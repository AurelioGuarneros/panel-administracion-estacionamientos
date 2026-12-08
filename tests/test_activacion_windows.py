import unittest
from unittest.mock import MagicMock, patch

from Models.activacion_windows import inspeccionar, _intercambiar, MARCA
from Models.configuracion_respaldos import conexion_local
from activador_respaldos import RELACIONES_OBLIGATORIAS, TABLAS_OBLIGATORIAS


class ActivacionWindowsTests(unittest.TestCase):
    def test_reutiliza_conexiones_limitadas_en_ambos_puertos(self):
        for puerto in (3306, 3317):
            opciones = conexion_local({'mariadb': {
                'puerto': puerto, 'importador': {'user': 'importador', 'password': 'ficticia'},
            }}, 'importador')
            self.assertEqual((opciones['host'], opciones['port']), ('127.0.0.1', puerto))
            self.assertFalse(opciones['local_infile'])

    def test_acepta_metadata_windows_en_minusculas(self):
        cursor = MagicMock()
        esquema = 'panel_stage_db_FICTICIO'
        cursor.fetchall.side_effect = [
            [(nombre.lower(), 'BASE TABLE', 'InnoDB') for nombre in TABLAS_OBLIGATORIAS],
            [(esquema.lower(), hija.lower(), esquema.lower(), padre.lower())
             for hija, padre in RELACIONES_OBLIGATORIAS],
        ]
        cursor.fetchone.return_value = (0,)
        self.assertEqual(inspeccionar(cursor, esquema, True), {t.lower() for t in TABLAS_OBLIGATORIAS})

    def test_rechaza_relaciones_externas_antes_del_intercambio(self):
        cursor = MagicMock()
        cursor.fetchall.side_effect = [
            [('Usuarios', 'BASE TABLE', 'InnoDB')],
            [('db_externa', 'OtraTabla', 'db_ficticia', 'Usuarios')],
        ]
        cursor.fetchone.return_value = (0,)
        with self.assertRaisesRegex(RuntimeError, 'otro esquema'):
            inspeccionar(cursor, 'db_ficticia', True)

    @patch('Models.activacion_windows._renombrar')
    @patch('Models.activacion_windows.verificar_integridad')
    @patch('Models.activacion_windows.inspeccionar')
    def test_revierte_intercambio_si_la_verificacion_falla(self, inspeccion, verificar, renombrar):
        inspeccion.side_effect = [{'Entradas'}, {'Entradas', MARCA}, {'Entradas', MARCA}]
        verificar.side_effect = [{'Entradas': 2}, {'Entradas': 1}, {'Entradas': 3}]
        cursor = MagicMock()
        cursor.fetchone.side_effect = [(1, None, None), (2, None, None)]
        with self.assertRaisesRegex(RuntimeError, 'no coinciden'):
            _intercambiar(MagicMock(), cursor, 'db_ficticia', 'panel_stage_db_ficticia', '1' * 64, True)
        directo, reverso = [llamada.args[1] for llamada in renombrar.call_args_list]
        self.assertEqual(reverso, [(destino, origen, tabla) for origen, destino, tabla in reversed(directo)])
