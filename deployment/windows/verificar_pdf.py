"""Prueba real de Calc y de la salida sin aplicaciones de Office."""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import xlsxwriter
import pywintypes

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Tools.proyect_tools import Tools

with tempfile.TemporaryDirectory() as tmp:
    archivo = Path(tmp) / 'Reporte de prueba.xlsx'
    with xlsxwriter.Workbook(archivo) as libro:
        libro.add_worksheet().write('A1', 'Corte de prueba')
    original = archivo.read_bytes()
    with patch('win32com.client.DispatchEx', side_effect=pywintypes.com_error(-2147221164, 'COM', None, None)), \
            patch('tkinter.messagebox.showwarning') as aviso:
        with patch.dict(os.environ, {'ProgramFiles': '', 'ProgramFiles(x86)': ''}):
            assert Tools().convert_excel_to_pdf(str(archivo)) is False
            aviso.assert_called_once()
            assert archivo.read_bytes() == original
        Tools().convert_excel_to_pdf(str(archivo))
        aviso.assert_called_once()
        assert archivo.with_suffix('.pdf').read_bytes().startswith(b'%PDF-')
        assert archivo.read_bytes() == original
print('OK: Excel preservado sin Office y PDF convertido con LibreOffice.')
