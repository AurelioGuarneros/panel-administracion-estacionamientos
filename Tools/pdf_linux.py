"""Conservar las dimensiones de Excel al imprimir desde LibreOffice en Linux."""
import os
import sys
from pathlib import Path
import subprocess
import tempfile
from xml.dom.minidom import parseString
from zipfile import ZipFile


def fijar_logo(xml):
    # Calc puede recalcular el ancho a partir de las columnas y la fuente local.
    # Mantener el origen y tomar la extensión que ya calculó XlsxWriter.
    with parseString(xml) as doc:
        for ancla in doc.getElementsByTagName('xdr:twoCellAnchor'):
            imagen = ancla.getElementsByTagName('xdr:pic')
            if not imagen or not any(n.getAttribute('descr') == 'logo_pase.jpg'
                                     for n in imagen[0].getElementsByTagName('xdr:cNvPr')):
                continue
            original = imagen[0].getElementsByTagName('a:xfrm')[0].getElementsByTagName('a:ext')[0]
            extension = doc.createElementNS(ancla.namespaceURI, 'xdr:ext')
            for eje in ('cx', 'cy'):
                extension.setAttribute(eje, original.getAttribute(eje))
            ancla.replaceChild(extension, ancla.getElementsByTagName('xdr:to')[0])
            if ancla.hasAttribute('editAs'):
                ancla.removeAttribute('editAs')
            doc.renameNode(ancla, ancla.namespaceURI, 'xdr:oneCellAnchor')
        return doc.toxml(encoding='utf-8')


def convertir(archivo, ejecutable='libreoffice'):
    ruta = Path(archivo).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / ruta.name
        with ZipFile(ruta) as origen, ZipFile(copia, 'w') as destino:
            for item in origen.infolist():
                datos = origen.read(item)
                if item.filename.startswith('xl/drawings/drawing') and item.filename.endswith('.xml'):
                    datos = fijar_logo(datos)
                destino.writestr(item, datos)
        entorno = os.environ.copy()
        # El proceso de sistema necesita sus propias bibliotecas fuera de PyInstaller.
        if 'LD_LIBRARY_PATH_ORIG' in entorno:
            entorno['LD_LIBRARY_PATH'] = entorno['LD_LIBRARY_PATH_ORIG']
        elif hasattr(sys, '_MEIPASS'):
            entorno.pop('LD_LIBRARY_PATH', None)
        subprocess.run([ejecutable, '-env:UserInstallation=' + (Path(tmp) / 'perfil').as_uri(),
                        '--headless', '--convert-to', 'pdf', str(copia), '--outdir', tmp],
                       env=entorno, check=True, timeout=120,
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        pdf = copia.with_suffix('.pdf')
        with pdf.open('rb') as entrada:
            if entrada.read(5) != b'%PDF-':
                raise ValueError('PDF inválido.')
        import shutil
        shutil.move(str(pdf), str(ruta.with_suffix('.pdf')))
