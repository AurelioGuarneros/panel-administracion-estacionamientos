"""MariaDB real, correo IMAP simulado y reporte XLSX del controlador del panel."""
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch
import io
import json
import os
import sys
import zipfile
from email.message import EmailMessage

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from activador_respaldos import RELACIONES_OBLIGATORIAS, TABLAS_OBLIGATORIAS
from actualizador_respaldos import ActualizadorRespaldos
from Models.queries import Queries
from Models import mariadb_windows as maria
from Models.database import database_connection
from Models.recuperacion_windows import leer_correo
from openpyxl import load_workbook

PUNTA = next(r for r in json.loads((RAIZ / 'Config/catalogo_inicial.json').read_text(encoding='utf-8'))['settings']
             if r['name_config'] == 'PUNTA SANTA ROSA PV')
BASE = PUNTA['database']
NOMBRE = PUNTA['name_config']
REMITENTE = 'estacion@example.invalid'
DATOS = Path(os.environ['LOCALAPPDATA']) / 'PanelEstacionamientos/datos'
ESTADO = DATOS / 'estado'
CATALOGO = ESTADO / 'catalogo-prueba.json'
CORREO = {'host': 'correo.example.invalid', 'puerto': 993, 'carpeta': 'INBOX',
          'usuario': 'panel@example.invalid', 'password': 'solo-fixture'}


def zip_respaldo(uid, base=BASE):
    sql = [f'USE `{base}`;']
    for tabla in sorted(TABLAS_OBLIGATORIAS):
        columnas = ['`id` INT NOT NULL', 'PRIMARY KEY (`id`)']
        if tabla == 'Entradas':
            columnas += ['`Entrada` DATETIME', '`Salida` DATETIME', '`Importe` INT', '`TiempoTotal` VARCHAR(12)',
                         '`CorteInc` INT', '`Placas` VARCHAR(20)', '`TarifaPreferente` VARCHAR(20)',
                         '`QRpromo` VARCHAR(20)']
        if tabla == 'Cortes':
            columnas += ['`FechaIni` DATETIME', '`Folio` INT']
        if tabla == 'Pensionados':
            columnas += [f'`{nombre}` VARCHAR(40)' for nombre in
                         ('Num_tarjeta', 'Nom_cliente', 'Apell1_cliente', 'Apell2_cliente')]
        for hija, padre in RELACIONES_OBLIGATORIAS:
            if tabla == hija:
                columnas += ['`padre` INT', f'FOREIGN KEY (`padre`) REFERENCES `{padre}` (`id`)']
        sql.append(f'CREATE TABLE `{tabla}` ({", ".join(columnas)}) ENGINE=InnoDB;')
    sql += [
        f"INSERT INTO `Entradas` VALUES ({uid},'2026-12-01 12:00:00','2026-12-01 12:15:00',{uid * 10},'00:15:00',1,'MUESTRA','Normal',NULL);",
        "INSERT INTO `Cortes` VALUES (1,'2026-12-01 12:15:00',1);",
    ]
    datos = io.BytesIO()
    with zipfile.ZipFile(datos, 'w') as archivo:
        archivo.writestr(zipfile.ZipInfo('respaldo.sql'), '\n'.join(sql))
    return datos.getvalue()


def correo(uid, zip_bytes):
    imap = Mock()
    imap.select.return_value = ('OK', [b'1'])
    imap.response.return_value = ('UIDVALIDITY', [b'90'])
    mensaje = EmailMessage()
    mensaje['From'] = REMITENTE
    mensaje.set_content('Mensaje de prueba')
    mensaje.add_attachment(zip_bytes, maintype='application', subtype='zip', filename='respaldo.zip')
    def respuesta(operacion, *argumentos):
        if operacion == 'search':
            return 'OK', [str(uid).encode()]
        if argumentos[-1] == '(RFC822.SIZE)':
            return 'OK', [b'1 (RFC822.SIZE 3000)']
        return 'OK', [(b'1 (INTERNALDATE "01-Dec-2026 12:00:00 -0600" BODY[] {1}', mensaje.as_bytes())]
    imap.uid.side_effect = respuesta
    return imap


def probar_interfaz_correo():
    """Pulsa el botón que fallaba, completa el formulario real y espera la descarga."""
    import tkinter as tk
    from tkinter import ttk
    from Views.view_estado_actualizaciones import ViewEstadoActualizaciones

    ruta_imap = ESTADO / 'imap-prueba.dpapi'
    ruta_mariadb = ESTADO / 'mariadb-prueba.dpapi'
    modelo = Mock(ruta=ESTADO / 'actualizaciones.sqlite3')
    modelo.catalogo.ruta = CATALOGO
    modelo.listar.return_value = {'registros': [], 'avisos': [], 'zona': 'UTC'}
    raiz = tk.Tk()
    raiz.withdraw()
    errores = []

    def abortar(error):
        errores.append(error)
        raiz.quit()
        # Si falló el formulario, salir también de su wait_window.
        for hijo in raiz.winfo_children():
            for ventana in hijo.winfo_children():
                if isinstance(ventana, tk.Toplevel):
                    ventana.destroy()

    raiz.report_callback_exception = lambda tipo, error, traza: abortar(error.with_traceback(traza))
    vista = ViewEstadoActualizaciones(raiz, modelo)
    adjunto = zip_respaldo(1)
    prueba_imap, descarga_imap = correo(1, adjunto), correo(1, adjunto)

    def completar_formulario():
        ventana = next(hijo for hijo in vista.window.winfo_children() if isinstance(hijo, tk.Toplevel))
        campos = [hijo for hijo in ventana.winfo_children() if isinstance(hijo, ttk.Entry)]
        for campo, nombre in zip(campos, ('host', 'puerto', 'usuario', 'carpeta', 'password'), strict=True):
            campo.delete(0, 'end')
            campo.insert(0, str(CORREO[nombre]))
        next(hijo for hijo in ventana.winfo_children() if isinstance(hijo, ttk.Button)).invoke()

    def esperar_descarga():
        if vista.ocupado:
            raiz.after(20, esperar_descarga)
        else:
            raiz.quit()

    def consultar():
        raiz.after_idle(completar_formulario)
        next(b for b in vista.acciones if b.cget('text') == 'Consultar y descargar ZIP').invoke()
        if not errores:
            esperar_descarga()

    try:
        with patch.object(maria, 'ruta_perfil', return_value=ruta_mariadb), patch(
            'Models.recuperacion_windows.ruta_correo', return_value=ruta_imap,
        ), patch('Tools.configurar_imap_windows.ruta_correo', return_value=ruta_imap), patch(
            'actualizador_respaldos.imaplib.IMAP4_SSL', side_effect=[prueba_imap, descarga_imap],
        ), patch('tkinter.messagebox.showerror', side_effect=lambda *_a, **_k: abortar(
            AssertionError('La interfaz mostró un error durante la prueba IMAP.')
        )):
            raiz.after(15000, lambda: abortar(TimeoutError('La interfaz IMAP no completó la consulta.')))
            raiz.after_idle(consultar)
            raiz.mainloop()
        if errores:
            raise errores[0]
        assert leer_correo(ruta_imap) == CORREO
        assert CORREO['password'].encode() not in ruta_imap.read_bytes()
        for imap in (prueba_imap, descarga_imap):
            imap.login.assert_called_once_with(CORREO['usuario'], CORREO['password'])
            imap.select.assert_called_once_with('INBOX', readonly=True)
        descarga_imap.uid.assert_any_call('search', None, 'FROM', f'"{REMITENTE}"')
        (archivo,) = (ESTADO / 'respaldos' / BASE).glob('*.zip')
        assert archivo.read_bytes() == adjunto
        assert 'Descargado y validado' in vista.aviso.cget('text')
    finally:
        raiz.destroy()


def probar_pantallas(consulta, destino, id_boleto):
    """Abre las consultas reales desde el menú y exporta desde General."""
    import tkinter as tk
    from tkinter import ttk
    from Views.view_select_report import View_Report

    def widgets(padre, clase):
        for hijo in padre.winfo_children():
            if isinstance(hijo, clase):
                yield hijo
            yield from widgets(hijo, clase)

    def boton(padre, texto):
        return next(b for b in widgets(padre, ttk.Button) if b.cget('text') == texto)

    def imagen(_self, tipo, nombre):
        assert tipo == 'images'
        archivo = 'logo_pase.jpg' if nombre == 'logo_pase' else nombre + '.png'
        return str(RAIZ / 'Public/Images' / archivo)

    consulta_vista = Queries.__new__(Queries)
    consulta_vista.data_base = consulta
    raiz = tk.Tk()
    raiz.withdraw()
    errores = []
    raiz.report_callback_exception = lambda _tipo, error, traza: errores.append(error.with_traceback(traza))
    contenedor = ttk.Frame(raiz)
    contenedor.pack()
    permisos = dict.fromkeys(('Reporte_General', 'Reporte_Boletos_Ingresos', 'Reporte_Dias',
                              'Reporte_Pensionados', 'Reporte_Ingresos_Pension', 'Reporte_Cambios_Sistema'), True)
    try:
        with patch('Views.view_select_report.Queries', return_value=consulta_vista), patch(
            'Tools.proyect_tools.Tools.read_path_config_file', imagen
        ), patch('tkinter.filedialog.asksaveasfilename', return_value=str(destino)), patch(
            'tkinter.messagebox.showinfo'
        ), patch('tkinter.messagebox.showwarning') as avisos, patch(
            'tkinter.messagebox.showerror'
        ) as fallos, patch('win32com.client.DispatchEx', side_effect=OSError('Excel ausente')):
            View_Report('Usuario ficticio', NOMBRE, permisos, container=contenedor)
            for titulo in ('General', 'Boletos / Ingresos', 'Diario', 'Pensiones',
                           'Ingresos Pensiones', 'Cambios del sistema'):
                boton(contenedor, titulo).invoke()
                raiz.update()
                if errores:
                    raise errores[0]
                if titulo == 'General':
                    folio = next(e for e in widgets(contenedor, ttk.Entry)
                                 if isinstance(e.master, ttk.LabelFrame) and e.master.cget('text') == 'Consulta boleto')
                    folio.insert(0, str(id_boleto))
                    boton(contenedor, 'Realizar consulta').invoke()
                    tabla = next(widgets(contenedor, ttk.Treeview))
                    (fila,) = tabla.get_children()
                    assert str(tabla.item(fila, 'values')[0]) == str(id_boleto)
                    boton(contenedor, 'Generar reporte').invoke()
                boton(contenedor, '← Volver a opciones').invoke()
                if errores:
                    raise errores[0]
            fallos.assert_not_called()
            avisos.assert_called_once()
    finally:
        raiz.destroy()


def comprobar_datos(puerto):
    perfil = maria.leer_perfil(ESTADO / 'mariadb-prueba.dpapi')
    lector = perfil['cuentas']['lector']
    with maria.conexion(puerto, lector['user'], lector['password'], database=BASE) as cn:
        with cn.cursor() as c:
            c.execute('SELECT id, Entrada, Salida, Importe FROM Entradas')
            assert c.fetchall() == ((2, datetime(2026, 12, 1, 12), datetime(2026, 12, 1, 12, 15), 20),)
    assert leer_correo(ESTADO / 'imap-prueba.dpapi') == CORREO
    assert len(list((ESTADO / 'respaldos' / BASE).glob('*.zip'))) == 2


def probar(puerto, clave):
    ESTADO.mkdir(parents=True, exist_ok=True)
    registro = {'name_config': NOMBRE, 'database': BASE, 'email': REMITENTE}
    CATALOGO.write_text(json.dumps({'settings': [registro]}), encoding='utf-8')
    with maria.conexion(puerto, 'root', clave, autocommit=True) as admin:
        cuentas = maria.aprovisionar(admin, [BASE])
        maria.guardar_perfil(ESTADO / 'mariadb-prueba.dpapi', puerto, [BASE], cuentas)
        probar_interfaz_correo()
        perfil = {'imap': CORREO, 'mariadb': {'puerto': puerto, **cuentas}, 'estaciones': [registro]}
        servicio = ActualizadorRespaldos(CATALOGO, ESTADO, perfil, ('root', clave))
        with patch('actualizador_respaldos.imaplib.IMAP4_SSL', return_value=correo(9, zip_respaldo(9, 'db_otra'))):
            assert servicio.ejecutar_todos(importar=True)[0][1].startswith('Error')
        assert servicio.obtener_ultima_importacion(NOMBRE) is None
        for uid in (1, 2, 2):
            imap = correo(uid, zip_respaldo(uid))
            with patch('actualizador_respaldos.imaplib.IMAP4_SSL', return_value=imap) as abrir:
                servicio.actualizar_estacion(NOMBRE)
                assert abrir.call_args.kwargs['ssl_context'].check_hostname
                imap.select.assert_called_once_with('INBOX', readonly=True)
        with patch('actualizador_respaldos.imaplib.IMAP4_SSL', return_value=correo(3, b'ZIP roto')):
            assert servicio.ejecutar_todos(importar=True)[0][1].startswith('Error')
        assert servicio.obtener_ultima_importacion(NOMBRE)['uid'] == '2'
        with admin.cursor() as c:
            c.execute('SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME LIKE %s',
                      ('panel\\_anterior\\_%',))
            (anterior,), = c.fetchall()
            c.execute(f'SELECT Importe FROM `{anterior}`.`Entradas`')
            assert c.fetchone() == (10,)
        comprobar_datos(puerto)

        # Usar la conexión y el exportador habituales del panel.
        with patch('Models.database.DatabaseConfig') as configuracion, patch.object(
            maria, 'ruta_perfil', return_value=ESTADO / 'mariadb-prueba.dpapi',
        ):
            configuracion.return_value.obtener_db_configuracion.return_value = registro
            consulta = database_connection(NOMBRE)
        assert consulta.lector_local_windows
        (id_boleto, entrada, salida, importe), = consulta.execute_query('SELECT id, Entrada, Salida, Importe FROM Entradas')
        assert consulta.execute_query('SELECT MAX(FechaIni) FROM Cortes') == ((salida,),)
        consulta.close_connection()
        destino = ESTADO / 'reporte-prueba.xlsx'
        with maria.conexion(puerto, cuentas['lector']['user'], cuentas['lector']['password'], database=BASE) as lector:
            consulta.connection = lector
            probar_pantallas(consulta, destino, id_boleto)
        libro = load_workbook(destino, read_only=True)
        try:
            assert 'MUESTRA' in [celda for fila in libro['Reporte'].values for celda in fila]
        finally:
            libro.close()


if __name__ == '__main__':
    try:
        if '--preparar' in sys.argv:
            probar(3317, os.environ.pop('PANEL_CI_MARIADB_CLAVE'))
        else:
            comprobar_datos(int(sys.argv[1]))
        print('Validación de recuperación Windows correcta.')
    except Exception as error:
        import traceback
        print(type(error).__name__)
        if error.args and isinstance(error.args[0], int):
            print('Código MariaDB:', error.args[0])
        for marco in traceback.extract_tb(error.__traceback__):
            print(f'{Path(marco.filename).name}:{marco.lineno} {marco.name}')
        raise SystemExit(1) from None
