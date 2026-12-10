@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "ERRORLEVEL="
pushd "%~dp0" || exit /b 1
if not exist "iniciar_integracion.py" (
    >&2 echo Falta iniciar_integracion.py en el directorio del proyecto.
    goto :error
)

set "entorno=.venv\Scripts\python.exe"
if not exist "%entorno%" (
    >&2 echo Falta el interprete .venv\Scripts\python.exe. Ejecuta instalar_windows.bat.
    goto :error
)
"%entorno%" -I -c "import sys; sys.exit(not (sys.prefix != sys.base_prefix and sys.version_info[:2] == (3, 12)))"
if not "%errorlevel%"=="0" (
    >&2 echo Se requiere un entorno virtual .venv con Python 3.12.
    goto :error
)
"%entorno%" -I -c "import tkinter" >nul 2>&1
if not "%errorlevel%"=="0" (
    >&2 echo Falta Tkinter para el Python de .venv. Habilita Tcl/Tk en el instalador de Python.
    goto :error
)

"%entorno%" iniciar_integracion.py
set "estado=%errorlevel%"
goto :salir

:error
set "estado=1"
:salir
popd
exit /b %estado%
