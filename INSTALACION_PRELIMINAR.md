# Instalación, actualización y recuperación del panel

El panel comparte el mismo código fuente en Ubuntu, Windows y Raspberry Pi OS. Cada instalación usa su propio `.venv` y abre `iniciar_integracion.py`. El instalador puede ejecutarse por un usuario ordinario y admite rutas con espacios y acentos. Trabaja en una carpeta privada del usuario y usa una copia independiente con datos ficticios para validar una plataforma.

## Requisitos por plataforma

| Plataforma | Intérprete | Preparación del equipo |
| --- | --- | --- |
| Ubuntu 24.04 x86_64 | CPython 3.12 | Paquetes `python3.12`, `python3.12-venv` y `python3-tk`. Una sesión gráfica para abrir el panel. |
| Windows x86_64 | CPython 3.12 de 64 bits | Python completo con Tcl/Tk y el iniciador `py`. PowerShell y el Escritorio del usuario para el acceso directo. |
| Raspberry Pi OS Desktop Trixie ARM64 | CPython 3.13 | Imagen Trixie de 64 bits, paquetes `python3.13`, `python3.13-venv` y `python3-tk`. |

El administrador del equipo puede proveer los paquetes del sistema antes de la instalación. Las dependencias de Python se fijan en `requirements.txt`. El instalador las instala dentro de `.venv` y ejecuta `pip check`. `pywin32` se instala exclusivamente en Windows. Pillow, PyCryptodome, charset-normalizer y pywin32 requieren ruedas compatibles. PyPI distribuye ttkthemes 3.3.0 como código fuente y pip puede construir su rueda. Para instalaciones desconectadas, prepara un directorio de ruedas por plataforma desde una fuente de confianza, incluida la rueda de ttkthemes, y define `PIP_NO_INDEX=1` y `PIP_FIND_LINKS` con su ruta local antes de ejecutar el instalador. Los pines fijan las versiones, y una colección de ruedas revisada y archivada permite repetir también los binarios exactos.

Referencias de plataforma y paquetes. [Python para Windows](https://www.python.org/downloads/windows/), [Raspberry Pi OS](https://www.raspberrypi.com/documentation/computers/os.html), [Python 3.13 en Trixie](https://packages.debian.org/trixie/python3.13), [ttkthemes 3.3.0](https://pypi.org/project/ttkthemes/3.3.0/).

## Ubuntu 24.04

En una terminal, entra en la carpeta del panel y ejecuta:

```bash
uname -m
python3.12 -c 'import sys, tkinter, venv; print(sys.version.split()[0], tkinter.TkVersion)'
bash instalar_linux.sh
.venv/bin/python -m pip check
.venv/bin/python configurar_instalacion.py validar
.venv/bin/python configurar_instalacion.py crear-admin
bash iniciar_linux.sh
```

Para agregar el panel al menú de aplicaciones de tu usuario, ejecuta `.venv/bin/python acceso_escritorio.py crear`. Busca **Panel de estacionamientos**. El archivo se crea en `${XDG_DATA_HOME:-$HOME/.local/share}/applications`.

## Windows x86_64 — validación de Jorge

Abre **Símbolo del sistema** en una copia local de prueba, preferentemente en NTFS y con un nombre como `Panel demostración México`. En el instalador de Python selecciona Tcl/Tk y conserva el iniciador `py`. Ejecuta:

```bat
py -3.12 -c "import struct, sys, tkinter, venv; print(sys.version.split()[0], struct.calcsize('P') * 8, tkinter.TkVersion)"
instalar_windows.bat
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe configurar_instalacion.py validar
.venv\Scripts\python.exe configurar_instalacion.py crear-admin
iniciar_windows.bat
.venv\Scripts\python.exe acceso_escritorio.py crear
```

El primer comando debe indicar Python 3.12 de 64 bits. Inicia sesión con el administrador ficticio, comprueba que aparece el selector vacío y cierra el panel. Abre **Panel de estacionamientos** desde el Escritorio. Ejecuta también `iniciar_windows.bat` por ruta absoluta entre comillas desde otro directorio. Sigue la comprobación de reinstalación y recuperación de más abajo. Si falla, anota el comando, el mensaje y `echo %ERRORLEVEL%` inmediatamente después del fallo. Comparte el resultado sin valores de los JSON ni contraseñas.

## Raspberry Pi OS Desktop Trixie ARM64

En la Raspberry Pi, usa una copia de prueba con espacios y acentos en su ruta. Verifica Trixie con `cat /etc/os-release` y comprueba que `uname -m` devuelve `aarch64`. Desde la carpeta del panel:

```bash
python3.13 -c 'import sys, tkinter, venv; print(sys.version.split()[0], tkinter.TkVersion)'
bash instalar_linux.sh
.venv/bin/python -c 'import platform, sys; print(platform.machine(), sys.version.split()[0])'
.venv/bin/python -m pip check
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python configurar_instalacion.py validar
.venv/bin/python configurar_instalacion.py crear-admin
.venv/bin/python acceso_escritorio.py crear
bash iniciar_linux.sh
```

Confirma que el venv utiliza 3.13 en ARM64. Comprueba el inicio de sesión ficticio desde terminal y menú de aplicaciones. Repite la prueba con el iniciador invocado por ruta absoluta desde otro directorio y sigue las comprobaciones de reinstalación. Si falta una rueda para ARM64, anota su nombre y versión. Mantén aislada la carpeta de prueba de cualquier configuración operativa.

## Configuración inicial y primer administrador

El instalador crea en `Config/config_files/` los archivos `database_connection_configuration.json`, `system_settings.json`, `user_settings.json` y `path_files_settings.json` que falten. El catálogo de estacionamientos, los perfiles de correo y la lista de usuarios se inicializan vacíos. El panel puede abrir el selector con el administrador inicial aunque el catálogo siga vacío.

Ejecuta `configurar_instalacion.py crear-admin` con el Python de `.venv` en una terminal interactiva. Escribe un nombre, un usuario y una contraseña única de al menos 15 caracteres. La entrada se oculta y se confirma. La operación se rechaza si ya existe un administrador. Mantén cerrado el panel mientras haces el alta. El campo `Password` del nuevo administrador almacena un verificador PBKDF2-SHA256 con sal. Las cuentas antiguas se siguen autenticando con el formato que tenían, por lo que los JSON antiguos requieren acceso restringido. Conserva los nombres de campos, incluida la clave histórica `ussers`.

Mantén privados este directorio, las copias de seguridad de sus JSON y sus huellas. En Linux los archivos nuevos se crean con modo privado. En Windows los archivos nuevos heredan los permisos de la carpeta de instalación. Los archivos `.example` contienen únicamente estructuras sin credenciales y se pueden versionar.

## Reinstalación, actualización y recuperación

1. Cierra el panel. Guarda fuera del repositorio una copia privada de los cuatro JSON exportados desde la instalación, conservando sus permisos. Ejecuta `configurar_instalacion.py sha256` con el Python del venv y guarda la salida en esa misma ubicación privada.
2. Para reinstalar, vuelve a ejecutar el instalador. Para actualizar, conserva los JSON y el código anterior en el respaldo privado, coloca el código verificado de la nueva versión y ejecuta el instalador de nuevo. Se reutiliza un venv compatible y se ajustan las dependencias a las versiones fijadas.
3. Repite `configurar_instalacion.py sha256`. Las huellas de los archivos preexistentes deben coincidir. El instalador compara dichas huellas y rechaza JSON inválido con un diagnóstico del archivo.
4. Si un JSON se daña, conserva una copia para diagnóstico y restaura el respaldo validado con sus permisos. Si te falta un JSON y esperabas datos previos, restaura ese archivo desde el respaldo antes de reinstalar. En una copia ficticia puedes renombrar un JSON para comprobar que el arranque informa su ausencia, y después restaurarlo.
5. Si `.venv` es incompatible, la creación anterior se interrumpió o moviste la carpeta, renombra el venv y crea uno nuevo con el instalador. Si el alta quedó interrumpida, comprueba que ningún proceso esté realizando un alta antes de retirar el directorio vacío `Config/config_files/.alta-administrador.lock`.
6. Si cambias la ubicación del proyecto o de Python, renombra el acceso gráfico anterior y vuelve a ejecutar `acceso_escritorio.py crear`. Si el acceso muestra un error, usa el iniciador de terminal de la plataforma para obtener el diagnóstico.

## Funciones que requieren software externo

- **PDF en Ubuntu y Raspberry Pi OS.** LibreOffice Calc y el comando `libreoffice` en PATH. El panel utiliza la conversión en modo sin interfaz.
- **PDF en Windows.** Microsoft Excel de escritorio con automatización COM. `pywin32` proporciona el enlace de Python. Prueba la exportación con una hoja ficticia.
- **Importación de respaldos.** Se requiere una instancia MariaDB de pruebas por TCP local, un buzón de pruebas y un cliente `mariadb` o `mysql`. En el catálogo, el perfil opcional `importacion_local` admite `host`, `port`, `user` y `cliente` con ruta absoluta. Si el perfil no existe, se usan el host y el puerto de la estación y la cuenta `importador_panel`. La contraseña se solicita al actualizar. Quien prepara las pruebas debe limitar la cuenta a esquemas de preparación `panel_stage_…` y usar exclusivamente datos ficticios. Los SQL deben ser adecuados para importar en un esquema nuevo, sin seleccionar otra base mediante `USE`. En Windows, confirma que el cliente existe antes de entregar el equipo a Jorge.
