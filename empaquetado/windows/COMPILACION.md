# Compilación Windows x64

En el historial local se encontraron scripts BAT preliminares. El material consultado no contiene el proyecto de empaquetado de un EXE anterior ni su AppId. La nueva receta utiliza PyInstaller para empaquetar CPython, Tk y las dependencias, e Inno Setup para instalar por usuario desde un EXE.

## Requisitos del equipo de compilación

- Equipo Windows x64, CPython 3.12 x64 con Tcl/Tk, Git e Inno Setup 6 instalado.
- Una copia limpia del commit candidato. Se excluyen de la carga útil los JSON activos, virtualenvs y copias locales. Los JSON se inicializan al abrir la aplicación empaquetada.
- Confirmar la integración funcional de restauración y consultas antes de entregar el candidato a Jorge.

Ejecutar `./empaquetado/windows/compilar.ps1` en PowerShell. El script ejecuta todas las pruebas disponibles en el equipo, construye el ejecutable con PyInstaller, comprueba que el EXE puede inicializar sus JSON en una copia descartable y compila el instalador. El resultado se escribe en `dist/windows/` como `PanelEstacionamientos-Setup-11.11.0-AAAAMMDD-COMMITCORTO-win-x64.exe`, con sus archivos `.sha256` y `.json`. El manifiesto incluye el SHA-256 y el commit completo.

La receta de Actions está preparada para ejecutar mediante despacho si el flujo ya está disponible en el repositorio o mediante la rama dedicada `compilacion/windows-11-11`, previa autorización. La compilación conserva el EXE como artefacto del trabajo. La prueba física debe instalar el EXE en una ruta con acentos, reinstalar sobre ella y comparar los cuatro JSON antes y después. Debe comprobarse también la apertura del acceso y el caso de Santa Rosa.

La receta instala el panel. La instancia MariaDB de pruebas y su cuenta TCP quedan bajo control del equipo que prepara el ambiente. Una actualización de una instalación previa usa la misma carpeta desde el asistente para que el nuevo ejecutable lea los JSON existentes.

Documentación del empaquetado. [PyInstaller](https://pyinstaller.org/en/stable/), [Inno Setup](https://jrsoftware.org/inno-setup/documentation/topic_setupsection.htm).
