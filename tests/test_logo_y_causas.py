"""Logo de reportes a tamaño de encabezado y registro de causas de recuperación.

- El logotipo real mide 2158x729 px; insertarlo a escala 1 (o 0.3) en los
  reportes Excel cubría las tablas al imprimir/PDF (prueba física
  2026-12-14). Todas las inserciones del logo en Controller/ deben usar la
  escala uniforme 0.10 (216x73 px), conservando proporciones.
- Cuando un respaldo es rechazado, la causa detallada debe quedar en
  logs/recuperacion.log sin credenciales, para poder diagnosticar casos
  como Punta Santa Rosa PV sin adivinar.
"""
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile
from email.message import EmailMessage

RAIZ = Path(__file__).resolve().parents[1]


class LogoReportesTests(unittest.TestCase):
    def test_todas_las_inserciones_del_logo_a_escala_de_encabezado(self):
        pares = []
        for archivo in sorted((RAIZ / 'Controller').glob('controller_panel_*.py')):
            texto = archivo.read_text(encoding='utf-8')
            pares += [(archivo.name, float(x), float(y)) for x, y in
                      re.findall(r"'x_scale': ([\d.]+), 'y_scale': ([\d.]+)", texto)]
        self.assertEqual(20, len(pares), pares)
        for nombre, x, y in pares:
            self.assertEqual((0.10, 0.10), (x, y), f'{nombre}: escala de logo incorrecta')

    def test_tamano_resultante_en_un_excel_real(self):
        import xlsxwriter
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / 'muestra.xlsx'
            libro = xlsxwriter.Workbook(str(ruta))
            hoja = libro.add_worksheet()
            hoja.insert_image(0, 0, str(RAIZ / 'Public/Images/logo_pase.jpg'),
                              {'x_offset': 0, 'y_offset': 0, 'x_scale': 0.10, 'y_scale': 0.10})
            hoja.write(6, 0, 'Reporte de muestra')
            libro.close()
            # El tamaño impreso viaja en las extensiones del dibujo (EMU: 9525 por píxel).
            with zipfile.ZipFile(ruta) as z:
                dibujo = z.read('xl/drawings/drawing1.xml').decode('utf-8')
            cx, cy = (int(v) for v in re.search(r'<a:ext cx="(\d+)" cy="(\d+)"', dibujo).groups())
            self.assertEqual((216, 73), (round(cx / 9525), round(cy / 9525)))
            # Proporción original conservada (2158x729).
            self.assertAlmostEqual(2158 / 729, cx / cy, places=2)


def _sql(base):
    from Models.sql_respaldo import TABLAS
    return ('CREATE DATABASE IF NOT EXISTS `' + base + '`; USE `' + base + '`;\\n'
            + ''.join('DROP TABLE IF EXISTS `' + t + '`; CREATE TABLE `' + t +
                      '` (`id` int NOT NULL, PRIMARY KEY (`id`)) ENGINE=InnoDB;\\n'
                      for t in sorted(TABLAS)))


def _zip(sql):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('respaldo.sql', sql)
    return b.getvalue()


class RegistroCausasTests(unittest.TestCase):
    def setUp(self):
        from actualizador_respaldos import ActualizadorRespaldos
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.perfil = {'version': 1,
                       'imap': {'host': 'correo.example.invalid', 'puerto': 993,
                                'usuario': 'receptor@example.invalid', 'password': 'ficticia',
                                'carpeta': 'INBOX'},
                       'mariadb': {'socket': '/run/mysqld/mysqld.sock',
                                   'importador': {'user': 'imp', 'password': 'ficticia'},
                                   'lector': {'user': 'lec', 'password': 'ficticia'}},
                       'estaciones': [{'database': 'db_correcta', 'email': 'origen@example.invalid',
                                       'activo': True, 'name_config': 'Estación de prueba'}]}
        catalogo = self.raiz / 'catalogo.json'
        catalogo.write_text(json.dumps({'settings': [dict(self.perfil['estaciones'][0])],
                                        'estacionamientos_eliminados': []}))
        self.servicio = ActualizadorRespaldos.__new__(ActualizadorRespaldos)
        self.servicio.configuracion = Mock(database_config_file=catalogo)
        self.servicio.perfil = self.perfil
        self.servicio.directorio = self.raiz
        self.servicio.archivo_estado = self.raiz / 'estado.sqlite3'
        self.servicio.inicializar_registro()

    def _correo_con(self, contenido_zip):
        conexion = Mock()
        conexion.response.return_value = ('UIDVALIDITY', [b'90'])

        def uid(accion, *args):
            if accion == 'search':
                return 'OK', [b'1']
            if args[1] == '(RFC822.SIZE)':
                return 'OK', [b'1 (RFC822.SIZE 3000)']
            mensaje = EmailMessage()
            mensaje['From'] = 'origen@example.invalid'
            mensaje['Date'] = 'Fri, 30 Oct 2026 10:00:00 -0600'
            mensaje.set_content('Ficticio')
            mensaje.add_attachment(contenido_zip, maintype='application',
                                   subtype='zip', filename='respaldo.zip')
            return 'OK', [(b'1 (INTERNALDATE "30-Oct-2026 10:00:00 -0600" BODY[] {1}',
                           mensaje.as_bytes())]
        conexion.uid.side_effect = uid
        return conexion

    def test_respaldo_de_otra_base_registra_la_causa_sin_secretos(self):
        # El respaldo declara otra base (db_otra): debe rechazarse y la causa
        # detallada debe quedar registrada, sin la contraseña del perfil.
        conexion = self._correo_con(_zip(_sql('db_otra')))
        with patch.object(self.servicio, '_correo', return_value=conexion):
            with self.assertRaises(RuntimeError):
                self.servicio.descargar_respaldo('Estación de prueba')
        registro = (self.raiz / 'logs' / 'recuperacion.log').read_text(encoding='utf-8')
        self.assertIn('Base de origen incorrecta.', registro)
        self.assertIn('No se encontró respaldo válido en el correo.', registro)
        self.assertNotIn('ficticia', registro)


if __name__ == '__main__':
    unittest.main()
