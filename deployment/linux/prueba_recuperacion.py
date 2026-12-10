"""Flujo con correo ficticio y MariaDB real, como usuario sin privilegios."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import Mock, patch

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / 'tests')]

from actualizador_respaldos import ActualizadorRespaldos
from Models.configuracion_respaldos import conectar_local, leer_perfil, leer_perfil_wsl
from test_recuperacion_respaldos import RecuperacionTests, zip_ficticio

BASE = 'db_PUNTO_SANTA_ROSA_PV'
NOMBRE = 'PV ficticio'
CORREO = 'origen@example.invalid'


def respaldo(filas):
    columnas = {
        'Entradas': '`id` int PRIMARY KEY, `Entrada` datetime, `Salida` datetime',
        'PagosPens': '`id` int PRIMARY KEY, `padre` int, FOREIGN KEY (`padre`) REFERENCES `Pensionados` (`id`)',
        'MovsUsuarios': '`id` int PRIMARY KEY, `padre` int, FOREIGN KEY (`padre`) REFERENCES `Usuarios` (`id`)',
        'MovimientosPens': '`id` int PRIMARY KEY, `padre` int, FOREIGN KEY (`padre`) REFERENCES `Pensionados` (`id`)',
    }
    tablas = ('Cortes', 'Entradas', 'Pensionados', 'Usuarios', 'MovimientosPens', 'MovsUsuarios', 'PagosPens')
    sql = f'CREATE DATABASE IF NOT EXISTS `{BASE}`; USE `{BASE}`;\n'
    for tabla in tablas:
        sql += f'CREATE TABLE `{tabla}` ({columnas.get(tabla, "`id` int PRIMARY KEY")}) ENGINE=InnoDB;\n'
    for fila in range(1, filas + 1):
        sql += f"INSERT INTO Entradas VALUES ({fila}, '2026-11-01 12:00:00', '2026-11-01 12:30:00');\n"
    return zip_ficticio(sql)


def probar(perfil, carpeta, filas):
    carpeta.mkdir()
    archivo = carpeta / 'catalogo.json'
    archivo.write_text(json.dumps({'settings': perfil['estaciones']}), encoding='utf-8')
    servicio = ActualizadorRespaldos.__new__(ActualizadorRespaldos)
    servicio.configuracion = Mock(database_config_file=archivo)
    servicio.perfil, servicio.directorio = perfil, carpeta
    servicio.archivo_estado = carpeta / 'registro.sqlite3'
    servicio.inicializar_registro()
    correo = RecuperacionTests.correo(None, {filas: (CORREO, respaldo(filas))})
    with patch.object(servicio, '_correo', return_value=correo):
        primero = servicio.actualizar_estacion(NOMBRE)
        segundo = servicio.actualizar_estacion(NOMBRE)
    assert primero['sha256'] == segundo['sha256']
    assert servicio.recibo_activacion(BASE)['sha256'] == primero['sha256']
    with conectar_local(perfil, 'lector', database=BASE) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute('SELECT COUNT(*) FROM Entradas')
            assert cursor.fetchone() == (filas,)
    assert servicio.obtener_ultima_importacion(NOMBRE)['uid'] == str(filas)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temporal:
        raiz = Path(temporal)
        if sys.platform == 'win32':
            from Tools.configurar_wsl import vincular

            distribucion = sys.argv[1]
            vincular(distribucion, raiz / 'vinculo.json')
            probar(leer_perfil_wsl(distribucion), raiz / 'wsl', 1)
            probar(leer_perfil_wsl(distribucion), raiz / 'wsl-segunda', 2)
        else:
            probar(leer_perfil(), raiz / 'linux', 1)
            # Únicamente sustituye el lanzador wsl.exe; socat, PyMySQL, sudo y
            # MariaDB trabajan con los procesos y las cuentas reales del contenedor.
            with patch('Models.transporte_wsl.comando_wsl', side_effect=lambda _, *argumentos: list(argumentos)):
                probar(leer_perfil_wsl('PanelEstacionamientos'), raiz / 'wsl', 2)
    print('OK: IMAP ficticio, importación, sudo, consultas MariaDB y deduplicación.')
