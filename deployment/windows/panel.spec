# Lista explícita de datos: jamás incluir Config completo ni archivos locales.
from pathlib import Path
import sys
from PyInstaller.utils.hooks import collect_all, collect_submodules

raiz = Path(SPECPATH).parents[1]
datos = [(str(raiz / 'Config/catalogo_inicial.json'), 'Config')]
for nombre in ('path_files_settings', 'user_settings', 'database_connection_configuration', 'system_settings'):
    datos.append((str(raiz / f'Config/config_files/{nombre}.json.example'), 'Config/config_files'))
for nombre in ('logo_pase.jpg', 'icono_desconectar.png', 'icono_salir.png', 'icono_borrar.png', 'icono_calendario.png'):
    datos.append((str(raiz / 'Public/Images' / nombre), 'Public/Images'))
binarios, ocultos = [], ['babel.numbers', 'PIL._tkinter_finder']
windows = sys.platform == 'win32'
if windows:
    ocultos += ['win32com.client', 'pythoncom', 'pywintypes', 'win32crypt', 'win32job']
excluidos = ['Models.transporte_wsl', 'Tools.configurar_wsl'] if windows else []

for paquete in ('ttkthemes', 'tkcalendar', 'Crypto', 'babel', 'tzdata'):
    d, b, h = collect_all(paquete, include_py_files=False)
    datos += d
    binarios += b
    ocultos += h
for paquete in ('Views', 'Controller', 'Models', 'Config', 'Tools'):
    ocultos += collect_submodules(paquete)
a = Analysis([str(raiz / 'deployment/windows/arranque.py')], pathex=[str(raiz)],
             binaries=binarios, datas=[(origen, destino) for origen, destino in datos if Path(origen).suffix not in ('.py', '.pyw')],
             hiddenimports=[nombre for nombre in ocultos if nombre not in excluidos],
             excludes=excluidos, noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='PanelEstacionamientos',
          debug=False, strip=False, upx=False, console=not windows)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='PanelEstacionamientos')
