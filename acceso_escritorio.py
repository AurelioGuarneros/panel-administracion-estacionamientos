"""Instala un acceso gráfico por usuario o ejecuta el panel desde ese acceso."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from configurar_instalacion import ErrorConfiguracion, revisar
from iniciar_integracion import RAIZ


def argumento_desktop(valor):
    if any(ord(caracter) < 32 for caracter in valor):
        raise ValueError('La ruta contiene caracteres de control.')
    # Primero se protege el argumento Exec y luego los escapes de la clave.
    comillas = ''.join('\\' + c if c in '\\"$`' else c for c in valor)
    return '"' + comillas.replace('\\', '\\\\').replace('%', '%%') + '"'


def crear_linux(raiz, base, datos):
    destino = datos / 'applications' / 'panel-estacionamientos.desktop'
    destino.parent.mkdir(parents=True, exist_ok=True)
    argumentos = (str(base), str(raiz / 'acceso_escritorio.py'))
    ejecutable = ' '.join(map(argumento_desktop, argumentos))
    contenido = ('[Desktop Entry]\nType=Application\nName=Panel de estacionamientos\n'
                 f'Exec={ejecutable} abrir\nTerminal=false\nCategories=Office;\n')
    try:
        with destino.open('x', encoding='utf-8') as archivo:
            archivo.write(contenido)
    except FileExistsError:
        raise ValueError('Ya existe un acceso. Conserva el anterior o renómbralo para generar uno nuevo.') from None
    return destino


def crear_windows(raiz, base):
    # Las rutas se pasan por entorno para evitar interpolarlas en código PowerShell.
    env = dict(os.environ, PANEL_PYTHONW=str(base), PANEL_RAIZ=str(raiz))
    comando = """
$ErrorActionPreference = 'Stop'
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
if (-not $desktop) { throw 'No se encuentra el Escritorio del usuario.' }
$destino = Join-Path $desktop 'Panel de estacionamientos.lnk'
if (Test-Path -LiteralPath $destino) { throw 'Ya existe el acceso. Renombrandolo puedes generar otro.' }
$shell = New-Object -ComObject WScript.Shell
$acceso = $shell.CreateShortcut($destino)
$acceso.TargetPath = $env:PANEL_PYTHONW
$acceso.Arguments = '"' + (Join-Path $env:PANEL_RAIZ 'acceso_escritorio.py') + '" abrir'
$acceso.WorkingDirectory = $env:PANEL_RAIZ
$acceso.Save()
"""
    subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', comando],
                   env=env, check=True)


def abrir(raiz):
    try:
        revisar(raiz, exigir_todos=True)
        if os.name == 'nt':
            python = raiz / '.venv' / 'Scripts' / 'python.exe'
            opciones = {'creationflags': subprocess.CREATE_NO_WINDOW}
        else:
            python = raiz / '.venv' / 'bin' / 'python'
            opciones = {}
        if not python.is_file():
            raise ErrorConfiguracion('Falta el intérprete .venv. Ejecuta el instalador.')
        estado = subprocess.run(
            [str(python), str(raiz / 'iniciar_integracion.py')],
            cwd=raiz, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, **opciones,
        ).returncode
        if estado:
            mostrar_error(f'El panel salió con código {estado}. Ejecuta el iniciador desde una terminal para ver el diagnóstico.')
        return estado
    except ErrorConfiguracion as error:
        mostrar_error(str(error))
        return 1
    except OSError:
        mostrar_error('No se pudo abrir el panel. Revisa los permisos y ejecuta el iniciador desde una terminal.')
        return 1


def mostrar_error(mensaje):
    import tkinter as tk
    from tkinter import messagebox

    ventana = tk.Tk()
    try:
        ventana.withdraw()
        messagebox.showerror('Panel de estacionamientos', mensaje, parent=ventana)
    finally:
        ventana.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('accion', choices=('crear', 'abrir'))
    if parser.parse_args().accion == 'abrir':
        return abrir(RAIZ)
    base = Path(sys._base_executable).absolute()
    try:
        if os.name == 'nt':
            pythonw = base.with_name('pythonw.exe')
            if not pythonw.is_file():
                raise ValueError('Falta pythonw.exe en la instalación de Python.')
            crear_windows(RAIZ, pythonw)
            print('Acceso creado en el Escritorio del usuario.')
        else:
            datos = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
            if not datos.is_absolute():
                raise ValueError('XDG_DATA_HOME debe ser una ruta absoluta.')
            print(crear_linux(RAIZ, base, datos))
    except ValueError as error:
        parser.exit(1, f'{error}\n')
    except (OSError, subprocess.CalledProcessError):
        parser.exit(1, 'No se pudo crear el acceso gráfico. Revisa los permisos del usuario.\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
