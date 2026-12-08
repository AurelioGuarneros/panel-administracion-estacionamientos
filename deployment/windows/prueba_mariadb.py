"""Verificación real en Windows. Usa exclusivamente una instancia efímera de CI."""
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import pymysql
from Models import mariadb_windows as maria


def probar():
    puerto = maria.PUERTO_PANEL
    with maria.conexion(puerto, 'root', os.environ.pop('PANEL_CI_MARIADB_CLAVE'), autocommit=True) as admin:
        assert maria.comprobar_servidor(admin).startswith('10.11.')
        if '--despues-de-reinstalar' in sys.argv:
            with admin.cursor() as cursor:
                cursor.execute('SELECT valor FROM db_panel_prueba.testigo')
                assert cursor.fetchall() == ((19,),)
            return
        with admin.cursor() as cursor:
            cursor.execute('CREATE DATABASE db_panel_prueba')
            cursor.execute('CREATE DATABASE dbXpanelXprueba')
            cursor.execute('CREATE TABLE db_panel_prueba.testigo (valor INT)')
            cursor.execute('INSERT INTO db_panel_prueba.testigo VALUES (19)')
        cuentas = maria.aprovisionar(admin, ['db_panel_prueba'])
        with admin.cursor() as cursor:
            for cuenta in cuentas.values():
                cursor.execute("SELECT plugin FROM mysql.user WHERE User=%s AND Host='127.0.0.1'", cuenta['user'])
                assert cursor.fetchone() == ('mysql_native_password',)
        try:
            maria.conexion(puerto, cuentas['lector']['user'], 'credencial-incorrecta-de-prueba').close()
        except pymysql.err.OperationalError as error:
            assert error.args[0] == 1045
        else:
            raise AssertionError('La cuenta aceptó una contraseña incorrecta.')
        with tempfile.TemporaryDirectory() as carpeta:
            perfil = Path(carpeta) / 'mariadb.dpapi'
            maria.guardar_perfil(perfil, puerto, ['db_panel_prueba'], cuentas)
            assert maria.leer_perfil(perfil)['cuentas'] == cuentas
            assert all(c['password'].encode() not in perfil.read_bytes() for c in cuentas.values())
        for rol, cuenta in cuentas.items():
            with maria.conexion(puerto, cuenta['user'], cuenta['password'], autocommit=True) as cliente:
                with cliente.cursor() as cursor:
                    cursor.execute('SELECT CURRENT_USER()')
                    assert cursor.fetchone()[0] == cuenta['user'] + '@127.0.0.1'
                    if rol == 'importador':
                        cursor.execute('CREATE DATABASE panel_stage_db_panel_prueba')
                        cursor.execute('CREATE TABLE panel_stage_db_panel_prueba.carga (id INT)')
                        cursor.execute('INSERT INTO panel_stage_db_panel_prueba.carga VALUES (3)')
                        denegadas = ('SELECT valor FROM db_panel_prueba.testigo',)
                    else:
                        cursor.execute('SELECT valor FROM db_panel_prueba.testigo')
                        assert cursor.fetchone() == (19,)
                        denegadas = ('INSERT INTO db_panel_prueba.testigo VALUES (99)',)
                    for sql in (*denegadas, 'USE dbXpanelXprueba', 'CREATE DATABASE db_no_autorizada'):
                        try:
                            cursor.execute(sql)
                        except pymysql.err.OperationalError as error:
                            assert error.args[0] in (1044, 1142)
                        else:
                            raise AssertionError('Permiso fuera del alcance del rol.')
        with admin.cursor() as cursor:
            cursor.execute('SELECT valor FROM db_panel_prueba.testigo')
            assert cursor.fetchall() == ((19,),)


if __name__ == '__main__':
    try:
        probar()
    except Exception as error:
        import traceback
        # Registro seguro: el mensaje del driver puede contener parámetros SQL.
        print(type(error).__name__)
        if error.args and isinstance(error.args[0], int):
            print('Código MariaDB:', error.args[0])
        for marco in traceback.extract_tb(error.__traceback__):
            print(f'{Path(marco.filename).name}:{marco.lineno} {marco.name}')
        raise SystemExit(1) from None
