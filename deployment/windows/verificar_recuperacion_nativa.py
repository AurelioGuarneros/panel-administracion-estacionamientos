"""Recuperación con correo ficticio y con el MariaDB del EXE instalado."""
import json
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / 'tests'), str(RAIZ / 'deployment/linux')]

from Models.mariadb_windows import directorio
from io import BytesIO
from zipfile import ZipFile
from unittest.mock import Mock, patch
from actualizador_respaldos import ActualizadorRespaldos
from Models.mariadb_windows import conectar
from prueba_recuperacion import BASE as PLANTILLA, respaldo
from test_recuperacion_respaldos import RecuperacionTests, zip_ficticio
from Tools.configurar_recuperacion_windows import leer

BASE = 'db_prueba_uno'
OTRA = 'db_prueba_dos'
NOMBRE = 'Prueba uno'
CORREO = 'uno@example.invalid'
ESTACIONES = [{'id': b, 'database': b, 'email': e, 'name_config': n}
              for b, e, n in [(BASE, CORREO, NOMBRE), (OTRA, 'dos@example.invalid', 'Prueba dos')]]
from test_recuperacion_respaldos import perfil_ficticio
from Tools.configurar_recuperacion_windows import configurar, ruta
from Tools.entorno_windows import datos_usuario


def preparar():
    catalogo = datos_usuario() / 'estado-prueba-catalogo.json'
    catalogo.write_text(json.dumps({'settings': ESTACIONES}), encoding='utf-8')
    perfil_anterior = perfil_ficticio()
    perfil_anterior['estaciones'] = ESTACIONES
    perfil_anterior['imap']['password'] = 'solo-prueba-ficticia'
    origen = datos_usuario() / 'prueba-perfil-origen.json'
    originales = json.dumps(perfil_anterior).encode()
    origen.write_bytes(originales)
    perfil = configurar(origen=origen, catalogo=catalogo)
    assert origen.read_bytes() == originales
    assert b'solo-prueba-ficticia' not in ruta().read_bytes()
    servicio = abrir(perfil)
    # Reproducir el RENAME entre esquemas de la 2026.12.15.5 en datos ficticios.
    from Models.sql_respaldo import sql_validado, TABLAS
    with ZipFile(BytesIO(respaldo(1))) as z:
        sql = z.read(z.namelist()[0]).decode().replace(PLANTILLA, BASE)
    archivo = datos_usuario() / 'muestra.zip'
    archivo.write_bytes(zip_ficticio(sql))
    with conectar('root') as con, con.cursor() as c:
        c.execute(f'CREATE DATABASE panel_stage_{BASE}')
        c.execute(f'USE panel_stage_{BASE}')
        for sentencia in sql_validado(archivo, BASE):
            c.execute(sentencia)
        c.execute('CREATE TABLE _panel_respaldo (sha256 CHAR(64), activado TIMESTAMP DEFAULT CURRENT_TIMESTAMP) ENGINE=InnoDB')
        c.execute("INSERT INTO _panel_respaldo VALUES (REPEAT('0',64),DEFAULT)")
        c.execute(f'CREATE DATABASE {BASE}')
        c.execute('RENAME TABLE ' + ', '.join(
            f'panel_stage_{BASE}.`{t}` TO {BASE}.`{t}`' for t in (TABLAS - {'Cambios'}) | {'_panel_respaldo'}))
    # Interrupción tras DDL confirmado. La sesión libera el bloqueo, las tablas persisten.
    with conectar('importador') as con, con.cursor() as c:
        bloquear(c)
        c.execute(f'CREATE TABLE panel_stage_{BASE}.Cortes (id int) ENGINE=InnoDB')
        try:
            importar(servicio, 0, 2)
        except RuntimeError as exc:
            assert 'Otra importación' in str(exc)
        else:
            raise AssertionError('Se invadió la preparación activa')
        c.execute(f'SELECT COUNT(*) FROM panel_stage_{BASE}.Cortes')
        assert c.fetchone() == (0,)
    consultar(BASE, 1)


def bloquear(c):
    c.execute('SELECT GET_LOCK(SHA2(%s, 224), 0)', ('panel:restaurar:panel_stage_' + BASE,))
    assert c.fetchone() == (1,)


def abrir(perfil):
    servicio = ActualizadorRespaldos.__new__(ActualizadorRespaldos)
    servicio.configuracion = Mock(database_config_file=datos_usuario() / 'estado-prueba-catalogo.json')
    servicio.perfil, servicio.directorio = perfil, datos_usuario()
    servicio.archivo_estado = datos_usuario() / 'registro.sqlite3'
    servicio.inicializar_registro()
    return servicio


def consultar(base, filas):
    with conectar('lector', database=base) as con, con.cursor() as c:
        c.execute('SELECT COUNT(*), DAY(MAX(Entrada)) FROM Entradas')
        assert c.fetchone() == (filas, filas)


def importar(servicio, indice, filas, defecto=''):
    estacion = ESTACIONES[indice]
    base = estacion['database']
    with ZipFile(BytesIO(respaldo(filas))) as z:
        sql = z.read(z.namelist()[0]).decode().replace(PLANTILLA, base)
    sql = sql.replace('2026-11-01', f'2026-11-{filas:02d}')
    if defecto == 'antiguo':
        sql = sql.replace('2026-11-', '2026-10-')
    if defecto == 'incompleto':
        sql = sql.replace('CREATE TABLE `Cortes`', 'CREATE TABLE `Cambios`')
    if defecto == 'duplicado':
        sql += sql.splitlines()[-1]
    correo = RecuperacionTests.correo(None, {filas: (estacion['email'], zip_ficticio(sql))})
    with patch.object(servicio, '_correo', return_value=correo):
        r = servicio.actualizar_estacion(estacion['name_config'])
        assert servicio.recibo_activacion(base)['sha256'] == r['sha256']
        assert servicio.actualizar_estacion(estacion['name_config'])['sha256'] == r['sha256']
    consultar(base, filas)
    print('Consulta y deduplicación correctas', base, filas)


def continuar():
    import pymysql
    perfil = leer()
    assert perfil['imap']['password'] == 'solo-prueba-ficticia'
    servicio = abrir(perfil)
    consultar(BASE, 1)
    with conectar('root') as con, con.cursor() as c:
        c.execute('SELECT TABLE_SCHEMA,TABLE_NAME,REFERENCED_TABLE_SCHEMA,REFERENCED_TABLE_NAME '
                  'FROM information_schema.KEY_COLUMN_USAGE WHERE REFERENCED_TABLE_SCHEMA IS NOT NULL')
        print('Relaciones ficticias tras reiniciar:', c.fetchall())
        c.execute('SHOW CREATE TABLE db_prueba_uno.MovsUsuarios')
        print(c.fetchone())
    for n in (2, 3, 4):
        importar(servicio, 0, n)
    for defecto, causa in [('antiguo', 'anterior'), ('incompleto', 'válido'), ('duplicado', 1062)]:
        recibo = servicio.recibo_activacion(BASE)
        try:
            importar(servicio, 0, 5, defecto)
        except (RuntimeError, pymysql.IntegrityError) as exc:
            assert (exc.args[0] == causa if isinstance(causa, int) else causa in str(exc))
        else:
            raise AssertionError(defecto)
        consultar(BASE, 4)
        assert servicio.recibo_activacion(BASE) == recibo
    importar(servicio, 1, 1)
    importar(servicio, 0, 6)
    importar(servicio, 1, 2)
    # Interrumpir la carga después de que MariaDB haya confirmado el primer DDL.
    ejecutar = pymysql.cursors.Cursor.execute
    def interrumpir(cursor, sql, *args, **kwargs):
        resultado = ejecutar(cursor, sql, *args, **kwargs)
        if isinstance(sql, str) and sql.startswith('CREATE TABLE `Cortes`'):
            raise InterruptedError('interrupción de prueba')
        return resultado
    with patch.object(pymysql.cursors.Cursor, 'execute', interrumpir):
        try:
            importar(servicio, 0, 7)
        except InterruptedError:
            pass
        else:
            raise AssertionError('No se interrumpió la restauración')
    consultar(BASE, 6)
    assert len(list((directorio() / 'resguardos').glob('*.sql'))) == 5
    log = (datos_usuario() / 'logs/recuperacion.log').read_text(encoding='utf-8')
    assert 'MariaDB=1062' in log and 'aislada=' in log and 'solo-prueba-ficticia' not in log
    print('OK: bloqueo, cierre, recuperación, fechas, SQL incompleto, duplicado y resguardos')


if __name__ == '__main__':
    # El código de producción resuelve los binarios dentro del paquete instalado.
    import Models.mariadb_windows as motor
    instalado = Path(sys.argv[1])
    motor.recursos = lambda: instalado / '_internal'
    if sys.argv[2] == 'inicial':
        preparar()
    elif sys.argv[2] == 'continuar':
        continuar()
    else:
        from Models.activacion_windows import inspeccionar
        from Models.mariadb_windows import vigente
        for base, filas in ((BASE, 6), (OTRA, 2)):
            consultar(base, filas)
            with conectar('root') as con, con.cursor() as c:
                inspeccionar(con, c, vigente(base))
        importar(abrir(leer()), 0, 7)
        print('OK: relaciones internas y nueva importación tras segundo reinicio')
