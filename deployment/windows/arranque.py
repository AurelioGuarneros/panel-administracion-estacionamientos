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


def configurar_wsl():
    import tkinter as tk
    from tkinter import messagebox, simpledialog
    from Tools.configurar_wsl import vincular

    raiz = tk.Tk()
    raiz.withdraw()
    try:
        distribucion = simpledialog.askstring(
            'Recuperación de respaldos',
            'Nombre de la distribución WSL2 preparada para el Panel:',
            initialvalue='PanelEstacionamientos', parent=raiz)
        if distribucion is None:
            return 0
        if not messagebox.askokcancel(
                'Recuperación de respaldos',
                'Las estaciones autorizadas del perfil usarán las bases de consulta de esa distribución. '
                'Se conservarán los archivos de configuración existentes.',
                parent=raiz):
            return 0
        vincular(distribucion.strip())
        messagebox.showinfo('Recuperación de respaldos',
                            'El perfil, las conexiones y los permisos de WSL están disponibles.', parent=raiz)
    except Exception:
        registrar(*sys.exc_info())
        messagebox.showerror('Recuperación de respaldos',
                             'No se pudo vincular WSL. Verifica la distribución, MariaDB, el perfil y sudoers. '
                             'El vínculo anterior se conserva.', parent=raiz)
        return 1
    finally:
        raiz.destroy()
    return 0


if __name__ == '__main__':
    try:
        if sys.platform != 'win32':
            os.umask(0o077)
        if sys.platform == 'win32' and sys.argv[1:] == ['--configurar-recuperacion-wsl']:
            raise SystemExit(configurar_wsl())
        if sys.platform == 'linux' and sys.argv[1:2] == ['--configurar-respaldos']:
            import argparse
            from Tools.configurar_respaldos import configurar
            parser = argparse.ArgumentParser(prog='panel-estacionamientos --configurar-respaldos')
            parser.add_argument('--catalogo', type=Path)
            args = parser.parse_args(sys.argv[2:])
            configurar(raiz=datos_usuario(), catalogo=args.catalogo)
            print('Perfil privado creado. Continúa con la preparación de MariaDB y del auxiliar.')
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
        elif '--smoke-test' not in sys.argv:
            from tkinter import messagebox
            messagebox.showerror('Panel de Estacionamientos', 'No se pudo iniciar el panel. Consulta el archivo logs/errores.log en la carpeta de datos del panel.')
        raise SystemExit(1)
