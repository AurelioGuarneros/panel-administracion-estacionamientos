"""Activación de un respaldo validado en la instancia privada de Windows."""
from datetime import datetime
import os
import re
import subprocess
from uuid import uuid4
from contextlib import contextmanager

from activador_respaldos import RELACIONES_OBLIGATORIAS, verificar_integridad
from Models.bloqueo_respaldos import bloqueo
from Models.mariadb_windows import (binario, conectar, directorio, motor, guardar_privado,
                                    leer_privado, validar_version, vigente)
from Models.sql_respaldo import TABLAS

MARCA = '_panel_respaldo'


def inspeccionar(conexion, cursor, base, consulta=False, legado=False):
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
    esquemas = {base.casefold()}
    # Solo al comparar una instalación anterior con recibo del Panel. MariaDB
    # 11.4.14/Windows puede persistir la FK con el nombre previo al RENAME.
    # verificar_integridad comprueba los padres en la propia base de consulta.
    if legado and consulta and MARCA in nombres:
        esquemas.add('panel_stage_' + base.casefold())
    if (any(esquema.casefold() not in esquemas for _, _, esquema in relaciones)
            or {(tabla.casefold(), ref.casefold()) for tabla, ref, _ in relaciones} != esperadas):
        raise RuntimeError('El esquema contiene relaciones ajenas al respaldo esperado.')
    conteo = verificar_integridad(conexion, base, consulta=base.startswith('db_'),
                                  ignorar_mayusculas=True)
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


def bloquear(c, base):
    c.execute('SELECT GET_LOCK(SHA2(%s, 224), 0)', ('panel:restaurar:panel_stage_' + base,))
    if c.fetchone() != (1,):
        raise RuntimeError('Otra importación está preparando esta base.')


@contextmanager
def preparar_version(perfil, base, notificar):
    """Crear una versión independiente. Nunca escribir en una temporal de otra sesión."""
    temporal = validar_version(base, 'panel_stage_' + base + '_' + uuid4().hex[:16])
    if base not in {e['database'] for e in perfil['estaciones']}:
        raise PermissionError('Estación fuera del perfil privado.')
    pendiente = directorio() / (base + '.pendiente')
    with conectar('root') as con, con.cursor() as c:
        bloquear(c, base)
        if pendiente.exists():
            previa = validar_version(base, leer_privado(pendiente)['esquema'])
            if previa != vigente(base):
                notificar(f'aislada={previa} vigente=intacta')
        elif vigente(base) == base:
            c.execute('SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s',
                      ('panel_stage_' + base,))
            if c.fetchone()[0]:
                notificar(f'aislada=panel_stage_{base} vigente=intacta')
        guardar_privado(pendiente, {'esquema': temporal})
        notificar(f'temporal={temporal} etapa=preparacion')
        c.execute(f'CREATE DATABASE `{temporal}`')
        patron = temporal.replace('_', r'\_')
        cuenta = f"ON `{patron}`.* TO 'panel_importador'@'127.0.0.1'"
        c.execute('GRANT CREATE,DROP,INSERT,SELECT,REFERENCES,ALTER,INDEX ' + cuenta)
        try:
            yield temporal
        except Exception as exc:
            exc.temporal_panel = temporal
            raise
        finally:
            c.execute('REVOKE ALL PRIVILEGES ' + cuenta.replace(' TO ', ' FROM '))


def activar(perfil, base, huella, temporal):
    validar_version(base, temporal)
    if not re.fullmatch(r'[0-9a-f]{64}', huella):
        raise ValueError('Huella inválida.')
    if base not in {e['database'] for e in perfil['estaciones']}:
        raise PermissionError('Estación fuera del perfil privado.')
    pendiente = directorio() / (base + '.pendiente')
    with bloqueo(directorio() / 'activacion.lock'), conectar('root') as conexion, conexion.cursor() as c:
        bloquear(c, base)
        if leer_privado(pendiente)['esquema'] != temporal:
            raise RuntimeError('La preparación fue sustituida.')
        actual = vigente(base)
        preparado, nuevas = inspeccionar(conexion, c, temporal)
        if MARCA not in nuevas:
            raise RuntimeError('Temporal sin validación SHA-256.')
        c.execute(f'SELECT sha256 FROM `{temporal}`.`{MARCA}`')
        if c.fetchall() != ((huella,),):
            raise RuntimeError('La huella de la base preparada no coincide.')
        c.execute('SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s', (actual,))
        if c.fetchone()[0]:
            anterior, _ = inspeccionar(conexion, c, actual, consulta=True, legado=actual == base)
            if any(preparado.get(tabla, -1) < total for tabla, total in anterior.items()):
                raise RuntimeError('El respaldo contiene menos datos que la base actual.')
            c.execute(f'SELECT MAX(id),MAX(Entrada),MAX(Salida) FROM `{actual}`.`Entradas`')
            antes = c.fetchone()
            c.execute(f'SELECT MAX(id),MAX(Entrada),MAX(Salida) FROM `{temporal}`.`Entradas`')
            if any(a is not None and (b is None or b < a) for a, b in zip(antes, c.fetchone())):
                raise RuntimeError('El respaldo es anterior a la base de consulta.')
            respaldar(actual, datetime.now().strftime('%Y%m%d%H%M%S') + uuid4().hex[:5])
        elif actual != base:
            raise RuntimeError('No se encuentra la versión vigente.')
        patron = temporal.replace('_', r'\_')
        c.execute(f"GRANT SELECT,SHOW VIEW ON `{patron}`.* TO 'panel_lector'@'127.0.0.1'")
        # Probar la cuenta de consulta antes de publicar. El reemplazo del archivo
        # DPAPI es atómico y las consultas ya abiertas conservan su versión.
        with conectar('lector', database=base, version=temporal) as lector, lector.cursor() as consulta:
            if inspeccionar(lector, consulta, temporal)[0] != preparado:
                raise RuntimeError('La verificación posterior no coincide.')
        guardar_privado(directorio() / (base + '.vigente'),
                        {'esquema': temporal, 'anterior': actual, 'sha256': huella})
        # Si el proceso termina aquí, la siguiente preparación reconoce el
        # marcador coincidente como ya publicado y lo sustituye.
        try:
            pendiente.unlink(missing_ok=True)
        except OSError:
            pass
