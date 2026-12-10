"""Arranque normal con rutas limitadas a las copias de integración."""
import os
import sys
from pathlib import Path


RECURSOS = Path(__file__).resolve().parent
RAIZ = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else RECURSOS
CONFIGURACIONES = {
    'database_config_file': 'database_connection_configuration.json',
    'user_settings_file': 'user_settings.json',
    'system_settings_file': 'system_settings.json',
}
IMAGENES = {
    'logo_pase': 'logo_pase.jpg',
    'icono_calendario': 'icono_calendario.png',
    'icono_borrar': 'icono_borrar.png',
    'icono_salir': 'icono_salir.png',
    'icono_desconectar': 'icono_desconectar.png',
}


def ruta_local(self, tipo, clave):
    if tipo == 'config_files' and clave in CONFIGURACIONES:
        ruta = RAIZ / 'Config' / 'config_files' / CONFIGURACIONES[clave]
    elif tipo == 'images' and clave in IMAGENES:
        ruta = RECURSOS / 'Public' / 'Images' / IMAGENES[clave]
    else:
        raise ValueError('Recurso no definido para el arranque de integración.')
    raiz_permitida = RECURSOS if tipo == 'images' else RAIZ
    if not ruta.resolve().is_relative_to(raiz_permitida):
        raise ValueError('El recurso debe permanecer dentro de integración.')
    return str(ruta)


def main():
    from configurar_instalacion import revisar

    revisar(RAIZ, exigir_todos=True)
    os.chdir(RAIZ)
    from Tools.proyect_tools import Tools
    original = Tools.read_path_config_file
    Tools.read_path_config_file = ruta_local
    try:
        from main import main as iniciar_programa
        iniciar_programa()
    finally:
        Tools.read_path_config_file = original


if __name__ == '__main__':
    from sys import exit, stderr
    from tkinter import TclError

    from configurar_instalacion import ErrorConfiguracion

    try:
        main()
    except ErrorConfiguracion as error:
        print(error, file=stderr)
        exit(1)
    except OSError:
        print('No se pudo leer la configuración o un recurso del panel.', file=stderr)
        exit(1)
    except ModuleNotFoundError:
        print('Falta una dependencia de Python. Ejecuta el instalador y revisa su salida.', file=stderr)
        exit(1)
    except TclError:
        print('No se pudo abrir la interfaz gráfica. Revisa Tkinter y la sesión de escritorio.', file=stderr)
        exit(1)
