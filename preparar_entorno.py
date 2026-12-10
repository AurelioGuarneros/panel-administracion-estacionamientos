"""Instala las dependencias fijadas y prepara la configuración del panel."""
import subprocess
import sys

from configurar_instalacion import ErrorConfiguracion, inicializar, revisar
from iniciar_integracion import RAIZ


def main():
    if sys.prefix == sys.base_prefix:
        print('Ejecuta el instalador para preparar .venv.', file=sys.stderr)
        return 1
    try:
        revisar(RAIZ, exigir_todos=False)
        for argumentos in (
            ('install', '--only-binary=pillow,pycryptodome,charset-normalizer,pywin32',
             '-r', str(RAIZ / 'requirements.txt')),
            ('check',),
        ):
            proceso = subprocess.run(
                [sys.executable, '-I', '-m', 'pip', '--disable-pip-version-check', *argumentos],
                cwd=RAIZ,
            )
            if proceso.returncode:
                print('Falló la preparación de dependencias. Revisa pip, el índice o el repositorio local de ruedas.',
                      file=sys.stderr)
                return proceso.returncode
        inicializar(RAIZ)
    except ErrorConfiguracion as error:
        print(error, file=sys.stderr)
        return 1
    except OSError:
        print('No se pudo preparar la instalación. Revisa las rutas, los permisos y el sistema de archivos.',
              file=sys.stderr)
        return 1
    print('Dependencias verificadas y configuraciones listas.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
