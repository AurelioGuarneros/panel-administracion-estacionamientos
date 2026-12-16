"""Instancia privada de MariaDB, administrada por la sesión de Windows del Panel."""
import atexit
from contextlib import suppress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import tempfile
from threading import RLock
import time

import pymysql

from Tools.entorno_windows import datos_usuario, recursos

_LOCK = RLock()
_MOTOR = None


def directorio():
    return datos_usuario() / 'mariadb-nativo'


def binario(nombre):
    return recursos() / 'MariaDB/bin' / (nombre + '.exe')


def guardar_privado(ruta, datos):
    import win32crypt
    cifrado = win32crypt.CryptProtectData(json.dumps(datos).encode(), 'Panel de Estacionamientos',
                                          None, None, None, 1)
    with tempfile.NamedTemporaryFile(dir=ruta.parent, delete=False) as archivo:
        temporal = Path(archivo.name)
        try:
            archivo.write(cifrado)
            archivo.flush()
            os.fsync(archivo.fileno())
        except BaseException:
            archivo.close()
            temporal.unlink(missing_ok=True)
            raise
    try:
        temporal.replace(ruta)
    finally:
        temporal.unlink(missing_ok=True)


def leer_privado(ruta):
    import win32crypt
    return json.loads(win32crypt.CryptUnprotectData(ruta.read_bytes(), None, None, None, 1)[1])


def ejecutar(argumentos, contenido=None, timeout=120):
    proceso = subprocess.run(argumentos, input=contenido, stdin=subprocess.DEVNULL if contenido is None else None,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    if proceso.returncode:
        raise RuntimeError(f'MariaDB no completó el paso {Path(argumentos[0]).stem} ({proceso.returncode}).')


def _ini(ruta, datos, puerto):
    ruta.write_text(
        f'[mysqld]\nbasedir="{binario("mariadbd").parents[1].as_posix()}"\n'
        f'datadir="{datos.as_posix()}"\nport={puerto}\nbind-address=127.0.0.1\n'
        'lower-case-table-names=2\nlocal-infile=0\nskip-name-resolve\n', encoding='utf-8')


def _crear(raiz):
    # El motor auxiliar de inicialización no escucha TCP. La única clave sale por stdin.
    estado = {rol: secrets.token_hex(32) for rol in ('root', 'importador', 'lector')}
    with tempfile.TemporaryDirectory(prefix='inicializar-', dir=raiz) as temporal:
        etapa = Path(temporal)
        datos = etapa / 'datos'
        configuracion = etapa / 'inicial.ini'
        _ini(configuracion, datos, 3306)
        ejecutar([str(binario('mariadb-install-db')), f'--datadir={datos}', f'--config={configuracion}'])
        sql = (
            "UPDATE mysql.global_priv SET Priv=JSON_SET(Priv,'$.plugin','mysql_native_password',"
            f"'$.authentication_string',PASSWORD('{estado['root']}')) WHERE User='root' AND Host='localhost';\n"
            "DELETE FROM mysql.global_priv WHERE User='' OR (User='root' AND Host<>'localhost');\n"
            "FLUSH PRIVILEGES;\n"
            f"CREATE USER 'panel_importador'@'127.0.0.1' IDENTIFIED BY '{estado['importador']}';\n"
            f"CREATE USER 'panel_lector'@'127.0.0.1' IDENTIFIED BY '{estado['lector']}';\n"
        )
        # root por loopback literal, con la misma clave, para skip-name-resolve.
        sql += f"CREATE USER 'panel_activador'@'127.0.0.1' IDENTIFIED BY '{estado['root']}';\n"
        sql += "GRANT ALL PRIVILEGES ON *.* TO 'panel_activador'@'127.0.0.1' WITH GRANT OPTION;\n"
        ejecutar([str(binario('mariadbd')), f'--defaults-file={configuracion}', '--bootstrap',
                  '--skip-networking', '--console'], sql.encode('ascii'))
        guardar_privado(raiz / 'motor.dpapi', estado)
        datos.rename(raiz / 'datos')
    return estado


def _conectar(puerto, usuario, clave, **opciones):
    return pymysql.connect(host='127.0.0.1', port=puerto, user=usuario, password=clave,
                           autocommit=opciones.pop('autocommit', True), local_infile=False,
                           charset='utf8mb4', connect_timeout=2, read_timeout=300,
                           write_timeout=300, **opciones)


def _cerrar(proceso, puerto, estado):
    if proceso.poll() is not None:
        return
    with suppress(OSError, pymysql.MySQLError, subprocess.TimeoutExpired):
        with _conectar(puerto, 'panel_activador', estado['root']) as conexion, conexion.cursor() as cursor:
            cursor.execute('SHUTDOWN')
        proceso.wait(timeout=15)
    if proceso.poll() is None:
        proceso.terminate()
        proceso.wait(timeout=10)



def _asignar_trabajo(proceso):
    import win32api
    import win32job

    trabajo = win32job.CreateJobObject(None, 'Local\\PanelMariaDB-' + secrets.token_hex(16))
    try:
        clase = win32job.JobObjectExtendedLimitInformation
        limites = win32job.QueryInformationJobObject(trabajo, clase)
        limites['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(trabajo, clase, limites)
        # PROCESS_SET_QUOTA | PROCESS_TERMINATE, requeridos por AssignProcessToJobObject.
        proceso_handle = win32api.OpenProcess(0x0101, False, proceso.pid)
        try:
            win32job.AssignProcessToJobObject(trabajo, proceso_handle)
        finally:
            proceso_handle.Close()
        return trabajo
    except BaseException:
        trabajo.Close()
        raise

def motor():
    global _MOTOR
    with _LOCK:
        if _MOTOR and _MOTOR[0].poll() is None:
            return _MOTOR[1:]
        raiz = directorio()
        raiz.mkdir(parents=True, exist_ok=True)
        from Models.bloqueo_respaldos import bloqueo
        with bloqueo(raiz / 'arranque.lock'):
            datos = raiz / 'datos'
            estado = leer_privado(raiz / 'motor.dpapi') if datos.exists() else _crear(raiz)
            with socket.socket() as reserva:
                reserva.bind(('127.0.0.1', 0))
                puerto = reserva.getsockname()[1]
            configuracion = raiz / 'motor.ini'
            _ini(configuracion, datos, puerto)
            proceso = subprocess.Popen(
                [str(binario('mariadbd')), f'--defaults-file={configuracion}', '--console'],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)
            trabajo = None
            try:
                trabajo = _asignar_trabajo(proceso)
                limite = time.monotonic() + 35
                while time.monotonic() < limite and proceso.poll() is None:
                    try:
                        with _conectar(puerto, 'panel_activador', estado['root']) as conexion, conexion.cursor() as cursor:
                            cursor.execute('SELECT @@datadir, @@lower_case_table_names, @@bind_address, @@local_infile')
                            carpeta, caso, ip, infile = cursor.fetchone()
                            if (Path(carpeta).resolve() != datos.resolve() or (caso, ip, infile) != (2, '127.0.0.1', 0)):
                                raise RuntimeError('La instancia MariaDB no coincide con la configuración privada.')
                        _MOTOR = proceso, puerto, estado
                        atexit.register(trabajo.Close)
                        atexit.register(_cerrar, proceso, puerto, estado)
                        return puerto, estado
                    except pymysql.err.OperationalError:
                        time.sleep(.25)
                raise RuntimeError('No se pudo abrir la instancia privada de MariaDB.')
            except BaseException:
                if proceso.poll() is None:
                    proceso.terminate()
                    proceso.wait(timeout=10)
                if trabajo is not None:
                    trabajo.Close()
                raise


def validar_version(base, nombre):
    if (not re.fullmatch(r'db_[A-Za-z0-9_]{1,32}', base) or
            not re.fullmatch('panel_stage_' + base + '_[0-9a-f]{16}', nombre)):
        raise ValueError('Versión de base inválida.')
    return nombre


def vigente(base):
    if not re.fullmatch(r'db_[A-Za-z0-9_]{1,32}', base):
        raise ValueError('Base no autorizada.')
    ruta = directorio() / (base + '.vigente')
    if not ruta.exists():
        return base
    return validar_version(base, leer_privado(ruta)['esquema'])


def conectar(rol, **opciones):
    if rol == 'lector' and opciones.get('database'):
        base = opciones['database']
        version = opciones.pop('version', None)
        opciones['database'] = validar_version(base, version) if version else vigente(base)
    usuario = {'root': 'panel_activador', 'lector': 'panel_lector',
               'importador': 'panel_importador'}[rol]
    puerto, estado = motor()
    return _conectar(puerto, usuario, estado[rol], **opciones)


def autorizar(estaciones):
    with conectar('root') as conexion, conexion.cursor() as cursor:
        for estacion in estaciones:
            base = estacion['database']
            if not re.fullmatch(r'db_[A-Za-z0-9_]{1,32}', base):
                raise ValueError('Nombre de base no válido para la instancia privada.')
            base = base.replace('_', r'\_')
            cursor.execute(f"GRANT CREATE,DROP,INSERT,SELECT,REFERENCES,ALTER,INDEX ON "
                           f"`panel\\_stage\\_{base}`.* TO 'panel_importador'@'127.0.0.1'")
            cursor.execute(f"GRANT SELECT,SHOW VIEW ON `{base}`.* TO 'panel_lector'@'127.0.0.1'")
