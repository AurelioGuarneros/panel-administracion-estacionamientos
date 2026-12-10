"""Transporte TCP local para preparar y verificar respaldos de MariaDB."""
from dataclasses import dataclass, field
from ipaddress import ip_address
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

import pymysql

from Models.sql_respaldo import MAX_SQL, sentencias, validar_sentencia


TABLAS_REQUERIDAS = frozenset({
    'Cortes', 'Entradas', 'MovimientosPens', 'MovsUsuarios',
    'PagosPens', 'Pensionados', 'Usuarios',
})


class ErrorRespaldo(Exception):
    """Diagnóstico sin credenciales, SQL del respaldo ni salidas del cliente."""


def puerto_mariadb(valor=3306):
    if isinstance(valor, str) and valor.isascii() and valor.isdecimal():
        valor = int(valor)
    if type(valor) is not int or not 1 <= valor <= 65535:
        raise ValueError('El puerto de MariaDB debe ser un entero de 1 a 65535.')
    return valor


def mensaje_conexion(error, base=None):
    codigo = error.args[0] if error.args else None
    if codigo == 1049:
        return (f'MariaDB no encuentra la base «{base}» (1049). '
                'Verifica el host, el puerto y que el respaldo ya esté importado.')
    if codigo == 1045:
        return 'MariaDB rechazó la cuenta (1045). Verifica los permisos y credenciales.'
    if codigo in (2002, 2003, 2006, 2013):
        return f'No hay conexión con MariaDB ({codigo}). Verifica el servicio y el puerto.'
    return 'MariaDB rechazó la operación. Revisa el servidor y los permisos de la cuenta.'


def nombre_base(nombre):
    if not isinstance(nombre, str) or not re.fullmatch(r'db_[a-z0-9_]{1,61}', nombre):
        raise ValueError('El nombre de base debe comenzar con db_ y usar letras minúsculas, dígitos o guion bajo.')
    return nombre


@dataclass(frozen=True)
class ConexionLocal:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    cliente: str | None = None

    def __post_init__(self):
        if not isinstance(self.host, str):
            raise ValueError('Indica una dirección local de MariaDB.')
        host = '127.0.0.1' if self.host.lower() == 'localhost' else self.host
        try:
            direccion = ip_address(host)
        except ValueError:
            raise ValueError('La importación requiere una dirección local de bucle invertido.') from None
        if not direccion.is_loopback:
            raise ValueError('La importación requiere una dirección local de bucle invertido.')
        object.__setattr__(self, 'host', str(direccion))
        object.__setattr__(self, 'port', puerto_mariadb(self.port))
        if not isinstance(self.user, str) or not self.user.strip():
            raise ValueError('Indica la cuenta local de importación.')

    def conectar(self, base=None):
        return pymysql.connect(host=self.host, port=self.port, user=self.user,
                               password=self.password, database=base, autocommit=True,
                               connect_timeout=5)


def buscar_cliente(cliente=None):
    if cliente is not None:
        ruta = Path(cliente)
        if not ruta.is_absolute() or not ruta.is_file():
            raise ErrorRespaldo('El cliente MariaDB configurado debe existir y tener una ruta absoluta.')
        return str(ruta)
    if os.name == 'nt':
        for carpeta in os.get_exec_path():
            if not Path(carpeta).is_absolute():
                continue
            for nombre in ('mariadb.exe', 'mysql.exe'):
                ruta = Path(carpeta) / nombre
                if ruta.is_file():
                    return str(ruta)
        for nombre in ('mariadb.exe', 'mysql.exe'):
            ruta = Path('C:/xampp/mysql/bin') / nombre
            if ruta.is_file():
                return str(ruta)
    else:
        ruta = shutil.which('mariadb') or shutil.which('mysql')
        if ruta:
            return ruta
    raise ErrorRespaldo('No se encontró el cliente de MariaDB para importar respaldos.')


def ejecutar_importacion(configuracion, cliente, sql, base):
    entorno = dict(os.environ, MYSQL_PWD=configuracion.password)
    comando = [
        cliente, '--no-defaults', '--protocol=TCP',
        f'--host={configuracion.host}', f'--port={configuracion.port}',
        f'--user={configuracion.user}', '--default-character-set=utf8mb4',
        '--batch', '--binary-mode', '--local-infile=0', '--skip-reconnect',
        f'--database={base}',
    ]
    opciones = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
    try:
        resultado = subprocess.run(comando, env=entorno, stdin=sql, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.PIPE, timeout=1800, **opciones)
    except FileNotFoundError:
        raise ErrorRespaldo('No se pudo iniciar el cliente MariaDB.') from None
    except subprocess.TimeoutExpired:
        raise ErrorRespaldo('La importación superó el tiempo máximo. Conserva el respaldo para reintentar.') from None
    if resultado.returncode:
        coincidencia = re.search(rb'(?m)^ERROR (\d+)\b', resultado.stderr)
        codigo = int(coincidencia[1]) if coincidencia else None
        if codigo in (1049, 1045, 2002, 2003, 2006, 2013):
            raise ErrorRespaldo(mensaje_conexion(Exception(codigo), base))
        detalle = f' ({codigo})' if codigo is not None else ''
        raise ErrorRespaldo(f'MariaDB rechazó el SQL del respaldo{detalle}. La base temporal no se abrirá.')



def verificar_permisos(cursor):
    """Rechaza cuentas con acceso a esquemas ajenos al área de preparación."""
    cursor.execute('SHOW GRANTS')
    restringida = False
    for (permiso,) in cursor.fetchall():
        permiso = permiso.upper()
        if permiso.startswith('GRANT USAGE ON *.* TO ') and ' WITH GRANT OPTION' not in permiso:
            continue
        if re.match(r'GRANT [A-Z ,]+ ON `PANEL\\_STAGE\\_%`\.\* TO ', permiso) and ' WITH GRANT OPTION' not in permiso:
            restringida = True
            continue
        raise ErrorRespaldo('La cuenta de importación tiene permisos fuera del área de preparación.')
    if not restringida:
        raise ErrorRespaldo('La cuenta de importación requiere permisos sobre los esquemas de preparación.')


def eliminar_generacion(configuracion, base):
    if not re.fullmatch(r'panel_stage_db_[a-z0-9_]+_[0-9a-f]{12}', base):
        raise ErrorRespaldo('El esquema no pertenece al registro de importación.')
    with configuracion.conectar() as conexion, conexion.cursor() as cursor:
        verificar_permisos(cursor)
        cursor.execute(f'DROP DATABASE IF EXISTS `{base}`')


def restaurar_zip(archivo, base, configuracion, *, registrar=None):
    """Crea una base nueva y devuelve su nombre solo si contiene las tablas requeridas."""
    base = nombre_base(base)
    # MariaDB admite identificadores de hasta 64 caracteres.
    temporal = f'panel_stage_{base[:39]}_{uuid4().hex[:12]}'
    cliente = buscar_cliente(configuracion.cliente)
    creada = False
    verificada = False
    try:
        with ZipFile(archivo) as zip_sql, tempfile.TemporaryFile() as sql:
            entradas = [entrada for entrada in zip_sql.infolist() if not entrada.is_dir()]
            if len(entradas) != 1 or not entradas[0].filename.lower().endswith('.sql'):
                raise ErrorRespaldo('El respaldo debe contener un único archivo SQL.')
            if entradas[0].file_size > MAX_SQL:
                raise ErrorRespaldo('El SQL del respaldo supera el tamaño admitido.')
            with zip_sql.open(entradas[0]) as entrada:
                for sentencia in sentencias(entrada):
                    segura = validar_sentencia(sentencia, base)
                    if segura:
                        sql.write((segura + ';\n').encode('utf-8'))
            if not sql.tell():
                raise ErrorRespaldo('El archivo SQL del respaldo está vacío.')
            sql.seek(0)
            with configuracion.conectar() as conexion, conexion.cursor() as cursor:
                verificar_permisos(cursor)
                cursor.execute(f'CREATE DATABASE `{temporal}`')
            creada = True
            if registrar is not None:
                registrar(temporal)
            ejecutar_importacion(configuracion, cliente, sql, temporal)
        with configuracion.conectar(temporal) as conexion, conexion.cursor() as cursor:
            cursor.execute('SHOW TABLES')
            tablas = [fila[0] for fila in cursor.fetchall()]
            if not TABLAS_REQUERIDAS.issubset(tablas):
                raise ErrorRespaldo('El respaldo no contiene todas las tablas requeridas.')
            cursor.execute('SELECT MAX(FechaIni) FROM Cortes')
            ultimo_corte = cursor.fetchone()[0]
            verificada = True
    except pymysql.MySQLError as error:
        raise ErrorRespaldo(mensaje_conexion(error, temporal)) from None
    except (BadZipFile, NotImplementedError, RuntimeError):
        raise ErrorRespaldo('El ZIP está dañado, cifrado o usa una compresión incompatible.') from None
    except OSError:
        raise ErrorRespaldo('No se pudo leer el respaldo, escribir el archivo temporal o ejecutar el cliente.') from None
    except (ValueError, IndexError):
        raise ErrorRespaldo('El SQL contiene instrucciones fuera del formato de respaldo admitido.') from None
    finally:
        if creada and not verificada:
            try:
                eliminar_generacion(configuracion, temporal)
            except (pymysql.MySQLError, ErrorRespaldo):
                # El registro de la importación permite reintentar la limpieza.
                pass
    return temporal, tablas, ultimo_corte
