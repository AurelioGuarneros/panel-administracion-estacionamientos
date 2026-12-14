"""Diagnóstico de MariaDB nativo con una instancia desechable del runner."""
import json
from io import BytesIO
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

import pymysql

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from activador_respaldos import verificar_integridad
from Models.sql_respaldo import sql_validado

BASE = "db_PUNTO_SANTA_ROSA_PV"

STAGE = 'panel_stage_' + BASE
ANTERIOR = 'panel_anterior_' + BASE



def respaldo(filas):
    relaciones = {
        'MovimientosPens': 'Pensionados',
        'MovsUsuarios': 'Usuarios',
        'PagosPens': 'Pensionados',
    }
    tablas = ('Cortes', 'Entradas', 'Pensionados', 'Usuarios', *relaciones)
    sentencias = []
    for tabla in tablas:
        columnas = '`id` int PRIMARY KEY'
        if tabla in relaciones:
            columnas += f', `padre` int, FOREIGN KEY (`padre`) REFERENCES `{relaciones[tabla]}` (`id`)'
        sentencias.append(f'CREATE TABLE `{tabla}` ({columnas}) ENGINE=InnoDB;')
    for fila in range(1, filas + 1):
        sentencias.append(f'INSERT INTO `Entradas` VALUES ({fila});')
    salida = BytesIO()
    with ZipFile(salida, 'w') as zip_sql:
        zip_sql.writestr('respaldo.sql', '\n'.join(sentencias))
    return salida.getvalue()

def conectar(puerto, usuario, clave):
    return pymysql.connect(host='127.0.0.1', port=puerto, user=usuario, password=clave,
                           autocommit=True, connect_timeout=2, read_timeout=10,
                           write_timeout=10, local_infile=False)


def iniciar(binarios, configuracion, puerto, clave, registro):
    proceso = subprocess.Popen(
        [str(binarios / 'mariadbd.exe'), f'--defaults-file={configuracion}', '--console'],
        stdin=subprocess.DEVNULL, stdout=registro, stderr=subprocess.STDOUT)
    inicio = time.monotonic()
    try:
        while time.monotonic() - inicio < 30 and proceso.poll() is None:
            try:
                return proceso, conectar(puerto, 'root', clave)
            except pymysql.MySQLError:
                time.sleep(0.3)
        raise RuntimeError('La instancia de prueba no quedó disponible.')
    except BaseException:
        proceso.kill()
        proceso.wait()
        raise


def detener(proceso, conexion):
    try:
        with conexion.cursor() as cursor:
            cursor.execute('SHUTDOWN')
        proceso.wait(timeout=20)
    finally:
        conexion.close()
        if proceso.poll() is None:
            proceso.kill()
            proceso.wait()


def importar(puerto, clave, carpeta, filas):
    archivo = carpeta / f'{filas}.zip'
    archivo.write_bytes(respaldo(filas))
    with conectar(puerto, 'panel_importador', clave) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(f'CREATE DATABASE IF NOT EXISTS `{STAGE}`')
            cursor.execute(f'USE `{STAGE}`')
            for sql in sql_validado(archivo, BASE):
                cursor.execute(sql)
            try:
                cursor.execute(f'DROP DATABASE `{BASE}`')
            except pymysql.err.OperationalError as error:
                assert error.args[0] in (1044, 1142), error.args[0]
            else:
                raise AssertionError('La cuenta de preparación pudo borrar el esquema de consulta.')
        return verificar_integridad(conexion, STAGE)


def activar(conexion, tablas, anterior=False):
    movimientos = []
    with conexion.cursor() as cursor:
        if anterior:
            cursor.execute(f'CREATE DATABASE `{ANTERIOR}`')
            movimientos.extend(f'`{BASE}`.`{tabla}` TO `{ANTERIOR}`.`{tabla}`' for tabla in tablas)
        movimientos.extend(f'`{STAGE}`.`{tabla}` TO `{BASE}`.`{tabla}`' for tabla in tablas)
        cursor.execute('RENAME TABLE ' + ', '.join(movimientos))


def consultar(puerto, clave, filas):
    with conectar(puerto, 'panel_lector', clave) as conexion, conexion.cursor() as cursor:
        cursor.execute(f'SELECT COUNT(*) FROM `{BASE}`.`Entradas`')
        assert cursor.fetchone() == (filas,)
        try:
            cursor.execute(f'DELETE FROM `{BASE}`.`Entradas`')
        except pymysql.err.OperationalError as error:
            assert error.args[0] in (1044, 1142), error.args[0]
        else:
            raise AssertionError('La cuenta lectora pudo escribir.')


def probar(distribucion, salida):
    binarios = distribucion / 'bin'
    with tempfile.TemporaryDirectory(prefix='panel-mariadb-ci-') as nombre:
        carpeta = Path(nombre)
        datos = carpeta / 'datos'
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            puerto = s.getsockname()[1]
        admin, importador, lector = (secrets.token_hex(24) for _ in range(3))
        configuracion = carpeta / 'mariadb.ini'
        configuracion.write_text(
            f'[mariadbd]\nbasedir="{distribucion.as_posix()}"\n'
            f'datadir="{datos.as_posix()}"\nport={puerto}\nbind-address=127.0.0.1\n'
            'lower-case-table-names=2\nlocal-infile=0\n', encoding='ascii')
        # Son claves efímeras de prueba, nunca se imprimen ni forman parte de un instalador.
        with (carpeta / 'servidor.log').open('wb') as registro:
            inicializar = subprocess.run(
                [str(binarios / 'mariadb-install-db.exe'), f'--datadir={datos}',
                 f'--config={configuracion}', f'--password={admin}'],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, timeout=60)
            if inicializar.returncode:
                raise RuntimeError(f'Inicialización nativa falló ({inicializar.returncode}).')
            proceso, conexion = iniciar(binarios, configuracion, puerto, admin, registro)
            try:
                with conexion.cursor() as cursor:
                    cursor.execute('SELECT @@lower_case_table_names, @@local_infile, @@bind_address')
                    assert cursor.fetchone() == (2, 0, '127.0.0.1')
                    cursor.execute(f'CREATE DATABASE `{BASE}`')
                    cursor.execute("CREATE USER 'panel_importador'@'localhost' IDENTIFIED BY %s", (importador,))
                    cursor.execute("CREATE USER 'panel_lector'@'localhost' IDENTIFIED BY %s", (lector,))
                    patron_stage = STAGE.replace('_', r'\_')
                    patron_base = BASE.replace('_', r'\_')
                    cursor.execute(f"GRANT CREATE, DROP, INSERT, SELECT, REFERENCES ON `{patron_stage}`.* TO 'panel_importador'@'localhost'")
                    cursor.execute(f"GRANT SELECT ON `{patron_base}`.* TO 'panel_lector'@'localhost'")
                activar(conexion, importar(puerto, importador, carpeta, 1))
                consultar(puerto, lector, 1)
                activar(conexion, importar(puerto, importador, carpeta, 2), anterior=True)
                with conexion.cursor() as cursor:
                    cursor.execute(f'SELECT COUNT(*) FROM `{ANTERIOR}`.`Entradas`')
                    assert cursor.fetchone() == (1,)
            finally:
                detener(proceso, conexion)
            proceso, conexion = iniciar(binarios, configuracion, puerto, admin, registro)
            try:
                consultar(puerto, lector, 2)
            finally:
                detener(proceso, conexion)
    salida.write_text(json.dumps({
        'resultado': 'OK', 'version': '11.4.14', 'lower_case_table_names': 2,
        'pruebas': ['local_sin_servicio', 'roles_restringidos', 'validador_sql_existente',
                    'activacion_rename', 'resguardo_anterior', 'reinicio_motor'],
    }, indent=2), encoding='utf-8')


if __name__ == '__main__':
    probar(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
