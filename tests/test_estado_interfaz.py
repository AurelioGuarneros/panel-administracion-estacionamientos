import unittest
from unittest.mock import Mock, patch

from Controller.controller_select_conection import Controller_Select_Conection
from Views.view_select_conection import View_Conect


class EstadoInterfazTests(unittest.TestCase):
    def test_controlador_exige_admin_antes_de_crear_ventana(self):
        controlador = Controller_Select_Conection.__new__(Controller_Select_Conection)
        controlador.permiso = 'normal'
        with patch('Views.view_estado_actualizaciones.ViewEstadoActualizaciones') as vista:
            with self.assertRaises(PermissionError):
                controlador.abrir_estado_actualizacion(Mock(), 'ficticio.sqlite3')
        vista.assert_not_called()

    def test_controlador_usa_lector_local_no_actualizador(self):
        controlador = Controller_Select_Conection.__new__(Controller_Select_Conection)
        controlador.permiso = 'admin'
        controlador.config = Mock()
        padre = Mock()
        with patch('Models.estado_actualizaciones.EstadoActualizaciones') as modelo, \
             patch('Views.view_estado_actualizaciones.ViewEstadoActualizaciones') as vista:
            controlador.abrir_estado_actualizacion(padre, 'ficticio.sqlite3')
        modelo.assert_called_once_with(controlador.config, 'ficticio.sqlite3')
        vista.assert_called_once_with(padre, modelo.return_value, None, None)

    def crear_selector(self):
        selector = View_Conect.__new__(View_Conect)
        selector.panel_connect = Mock()
        selector.contenido = Mock()
        selector.titulo_contenido = Mock()
        selector.select_controller = Mock()
        return selector

    def test_selector_conserva_vista_si_hay_una_actualizacion(self):
        selector = self.crear_selector()
        selector.estado_actualizacion = Mock(ocupado=True)
        with patch('tkinter.messagebox.showinfo') as aviso:
            selector.abrir_estado_actualizacion()
        aviso.assert_called_once()
        selector.select_controller.abrir_estado_actualizacion.assert_not_called()

    def test_selector_abre_vista_integrada(self):
        selector = self.crear_selector()
        selector.estado_actualizacion = Mock(ocupado=False)
        widget = Mock()
        selector.contenido.winfo_children.return_value = [widget]
        selector.abrir_estado_actualizacion()
        widget.destroy.assert_called_once()
        selector.select_controller.abrir_estado_actualizacion.assert_called_once_with(
            selector.panel_connect, container=selector.contenido, on_close=selector.mostrar_inicio)
        self.assertIs(selector.estado_actualizacion, selector.select_controller.abrir_estado_actualizacion.return_value)

    def test_error_catalogo_no_muestra_excepcion_con_datos_sensibles(self):
        selector = self.crear_selector()
        selector.mostrar_inicio = Mock()
        selector.contenido.winfo_children.return_value = []
        selector.select_controller.abrir_estado_actualizacion.side_effect = ValueError('SECRETO_FICTICIO')
        with patch('tkinter.messagebox.showerror') as error:
            selector.abrir_estado_actualizacion()
        error.assert_called_once()
        self.assertNotIn('SECRETO_FICTICIO', str(error.call_args))
        selector.mostrar_inicio.assert_called_once()
