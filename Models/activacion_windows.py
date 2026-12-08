"""Activación de bases de consulta MariaDB con autorización administrativa puntual."""
import re
from secrets import token_hex

from activador_respaldos import (
    RELACIONES_OBLIGATORIAS, TABLAS_OBLIGATORIAS, nombre_tabla,
    validar_nombre, verificar_integridad,
)

MARCA = '_panel_respaldo'


def tabla(esquema, nombre):
    if nombre != MARCA:
        validar_nombre(nombre)
    return f'`{validar_nombre(esquema)}`.`{nombre}`'


def inspeccionar(cursor, esquema, ignorar_mayusculas, *, previa=False):
    cursor.execute('SELECT TABLE_NAME, TABLE_TYPE, ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s',
                   (esquema,))
    tablas = set()
    tiene_vistas = False
    for nombre, tipo, motor in cursor.fetchall():
        if previa and tipo == 'VIEW':
            tiene_vistas = True
            continue
        if tipo != 'BASE TABLE' or motor != 'InnoDB':
            raise RuntimeError('La base contiene objetos incompatibles con el intercambio.')
        tabla(esquema, nombre)
        tablas.add(nombre)
    cursor.execute('SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=%s', (esquema,))
    if cursor.fetchone()[0]:
        raise RuntimeError('La base contiene disparadores.')
    cursor.execute(
        'SELECT TABLE_SCHEMA, TABLE_NAME, REFERENCED_TABLE_SCHEMA, REFERENCED_TABLE_NAME '
        'FROM information_schema.KEY_COLUMN_USAGE WHERE REFERENCED_TABLE_SCHEMA IS NOT NULL '
        'AND (TABLE_SCHEMA=%s OR REFERENCED_TABLE_SCHEMA=%s)', (esquema, esquema),
    )
    relaciones = set()
    for origen, hija, destino, padre in cursor.fetchall():
        comparar = str.casefold if ignorar_mayusculas else str
        if comparar(origen) != comparar(esquema) or comparar(destino) != comparar(esquema):
            raise RuntimeError('La base tiene claves foráneas con otro esquema.')
        relaciones.add((nombre_tabla(hija, ignorar_mayusculas), nombre_tabla(padre, ignorar_mayusculas)))
    normalizadas = {nombre_tabla(t, ignorar_mayusculas) for t in tablas} - {MARCA}
    if tiene_vistas and not tablas:
        raise RuntimeError('La base contiene vistas sin tablas del Panel.')
    if tablas and (not TABLAS_OBLIGATORIAS <= normalizadas
                   or normalizadas - TABLAS_OBLIGATORIAS - {'Cambios', 'cambios'}
                   or relaciones != RELACIONES_OBLIGATORIAS):
        raise RuntimeError('La estructura no corresponde a una base de consulta del Panel.')
    return tablas


def activar(admin, base, huella):
    if not re.fullmatch(r'db_[A-Za-z0-9_]{1,49}', base) or not re.fullmatch(r'[0-9a-f]{64}', huella):
        raise ValueError('Base o huella inválida.')
    from Models.mariadb_windows import comprobar_servidor, esquema_servidor, modo_nombres

    comprobar_servidor(admin)
    with admin.cursor() as cursor:
        modo = modo_nombres(cursor)
        base = esquema_servidor(base, modo)
        temporal = 'panel_stage_' + base
        plegar = bool(modo)
        # El bloqueo del servidor también cubre diferentes perfiles de Windows.
        cursor.execute('SELECT GET_LOCK(%s, 0)', ('panel:' + base.lower(),))
        if cursor.fetchone()[0] != 1:
            raise RuntimeError('Hay otra activación en curso.')
        try:
            _intercambiar(admin, cursor, base, temporal, huella, plegar)
        finally:
            cursor.execute('SELECT RELEASE_LOCK(%s)', ('panel:' + base.lower(),))


def _intercambiar(admin, cursor, base, temporal, huella, plegar):
    nuevas = inspeccionar(cursor, temporal, plegar)
    anteriores = inspeccionar(cursor, base, plegar, previa=True)
    preparadas = verificar_integridad(admin, temporal, ignorar_mayusculas=plegar)
    if anteriores:
        if anteriores - {MARCA} - nuevas:
            raise RuntimeError('El respaldo omite tablas de la base activa.')
        actuales = verificar_integridad(admin, base, ignorar_mayusculas=plegar, permitir_activa=True)
        if any(preparadas[t] < cantidad for t, cantidad in actuales.items()):
            raise RuntimeError('El respaldo contiene menos filas que la base activa.')
        ultimos = []
        for esquema in (base, temporal):
            cursor.execute(f'SELECT MAX(id),MAX(Entrada),MAX(Salida) FROM {tabla(esquema, "Entradas")}')
            ultimos.append(cursor.fetchone())
        if any(a is not None and (b is None or b < a) for a, b in zip(*ultimos)):
            raise RuntimeError('El respaldo es anterior a la base activa.')

    archivo = 'panel_anterior_' + base.lower()[:32] + '_' + token_hex(8)
    if anteriores:
        cursor.execute(f'CREATE DATABASE `{archivo}`')
    cursor.execute(f'CREATE DATABASE IF NOT EXISTS `{base}`')
    cursor.execute(f'DROP TABLE IF EXISTS {tabla(temporal, MARCA)}')
    cursor.execute(f'CREATE TABLE {tabla(temporal, MARCA)} (sha256 CHAR(64) NOT NULL, '
                   'activado TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)) ENGINE=InnoDB')
    cursor.execute(f'INSERT INTO {tabla(temporal, MARCA)} (sha256) VALUES (%s)', (huella,))
    movimientos = [(base, archivo, t) for t in sorted(anteriores)]
    movimientos += [(temporal, base, t) for t in sorted(nuevas | {MARCA})]
    _renombrar(cursor, movimientos)
    try:
        inspeccionar(cursor, base, plegar, previa=True)
        if verificar_integridad(admin, base, ignorar_mayusculas=plegar, permitir_activa=True) != preparadas:
            raise RuntimeError('Las filas de la base activada no coinciden.')
    except Exception:
        _renombrar(cursor, [(destino, origen, t) for origen, destino, t in reversed(movimientos)])
        raise


def _renombrar(cursor, movimientos):
    cursor.execute('RENAME TABLE ' + ', '.join(
        f'{tabla(origen, t)} TO {tabla(destino, t)}' for origen, destino, t in movimientos
    ))
