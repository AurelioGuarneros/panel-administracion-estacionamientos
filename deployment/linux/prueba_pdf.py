"""Comprueba el tamaño impreso del logo de la muestra Excel de regresión."""
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import xlsxwriter
from Tools.proyect_tools import Tools

with tempfile.TemporaryDirectory() as tmp:
    ruta = Path(tmp) / 'muestra.xlsx'
    with xlsxwriter.Workbook(str(ruta)) as libro:
        hoja = libro.add_worksheet()
        hoja.insert_image(0, 0, 'Public/Images/logo_pase.jpg', {'x_scale': .10, 'y_scale': .10})
        hoja.write(6, 0, 'Reporte de muestra')
    Tools.convert_excel_to_pdf(None, str(ruta))
    xml = subprocess.check_output(['pdftohtml', '-xml', '-zoom', '1', '-stdout',
                                   str(ruta.with_suffix('.pdf'))], cwd=tmp)
    pagina = ET.fromstring(xml).find('page')
    logo, = pagina.findall('image')
    ancho, alto = (int(logo.get(k)) for k in ('width', 'height'))
    print('Logo PDF en puntos:', ancho, alto)
    assert abs(ancho - 162) <= 3 and abs(alto - 55) <= 2
    assert int(logo.get('top')) + alto <= int(pagina.find('text').get('top'))

# Reutilizar el libro producido por el controlador en la suite gráfica anterior.
libros = list(Path('/tmp').glob('*test_diario_una_tarifa_un_dia/Reporte_Diario_Prueba.xlsx'))
libro, = libros
Tools.convert_excel_to_pdf(None, str(libro))
xml = subprocess.check_output(['pdftohtml', '-xml', '-zoom', '1', '-stdout', '-l', '1',
                               str(libro.with_suffix('.pdf'))], cwd=libro.parent)
logo, = ET.fromstring(xml).findall('page/image')
ancho, alto = (int(logo.get(k)) for k in ('width', 'height'))
print('Logo del reporte Diario en puntos:', ancho, alto)
assert abs(ancho - 162) <= 3 and abs(alto - 55) <= 2
