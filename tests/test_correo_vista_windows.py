import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from Views import view_estado_actualizaciones as modulo


class CorreoVistaWindowsTests(unittest.TestCase):
    def test_consulta_abre_configuracion_y_continua_con_perfil_guardado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            correo = Path(carpeta) / 'imap.dpapi'
            maria = Path(carpeta) / 'mariadb.dpapi'
            maria.touch()
            vista = modulo.ViewEstadoActualizaciones.__new__(modulo.ViewEstadoActualizaciones)
            vista.ocupado = False
            vista.configurar_correo_windows = Mock(side_effect=correo.touch)
            vista.tabla = Mock()
            vista.acciones = []
            vista.aviso = Mock()
            vista.window = Mock()
            vista.modelo = Mock()
            vista.cola = Mock()

            def ejecutar_trabajador(*, target, daemon):
                target()
                return Mock()

            with patch.object(modulo, 'os', SimpleNamespace(name='nt')), patch(
                'Models.recuperacion_windows.ruta_correo', return_value=correo
            ), patch('Models.mariadb_windows.ruta_perfil', return_value=maria), patch(
                'actualizador_respaldos.ActualizadorRespaldos'
            ) as servicio, patch.object(modulo.threading, 'Thread', side_effect=ejecutar_trabajador):
                servicio.return_value.ejecutar_todos.return_value = [('Prueba', 'Descargado y validado')]
                vista.actualizar(False, True)

            vista.configurar_correo_windows.assert_called_once_with()
            servicio.return_value.ejecutar_todos.assert_called_once_with(importar=False)
            vista.cola.put.assert_called_once_with('Prueba: Descargado y validado')
