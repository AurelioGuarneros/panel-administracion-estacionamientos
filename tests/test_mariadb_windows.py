import unittest
from unittest.mock import MagicMock, patch

from Models import mariadb_windows as maria


class MariaDBWindowsTests(unittest.TestCase):
    def setUp(self):
        self.admin = MagicMock()
        self.cursor = self.admin.cursor.return_value.__enter__.return_value
        self.cursor.fetchone.return_value = ('10.11.20-MariaDB',)

    def test_compatibilidad_solo_lectura(self):
        self.assertEqual(maria.comprobar_servidor(self.admin), '10.11.20-MariaDB')
        self.cursor.execute.assert_called_once_with('SELECT VERSION()')
        self.cursor.fetchone.return_value = ('8.4.0-MySQL',)
        with self.assertRaises(ValueError):
            maria.comprobar_servidor(self.admin)

    def test_cuentas_diferentes_y_grants_acotados(self):
        cuentas = maria.aprovisionar(self.admin, ['db_prueba'])
        self.assertNotEqual(cuentas['importador']['password'], cuentas['lector']['password'])
        consultas = self.cursor.execute.call_args_list
        sql = [llamada.args[0] for llamada in consultas]
        self.assertIn("GRANT CREATE, DROP, INSERT, SELECT, ALTER, INDEX, REFERENCES ON `panel\\_stage\\_db\\_prueba`.* TO %s@'127.0.0.1'", sql)
        self.assertIn("GRANT SELECT, SHOW VIEW ON `db\\_prueba`.* TO %s@'127.0.0.1'", sql)
        for cuenta in cuentas.values():
            self.assertNotIn(cuenta['password'], repr(consultas))
        self.assertTrue(all('GRANT OPTION' not in sentencia for sentencia in sql))

    def test_grants_de_punta_respetan_modo_de_nombres_del_servidor(self):
        base = 'db_PUNTO_SANTA_ROSA_PV'
        for modo, esperado in ((0, base), (1, base.lower()), (2, base)):
            with self.subTest(modo=modo):
                self.cursor.reset_mock()
                self.cursor.fetchone.side_effect = [('10.11.20-MariaDB',), (modo,)]
                maria.aprovisionar(self.admin, [base])
                esquema = esperado.replace('_', r'\_')
                grants = [l.args[0] for l in self.cursor.execute.call_args_list if l.args[0].startswith('GRANT')]
                self.assertEqual(len(grants), 2)
                self.assertIn(f'`{esquema}`.*', grants[1])

    def test_distingue_base_ausente_de_permiso_denegado(self):
        self.assertIn('aún no existe', maria.mensaje_conexion(Exception(1049, 'dato privado')))
        self.assertIn('denegó un permiso', maria.mensaje_conexion(Exception(1044, 'dato privado')))
        self.assertNotIn('dato privado', maria.mensaje_conexion(Exception(1044, 'dato privado')))

    def test_catalogo_invalido_sin_sql(self):
        with self.assertRaises(ValueError):
            maria.aprovisionar(self.admin, ['db_a`.*'])
        self.cursor.execute.assert_not_called()

    def test_2059_no_muestra_error_crudo(self):
        mensaje = maria.mensaje_conexion(Exception(2059, 'auth_gssapi_client prueba-privada'))
        self.assertIn('mysql_native_password', mensaje)
        self.assertNotIn('prueba-privada', mensaje)

    @patch.object(maria.pymysql, 'connect')
    def test_cliente_tcp_ipv4_local(self, conectar):
        maria.conexion(3317, 'lector', 'clave-ficticia')
        opciones = conectar.call_args.kwargs
        self.assertEqual((opciones['host'], opciones['port']), ('127.0.0.1', 3317))
        self.assertFalse(opciones['local_infile'])
