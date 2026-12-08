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
from Controller.controller_panel_general import Controller_Panel_General
from Models import mariadb_windows as maria
from Models.database import database_connection
from Models.recuperacion_windows import leer_correo
from openpyxl import load_workbook

BASE = 'db_integracion_windows'
NOMBRE = 'Estacionamiento ficticio'
REMITENTE = 'estacion@example.invalid'
DATOS = Path(os.environ['LOCALAPPDATA']) / 'PanelEstacionamientos/datos'
ESTADO = DATOS / 'estado'
CATALOGO = ESTADO / 'catalogo-prueba.json'
CORREO = {'host': 'correo.example.invalid', 'puerto': 993, 'carpeta': 'INBOX',
          'usuario': 'panel@example.invalid', 'password': 'solo-fixture'}


def zip_respaldo(uid):
    sql = []
    for tabla in sorted(TABLAS_OBLIGATORIAS):
        columnas = ['`id` INT NOT NULL', 'PRIMARY KEY (`id`)']
        if tabla == 'Entradas':
            columnas += ['`Entrada` DATETIME', '`Salida` DATETIME', '`Importe` INT']
        if tabla == 'Cortes':
            columnas += ['`FechaIni` DATETIME']
        for hija, padre in RELACIONES_OBLIGATORIAS:
            if tabla == hija:
                columnas += ['`padre` INT', f'FOREIGN KEY (`padre`) REFERENCES `{padre}` (`id`)']
        sql.append(f'CREATE TABLE `{tabla}` ({", ".join(columnas)}) ENGINE=InnoDB;')
    sql += [
        f"INSERT INTO `Entradas` VALUES ({uid},'2026-12-01 12:00:00','2026-12-01 12:15:00',{uid * 10});",
        "INSERT INTO `Cortes` VALUES (1,'2026-12-01 12:15:00');",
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
        controlador = Controller_Panel_General(estacionamiento=NOMBRE, user_name='Usuario ficticio')
        destino = ESTADO / 'reporte-prueba.xlsx'
        with patch('Controller.controller_panel_general.filedialog.asksaveasfilename', return_value=str(destino)), patch(
            'Controller.controller_panel_general.messagebox'
        ) as avisos, patch.object(controlador.tools_instance, 'read_path_config_file',
                                   return_value=str(RAIZ / 'Public/Images/logo_pase.jpg')), patch(
            'tkinter.messagebox.showwarning'
        ) as aviso_pdf, patch('win32com.client.DispatchEx', side_effect=OSError('Excel ausente')):
            controlador.realizar_reporte_general(
                [(id_boleto, entrada, salida, '00:15:00', importe, 1, 'MUESTRA', None, None)], {}, [],
            )
        avisos.showerror.assert_not_called()
        aviso_pdf.assert_called_once()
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
