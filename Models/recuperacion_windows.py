"""Perfil IMAP cifrado y composición con las cuentas locales de MariaDB."""
import json
from pathlib import Path
import tempfile

from Models import mariadb_windows


def ruta_correo():
    return mariadb_windows.ruta_perfil().with_name('imap.dpapi')


def leer_correo(ruta):
    import win32crypt

    _, datos = win32crypt.CryptUnprotectData(ruta.read_bytes(), None, None, None, 1)
    return json.loads(datos)


def guardar_correo(ruta, imap):
    import win32crypt

    ruta.parent.mkdir(parents=True, exist_ok=True)
    datos = json.dumps(imap).encode('utf-8')
    protegido = win32crypt.CryptProtectData(datos, 'Panel IMAP', None, None, None, 1)
    with tempfile.TemporaryDirectory(dir=ruta.parent) as directorio:
        provisional = Path(directorio) / ruta.name
        provisional.write_bytes(protegido)
        provisional.replace(ruta)


def perfil_recuperacion(catalogo):
    db = mariadb_windows.leer_perfil(mariadb_windows.ruta_perfil())
    imap = leer_correo(ruta_correo())
    registros = json.loads(Path(catalogo).read_text(encoding='utf-8'))['settings']
    return {
        'imap': imap,
        'mariadb': {'puerto': db['puerto'], **db['cuentas']},
        'estaciones': [r for r in registros if r['database'] in db['bases']
                       and r['name_config'] != 'Admin' and r.get('activo', True)],
    }
