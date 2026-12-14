import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from Models.transporte_wsl import abrir_puente, comando_wsl
from Tools.configurar_wsl import vincular
from test_recuperacion_respaldos import perfil_ficticio


class TransporteWslTests(unittest.TestCase):
    def test_argv_sin_interprete_y_distribucion_validada(self):
        self.assertEqual(comando_wsl('PanelEstacionamientos', '/usr/bin/socat', 'STDIO')[1:],
                         ['--distribution', 'PanelEstacionamientos', '--exec', '/usr/bin/socat', 'STDIO'])
        with self.assertRaises(ValueError):
            comando_wsl('--user', '/usr/bin/socat')

    def test_puente_binario_bidireccional_y_cierre(self):
        comando = [sys.executable, '-c',
                   'import sys; d=sys.stdin.buffer.read(65536); sys.stdout.buffer.write(d[::-1])']
        datos = bytes(range(256)) * 256
        with abrir_puente(comando) as cliente:
            cliente.settimeout(15)
            cliente.sendall(datos)
            with cliente.makefile('rb') as entrada:
                self.assertEqual(entrada.read(len(datos)), datos[::-1])
                self.assertEqual(entrada.read(), b'')

    def test_vinculo_solo_guarda_nombre_y_rechazo_conserva_anterior(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / 'recuperacion-wsl.json'
            with patch('Tools.configurar_wsl.leer_perfil_wsl', return_value=perfil_ficticio()), \
                    patch('Tools.configurar_wsl.conectar_local', return_value=Mock()) as conectar, \
                    patch('Tools.configurar_wsl.ejecutar_wsl') as ejecutar:
                vincular('PanelEstacionamientos', destino)
                self.assertEqual(json.loads(destino.read_bytes()), {'distribucion': 'PanelEstacionamientos'})
                self.assertEqual(conectar.call_count, 2)
                self.assertIn('-l', ejecutar.call_args.args)
                ejecutar.side_effect = subprocess.CalledProcessError(1, 'sudo')
                with self.assertRaises(subprocess.CalledProcessError):
                    vincular('Otra', destino)
                self.assertEqual(json.loads(destino.read_bytes()), {'distribucion': 'PanelEstacionamientos'})

    def test_perfil_wsl_solo_se_lee_mediante_la_distribucion_vinculada(self):
        from Models.configuracion_respaldos import leer_perfil_wsl

        perfil = perfil_ficticio()
        with patch('Models.transporte_wsl.ejecutar_wsl',
                   return_value=Mock(stdout=json.dumps(perfil).encode())) as ejecutar:
            perfil_leido = leer_perfil_wsl('PanelEstacionamientos')
        self.assertEqual(perfil_leido, dict(perfil, _distribucion_wsl='PanelEstacionamientos'))
        ejecutar.assert_called_once_with('PanelEstacionamientos', '/usr/bin/panel-estacionamientos-recuperacion', 'perfil')

    def test_vista_acepta_perfil_windows_sin_descifrarlo_en_tk(self):
        from Views.view_estado_actualizaciones import ViewEstadoActualizaciones

        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / 'recuperacion.dpapi'
            destino.write_bytes(b'perfil cifrado de prueba')
            vista = ViewEstadoActualizaciones.__new__(ViewEstadoActualizaciones)
            with patch('sys.platform', 'win32'), patch('Tools.configurar_recuperacion_windows.ruta',
                                                       return_value=destino), patch(
                    'Tools.configurar_recuperacion_windows.leer_privado') as leer:
                self.assertTrue(vista.solicitar_clave_correo())
                leer.assert_not_called()
