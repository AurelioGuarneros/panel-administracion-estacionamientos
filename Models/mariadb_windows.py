"""Conexión y aprovisionamiento local para el panel Windows."""
from hashlib import sha1
import json
from pathlib import Path
import re
import secrets
import tempfile

import pymysql

HOST = '127.0.0.1'
PUERTO_PANEL = 3317
ROLES = ('importador', 'lector')
ERROR_GSSAPI = (
    'La cuenta solicita un complemento de autenticación que este cliente no admite '
    '(2059 o GSSAPI). Usa una cuenta local del panel con mysql_native_password '
    'o pide al administrador que aprovisione las cuentas dedicadas.'
)


def mensaje_conexion(error):
    argumentos = getattr(error, 'args', ())
    codigo = argumentos[0] if argumentos else None
    if codigo in (2059, 1251) or any('gssapi' in str(valor).lower() for valor in argumentos):
        return ERROR_GSSAPI
    if codigo == 1049:
        return 'La base de consulta aún no existe. Descarga e importa un respaldo antes de abrir reportes (1049).'
    if codigo in (1044, 1142, 1227):
        return f'MariaDB denegó un permiso para el esquema u operación solicitados ({codigo}).'
    if codigo == 1146:
        return 'Falta una tabla de la base de consulta. Verifica el respaldo importado (1146).'
    if codigo == 1045:
        return 'MariaDB rechazó las credenciales o el origen de la cuenta.'
    if codigo in (2002, 2003):
        return 'No se pudo conectar al servicio MariaDB local. Comprueba el puerto.'
    return 'No se pudo usar MariaDB. Comprueba la versión y los permisos de la cuenta.'


def conexion(puerto, usuario, clave, **opciones):
    if not isinstance(puerto, int) or not 1 <= puerto <= 65535:
        raise ValueError('Puerto MariaDB inválido.')
    return pymysql.connect(
        host=HOST, port=puerto, user=usuario, password=clave,
        charset='utf8mb4', local_infile=False, connect_timeout=5,
        read_timeout=60, write_timeout=60, **opciones,
    )


def comprobar_servidor(admin):
    with admin.cursor() as cursor:
        cursor.execute('SELECT VERSION()')
        version = cursor.fetchone()[0]
    if not re.match(r'^(?:5\.5\.5-)?10\.11\.\d+.*MariaDB', version, re.IGNORECASE):
        raise ValueError('Se requiere MariaDB 10.11 LTS.')
    return version


def modo_nombres(cursor):
    cursor.execute('SELECT @@lower_case_table_names')
    return cursor.fetchone()[0]


def esquema_servidor(esquema, modo):
    return esquema.lower() if modo == 1 else esquema


def aprovisionar(admin, bases):
    """Crea identidades nuevas. Solo concede permisos sobre los esquemas del catálogo."""
    bases = sorted(set(bases))
    if not bases or any(not re.fullmatch(r'db_[A-Za-z0-9_]{1,49}', base) for base in bases):
        raise ValueError('Catálogo de bases inválido.')
    comprobar_servidor(admin)
    sufijo = secrets.token_hex(6)
    cuentas = {
        rol: {'user': f'panel_{prefijo}_{sufijo}', 'password': secrets.token_hex(32)}
        for rol, prefijo in zip(ROLES, ('imp', 'lect'))
    }
    creadas = []
    try:
        with admin.cursor() as cursor:
            modo = modo_nombres(cursor)
            for rol, cuenta in cuentas.items():
                cursor.execute(
                    "CREATE USER %s@'127.0.0.1' IDENTIFIED VIA mysql_native_password USING %s",
                    (cuenta['user'], '*' + sha1(sha1(cuenta['password'].encode()).digest()).hexdigest().upper()),
                )
                creadas.append(cuenta['user'])
                for base in bases:
                    esquema = 'panel_stage_' + base if rol == 'importador' else base
                    # En GRANT los guiones bajos de esquemas se tratan como comodines.
                    literal = esquema_servidor(esquema, modo).replace('_', r'\_')
                    permisos = ('CREATE, DROP, INSERT, SELECT, ALTER, INDEX, REFERENCES'
                                if rol == 'importador' else 'SELECT, SHOW VIEW')
                    cursor.execute(f"GRANT {permisos} ON `{literal}`.* TO %s@'127.0.0.1'", cuenta['user'])
    except Exception:
        eliminar_cuentas(admin, creadas)
        raise
    return cuentas


def eliminar_cuentas(admin, usuarios):
    with admin.cursor() as cursor:
        for usuario in usuarios:
            cursor.execute("DROP USER %s@'127.0.0.1'", usuario)


def guardar_perfil(ruta, puerto, bases, cuentas):
    import win32crypt

    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    datos = json.dumps({'puerto': puerto, 'bases': sorted(set(bases)), 'cuentas': cuentas})
    protegido = win32crypt.CryptProtectData(datos.encode('utf-8'), 'Panel MariaDB', None, None, None, 1)
    # Publicación atómica sin sobrescribir el perfil de una configuración anterior.
    with tempfile.TemporaryDirectory(dir=ruta.parent) as carpeta:
        provisional = Path(carpeta) / 'mariadb.dpapi'
        provisional.write_bytes(protegido)
        provisional.rename(ruta)  # En Windows falla si el destino ya existe.


def leer_perfil(ruta):
    import win32crypt

    _, datos = win32crypt.CryptUnprotectData(Path(ruta).read_bytes(), None, None, None, 1)
    return json.loads(datos)


def ruta_perfil():
    from Tools.entorno_windows import datos_usuario

    return datos_usuario() / 'Config' / 'mariadb.dpapi'


def conectar_lector(base):
    ruta = ruta_perfil()
    if not ruta.is_file():
        return None
    perfil = leer_perfil(ruta)
    if base not in perfil['bases']:
        return None
    cuenta = perfil['cuentas']['lector']
    return conexion(perfil['puerto'], cuenta['user'], cuenta['password'], database=base)
