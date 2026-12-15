"""Regresión de los reportes por corte (prueba física de Jorge, 2026-12-14).

Dos fallas reales que dejaban al usuario sin archivo y sin mensaje:

- Boletos/Ingresos: la consulta entrega los tiempos «Intervalo» y
  «Tiempo_Promedio» como texto 'HH:MM:SS' y el generador del reporte
  esperaba objetos timedelta (valor.days), así que moría con
  AttributeError atrapado en un print invisible en el ejecutable.
- Diario: con una sola tarifa, la letra de la última columna quedaba
  antes de la F y los rangos combinados del encabezado se encimaban
  (MergeRangeError de xlsxwriter), también atrapado en un print.

Aquí ambos reportes deben producir su Excel sin mostrar error.
"""
import datetime
import os
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from Tools.proyect_tools import Tools

RAIZ = Path(__file__).resolve().parents[1]
LOGO = str(RAIZ / 'Public/Images/logo_pase.jpg')


def _ruta_logo(self, tipo, clave):
    if tipo == 'images' and clave == 'logo_pase':
        return LOGO
    raise AssertionError(f'Recurso no autorizado en prueba: {tipo}/{clave}')


class ReportesCorteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.root = tk.Tk()
        except tk.TclError:
            raise unittest.SkipTest('Sin pantalla disponible para pruebas gráficas')
        cls.root.withdraw()

    def setUp(self):
        self.tmp = Path(self.id().replace('.', '_'))
        self.tmp = Path(os.environ.get('TMPDIR', '/tmp')) / self.tmp.name
        self.tmp.mkdir(parents=True, exist_ok=True)
        parches = [
            patch.object(Tools, 'read_path_config_file', _ruta_logo),
            patch.object(Tools, 'convert_excel_to_pdf', lambda self, ruta: None),
        ]
        for p in parches:
            p.start()
            self.addCleanup(p.stop)

    def test_boletos_con_tiempos_como_texto(self):
        import Controller.controller_panel_boletos_ingresos as modulo
        msg = Mock()
        with patch.object(modulo, 'messagebox', msg), \
                patch.object(modulo.filedialog, 'askdirectory',
                             return_value=str(self.tmp)):
            c = modulo.Controller_Panel_Boletos_Ingresos(
                estacionamiento='Prueba', user_name='jorge', query=None)
            campos = ['Intervalo', 'Normal_Boletos', 'Normal_Importe',
                      'Tiempo_Promedio', 'Importe_Intervalo']
            registros = [('00:00:00', 10, 250.0, '00:45:00', 250.0),
                         ('25:00:00', 5, 120.0, '01:05:00', 120.0)]
            ingresos = [('Normal', 370.0, 15), ('Cortesia', 0.0, 2)]
            # En la interfaz integrada la vista pasa el Frame del panel,
            # no una ventana: realizar_reporte no debe pedirle title().
            from tkinter import ttk
            marco = ttk.Frame(self.root)
            c.realizar_reporte((registros, campos), ingresos,
                               {'corte_numero': 7}, marco)
        msg.showerror.assert_not_called()
        nombres = os.listdir(self.tmp)
        self.assertTrue(any(n.startswith('Reporte_Boletos_') and n.endswith('.xlsx')
                            for n in nombres), nombres)
        self.assertTrue(any(n.startswith('Reporte_Ingresos_') and n.endswith('.xlsx')
                            for n in nombres), nombres)

    def _diario(self, campos, registros):
        import Controller.controller_panel_dias as modulo
        destino = str(self.tmp / 'Reporte_Diario_Prueba.xlsx')
        msg = Mock()
        with patch.object(modulo, 'messagebox', msg), \
                patch.object(modulo.filedialog, 'asksaveasfilename',
                             return_value=destino):
            c = modulo.Controller_Panel_Dias(
                estacionamiento='Prueba', user_name='jorge', query=None)
            c.realizar_reporte_dias(registros, {'corte_numero': 9}, campos)
        msg.showerror.assert_not_called()
        self.assertTrue(os.path.exists(destino))

    def test_diario_una_tarifa_un_dia(self):
        campos = ['DIA', 'FECHA', 'EXPEDIDOS', 'Normal', 'IMPORTE']
        registros = [(5, datetime.date(2026, 12, 5), 3, 3, 150.0)]
        self._diario(campos, registros)

    def test_diario_varias_tarifas_varios_dias(self):
        tarifas = ['Cancelado', 'Cortesia', 'Normal', 'Perdido',
                   'Proveedor', 'Sonora_Grill']
        campos = ['DIA', 'FECHA', 'EXPEDIDOS'] + tarifas + ['IMPORTE']
        base = datetime.date(2026, 11, 1)
        registros = []
        for i in range(30):
            f = base + datetime.timedelta(days=i)
            registros.append(tuple([f.day, f, 20] + [3] * len(tarifas) + [900.0]))
        self._diario(campos, registros)


if __name__ == '__main__':
    unittest.main()
