"""Activación de un respaldo validado en la instancia privada de Windows."""
from datetime import datetime
import os
import re
import subprocess
from uuid import uuid4

from activador_respaldos import RELACIONES_OBLIGATORIAS, verificar_integridad
from Models.bloqueo_respaldos import bloqueo
from Models.mariadb_windows import binario, conectar, directorio, motor
from Models.sql_respaldo import TABLAS

MARCA = '_panel_respaldo'


def inspeccionar(conexion, cursor, base, consulta=False):
    cursor.execute('SELECT TABLE_NAME, TABLE_TYPE FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s', (base,))
    nombres = {nombre for nombre, tipo in cursor.fetchall() if tipo == 'BASE TABLE'}
    if nombres - TABLAS - {MARCA}:
        raise RuntimeError('Hay tablas ajenas al Panel.')
    cursor.execute('SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=%s', (base,))
    if cursor.fetchone()[0]:
        raise RuntimeError('El esquema contiene disparadores.')
    cursor.execute('SELECT COUNT(*) FROM information_schema.VIEWS WHERE TABLE_SCHEMA=%s', (base,))
    if cursor.fetchone()[0] and not consulta:
        raise RuntimeError('El respaldo contiene vistas.')
    cursor.execute('SELECT TABLE_NAME, REFERENCED_TABLE_NAME, REFERENCED_TABLE_SCHEMA '
                   'FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=%s '
                   'AND REFERENCED_TABLE_SCHEMA IS NOT NULL', (base,))
    relaciones = cursor.fetchall()
    # Con lower_case_table_names=2, InnoDB puede devolver el esquema de la FK en minúsculas.
    esperadas = {(tabla.casefold(), ref.casefold()) for tabla, ref in RELACIONES_OBLIGATORIAS}
    if (any(esquema.casefold() != base.casefold() for _, _, esquema in relaciones)
            or {(tabla.casefold(), ref.casefold()) for tabla, ref, _ in relaciones} != esperadas):
        raise RuntimeError('El esquema contiene relaciones ajenas al respaldo esperado.')
    conteo = verificar_integridad(conexion, base, consulta=consulta, ignorar_mayusculas=True)
    if 'Cambios' in nombres:
        cursor.execute(f'SELECT COUNT(*) FROM `{base}`.`Cambios`')
        conteo['Cambios'] = cursor.fetchone()[0]
    return conteo, nombres


def respaldar(base, sello):
    puerto, estado = motor()
    carpeta = directorio() / 'resguardos'
    carpeta.mkdir(exist_ok=True)
    archivo = carpeta / (base + '_' + sello + '.sql')
    salida = archivo.open('xb')
    try:
        with salida:
            proceso = subprocess.run(
                [str(binario('mariadb-dump')), '--no-defaults', '--host=127.0.0.1',
                 f'--port={puerto}', '--user=panel_activador', '--single-transaction', base],
                env={**os.environ, 'MYSQL_PWD': estado['root']}, stdin=subprocess.DEVNULL,
                stdout=salida, stderr=subprocess.DEVNULL, timeout=300, creationflags=subprocess.CREATE_NO_WINDOW)
            if proceso.returncode or salida.tell() == 0:
                raise RuntimeError('No se pudo resguardar la base anterior.')
            salida.flush()
            os.fsync(salida.fileno())
    except BaseException:
        archivo.unlink(missing_ok=True)
        raise


def renombrar(cursor, pasos):
    cursor.execute('RENAME TABLE ' + ', '.join(
        f'`{origen}`.`{tabla}` TO `{destino}`.`{tabla}`'
        for origen, destino, tablas in pasos for tabla in sorted(tablas)))


def aislar_abandonada(temporal):
    """El importador mantiene GET_LOCK y el Panel mantiene actualizacion.lock."""
    if not re.fullmatch(r'panel_stage_db_[A-Za-z0-9_]{1,32}', temporal):
        raise ValueError('Temporal no autorizada.')
    with bloqueo(directorio() / 'activacion.lock'), conectar('root') as con, con.cursor() as c:
        c.execute('SELECT TABLE_NAME,TABLE_TYPE,ENGINE FROM information_schema.TABLES '
                  'WHERE TABLE_SCHEMA=%s', (temporal,))
        filas = c.fetchall()
        permitidas = {t.casefold() for t in TABLAS | {MARCA}}
        if not filas or any(t.casefold() not in permitidas or tipo != 'BASE TABLE' or motor != 'InnoDB'
                            for t, tipo, motor in filas):
            raise RuntimeError('Temporal con objetos desconocidos. Se conserva intacta.')
        c.execute('SELECT TABLE_SCHEMA, REFERENCED_TABLE_SCHEMA FROM information_schema.KEY_COLUMN_USAGE '
                  'WHERE REFERENCED_TABLE_SCHEMA IS NOT NULL')
        clave = temporal.casefold()
        if any((origen.casefold() == clave) != (ref.casefold() == clave) for origen, ref in c.fetchall()):
            raise RuntimeError('Temporal con referencias externas. Se conserva intacta.')
        destino = 'panel_revision_' + uuid4().hex
        c.execute(f'CREATE DATABASE `{destino}`')
        renombrar(c, [(temporal, destino, {t for t, _, _ in filas})])
        return destino


def activar(perfil, base, huella):
    if not re.fullmatch(r'db_[A-Za-z0-9_]{1,32}', base) or not re.fullmatch(r'[0-9a-f]{64}', huella):
        raise ValueError('Base o huella inválida.')
    if base not in {e['database'] for e in perfil['estaciones']}:
        raise PermissionError('Estación fuera del perfil privado.')
    temporal = 'panel_stage_' + base
    sello = datetime.now().strftime('%Y%m%d%H%M%S') + uuid4().hex[:5]
    anterior = 'panel_old_' + base + '_' + sello
    directorio().mkdir(parents=True, exist_ok=True)
    with bloqueo(directorio() / 'activacion.lock'), conectar('root') as conexion, conexion.cursor() as c:
        c.execute('SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s', (base, MARCA))
        if c.fetchone()[0]:
            c.execute(f'SELECT sha256 FROM `{base}`.`{MARCA}`')
            if c.fetchone() == (huella,):
                inspeccionar(conexion, c, base, consulta=True)
                return
        c.execute('SELECT GET_LOCK(SHA2(%s, 224), 0)', ('panel:restaurar:' + temporal,))
        if c.fetchone() != (1,):
            raise RuntimeError('Otra importación está preparando esta base.')
        preparado, nuevas = inspeccionar(conexion, c, temporal)
        c.execute('SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s', (base,))
        previas = set()
        if c.fetchone()[0]:
            vigente, previas = inspeccionar(conexion, c, base, consulta=True)
            if any(preparado.get(tabla, -1) < total for tabla, total in vigente.items()):
                raise RuntimeError('El respaldo contiene menos datos que la base actual.')
            c.execute(f'SELECT MAX(id),MAX(Entrada),MAX(Salida) FROM `{base}`.`Entradas`')
            antes = c.fetchone()
            c.execute(f'SELECT MAX(id),MAX(Entrada),MAX(Salida) FROM `{temporal}`.`Entradas`')
            if any(a is not None and (b is None or b < a) for a, b in zip(antes, c.fetchone())):
                raise RuntimeError('El respaldo es anterior a la base de consulta.')
            respaldar(base, sello)
            c.execute(f'CREATE DATABASE `{anterior}`')
        else:
            c.execute(f'CREATE DATABASE IF NOT EXISTS `{base}`')
        if MARCA not in nuevas:
            raise RuntimeError('Temporal sin validación SHA-256.')
        c.execute(f'SELECT sha256 FROM `{temporal}`.`{MARCA}`')
        if c.fetchall() != ((huella,),):
            raise RuntimeError('La huella de la base preparada no coincide.')
        renombrar(c, [(base, anterior, previas), (temporal, base, nuevas)])
        try:
            if inspeccionar(conexion, c, base, consulta=True)[0] != preparado:
                raise RuntimeError('La verificación posterior no coincide.')
        except Exception:
            renombrar(c, [(base, temporal, nuevas), (anterior, base, previas)])
            # Mantener el recibo en la temporal revertida para diagnóstico.
            raise
