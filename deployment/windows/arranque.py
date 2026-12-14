"""Entrada gráfica para PyInstaller. El código original conserva su entrada main.py."""
import ctypes
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
import threading
import traceback

from Tools.entorno_windows import datos_usuario, preparar

_MUTEX = None


def bloquear_instancia():
    global _MUTEX
    from ctypes import wintypes
    crear = ctypes.WinDLL('kernel32', use_last_error=True).CreateMutexW
    crear.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    crear.restype = wintypes.HANDLE
    _MUTEX = crear(None, False, 'Local\\PanelEstacionamientosUsuario')
    if not _MUTEX:
        raise ctypes.WinError(ctypes.get_last_error())
    return ctypes.get_last_error() != 183


def registrar(tipo, valor, traza):
    # Sin mensajes de excepción, variables locales, contraseñas ni rutas de usuario.
    ruta = datos_usuario() / 'logs'
    ruta.mkdir(parents=True, exist_ok=True)
    archivo = ruta / 'errores.log'
    if archivo.exists() and archivo.stat().st_size > 1024 * 1024:
        archivo.replace(ruta / 'errores-anteriores.log')
    with archivo.open('a', encoding='utf-8') as salida:
        salida.write(f'{datetime.now(timezone.utc).isoformat()} {tipo.__name__}\n')
        for marco in traceback.extract_tb(traza):
            salida.write(f'  {Path(marco.filename).name}:{marco.lineno} {marco.name}\n')


def iniciar():
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog
    if sys.platform == 'win32' and not bloquear_instancia():
        messagebox.showinfo('Panel de Estacionamientos', 'El panel ya está abierto.')
        return 0
    raiz = tk.Tk()
    raiz.withdraw()
    destino = datos_usuario()
    destino.mkdir(parents=True, exist_ok=True)

    def error(tipo, valor, traza):
        registrar(tipo, valor, traza)
        messagebox.showerror('Panel de Estacionamientos',
                             'Ocurrió un error. Consulta datos/logs/errores.log en la carpeta del panel de tu usuario.')

    sys.excepthook = error
    threading.excepthook = lambda args: error(args.exc_type, args.exc_value, args.exc_traceback)
    tk.Tk.report_callback_exception = lambda self, *args: error(*args)
    origen = None
    if not (destino / 'Config/config_files').exists():
        importar = messagebox.askyesnocancel('Primer inicio',
            '¿Quieres importar las configuraciones de una instalación anterior?\n'
            'Sí: seleccionar la carpeta anterior. No: crear una instalación nueva.\n'
            'Los archivos originales se conservarán.')
        if importar is None:
            raiz.destroy()
            return 0
        if importar:
            origen = filedialog.askdirectory(title='Carpeta anterior que contiene Config')
            if not origen:
                raiz.destroy()
                return 0

    def pedir_clave(texto):
        clave = simpledialog.askstring('Crear administrador local Aurelio', texto, show='*', parent=raiz)
        if clave is None:
            raise InterruptedError('Preparación cancelada')
        return clave

    try:
        preparar(destino, pedir_clave, origen)
    except InterruptedError:
        raiz.destroy()
        return 0
    except (ValueError, OSError):
        registrar(*sys.exc_info())
        messagebox.showerror('Primer inicio', 'No se pudo preparar la configuración. Comprueba la carpeta seleccionada y que la contraseña no esté vacía y coincida. No se reemplazaron configuraciones existentes.')
        raiz.destroy()
        return 1
    raiz.destroy()
    os.chdir(destino)
    from main import main
    main()
    return 0


def configurar_windows():
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog
    from Tools.configurar_recuperacion_windows import configurar, ruta

    if not bloquear_instancia():
        messagebox.showinfo('Recuperación de respaldos', 'Cierra el Panel antes de configurar la recuperación.')
        return 0
    raiz = tk.Tk()
    raiz.withdraw()
    titulo = 'Recuperación de respaldos'
    try:
        if ruta().exists() and not messagebox.askokcancel(
                titulo, '¿Deseas actualizar el perfil de correo existente?', parent=raiz):
            return 0
        importar = messagebox.askyesnocancel(
            titulo, '¿Importar un perfil privado existente? Pulsa No para ingresar los datos del correo.',
            parent=raiz)
        if importar is None:
            return 0
        if importar:
            origen = filedialog.askopenfilename(parent=raiz, title='Seleccionar perfil privado',
                                                filetypes=[('Perfil JSON', '*.json')])
            if not origen:
                return 0
            configurar(origen=origen)
        else:
            imap = {'puerto': 993, 'carpeta': 'INBOX'}
            for campo, etiqueta in (('host', 'Servidor IMAP TLS'), ('usuario', 'Usuario de correo'),
                                    ('password', 'Contraseña'), ('puerto', 'Puerto TLS'), ('carpeta', 'Carpeta IMAP')):
                valor = simpledialog.askstring(titulo, etiqueta, parent=raiz,
                    initialvalue=str(imap.get(campo, '')), show='*' if campo == 'password' else '')
                if valor is None:
                    return 0
                imap[campo] = int(valor) if campo == 'puerto' else valor
            configurar(imap=imap)
        messagebox.showinfo(titulo, 'Perfil guardado para este usuario de Windows.', parent=raiz)
    except Exception:
        registrar(*sys.exc_info())
        messagebox.showerror(titulo, 'No se completó la configuración. Revisa el catálogo, el perfil y los registros.',
                             parent=raiz)
        return 1
    finally:
        raiz.destroy()
    return 0


def verificar_recuperacion(base, salida):
    import json
    from Models.configuracion_respaldos import conectar_local, leer_perfil

    perfil = leer_perfil()
    if base not in {e['database'] for e in perfil['estaciones']}:
        raise PermissionError('La base no pertenece al perfil local.')
    with conectar_local(perfil, 'lector', database=base) as conexion, conexion.cursor() as cursor:
        cursor.execute('SELECT COUNT(*) FROM Entradas')
        cantidad, = cursor.fetchone()
    Path(salida).write_text(json.dumps({'filas': cantidad}), encoding='utf-8')


if __name__ == '__main__':
    try:
        if sys.platform != 'win32':
            os.umask(0o077)
        if sys.platform == 'win32' and sys.argv[1:] in (['--configurar-recuperacion'], ['--configurar-recuperacion-wsl']):
            raise SystemExit(configurar_windows())
        if sys.platform == 'linux' and sys.argv[1:2] == ['--configurar-respaldos']:
            import argparse
            from Tools.configurar_respaldos import configurar
            parser = argparse.ArgumentParser(prog='panel-estacionamientos --configurar-respaldos')
            parser.add_argument('--catalogo', type=Path)
            args = parser.parse_args(sys.argv[2:])
            configurar(raiz=datos_usuario(), catalogo=args.catalogo)
            print('Perfil privado creado. Continúa con la preparación de MariaDB y del auxiliar.')
        elif sys.platform == 'win32' and sys.argv[1:2] == ['--verificar-recuperacion']:
            verificar_recuperacion(*sys.argv[2:])
        elif '--smoke-test' in sys.argv:
            from Tools.prueba_paquete_windows import ejecutar
            ejecutar(Path(sys.argv[sys.argv.index('--smoke-test') + 1]))
        elif sys.platform == 'linux':
            from Models.bloqueo_respaldos import bloqueo
            destino = datos_usuario()
            destino.mkdir(parents=True, exist_ok=True)
            with bloqueo(destino / 'panel.lock'):
                raise SystemExit(iniciar())
        else:
            raise SystemExit(iniciar())
    except Exception:
        registrar(*sys.exc_info())
        if '--configurar-respaldos' in sys.argv:
            print('No se creó el perfil. Revisa el catálogo, el perfil existente y los permisos.', file=sys.stderr)
        elif not {'--smoke-test', '--verificar-recuperacion'}.intersection(sys.argv):
            from tkinter import messagebox
            messagebox.showerror('Panel de Estacionamientos', 'No se pudo iniciar el panel. Consulta el archivo logs/errores.log en la carpeta de datos del panel.')
        raise SystemExit(1)
