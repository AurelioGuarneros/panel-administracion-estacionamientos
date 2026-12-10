"""Pruebas de transporte e importación con respaldos y credenciales ficticios."""
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import json
from unittest.mock import MagicMock, patch
from zipfile import ZipFile

import pymysql

from Models.database import database_connection
from Models.mariadb_local import ConexionLocal, ErrorRespaldo, TABLAS_REQUERIDAS, restaurar_zip


GRANT_FICTICIO = r"GRANT ALL PRIVILEGES ON `panel\_stage\_%`.* TO 'importador_ficticio'@'localhost'"


class MariaDBLocalTests(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory(prefix='Santa Rosa ficticia ')
        self.addCleanup(temporal.cleanup)
        self.archivo = Path(temporal.name) / 'respaldo_uid_123.zip'
        self.sql = b'CREATE TABLE `Cortes` (`id` INT) ENGINE=InnoDB;'
        with ZipFile(self.archivo, 'w') as zip_sql:
            zip_sql.writestr('ruta de origen/estación.sql', self.sql)
        self.config = ConexionLocal('localhost', '13307', 'importador_ficticio', 'clave-ficticia')
        buscador = patch('Models.mariadb_local.buscar_cliente', return_value='mariadb.exe')
        self.addCleanup(buscador.stop)
        buscador.start()

    def test_host_y_puerto_validan_solo_importacion_local(self):
        self.assertEqual((self.config.host, self.config.port), ('127.0.0.1', 13307))
        for host, puerto in [('192.0.2.10', 3306), ('127.0.0.1', 0), ('127.0.0.1', 65536),
                             ('127.0.0.1', True), ('equipo.invalid', 3306)]:
            with self.subTest(host=host, puerto=puerto), self.assertRaises(ValueError):
                ConexionLocal(host, puerto, 'usuario_ficticio', 'clave-ficticia')

    def test_importa_por_tcp_en_windows_y_conserva_otras_bases(self):
        crear = MagicMock()
        crear.__enter__.return_value.cursor.return_value.__enter__.return_value.fetchall.return_value = [
            (GRANT_FICTICIO,),
        ]
        verificar = MagicMock()
        cursor = verificar.__enter__.return_value.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [(tabla,) for tabla in TABLAS_REQUERIDAS]

        def ejecutar(comando, *, stdin, env, **kwargs):
            self.assertEqual(stdin.read(), b'CREATE TABLE `Cortes` ( `id` INT ) ENGINE = InnoDB;\n')
            self.assertEqual(env['MYSQL_PWD'], 'clave-ficticia')
            self.assertIn('--protocol=TCP', comando)
            self.assertIn('--host=127.0.0.1', comando)
            self.assertIn('--port=13307', comando)
            self.assertEqual(kwargs['creationflags'], 0x08000000)
            self.assertNotIn('clave-ficticia', ' '.join(comando))
            self.assertIn('--local-infile=0', comando)
            return CompletedProcess(comando, 0, stderr=b'')

        with patch('Models.mariadb_local.os', SimpleNamespace(name='nt', environ={})), patch(
            'Models.mariadb_local.subprocess.CREATE_NO_WINDOW', 0x08000000, create=True
        ), patch('Models.mariadb_local.subprocess.run', side_effect=ejecutar) as cliente, patch(
            'pymysql.connect', side_effect=[crear, verificar, crear, verificar]
        ) as conectar:
            santa_rosa, _, _ = restaurar_zip(self.archivo, 'db_santa_rosa_ficticia', self.config)
            otro, _, _ = restaurar_zip(self.archivo, 'db_otro_ficticio', self.config)
        self.assertTrue(santa_rosa.startswith('panel_stage_db_santa_rosa_ficticia_'))
        self.assertTrue(otro.startswith('panel_stage_db_otro_ficticio_'))
        self.assertEqual([c.kwargs['database'] for c in conectar.call_args_list],
                         [None, santa_rosa, None, otro])
        self.assertTrue(all(c.kwargs['port'] == 13307 for c in conectar.call_args_list))
        self.assertIn(f'--database={santa_rosa}', cliente.call_args_list[0].args[0])
        self.assertIn(f'--database={otro}', cliente.call_args_list[1].args[0])
        comandos = crear.__enter__.return_value.cursor.return_value.__enter__.return_value.execute
        self.assertEqual([c.args[0] for c in comandos.call_args_list],
                         ['SHOW GRANTS', f'CREATE DATABASE `{santa_rosa}`', 'SHOW GRANTS', f'CREATE DATABASE `{otro}`'])

    def test_error_1049_del_cliente_impide_verificar_y_oculta_salida(self):
        conexion = MagicMock()
        conexion.__enter__.return_value.cursor.return_value.__enter__.return_value.fetchall.return_value = [
            (GRANT_FICTICIO,),
        ]
        with patch('pymysql.connect', return_value=conexion) as conectar, patch(
            'Models.mariadb_local.subprocess.run', return_value=CompletedProcess(
                [], 1, stderr=b"ERROR 1049 (42000): secreto-ficticio",
            ),
        ), self.assertRaisesRegex(ErrorRespaldo, '1049') as error:
            restaurar_zip(self.archivo, 'db_santa_rosa_ficticia', self.config)
        self.assertEqual(conectar.call_count, 2)
        comandos = conexion.__enter__.return_value.cursor.return_value.__enter__.return_value.execute
        self.assertTrue(comandos.call_args.args[0].startswith('DROP DATABASE IF EXISTS `panel_stage_db_'))
        self.assertNotIn('secreto-ficticio', str(error.exception))

    def test_servidor_tcp_inaccesible_no_lanza_cliente(self):
        with patch('pymysql.connect', side_effect=pymysql.OperationalError(2003, 'ficticio')), patch(
            'Models.mariadb_local.subprocess.run',
        ) as cliente, self.assertRaisesRegex(ErrorRespaldo, '2003'):
            restaurar_zip(self.archivo, 'db_santa_rosa_ficticia', self.config)
        cliente.assert_not_called()

    def test_zip_invalido_o_nombre_invalido_no_crean_base(self):
        with self.archivo.open('wb') as archivo:
            archivo.write(b'ZIP ficticio incorrecto')
        with patch('pymysql.connect') as conectar:
            with self.assertRaisesRegex(ErrorRespaldo, 'ZIP'):
                restaurar_zip(self.archivo, 'db_santa_rosa_ficticia', self.config)
            with self.assertRaises(ValueError):
                restaurar_zip(self.archivo, '../otra', self.config)
            conectar.assert_not_called()

    def test_sql_que_apunta_a_otra_base_se_rechaza_antes_de_conectar(self):
        with ZipFile(self.archivo, 'w') as zip_sql:
            zip_sql.writestr('corte.sql', self.sql + b' DROP DATABASE `db_otra`;')
        with patch('pymysql.connect') as conectar, self.assertRaisesRegex(ErrorRespaldo, 'instrucciones'):
            restaurar_zip(self.archivo, 'db_santa_rosa_ficticia', self.config)
        conectar.assert_not_called()

    def test_faltan_tablas_y_se_rechaza_apertura(self):
        conexion = MagicMock()
        cursor = conexion.__enter__.return_value.cursor.return_value.__enter__.return_value
        cursor.fetchall.side_effect = [[(GRANT_FICTICIO,)], [('Cortes',)], [(GRANT_FICTICIO,)]]
        with patch('pymysql.connect', return_value=conexion), patch(
            'Models.mariadb_local.subprocess.run', return_value=CompletedProcess([], 0, stderr=b''),
        ), self.assertRaisesRegex(ErrorRespaldo, 'tablas requeridas'):
            restaurar_zip(self.archivo, 'db_santa_rosa_ficticia', self.config)

    def test_importador_con_acceso_global_no_puede_crear_ni_importar(self):
        conexion = MagicMock()
        cursor = conexion.__enter__.return_value.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [("GRANT ALL PRIVILEGES ON *.* TO 'ficticio'@'localhost'",)]
        with patch('pymysql.connect', return_value=conexion), patch(
            'Models.mariadb_local.subprocess.run',
        ) as cliente, self.assertRaisesRegex(ErrorRespaldo, 'fuera del área'):
            restaurar_zip(self.archivo, 'db_santa_rosa_ficticia', self.config)
        cursor.execute.assert_called_once_with('SHOW GRANTS')
        cliente.assert_not_called()

    def test_consultas_reproducen_1049_y_usan_el_puerto_configurado(self):
        consultas = database_connection.__new__(database_connection)
        consultas.connection = None
        with patch('pymysql.connect', side_effect=pymysql.OperationalError(
            1049, 'Unknown database db_santa_rosa_ficticia',
        )) as conectar, patch('Models.database.messagebox.showwarning') as aviso:
            consultas.connect('127.0.0.1', 'usuario_ficticio', 'clave-ficticia',
                              'db_santa_rosa_ficticia', '13307')
        self.assertIsNone(consultas.connection)
        self.assertEqual(conectar.call_args.kwargs['port'], 13307)
        self.assertIn('1049', aviso.call_args.args[1])
        self.assertIn('db_santa_rosa_ficticia', aviso.call_args.args[1])


class DescargaFicticiaTests(unittest.TestCase):
    def test_descarga_santa_rosa_por_remitente_y_conserva_otro_respaldo(self):
        from email.message import EmailMessage
        from io import BytesIO

        from actualizador_respaldos import ActualizadorRespaldos

        with TemporaryDirectory(prefix='Descarga ficticia México ') as tmp:
            raiz = Path(tmp)
            otro = raiz / 'respaldos/db_otro_ficticio/respaldo_uid_41.zip'
            otro.parent.mkdir(parents=True)
            otro.write_bytes(b'respaldo anterior ficticio')
            buffer = BytesIO()
            with ZipFile(buffer, 'w') as archivo:
                archivo.writestr('corte.sql', b'CREATE TABLE Cortes (id INT);')
            mensaje = EmailMessage()
            mensaje['From'] = 'santa-rosa@example.invalid'
            mensaje['Date'] = 'Sun, 06 Dec 2026 12:00:00 +0000'
            mensaje.set_content('Respaldo ficticio')
            mensaje.add_attachment(buffer.getvalue(), 'application', 'zip', filename='Santa Rosa.zip')
            respuesta = MagicMock()
            respuesta.uid.side_effect = [
                ('OK', [b'42']),
                ('OK', [(b'42 RFC822', mensaje.as_bytes())]),
            ]
            servicio = ActualizadorRespaldos.__new__(ActualizadorRespaldos)
            servicio.directorio = raiz
            servicio.configuracion = MagicMock()
            perfil = raiz / 'system_settings.json'
            perfil.write_text(json.dumps({'system_config': [{
                'email': 'reportes.panel@pasesa.com.mx', 'password': 'cifrado-ficticio', 'iv': 'iv-ficticio',
            }]}), encoding='utf-8')
            servicio.configuracion.system_config_file = perfil
            servicio.listar_estacionamientos = lambda: [
                {'nombre': 'Santa Rosa', 'database': 'db_santa_rosa_ficticia',
                 'email': 'santa-rosa@example.invalid'},
            ]
            with patch('actualizador_respaldos.imaplib.IMAP4_SSL', return_value=respuesta), patch(
                'actualizador_respaldos.Tools.descifrar_AES', return_value='clave-ficticia',
            ):
                descargado = servicio.descargar_respaldo('Santa Rosa')
            archivo = Path(descargado['archivo'])
            self.assertEqual(archivo.parent, raiz / 'respaldos/db_santa_rosa_ficticia')
            self.assertEqual(archivo.name, 'respaldo_uid_42.zip')
            self.assertEqual(archivo.read_bytes(), buffer.getvalue())
            self.assertEqual(otro.read_bytes(), b'respaldo anterior ficticio')
            respuesta.logout.assert_called_once()


class FlujoSelectorTests(unittest.TestCase):
    def test_actualizacion_envia_zip_exacto_y_publica_base_para_consultas_de_santa_rosa(self):
        from actualizador_respaldos import ActualizadorRespaldos
        from Controller.controller_select_conection import Controller_Select_Conection

        with TemporaryDirectory(prefix='Flujo ficticio ') as tmp:
            raiz = Path(tmp)
            carpeta = raiz / 'respaldos/db_santa_rosa_ficticia'
            carpeta.mkdir(parents=True)
            elegido = carpeta / 'respaldo_uid_1.zip'
            elegido.touch()
            (carpeta / 'respaldo_uid_2.zip').touch()
            configuracion = raiz / 'catalogo.json'
            santa = {'name_config': 'Santa Rosa', 'host': 'localhost', 'port': 13311,
                     'database': 'db_santa_rosa_ficticia', 'email': 'sr@example.invalid',
                     'user': 'lector_ficticio', 'password': 'cifrado-ficticio', 'iv': 'iv-ficticio'}
            otra = dict(santa, name_config='Otra estación', database='db_otra')
            configuracion.write_text(json.dumps({'settings': [santa, otra]}), encoding='utf-8')
            temporal = 'panel_stage_db_santa_rosa_ficticia_abcdef123456'
            segundo = 'panel_stage_db_santa_rosa_ficticia_abcdef123457'
            ajeno = 'panel_stage_db_otra_abcdef123458'
            (raiz / 'respaldos/db_otra').mkdir()
            (raiz / 'respaldos/db_otra' / elegido.name).touch()

            def importar_ficticio(archivo, base, conexion, *, registrar):
                esquema = next(generaciones)
                registrar(esquema)
                return esquema, list(TABLAS_REQUERIDAS), '2026-12-06'

            generaciones = iter((temporal, ajeno, segundo))
            with patch('actualizador_respaldos.directorio_actualizaciones', return_value=raiz), patch(
                'actualizador_respaldos.DatabaseConfig',
                return_value=SimpleNamespace(database_config_file=configuracion),
            ), patch('actualizador_respaldos.Tools') as tools, patch('pymysql.connect'), patch.object(
                ActualizadorRespaldos, 'descargar_respaldo',
                side_effect=lambda nombre: {'archivo': str(elegido if nombre == 'Santa Rosa' else
                                                            raiz / 'respaldos/db_otra' / elegido.name)},
            ) as descargar, patch('actualizador_respaldos.eliminar_generacion') as limpiar, patch(
                'actualizador_respaldos.restaurar_zip', side_effect=importar_ficticio,
            ) as importar, patch('Controller.controller_select_conection.View_Report') as vista:
                tools.return_value.descifrar_AES.return_value = 'lectura-ficticia'

                def abrir_selector():
                    controlador = Controller_Select_Conection.__new__(Controller_Select_Conection)
                    controlador.permiso = 'admin'
                    controlador.config = MagicMock()
                    controlador.config.activos.return_value = [santa, otra]
                    return controlador

                controlador = abrir_selector()
                resultado = controlador.actualizar_respaldo('Santa Rosa', 'clave-ficticia')
                self.assertEqual(importar.call_args.args[:2], (elegido.resolve(), santa['database']))
                self.assertEqual(resultado['ultimo_inicio_corte'], '2026-12-06')
                controlador.actualizar_respaldo('Otra estación', 'clave-ficticia')

                # Un selector nuevo vuelve a resolver el estado desde disco sin abrir IMAP.
                controlador = abrir_selector()
                controlador.conectar('Santa Rosa', 'usuario ficticio', {})
                destino, base = vista.call_args.kwargs['restauracion']
                self.assertEqual((destino.host, destino.port, base), ('127.0.0.1', 13311, temporal))
                self.assertEqual(destino.user, 'lector_ficticio')
                self.assertEqual(descargar.call_count, 2)

                with patch('actualizador_respaldos.restaurar_zip', side_effect=ErrorRespaldo('ZIP dañado')):
                    with self.assertRaisesRegex(ErrorRespaldo, 'ZIP dañado'):
                        controlador.actualizar_respaldo('Santa Rosa', 'clave-ficticia')
                controlador.conectar('Santa Rosa', 'usuario ficticio', {})
                self.assertEqual(vista.call_args.kwargs['restauracion'][1], temporal)
                limpiar.assert_not_called()

                controlador.actualizar_respaldo('Santa Rosa', 'clave-ficticia')
                controlador.conectar('Santa Rosa', 'usuario ficticio', {})
                self.assertEqual(vista.call_args.kwargs['restauracion'][1], segundo)
                controlador.conectar('Otra estación', 'usuario ficticio', {})
                self.assertEqual(vista.call_args.kwargs['restauracion'][1], ajeno)
                self.assertEqual([c.args[1] for c in limpiar.call_args_list], [temporal])

    def test_vista_de_consulta_sobre_base_validada_usa_el_mismo_tcp(self):
        destino = ConexionLocal('127.0.0.1', 13311, 'importador_ficticio', 'clave-ficticia')
        with patch('Models.database.DatabaseConfig'), patch('pymysql.connect', return_value=MagicMock()) as conectar:
            database_connection('Santa Rosa', restauracion=(destino, 'panel_stage_db_santa_rosa_ficticia'))
        self.assertEqual(conectar.call_args.kwargs['database'], 'panel_stage_db_santa_rosa_ficticia')
        self.assertEqual(conectar.call_args.kwargs['port'], 13311)
