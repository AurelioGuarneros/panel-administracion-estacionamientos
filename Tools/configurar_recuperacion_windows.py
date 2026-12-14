"""Alta y migración del perfil privado de recuperación para Windows."""
import json
from pathlib import Path

from Models.configuracion_respaldos import validar_perfil
from Models.mariadb_windows import autorizar, directorio, guardar_privado, leer_privado
from Tools.configurar_respaldos import estaciones_catalogo
from Tools.entorno_windows import datos_usuario


def ruta():
    return directorio() / 'recuperacion.dpapi'


def leer():
    if not ruta().exists():
        return None
    perfil = leer_privado(ruta())
    validar_perfil(perfil, nativo_windows=True)
    return {**perfil, '_mariadb_windows': True}


def configurar(imap=None, origen=None, catalogo=None):
    catalogo = catalogo or datos_usuario() / 'Config/config_files/database_connection_configuration.json'
    estaciones = estaciones_catalogo(catalogo)
    if origen:
        anterior = validar_perfil(json.loads(Path(origen).read_text(encoding='utf-8-sig')))
        imap = anterior['imap']
        autorizadas = {(e['database'], e['email'].casefold()) for e in anterior['estaciones']}
        estaciones = [e for e in estaciones if (e['database'], e['email'].casefold()) in autorizadas]
    if not estaciones:
        raise ValueError('El perfil no autoriza estaciones activas del catálogo.')
    previo = leer()
    if previo and {
        (e['database'], e['email'].casefold()) for e in previo['estaciones']
    } != {(e['database'], e['email'].casefold()) for e in estaciones}:
        raise ValueError('No se puede sustituir el conjunto de estaciones autorizadas de una instancia existente.')
    perfil = validar_perfil({'version': 1, 'imap': imap, 'estaciones': estaciones}, nativo_windows=True)
    autorizar(estaciones)
    guardar_privado(ruta(), perfil)
    return leer()
