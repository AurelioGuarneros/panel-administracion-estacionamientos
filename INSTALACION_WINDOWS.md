# Instaladores Windows de prueba

Estado: desarrollo, sin publicación en Releases. Base: `v2026.10.30-recuperacion-catalogo.1` (commit `bf5c7ac`). Windows 10/11 x64; ARM64 y Windows de 32 bits no validados.

## Descargar e instalar

1. Abre https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/workflows/instaladores-windows.yml y selecciona una ejecución correcta de la rama `desarrollo/instalador-windows-completo`.
2. En **Artifacts**, descarga `instaladores-windows-prueba-x64` (GitHub puede pedir iniciar sesión). Extrae el ZIP.
3. Ejecuta **`PanelEstacionamientos-Usuarios-Prueba-Windows-x64.exe`**. Incluye Python y las bibliotecas; no necesita instalar Python, Git ni abrir una terminal. El equipo puede estar sin conexión durante la instalación y el primer inicio.
4. Elige los accesos directos y abre el panel. Para una instalación nueva, responde **No** a importar configuración y crea y confirma la contraseña local del usuario **Aurelio**. Cancelar no crea la configuración de usuarios.
5. Entra con **Aurelio** y tu contraseña. Comprueba que aparece el catálogo, con Ciudad Mendoza activo. Abrir el catálogo no inicia una conexión a MariaDB ni al correo.

El instalador de prueba no está firmado digitalmente con un certificado del proyecto. Windows puede mostrar su aviso habitual para ejecutables sin firma. Comprueba la procedencia y el archivo `SHA256SUMS.txt` antes de ejecutarlo.

## Datos, actualización y recuperación

- Programa: `%LOCALAPPDATA%\Programs\PanelEstacionamientos`.
- Datos persistentes: `%LOCALAPPDATA%\PanelEstacionamientos\datos`.
- Configuraciones: `datos\Config\config_files`. No se distribuyen archivos de configuración locales ni credenciales reales: solo ejemplos públicos y el catálogo público.
- Errores: `datos\logs\errores.log`, con rotación de 1 MiB. Guarda tipo de error y ubicación del código, sin mensajes de excepción ni variables que puedan contener credenciales. Errores de Tk y de hilos también se registran.
- Instalación: Inno Setup crea su registro en `%TEMP%`; para indicar un destino concreto, el administrador de pruebas puede usar `/LOG="ruta"`.

Cierra el panel y ejecuta el nuevo instalador para actualizar. El AppId y la carpeta de datos se mantienen. El instalador solo administra los archivos del programa; no borra datos al desinstalar. Haz una copia de la carpeta persistente antes de probar una actualización. No copies configuraciones privadas al repositorio.

Si ya tienes una instalación desde código, selecciona **Sí** en el primer inicio y elige la carpeta que contiene `Config`. Se copian las cuatro configuraciones y se conserva una copia literal en `datos\configuracion-importada-original`. El mapa de rutas de la copia se adapta al paquete. No se modifica ni se borra ningún archivo del origen. No se importan automáticamente bases, reportes ni respaldos: permanecen intactos en su ubicación anterior; guarda una copia de ellos y conserva esa instalación. Si ya existe configuración en el destino, no se importa encima ni se reemplaza con el catálogo inicial. Para catálogos antiguos incompletos, la recuperación del catálogo sigue siendo una operación explícita con las herramientas existentes, nunca una sustitución automática durante una actualización.

Las credenciales existentes conservan su formato compatible con el programa actual. El archivo local de usuarios requiere protección mediante los permisos de la cuenta Windows; no compartas la carpeta de datos.

## Herramientas de desarrollo separadas

**`PanelEstacionamientos-Desarrollo-Prueba-Windows-x64.exe`** incluye los instaladores oficiales fijados de Python 3.13.9 y Git 2.51.0. Instala para el usuario actual y genera un acceso directo **Preparar entorno de desarrollo**. Ese acceso clona la rama de desarrollo en `%USERPROFILE%\source\panel-administracion-estacionamientos` y prepara `.venv`; requiere internet para clonar e instalar bibliotecas. Si la carpeta ya existe, conserva el código y no hace `pull`, `reset` ni cambia ramas. Los errores de herramientas se guardan en `%LOCALAPPDATA%\Panel-Python-Instalacion.log` y `Panel-Git-Instalacion.log`.

Desinstalar este auxiliar no elimina Python, Git ni el repositorio, porque pueden ser usados por otros proyectos. Cada herramienta tiene su propia entrada de desinstalación. Un fallo parcial puede dejar una herramienta ya instalada: consulta los registros y sus entradas en Aplicaciones.

`instalar_windows.bat` queda destinado a desarrollo; requiere Python 3.13. El instalador de usuarios finales no lo ejecuta.

## Compilar desde Linux mediante GitHub Actions

El flujo `.github/workflows/instaladores-windows.yml` se ejecuta automáticamente al subir commits a la rama de desarrollo. No crea Releases, tags ni modifica main. También puede solicitarse con **Run workflow**, si el flujo ya está registrado en la rama predeterminada. Para esta etapa basta subir a la rama de desarrollo.

Desde Linux con GitHub CLI autenticado:

```bash
git push origin desarrollo/instalador-windows-completo
gh run list --workflow instaladores-windows.yml --branch desarrollo/instalador-windows-completo
gh run download NUMERO_DE_EJECUCION --name instaladores-windows-prueba-x64 --dir instaladores-prueba
```

La compilación ocurre en `windows-2022`, con CPython 3.13.9 x64, pip 25.2, Inno Setup 6.4.3 y versiones fijadas en `deployment/windows/requirements-build.txt`. `panel.spec` incluye únicamente los cinco recursos gráficos conocidos, ejemplos de configuración, catálogo y bibliotecas; nunca empaqueta carpetas locales completas. Los instaladores oficiales de herramientas se descargan por URL versionada y se verifican mediante Authenticode y editor esperado.

En esta rama, el artefacto de Actions contiene el instalador de usuarios, sus sumas SHA-256, las versiones instaladas, el commit y la imagen del ejecutor. La compilación local también genera el auxiliar de desarrollo y registra sus insumos cuando verifica correctamente las firmas de Python y Git. Permanece 30 días. Las dependencias y los insumos están fijados; no se promete identidad binaria byte a byte (metadatos PE e imagen de Actions pueden variar). Para repetir una compilación conserva el commit y sus manifiestos. La compilación requiere internet; el instalador de usuarios resultante es autónomo.

Para compilar directamente en Windows: instala Python e Inno Setup de las versiones indicadas, abre PowerShell en una copia limpia del repositorio y ejecuta `deployment\windows\compilar.ps1`. Las pruebas del instalador se ejecutan con `deployment\windows\verificar_instalador.ps1` y deben hacerse en una cuenta de pruebas, porque instalan/desinstalan el paquete.

## Alcance y validación

Se conservan las vistas, controladores, reportes y funciones existentes. El cambio de rutas solo se activa en el ejecutable empaquetado. La exportación a PDF mediante Excel conserva su dependencia externa de Microsoft Excel; no se incluye Office. Las operaciones que usan bases de datos necesitan un servidor configurado posteriormente. Raspberry Pi conserva su auxiliar de activación. Windows utiliza el mismo validador de respaldos y pide autorización administrativa para activar la base de consulta.

Linux permite validar lógica, catálogo, importación y conservación de configuraciones. Actions verifica el ejecutable Windows, construcción real del login, imágenes, temas, calendario, apertura de catálogo sin red, edición, instalación silenciosa, accesos directos, reinstalación y desinstalación con conservación de datos. La prueba del ejecutable restringe PATH para excluir Python/Git; el runner tiene herramientas preinstaladas y no equivale a una máquina limpia.

La suite Windows excluye explícitamente `test_auxiliar_empaquetado` y `test_recuperar_catalogo`, que importan infraestructura privilegiada de Linux; ambos se ejecutan en Linux. Las aserciones de modos POSIX se omiten en Windows, donde se usan DACL.

La aceptación final necesita Windows 10 y 11 limpios: doble clic, asistente gráfico, contraseña y cancelación, login incorrecto/correcto, edición y retiro de estacionamientos, cierre y reapertura, actualización con configuraciones modificadas, desinstalación/reinstalación, funcionamiento sin internet, instalación del auxiliar de desarrollo y comprobación de errores. Ver resultados de esta entrega en `PRUEBAS_INSTALADORES_WINDOWS.md`.

## MariaDB 10.11 en Windows

- **Instancia nueva.** Marca la tarea opcional de MariaDB al instalar el panel y acepta la elevación de Windows. El paquete incluye el ZIP oficial fijado de MariaDB 10.11.20 y su manifiesto SHA-256. Introduce y confirma una clave de administración de al menos 16 caracteres en el instalador local. El servicio automático `PanelMariaDB1011` usa una carpeta propia en Program Files y escucha en `127.0.0.1:3317`. La instalación silenciosa del panel deja este paso desactivado.
- **Instancia existente.** Deja la tarea desmarcada. Abre **Configurar MariaDB local** desde el menú Inicio. El asistente detecta puertos abiertos en 3317 y 3306 y acepta otro puerto TCP local. Primero comprueba que la instancia sea MariaDB 10.11. Solo después de tu confirmación crea dos cuentas nuevas en esa instancia. Usa una cuenta con autorización para crear usuarios y conceder los permisos necesarios. El panel no cambia el servicio, los ajustes, las tablas o las cuentas preexistentes.
- **Cuentas y datos.** Consulta puede leer las bases activas enumeradas al configurar el panel. Importación tiene permisos sobre sus esquemas temporales y carece de permisos de escritura en las bases activas. Las dos claves se guardan con DPAPI bajo la cuenta de Windows que ejecuta el panel. El archivo `datos\Config\mariadb.dpapi` no es portable a otra cuenta o equipo. Conserva ese perfil junto a tus datos y guarda por separado la clave administrativa con tu gestor habitual. Desinstalar y reinstalar el panel conserva el servicio MariaDB, sus datos y el perfil. La importación y activación desde correo se describen abajo.
- **2059 / auth_gssapi_client.** Una cuenta configurada para GSSAPI requiere un cliente con el complemento correspondiente. El panel informa de este caso con un mensaje que omite datos de conexión. Las cuentas nuevas usan `mysql_native_password` explícitamente y el cliente Python se conecta por TCP local, sin buscar el complemento de XAMPP. Si la única cuenta administrativa existente exige GSSAPI, el responsable de esa instancia debe usar su cliente compatible para habilitar el acceso administrativo necesario. El instalador del panel no cambia la autenticación de la instancia existente. Queda pendiente confirmar la causa exacta y verificar la solución en la computadora de Jorge.

## Comprobación para Jorge

1. Cierra el panel anterior y conserva una copia de sus datos y configuraciones. Extrae el artefacto de Actions y ejecuta **PanelEstacionamientos-Usuarios-Prueba-Windows-x64.exe**. Si MariaDB ya funciona en 3306, deja desmarcada la tarea de instalación nueva. Si instalas una instancia propia del panel, marca la tarea y configura la contraseña administrativa cuando aparezca la consola. El servicio nuevo usa el puerto 3317.
2. Abre **Configurar MariaDB local** en Inicio y selecciona el puerto. Autoriza la creación de las cuentas de consulta e importación. Si ya configuraste esas cuentas en la etapa 2 con el mismo usuario de Windows, se reutiliza su perfil.
3. Entra como administrador del panel. En **Estado de actualización**, pulsa **Configurar correo**, indica servidor, puerto TLS, usuario, contraseña y carpeta y pulsa **Probar y guardar**. Si el proveedor exige OAuth, este formulario no lo implementa. Admite credenciales aceptadas por IMAP LOGIN sobre TLS.
4. Pulsa **Consultar y descargar ZIP**. Comprueba el registro y selecciona un estacionamiento. Pulsa **Importar seleccionado**, confirma la activación e introduce una cuenta MariaDB autorizada para el intercambio. Esa credencial se usa solo durante la operación. El ZIP se valida y se restaura en un esquema temporal. Una sustitución válida conserva las tablas anteriores en un esquema `panel_anterior_…`. Usa bases de consulta dedicadas al Panel.
5. Abre el estacionamiento y compara el **Último corte disponible** con el inicio del último corte de la base. Consulta un periodo conocido y genera un reporte XLSX. La copia PDF usa Excel de escritorio cuando está operativo.
6. En una actualización vuelve a ejecutar el instalador con el panel cerrado. Se conservan los usuarios, configuración cifrada, ZIP e historial local, además del servicio y sus bases. El perfil cifrado está vinculado al mismo usuario de Windows. La migración desde un equipo anterior sigue siendo aparte de la reinstalación sobre el mismo equipo.

La aceptación en CI usa un servidor MariaDB real, correo IMAP simulado, un ZIP inválido y dos versiones de un respaldo ficticio válido. Verifica descarga, importación, resguardo de la versión anterior, reconexión a través de los puertos 3317 y 3306, reporte XLSX y conservación durante la reinstalación. El acceso al buzón real y la exportación PDF con Excel se comprueban en el equipo de Jorge.

## Diagnóstico de Punta Santa Rosa PV en Windows

El nombre de la estación es **PUNTA SANTA ROSA PV**. El identificador histórico del catálogo y del respaldo es `db_PUNTO_SANTA_ROSA_PV`. MariaDB puede guardar ese identificador en minúsculas según `lower_case_table_names`. El panel conserva el identificador del catálogo y usa la forma que espera el servidor al preparar el temporal y activar el respaldo. Un error 1049 al abrir el reporte indica que todavía falta la base activa. Un error 1044, 1142 o 1227 indica un privilegio denegado. Si falla la importación, no borres el temporal ni sustituyas los permisos: su estado permite distinguir un fallo de restauración de uno de activación.

Ejecuta en PowerShell con el mismo usuario de Windows que abre el panel. La salida muestra solo identificadores, puertos y metadatos de archivos.

```powershell
$datos = Join-Path $env:LOCALAPPDATA 'PanelEstacionamientos\datos'
$catalogo = Get-Content (Join-Path $datos 'Config\config_files\database_connection_configuration.json') -Raw | ConvertFrom-Json
$catalogo.settings | Where-Object { $_.name_config -eq 'PUNTA SANTA ROSA PV' } | Select-Object name_config,id,database,activo
3306,3317 | ForEach-Object { Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $_ -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort }
$zip = Join-Path $datos 'estado\respaldos\db_PUNTO_SANTA_ROSA_PV'
Get-ChildItem $zip -Filter '*.zip' -File -ErrorAction SilentlyContinue | Select-Object Name,Length,LastWriteTime
```

Para comprobar esquemas y permisos, usa el cliente oficial de MariaDB con el puerto seleccionado. `--password` abre un prompt local y permite mantener la contraseña fuera del comando. Ejecuta estas consultas con una cuenta autorizada a ver los metadatos.

```powershell
$cliente = Join-Path $env:ProgramFiles 'PanelMariaDB1011\mariadb-10.11.20-winx64\bin\mariadb.exe'
if (!(Test-Path $cliente)) { $cliente = (Get-Command mariadb.exe -ErrorAction Stop).Source }
$puerto = 3317  # Usa 3306 si el panel usa la instancia existente.
& $cliente --host=127.0.0.1 --port=$puerto --user=root --password --execute "SELECT VERSION(), @@lower_case_table_names; SELECT TABLE_SCHEMA,COUNT(*) AS tablas FROM information_schema.TABLES WHERE LOWER(TABLE_SCHEMA) IN ('db_punto_santa_rosa_pv','panel_stage_db_punto_santa_rosa_pv') GROUP BY TABLE_SCHEMA; SELECT GRANTEE,TABLE_SCHEMA,PRIVILEGE_TYPE FROM information_schema.SCHEMA_PRIVILEGES WHERE REPLACE(LOWER(TABLE_SCHEMA),CHAR(92),'') IN ('db_punto_santa_rosa_pv','panel_stage_db_punto_santa_rosa_pv') AND (GRANTEE LIKE '%panel_imp_%' OR GRANTEE LIKE '%panel_lect_%');"
```

Comparte también el estado de la fila de Punta en **Estado de actualización** después de descargar y después de intentar importar. Conserva los ZIP y los perfiles privados en el equipo.
