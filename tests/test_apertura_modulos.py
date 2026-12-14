"""Pruebas gráficas de apertura de los módulos de consulta en modo embebido.

Regresión del error físico del 2026-12-14 en Windows 11: al abrir cualquier
módulo desde el selector integrado aparecía «Ocurrió un error» porque los
métodos de ventana wm_minsize/wm_maxsize se llamaban sobre el Frame que
devuelve crear_panel_embebido (AttributeError en view_panel_general.py:701
y equivalentes). Aquí cada módulo se abre dentro de un contenedor, se
regresa al menú y se vuelve a abrir, sin excepciones.

Usa una consulta ficticia en memoria: no accede a MariaDB ni a archivos de
configuración reales. Si el entorno no tiene pantalla, las pruebas se omiten.
"""
import tkinter as tk
from pathlib import Path
import unittest
from unittest.mock import patch

from Tools.proyect_tools import Tools

RAIZ = Path(__file__).resolve().parents[1]
IMAGENES = {'logo_pase': 'logo_pase.jpg', 'icono_calendario': 'icono_calendario.png',
            'icono_salir': 'icono_salir.png', 'icono_desconectar': 'icono_desconectar.png',
            'icono_borrar': 'icono_borrar.png'}


def _rutas(self, tipo, clave):
    if tipo == 'images' and clave in IMAGENES:
        return str(RAIZ / 'Public/Images' / IMAGENES[clave])
    raise AssertionError(f'Recurso no autorizado en prueba gráfica: {tipo}/{clave}')


class _BaseFicticia:
    connection = True

    def close_connection(self):
        pass

    def execute_query(self, consulta):
        return []


class ConsultaFicticia:
    """Sustituto de Queries: cualquier consulta devuelve listas vacías o de años."""

    data_base = _BaseFicticia()

    def obtener_lista_de(self, *args, **kwargs):
        return ['2024', '2025', '2026', '2027']

    def __getattr__(self, nombre):
        return lambda *args, **kwargs: []


class AperturaModulosTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.root = tk.Tk()
        except tk.TclError:
            raise unittest.SkipTest('Sin pantalla disponible para pruebas gráficas')
        cls.root.geometry('1500x950')
        cls.errores = []
        tk.Tk.report_callback_exception = staticmethod(
            lambda ventana, *args: cls.errores.append(args))

    @classmethod
    def tearDownClass(cls):
        try:
            cls.root.destroy()
        except Exception:
            pass

    def setUp(self):
        AperturaModulosTests.errores.clear()
        self.contenedor = tk.Frame(self.root)
        self.contenedor.pack(fill='both', expand=True)
        self.addCleanup(self.contenedor.destroy)

    def _abrir(self, clase):
        with patch.object(Tools, 'read_path_config_file', new=_rutas):
            clase(user_name='Prueba', estacionamiento='Ficticio',
                  query=ConsultaFicticia(), container=self.contenedor,
                  on_back=lambda: None)
        self.root.update_idletasks()
        self.root.update()
        self.assertEqual([], [f'{e[0].__name__}: {e[1]}' for e in self.errores])

    def _abrir_regresar_y_reabrir(self, clase):
        self._abrir(clase)
        # Regresar al menú: se destruye el contenido embebido, como hace el selector.
        for widget in self.contenedor.winfo_children():
            widget.destroy()
        self.root.update_idletasks()
        self.root.update()
        self._abrir(clase)

    def test_general(self):
        from Views.view_panel_general import View_Panel_General
        self._abrir_regresar_y_reabrir(View_Panel_General)

    def test_boletos_ingresos(self):
        from Views.view_panel_boletos_ingresos import View_Panel_Boletos_Ingresos
        self._abrir_regresar_y_reabrir(View_Panel_Boletos_Ingresos)

    def test_diario(self):
        from Views.view_panel_dias import View_Panel_Dias
        self._abrir_regresar_y_reabrir(View_Panel_Dias)

    def test_pensiones(self):
        from Views.view_panel_pensionados import View_Panel_Pensionados
        self._abrir_regresar_y_reabrir(View_Panel_Pensionados)

    def test_ingresos_pensiones(self):
        from Views.view_panel_ingresos_pension import View_Panel_Ingresos_Pensiones
        self._abrir_regresar_y_reabrir(View_Panel_Ingresos_Pensiones)

    def test_cambios_sistema(self):
        from Views.view_panel_cambios_sistema import View_panel_cambios
        self._abrir_regresar_y_reabrir(View_panel_cambios)


if __name__ == '__main__':
    unittest.main()
