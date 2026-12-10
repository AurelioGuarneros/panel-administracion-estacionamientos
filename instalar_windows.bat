@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "ERRORLEVEL="
pushd "%~dp0" || exit /b 1
if not exist "iniciar_integracion.py" (
    >&2 echo Falta iniciar_integracion.py en el directorio del proyecto.
    goto :error
)

set "entorno=.venv\Scripts\python.exe"
if exist ".venv" goto :validar_entorno

py -3.12 -I -c "import sys; sys.exit(not (sys.version_info[:2] == (3, 12)))" >nul 2>&1
if not "%errorlevel%"=="0" (
    >&2 echo Se requiere Python 3.12 disponible mediante el iniciador py de Windows.
    goto :error
)
py -3.12 -I -c "import venv, ensurepip" >nul 2>&1
if not "%errorlevel%"=="0" (
    >&2 echo Falta el soporte de venv con ensurepip para Python 3.12.
    goto :error
)
py -3.12 -I -c "import tkinter" >nul 2>&1
if not "%errorlevel%"=="0" (
    >&2 echo Falta Tkinter para Python 3.12. Habilita Tcl/Tk en el instalador de Python.
    goto :error
)
py -3.12 -I -m venv ".venv"
set "estado=%errorlevel%"
if not "%estado%"=="0" (
    >&2 echo No se pudo crear .venv con Python 3.12. Revisa el error anterior.
    goto :salir
)
echo Entorno .venv creado con Python 3.12.
goto :preparar

:validar_entorno
if not exist "%entorno%" goto :incompatible
"%entorno%" -I -c "import sys; sys.exit(not (sys.prefix != sys.base_prefix and sys.version_info[:2] == (3, 12)))"
if not "%errorlevel%"=="0" goto :incompatible
"%entorno%" -I -c "import tkinter" >nul 2>&1
if not "%errorlevel%"=="0" (
    >&2 echo Falta Tkinter para el Python de .venv. Habilita Tcl/Tk en el instalador de Python.
    goto :error
)
echo Se conserva el entorno .venv existente.

:preparar
"%entorno%" preparar_entorno.py
set "estado=%errorlevel%"
goto :salir

:incompatible
>&2 echo El entorno .venv existente no es un entorno Windows valido con Python 3.12. Revisa o mueve .venv antes de repetir la instalacion.
:error
set "estado=1"
:salir
popd
exit /b %estado%
