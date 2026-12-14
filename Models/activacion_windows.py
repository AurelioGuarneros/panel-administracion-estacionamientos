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
        if MARCA in nuevas:
            c.execute(f'SELECT sha256 FROM `{temporal}`.`{MARCA}`')
            if c.fetchall() != ((huella,),):
                raise RuntimeError('La huella de la base preparada no coincide.')
            c.execute(f'DROP TABLE `{temporal}`.`{MARCA}`')
        c.execute(f'CREATE TABLE `{temporal}`.`{MARCA}` (sha256 CHAR(64) NOT NULL, '
                  'activado TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)) ENGINE=InnoDB')
        c.execute(f'INSERT INTO `{temporal}`.`{MARCA}` VALUES (%s,DEFAULT)', (huella,))
        nuevas.add(MARCA)
        try:
            renombrar(c, [(base, anterior, previas), (temporal, base, nuevas)])
        except Exception:
            c.execute(f'DROP TABLE `{temporal}`.`{MARCA}`')
            raise
        try:
            if inspeccionar(conexion, c, base, consulta=True)[0] != preparado:
                raise RuntimeError('La verificación posterior no coincide.')
        except Exception:
            renombrar(c, [(base, temporal, nuevas), (anterior, base, previas)])
            c.execute(f'DROP TABLE `{temporal}`.`{MARCA}`')
            raise
