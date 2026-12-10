# Resultados de los instaladores del Panel de Estacionamientos

Rama oficial `version-funcional-jorge-raspberry`. Base funcional de Jorge `60c41e8d765d2f2c8c85adb894872b5aa21bfde0`.

## Instaladores

Commit de compilación `779028468a57c73acf0f06cd1f9f0351712ccad0`. Compilación en [GitHub Actions](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/48483651590).

| Destino | Archivo | Tamaño exacto | Artefacto |
| --- | --- | ---: | --- |
| Windows 10/11 x64 | `PanelEstacionamientos-Windows-x64.exe` | 31 082 053 bytes | [Descargar ZIP](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/48483651590/artifacts/16372185572) |
| Ubuntu 24.04 AMD64 | `panel-estacionamientos_2026.12.9.1+ubuntu24.04_amd64.deb` | 33 392 658 bytes | [Descargar ZIP](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/48483651590/artifacts/16371566245) |
| Raspberry Pi OS Trixie ARM64 | `panel-estacionamientos_2026.12.9.1+trixie_arm64.deb` | 30 573 228 bytes | [Descargar ZIP](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/48483651590/artifacts/16372165214) |

Los tres archivos se generaron, se instalaron y se probaron en GitHub Actions. Descargué los tres artefactos y verifiqué cada archivo con la suma SHA-256 publicada. Las copias verificadas están en `dist/instaladores-verificados/` en el equipo local. Los artefactos de Actions expiran el 9 de enero de 2027.

```text
42d4f90adf947bba7082c5d51b5d4d3089870f6d77624d267f3217b719479f42  PanelEstacionamientos-Windows-x64.exe
8039bff2a56e6460d6ac81c761b96b220e416e6d40c08f6721311bf711192a1c  panel-estacionamientos_2026.12.9.1+ubuntu24.04_amd64.deb
e520518501e942eaca93630603b6f5ab72ff073dc48d37e25b796d682c86c815  panel-estacionamientos_2026.12.9.1+trixie_arm64.deb
```

## Pruebas realizadas

- GitHub Actions completó los tres trabajos. Ubuntu y Trixie pasaron 156 pruebas unitarias cada uno. En Windows se ejecutó la colección de 127 pruebas admitidas por su lanzador, con 120 aprobadas y siete saltos declarados. Las dos suites exclusivas de Linux se ejercitaron en los dos DEB.
- Los DEB se instalaron en contenedores Ubuntu 24.04 AMD64 y Debian 13 ARM64 sobre CPU nativa. Pasaron el arranque bajo Xvfb, el acceso de menú y la comparación SHA-256 de la configuración y los archivos testigo tras reinstalar, desinstalar y volver a instalar. Revisé las arquitecturas de los dos ELF descargados y sus archivos de configuración públicos. El DEB de Ubuntu descargado también pasó la prueba Xvfb en este equipo.
- El EXE pasó la instalación en Windows Server 2022 x64, la comprobación del acceso en Inicio, la prueba gráfica con un PATH limitado a Windows, y la conservación de configuraciones y un archivo testigo durante reinstalación, desinstalación y nueva instalación. Los logs de Actions registran Inno Setup 6.4.3. El campo `inno` del manifiesto de compilación muestra `0.0.0.0` porque el recurso de versión de ISCC no informó el número. El instalador EXE no está firmado.
- En Ubuntu 24.04 local, 156 pruebas unitarias pasaron con las dependencias de compilación fijadas. El commit base presentaba ocho fallos con expectativas de la interfaz anterior. Se actualizaron los dobles de prueba y las afirmaciones para comprobar el área de trabajo integrada, los permisos y el catálogo público de la versión de Jorge.
- El ejecutable empaquetado local se probó bajo Xvfb. Preparó configuraciones ficticias, confirmó su conservación al volver a preparar, editó una entrada ficticia, cargó el login y sus imágenes, cambió temas, abrió el calendario y accionó los botones de administración y estado. El acceso de red quedó bloqueado durante esta prueba.
- La ejecución de Tkinter usa controles invocados por la prueba y no requiere interacción humana. En Linux se limita a 180 segundos en Xvfb, con cierre forzado diez segundos después si se excede. En Windows, cada ejecución del verificador tiene un máximo de 180 segundos.

## Archivos modificados

| Función | Archivos |
| --- | --- |
| Compilación y publicación | `.github/workflows/instaladores-windows.yml` |
| PyInstaller e Inno Setup | `deployment/windows/arranque.py`, `panel.spec`, `requirements-build.txt`, `compilar.ps1`, `usuario.iss` y `verificar_instalador.ps1` en esa misma carpeta |
| Generación y verificación de los DEB | `deployment/linux/compilar.sh`, `deployment/linux/verificar.sh` y `deployment/linux/panel-estacionamientos.desktop` |
| Rutas y prueba del programa empaquetado | `Tools/entorno_windows.py`, `Tools/prueba_paquete_windows.py`, `Models/estado_actualizaciones.py` y `actualizador_respaldos.py` |
| Pruebas del panel integrado y la configuración | `tests/test_admin_estacionamientos.py`, `tests/test_admin_sin_mariadb.py`, `tests/test_estado_interfaz.py` y `tests/test_paquete_windows.py` |
| Entrega e instrucciones | `RESULTADOS_INSTALADORES.md` |

## Instrucciones para Jorge

Descarga el artefacto indicado para cada equipo, extrae el ZIP y conserva el archivo de sumas SHA-256 que lo acompaña. Para descargar artefactos de Actions, inicia sesión en GitHub. Los paquetes son para pruebas de aceptación. Usa instalaciones y bases de prueba hasta completar las comprobaciones abajo.

Para una migración, cierra el panel anterior, conserva un resguardo de su configuración y sus bases y elige **Sí** en el primer inicio. Selecciona la carpeta que contiene `Config/config_files` con los cuatro JSON privados vigentes. El asistente conserva una copia de los originales y adapta el JSON de rutas para que las imágenes y configuraciones se lean desde el paquete y la carpeta de datos. Los usuarios, contraseñas, permisos y catálogos se recuperan de los archivos privados que proporcione Aurelio. La copia de los JSON no restaura por sí sola las bases de MariaDB. Mantén los archivos privados fuera de los artefactos, GitHub y los informes.

### Lenovo de Jorge con Ubuntu

1. Confirma `amd64` con `dpkg --print-architecture` y Ubuntu 24.04 con `cat /etc/os-release`. La compilación de Ubuntu fija 24.04 como entorno de compatibilidad comprobable.
2. Desde la carpeta en la que extrajiste el artefacto, comprueba la suma con `sha256sum -c SHA256SUMS-amd64.txt` e instala con `sudo apt install ./panel-estacionamientos_*_amd64.deb`.
3. Abre **Panel de Estacionamientos** desde el menú de aplicaciones. Tus datos se guardan en `~/.local/share/panel-estacionamientos/datos` o bajo `$XDG_DATA_HOME/panel-estacionamientos/datos` si fue configurado. El registro SQLite y los respaldos de Linux siguen en `~/.local/share/panel-estacionamientos`.
4. Si ya tienes MariaDB, conserva su configuración y usa las bases de prueba correspondientes. Si necesitas PDF, confirma que LibreOffice Calc está disponible. Para habilitar recuperación de respaldos, usa el procedimiento privado de Linux de abajo.

### Raspberry Pi de Jorge con microSD adicional

1. Conserva la microSD funcional aparte y arranca con la microSD adicional con Raspberry Pi OS Trixie de 64 bits y escritorio. Confirma `arm64` con `dpkg --print-architecture` y `trixie` con `cat /etc/os-release`.
2. En la carpeta del artefacto ejecuta `sha256sum -c SHA256SUMS-arm64.txt` y `sudo apt install ./panel-estacionamientos_*_arm64.deb`.
3. Abre **Panel de Estacionamientos** desde el menú de aplicaciones. Importa la configuración privada autorizada o completa el primer inicio con una clave nueva si estás creando deliberadamente una instalación de prueba vacía. Después habilita la recuperación privada de Linux.

### Recuperación privada para los dos equipos Linux

1. Para una instalación nueva, el administrador prepara una instancia de prueba de MariaDB local con cliente, `python3-pymysql` y `sudo`. El auxiliar existente requiere MariaDB 10.6.1 o posterior, tablas InnoDB y `lower_case_table_names=0`. En un equipo que ya usa MariaDB, no cambies esa variable ni reutilices bases de otros programas.
2. Si ya existe `~/.config/panel-estacionamientos/recuperacion.json`, conserva el perfil privado y verifica que sus cuentas y autorizaciones correspondan a esa instancia. Si no existe, ejecuta `panel-estacionamientos --configurar-respaldos` como usuario del escritorio después del primer inicio. Usa los datos IMAP TLS autorizados y conserva el archivo con permisos `0600`.
3. El administrador aplica el mecanismo de activación existente desde una copia administrativa de este mismo commit. Ejecuta primero la comprobación y luego, solo para aprovisionar una instancia, ejecuta el segundo comando. Verifica el archivo sudoers resultante. Estos pasos son independientes de la instalación del DEB.

   ```bash
   sudo /usr/bin/python3 deployment/trixie/preparar_sistema.py \
     --usuario "$USER" \
     --perfil "$HOME/.config/panel-estacionamientos/recuperacion.json"
   sudo /usr/bin/python3 deployment/trixie/preparar_sistema.py \
     --usuario "$USER" \
     --perfil "$HOME/.config/panel-estacionamientos/recuperacion.json" --instalar
   sudo visudo -cf /etc/sudoers.d/panel-estacionamientos
   ```

4. En **Estado de actualización**, prueba primero la descarga de un respaldo autorizado y después la importación de una sola estación de prueba. Abre consultas y reportes sobre la base restaurada. Verifica que repetir la importación mantenga el resultado sin duplicar datos. Deja la importación masiva para después de comprobar ese flujo.

### Computadora Windows de Edgar

1. Usa la sesión habitual de Edgar en Windows 10/11 x64. En PowerShell calcula `Get-FileHash .\PanelEstacionamientos-Windows-x64.exe -Algorithm SHA256` y compara con `SHA256SUMS.txt`. Ejecuta el instalador desde esa sesión. La instalación es por usuario y crea accesos en Inicio y, si dejas seleccionada la opción, en el escritorio.
2. Inicia desde **Panel de Estacionamientos**, importa los JSON privados compatibles y conserva `%LOCALAPPDATA%\PanelEstacionamientos\datos`. Comprueba el acceso con un usuario autorizado y con un usuario de permisos limitados. Para la exportación a PDF mediante el flujo existente se necesita Microsoft Excel.
3. Comprueba las consultas contra las bases de prueba autorizadas, genera un reporte, edita un registro de prueba y reinstala el mismo EXE. Comprueba que permanezcan los archivos de datos y los accesos. La actualización de respaldos mediante el auxiliar MariaDB de Linux queda pendiente en Windows.

## Pruebas físicas pendientes

- Raspberry Pi con microSD adicional y Trixie de 64 bits. Verificar inicio, catálogo y usuarios migrados, descarga e importación con el perfil real y los permisos del auxiliar, consultas y reportes.
- Lenovo con Ubuntu. Verificar las mismas funciones de Linux, exportación a PDF con LibreOffice y conservación de datos tras reinstalación.
- Windows de Edgar. Verificar instalación desde la sesión habitual, inicio, usuarios y permisos, consultas contra MariaDB de prueba, reportes con Excel y conservación de datos.

## Limitaciones

La recuperación de respaldos de la base oficial usa un socket Unix de MariaDB y un auxiliar privilegiado restringido por sudoers. El EXE empaqueta la misma interfaz y el mismo programa, pero este flujo de descarga e importación no está habilitado en Windows. La paridad requerida para Windows queda pendiente. En Linux se conserva el mecanismo existente y debe prepararse aparte por un administrador con los datos autorizados.

Las pruebas automatizadas usan datos ficticios. No validan credenciales, bases, correo ni equipos reales de Jorge o Edgar. La compilación ARM64 usa Debian Trixie en CPU ARM64. La prueba en Raspberry Pi OS sobre la microSD sigue pendiente.

El directorio Git del espacio local es de solo lectura. Los commits y la publicación se hicieron desde una copia temporal de la misma rama oficial. El espacio local contiene las ediciones y conserva la referencia original en sus metadatos Git.
