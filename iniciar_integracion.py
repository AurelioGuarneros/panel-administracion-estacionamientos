"""Arranque normal con rutas limitadas a las copias de integración."""
import os
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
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
        ruta = RAIZ / 'Public' / 'Images' / IMAGENES[clave]
    else:
        raise ValueError('Recurso no definido para el arranque de integración.')
    if not ruta.resolve().is_relative_to(RAIZ):
        raise ValueError('El recurso debe permanecer dentro de integración.')
    return str(ruta)


def main():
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
    main()
