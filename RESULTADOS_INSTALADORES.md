# Resultados de los instaladores del Panel de Estacionamientos

Rama oficial `version-funcional-jorge-raspberry`. Base funcional de Jorge `60c41e8d765d2f2c8c85adb894872b5aa21bfde0`.

## Windows x64 2026.12.16.7 · Recuperación de actualizaciones

[Descargar el instalador EXE](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/releases/download/windows-2026.12.16.7/PanelEstacionamientos-Windows-x64.exe) · [SHA256SUMS.txt](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/releases/download/windows-2026.12.16.7/SHA256SUMS.txt) · Compilación `b7061abba70462fcc5a99d30b140431a5943f8b4` de la rama oficial · 76 025 800 bytes

```text
8B6EFB59FB75F634D1CBB6C2283DC4DB4402A7FB1F822E645344AF9E53123E38  PanelEstacionamientos-Windows-x64.exe
```

### Actualización para Jorge

1. Cierra todas las ventanas del Panel. Desde la misma cuenta de Windows que usas a diario, ejecuta el EXE sobre la instalación actual. Conserva la carpeta de datos y el perfil de correo.
2. Abre el Panel como administrador del Panel. En **Estado de actualización**, selecciona **Pino Suárez 27** y pulsa **Importar seleccionado**. El Panel aislará automáticamente la preparación abandonada y comprobará el ZIP antes de activarlo. Si detecta otra importación activa, espera a que termine.
3. Comprueba la fecha de la última importación y consulta el corte 6015 del 15 de diciembre de 2026 si está incluido en el respaldo. Repite con las demás estaciones afectadas. Para el uso diario está disponible **Descargar e importar todos**. Punta Santa Rosa sigue sin respaldos disponibles.
4. Si una validación falla, conserva los datos y consulta **Carpeta de datos y registros** → `logs/recuperacion.log`. Evita borrar temporales, desinstalar MariaDB o volver a configurar el correo.

### Diagnóstico y alcance

En MariaDB 11.4.14 nativa de Windows, el cambio de esquema con `RENAME TABLE` pasó la verificación inmediata. Tras reiniciar el motor, las tres relaciones de la base de consulta apuntaban otra vez al esquema temporal. Se comprobó en [GitHub Actions](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49867885991) mediante `KEY_COLUMN_USAGE` y `SHOW CREATE TABLE`. La validación de la base anterior rechazaba esas referencias. La carga fallida dejaba tablas y el siguiente ZIP encontraba la temporal fija ocupada. Reiniciar libera los bloqueos y conserva las tablas. El registro histórico no permite atribuir todos los errores individuales a esta causa.

El Panel comprueba los bloqueos de actualización y de MariaDB. Cada intento usa un esquema independiente. Las temporales abandonadas quedan aisladas y las activas se respetan. Para comparar instalaciones anteriores con recibo se reconoce el nombre histórico exacto de la temporal de la estación y se comprueban los padres dentro de la base vigente. Las nuevas versiones exigen referencias internas. Se validan el ZIP, SQL, la huella SHA-256, las relaciones, los recuentos y los máximos de Entradas. Tras resguardar la versión anterior y verificar la nueva con la cuenta lectora, el Panel cambia la referencia local mediante reemplazo atómico de un archivo protegido por DPAPI. La base anterior permanece disponible y las consultas abiertas conservan su versión. Los esquemas y resguardos históricos consumen espacio local. Las descargas admiten hasta tres intentos ante cortes transitorios.

Boletos/Ingresos ya protegía el acceso a `title()` del panel integrado y admitía tiempos en texto. Para PDF se inicia una instancia independiente de Excel por COM y se liberan sus recursos incluso al fallar. Se intenta LibreOffice si está instalado en su ruta habitual. Si ambos fallan se informa dónde quedó el XLSX. La consulta sigue disponible.

### Verificación automatizada

[Instalación y reportes](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49871682062) y [MariaDB nativa](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49871682004) aprobados en Windows Server 2022 con datos ficticios. Se ejecutó la suite de Windows con 148 casos, 7 omitidos. En Linux pasaron las 177 pruebas locales. Dos PDF locales conservaron el logo de 162 × 55 puntos.

- Instalación limpia, actualización sobre el EXE 2026.12.15.5 verificado por SHA-256 y reinstalación. Se compararon las huellas de los archivos de configuración, usuarios, catálogo, perfil de correo cifrado y datos ficticios.
- Se reprodujo la estructura heredada con el cambio de esquema anterior. Se comprobó que una sesión con bloqueo activo mantuviera su temporal y que el Panel pudiera actualizar tras el cierre. La primera estación pasó de 1 a 2, 3 y 4 registros con fechas crecientes. Después se alternaron dos estaciones hasta 6 y 2 registros respectivamente. Se comprobó cada consulta y la deduplicación.
- Se rechazaron un respaldo con fechas anteriores, SQL incompleto y una clave duplicada de MariaDB (1062). La versión vigente se conservó. Se interrumpió la carga tras crear la primera tabla. Tras reabrir se verificaron las relaciones internas y se importó la séptima fecha. El EXE instalado consultó 7 registros.
- Se simuló la indisponibilidad de Excel por COM y se comprobó que el XLSX quedara intacto sin Office. LibreOffice instalado solo para la prueba generó un PDF real.

**Pendiente en equipos físicos** — Confirmar en las computadoras de Jorge la recepción real, el corte de Pino Suárez y la siguiente actualización diaria. Comprobar Excel instalado mediante COM y la impresión. La consulta del corte 6015 en Ubuntu fue informada por Aurelio. Los instaladores de Linux no se modificaron.

## Linux 2026.12.15.6 · Ubuntu y Raspberry Pi

[Publicación y sumas SHA-256](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/releases/tag/linux-2026.12.15.6) · [Compilación y pruebas en GitHub Actions](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49628493354) · Commit `b1f9135eb3aed0770c06e704f48296e556475cfc` de la rama oficial.

| Sistema | Descarga | Bytes | SHA-256 |
|---|---|---:|---|
| Ubuntu 24.04 AMD64 | [DEB](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/releases/download/linux-2026.12.15.6/panel-estacionamientos_2026.12.15.6%2Bubuntu24.04_amd64.deb) | 33533954 | `223db0c592cf45fc8ef06f5926a27cea580c8be863d46f1843d3b7f705f4af50` |
| Raspberry Pi OS Trixie ARM64 | [DEB](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/releases/download/linux-2026.12.15.6/panel-estacionamientos_2026.12.15.6%2Btrixie_arm64.deb) | 30712452 | `19c4e7e98ee0d656591cf198c2b56256f2a623b37067317c66fdcd3710118215` |

### Instalación y actualización

Descarga el DEB de tu arquitectura y [SHA256SUMS.txt](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/releases/download/linux-2026.12.15.6/SHA256SUMS.txt) en la misma carpeta. Cierra el Panel. Desde esa carpeta ejecuta `sha256sum --ignore-missing -c SHA256SUMS.txt` y comprueba que el archivo elegido aparece como correcto. Instala con `sudo apt install ./NOMBRE_DEL_PAQUETE.deb`, sustituyendo el nombre por el descargado. Para actualizar, instala directamente encima de la versión anterior. El DEB incluye el auxiliar Linux y solicita a APT MariaDB Server y LibreOffice Calc para recuperación y PDF.

En un equipo nuevo, abre el Panel y completa el primer inicio o importa la configuración autorizada. Cierra el Panel, comprueba que el servicio MariaDB esté activo y abre **Panel de Estacionamientos — Configurar correo** desde el menú o ejecuta `panel-configurar-correo` como usuario normal. El asistente usa el configurador IMAP TLS existente. Solicita confirmación antes de preparar las cuentas locales y el auxiliar mediante sudo. Si el perfil ya existe, lo conserva. En una actualización funcional no hace falta repetir el asistente.

### Verificación automatizada

- Ubuntu 24.04 AMD64 y Debian 13 Trixie ARM64 en ejecutores nativos. En cada uno pasaron 176 pruebas. Xvfb abrió, cerró y volvió a abrir General, Boletos/Ingresos, Diario, Pensiones, Ingresos de Pensiones y Cambios del Sistema con datos ficticios en el código común. El ejecutable instalado pasó su prueba gráfica de inicio y catálogo.
- Se reutilizó la corrección `a00f2f0` en las seis vistas y las 20 inserciones Excel. La muestra XLSX midió 216 × 73 píxeles. En Ubuntu, Calc recalculaba el ancho según las columnas. La conversión usa las dimensiones de Excel en una copia temporal. El PDF de muestra y la primera página del reporte Diario midieron 162 × 55 puntos en ambos sistemas. Se corrigió también la llamada de Pensiones al conversor.
- Instalación nueva, reinstalación y actualización desde los DEB publicados 2026.12.10.1. Se verificaron las huellas del perfil privado, catálogo y archivo de usuario ficticio, la conexión del lector y dos filas restauradas. MariaDB se ejecutó en una instancia desechable por socket. El configurador creó el perfil con permisos 0600. La preparación repetida conservó el perfil. La prueba con IMAP simulado validó ZIP, importación, activación, deduplicación y consultas reales a MariaDB.
- Se inspeccionaron los paquetes sin fuentes Python originales ni directorio Git. El instalador Windows publicado se conserva.

### Verificación física pendiente

La prueba en Ubuntu 24.04.5 con MariaDB 10.11.14, Pino Suárez 27 y el corte 6012 corresponde a 2026.12.10.1. En la nueva versión falta confirmar en la laptop y en Raspberry Pi OS Trixie el arranque tras reiniciar, los accesos del escritorio, la conservación de datos reales, el correo corporativo, las seis consultas y la impresión. La ejecución ARM64 usa Debian 13 y no cubre el hardware ni el escritorio de la Raspberry Pi.

## Mejoras 2026.12.15.5 · Importar ZIP de respaldo desde archivo y ver perfil de correo

Versión **2026.12.15.5** (quinta entrega del Panel; primera construida el 15 de diciembre), compilada en el commit `3a9b70ff9f8ea3b5a5c2e61187d507e4bc255d96` de la rama oficial, sobre la 2026.12.14.4 (`27be6bc`). [Ejecución de GitHub Actions](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49484019368): el job de Windows aprobó compilación, pruebas automatizadas y verificación del instalador; el job de Linux quedó omitido a propósito (`[windows-nativo]`), por lo que **los instaladores DEB de Ubuntu y Raspberry Pi OS no se modificaron ni se reemplazaron**. Incluye todas las correcciones de la .2, la .3 y la .4.

### Descargar Windows 10/11 x64

Artefacto `panel-windows-x64`, **75 426 814 bytes** (ZIP que contiene el instalador `PanelEstacionamientos-Windows-x64.exe`, `SHA256SUMS.txt` y `compilacion.json`). El artefacto vence el **14 de enero de 2027**. [Descargar el instalador y sus manifiestos](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49484019368/artifacts/16852662117)

Digest SHA-256 del artefacto ZIP, según la API de GitHub:

```text
b1ca8f68994271d5a9f432ed9cca37fee41ba552f07d805e42f4fa9c824b2d0d  panel-windows-x64.zip
```

El tamaño exacto del EXE y su SHA-256 vienen en el `SHA256SUMS.txt` dentro del artefacto. Se instala sobre la versión actual conservando configuraciones, usuarios, catálogo y datos.

### Qué cambia

1. **Botón «Importar ZIP desde archivo»** en la ventana de Estado de actualización: importa el respaldo de la estación seleccionada desde un archivo ZIP local, recibido por cualquier medio (correo personal, WhatsApp, USB), para los casos en que el flujo de correo no puede traerlo. Aplica exactamente las mismas validaciones que el respaldo descargado del correo: tamaño máximo, estructura y **SQL completo validado antes de tocar MariaDB**; el archivo queda copiado en el directorio autorizado con el nombre canónico `respaldo_uid_manual_<sha>.zip`; si ese mismo respaldo ya está activado, no lo duplica; la base anterior se conserva si algo falla; y la importación queda registrada en el Estado como cualquier otra (uid «manual»).
2. **Botón «Ver perfil de correo»** en la misma ventana: muestra servidor, puerto, usuario y carpeta IMAP del perfil de recuperación configurado en esa máquina, **sin mostrar la contraseña**. Sirve para comprobar a qué buzón central está conectada cada instalación.
3. **Registros unificados en Windows:** `recuperacion.log` ahora se escribe en `datos/logs`, junto a `errores.log` (antes quedaba en `datos/estado/logs`).

No se modificó ninguna función que ya trabajaba: la importación desde archivo reutiliza el mismo mecanismo temporal y de activación del flujo de correo.

### Pruebas realizadas

- **Linux (local): suite completa aprobada**, incluidas 3 pruebas nuevas de la importación desde archivo: importación válida que copia, activa y registra; no duplicación cuando el mismo ZIP ya está activado; y rechazo de un ZIP con SQL peligroso y de un archivo que no es ZIP, sin tocar MariaDB ni crear el directorio de respaldos.
- **Windows (GitHub Actions):** compilación, pruebas y verificación del instalador aprobadas en la ejecución citada.

### Limitaciones pendientes

- Prueba física de Jorge con esta versión: instalarla sobre la actual y (a) generar el reporte de Boletos/Ingresos y el Diario — la validación física que quedó pendiente de la .4 se traslada a esta versión, que la incluye —; (b) cuando la estación entregue el ZIP vigente de Punta Santa Rosa PV, importarlo con el nuevo botón y confirmar que su base abre en «Cargar información».
- Punta Santa Rosa PV: el ZIP vigente tiene que salir de la estación (sin internet desde inicios de noviembre, según Aurelio, por confirmar con la estación); el mensaje para pedirlo ya está redactado. El detalle completo del caso está en las limitaciones de la sección de la .4.
- Los DEB de Ubuntu y Raspberry Pi OS siguen en la 2026.12.10.1: estas mejoras llegarán a Linux cuando se decida regenerarlos.

## Correcciones 2026.12.14.4 · Título de ventana en el reporte de Boletos (modo integrado)

Versión **2026.12.14.4**, compilada en el commit `27be6bcc8393346fa349175b2dc3d6a772ab97bf` de la rama oficial, sobre la 2026.12.14.3 (`3c36f91`). [Ejecución de GitHub Actions](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49470991252): el job de Windows aprobó compilación, pruebas automatizadas y verificación del instalador; el job de Linux quedó omitido a propósito (`[windows-nativo]`), por lo que **los instaladores DEB de Ubuntu y Raspberry Pi OS no se modificaron ni se reemplazaron**.

### Descargar Windows 10/11 x64

Artefacto `panel-windows-x64`, **75 427 063 bytes** (ZIP que contiene el instalador `PanelEstacionamientos-Windows-x64.exe`, `SHA256SUMS.txt` y `compilacion.json`). El artefacto vence el **14 de enero de 2027**. [Descargar el instalador y sus manifiestos](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49470991252/artifacts/16847666792)

Digest SHA-256 del artefacto ZIP, según la API de GitHub:

```text
f5525cf43ea2671a570d3cc6be8b96b5e13c2d14bf61275413d7d26fec9aadda  panel-windows-x64.zip
```

El tamaño exacto del EXE y su SHA-256 vienen en el `SHA256SUMS.txt` dentro del artefacto. Se instala sobre la versión actual conservando configuraciones, usuarios, catálogo y datos.

### Error corregido

El `errores.log` físico de Jorge mostró que, ya con la 2026.12.14.3, el reporte de Boletos/Ingresos seguía muriendo en `controller_panel_boletos_ingresos.py:193` (`realizar_reporte`), en intentos del 2026-12-14 a las 23:08–23:16 CST. Causa: `realizar_reporte` ejecuta `ventana.title(...)` sobre el objeto que le pasa la vista, y en la interfaz integrada ese objeto es el `ttk.Frame` del panel, que no tiene método `title`: el `AttributeError` ocurría justo después de elegir la carpeta y **antes** de generar cualquier archivo, tapando la corrección de tiempos de la .3 (que era el error siguiente en el mismo flujo). Es la misma familia del error de `wm_minsize`/`wm_maxsize` corregido en la .2. Corrección: el título solo se establece cuando el objeto es una ventana independiente (`isinstance(ventana, Toplevel)`), el mismo criterio aplicado en las vistas. La reproducción local de la .3 no lo detectó porque le pasaba una ventana real al generador; la prueba de regresión ahora le pasa el Frame del panel integrado, que es el objeto real en producción.

### Pruebas realizadas

- **Linux (local): 173 pruebas automatizadas aprobadas**, incluida la prueba de boletos actualizada para usar el Frame integrado: genera los Excel de boletos e ingresos sin excepciones ni diálogos de error.
- **Windows (GitHub Actions):** compilación, pruebas y verificación del instalador aprobadas en la ejecución citada.

### Limitaciones pendientes

- Prueba física de la 2026.12.14.4 en el equipo de Jorge: generar el reporte de un corte real en Boletos/Ingresos y confirmar Excel y PDF (y de paso el Diario de la .3, cuya corrección no tiene confirmación física aún).
- Punta Santa Rosa PV: **causa encontrada** en el `recuperacion.log` de Jorge (recibido el 2026-12-14): los 10 intentos de la noche terminan en la fase de descarga con «RuntimeError: No se encontraron correos». El programa busca en el buzón correos del remitente registrado para la estación, `hidalgo401.pv@pasesa.com.mx`, y no hay ninguno: nunca llega un ZIP a validación, así que el nombre de la base (`db_PUNTO_SANTA_ROSA_PV`) no es la causa de esta falla. Quedan dos posibilidades: que ese remitente esté mal registrado (la estación envía desde otra dirección) o que la estación no esté enviando respaldos a ese buzón. Verificación posterior (2026-12-15): Aurelio comparó la pantalla «Administrar estacionamientos» del Windows de Jorge y de la Raspberry y **los catálogos vivos son idénticos** (Punta: `hidalgo401.pv@pasesa.com.mx` / `db_PUNTO_SANTA_ROSA_PV`; Ciudad Mendoza activo con `hidalgo401@pasesa.com.mx`), así que el registro de la estación queda descartado como diferencia. **Resolución (2026-12-15, foto del Estado de actualización de la Raspberry):** el flujo de recuperación de Punta **también falla en la Raspberry** — comprobación de hoy 00:36 con «Error de actualización» y «Último respaldo recibido: Sin fecha registrada» (ese buzón jamás ha recibido un respaldo de Punta por el flujo), mientras las demás estaciones, incluida Ciudad Mendoza (`hidalgo401@pasesa.com.mx`), descargaron y validaron hoy. La base de Punta que la Raspberry sí consulta proviene de **una importación única del 2026-11-12 14:06** (datos hasta el corte 144, boletos del 2026-11-02: está atrasada más de un mes); el Windows de Jorge nunca tuvo ni esa carga, y por eso ahí la base local no existe. Conclusión: la causa está en el origen — **al buzón central no llega ningún respaldo de Punta Santa Rosa PV** (la estación no lo envía a ese buzón, o lo envía desde otra dirección). No es un problema del código del Panel ni de una instalación en particular. Corrección pendiente de decidir: revisar la carpeta de Enviados de la cuenta `hidalgo401.pv@pasesa.com.mx` para saber si la estación envía y a quién, y/o pedir a la estación un ZIP fresco para importarlo en ambas instalaciones mientras se corrige el envío en la estación. Dato reportado por Aurelio (2026-12-15, por confirmar con la estación): la estación **no tendría internet desde inicios de noviembre**, lo que encaja con toda la evidencia — los datos de la base de la Pi llegan hasta el 2026-11-02 y entraron como archivo en la importación única del 2026-11-12 (no por el flujo de correo, que nunca registró recepción); desde entonces el equipo no podría enviar aunque su configuración sea correcta. Confirmación pendiente de la estación: si tienen internet y desde cuándo no, y obtención manual del ZIP de respaldo vigente mientras tanto. Revisión posterior (2026-12-15): Aurelio consultó el correo de la estación y **no hay correos de respaldo** (aparentemente se borraron), así que no existe copia recuperable por esa vía: los respaldos históricos de Punta solo viven en la importación única de la Raspberry. Plan acordado: el 2026-12-16 se intentará dar internet a la estación para que su sistema envíe la última base; con ese envío, la importación se hace por el flujo normal del Panel (y la .5 conserva el botón de importación desde archivo como respaldo).
- Los DEB de Ubuntu y Raspberry Pi OS siguen en la 2026.12.10.1.

## Correcciones 2026.12.14.3 · Reportes por corte de Boletos/Ingresos y Diario

Versión **2026.12.14.3**, compilada en el commit `3c36f91281cb3342623589666ce1d22f2abf98b1` de la rama oficial, sobre la 2026.12.14.2 (`a00f2f0`). [Ejecución de GitHub Actions](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49465244059): el job de Windows aprobó compilación, pruebas automatizadas y verificación del instalador; el job de Linux quedó omitido a propósito (`[windows-nativo]`), por lo que **los instaladores DEB de Ubuntu y Raspberry Pi OS no se modificaron ni se reemplazaron**.

### Descargar Windows 10/11 x64

Artefacto `panel-windows-x64`, **75 422 434 bytes** (ZIP que contiene el instalador `PanelEstacionamientos-Windows-x64.exe`, `SHA256SUMS.txt` y `compilacion.json`). El artefacto vence el **14 de enero de 2027**. [Descargar el instalador y sus manifiestos](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49465244059/artifacts/16845131082)

Digest SHA-256 del artefacto ZIP, según la API de GitHub:

```text
acc596d1cd712afbe34ae034c2b06b09a018a3ee0c1061b3d872d76fc90167b8  panel-windows-x64.zip
```

El tamaño exacto del EXE y su SHA-256 vienen en el `SHA256SUMS.txt` dentro del artefacto. Se instala sobre la versión actual conservando configuraciones, usuarios, catálogo y datos.

### Errores corregidos

En su prueba física de la 2026.12.14.2, Jorge confirmó resueltos el error al abrir los módulos y el tamaño del logotipo, y reportó que en **Boletos/Ingresos** y en **Diario** la consulta por corte funcionaba pero «Generar reporte» no producía ni el Excel ni el PDF, sin mensaje alguno. Ambas causas se reprodujeron localmente:

1. **Boletos/Ingresos — reporte de boletos.** La consulta actual entrega los tiempos «Intervalo» y «Tiempo_Promedio» ya formateados como texto `HH:MM:SS` (la capa de consultas los formatea en Python), pero el generador del reporte esperaba objetos `timedelta` y leía `valor.days`/`valor.seconds`: moría con `'str' object has no attribute 'days'` antes de cerrar el archivo. Corrección: el generador acepta ambos tipos (texto `HH:MM:SS`, con horas que pueden pasar de 24, y `timedelta`), conservando el formato de salida del reporte.
2. **Diario — encabezado con pocas tarifas.** La letra de la última columna se calcula desde el número de campos; con una sola tarifa quedaba en la columna E, antes de la F fija del bloque «Datos de quien realiza el reporte», y los rangos combinados se encimaban (`E8:F8` sobre `D8:E8`), así que xlsxwriter cancelaba el archivo (MergeRangeError). Con varias tarifas no ocurría. Corrección: ese bloque del encabezado llega al menos hasta la columna F; el resto del diseño no cambia.
3. **Errores de reporte invisibles.** En ambos generadores, la excepción genérica quedaba solo en un `print(e)`, que en el ejecutable instalado no se ve en ningún lado: el usuario elegía la carpeta y no pasaba nada. Ahora esa excepción también se muestra en el diálogo de error del propio módulo, como ya hacían los demás errores de esos generadores. No se eliminó ningún registro ni se ocultaron excepciones.

### Pruebas realizadas

- **Reproducción previa a la corrección** con datos en la forma exacta que entrega la capa de consultas: el reporte de boletos moría con `'str' object has no attribute 'days'` sin crear archivo, y el Diario de un día y una tarifa moría con el encimado de rangos, también sin archivo.
- **Linux (local): 173 pruebas automatizadas aprobadas** (170 anteriores + 3 nuevas en `tests/test_reportes_corte.py`): boletos con tiempos como texto genera los Excel de boletos e ingresos; Diario con una tarifa y un día genera su Excel; Diario con 6 tarifas y 30 días sigue generándolo (sin regresión). En la verificación manual, ambos casos producen también su PDF vía LibreOffice.
- **Windows (GitHub Actions):** compilación, pruebas y verificación del instalador aprobadas en la ejecución citada.

### Limitaciones pendientes

- Prueba física de la 2026.12.14.3 en el equipo de Jorge: generar el reporte de un corte real en Boletos/Ingresos y en Diario (con una sola tarifa) y comprobar Excel y PDF.
- Punta Santa Rosa PV: sigue pendiente; con la .2 el mensaje ya acota a «perfil local, MariaDB, permisos o registro de la estación», y la causa exacta queda en `datos/estado/logs/recuperacion.log` de ese equipo, que aún no se ha recibido.
- Los DEB de Ubuntu y Raspberry Pi OS siguen en la 2026.12.10.1: estas correcciones de código compartido aún no se publican en instaladores Linux.

## Correcciones 2026.12.14.2 · Pruebas físicas de Jorge en Windows 11

Versión **2026.12.14.2**, compilada en el commit `a00f2f09c1155ee7407a5fca6bbd2226f4cfd19c` de la rama oficial, sobre la base funcional de Windows 2026.12.14.1 (`f3e7ea3`). [Ejecución de GitHub Actions](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49420144262): el job de Windows aprobó compilación, pruebas automatizadas y verificación del instalador; el job de Linux quedó omitido a propósito (`[windows-nativo]`), por lo que **los instaladores DEB de Ubuntu y Raspberry Pi OS no se modificaron ni se reemplazaron** y siguen vigentes los de 2026.12.10.1.

### Descargar Windows 10/11 x64

Artefacto `panel-windows-x64`, **75 425 689 bytes** (ZIP que contiene el instalador `PanelEstacionamientos-Windows-x64.exe`, `SHA256SUMS.txt` y `compilacion.json`). El artefacto vence el **13 de enero de 2027**. [Descargar el instalador y sus manifiestos](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49420144262/artifacts/16825406244)

Digest SHA-256 del artefacto ZIP, tal como lo muestra GitHub en la página de la ejecución:

```text
9fbe28bd91d7f533d2f0a9399b1b672b2e063963410b71e5f842e6a9754fc45d  panel-windows-x64.zip
```

El tamaño exacto del EXE y su SHA-256 vienen en el `SHA256SUMS.txt` dentro del artefacto; su verificación al descargar queda pendiente en esta entrega porque la descarga de artefactos requiere sesión iniciada en GitHub y en esta sesión solo se pudo verificar la página pública de la ejecución (resultado «Success», 5m 54s) y los metadatos del artefacto por la API pública.

Se instala sobre la versión actual conservando configuraciones, usuarios, catálogo y datos, igual que la entrega anterior.

### Errores corregidos

1. **Error al abrir los módulos de consulta** (General, Boletos/Ingresos, Diario, Pensiones, Ingresos Pensiones y Cambios del Sistema). Causa identificada en el registro físico `errores.log` de Jorge: `AttributeError` en `view_panel_general.py:701` y equivalentes. En la interfaz integrada el panel es un `ttk.Frame` (lo devuelve `crear_panel_embebido`), y los métodos de ventana `wm_minsize`/`wm_maxsize` se ejecutaban sobre ese Frame al final de `view_campos_consulta`. Corrección: esas llamadas solo se ejecutan en ventana independiente, con la misma condición `if not self.embebido:` que esos archivos ya usaban en su inicio. No se eliminó el registro de errores, no se ocultaron excepciones y no se alteró el diseño de las interfaces. Ingresos (ventana independiente) no presentaba el fallo y no se modificó su apertura.
2. **Logotipo PASE desproporcionado en los reportes Excel/PDF.** Causa: el archivo del logotipo mide 2158×729 px y los controladores lo insertaban a escala 1 (una inserción a 0.3). Corrección: las 20 inserciones del logotipo en los 7 controladores de reportes usan escala uniforme 0.10, resultando **216×73 px** en el encabezado, con las proporciones originales y sin cubrir tablas, encabezados ni datos. No se modificaron el diseño, las tablas, los totales ni los datos de los reportes, ni el archivo del logotipo.
3. **Punta Santa Rosa PV — NO resuelto; se dejó diagnóstico.** La descarga de su respaldo real termina con «Error; se conservan las bases anteriores» / «Error de actualización; revisar configuración, correo o temporal», y la causa detallada se perdía porque el flujo registraba solo el mensaje genérico. Desde esta versión, la causa queda registrada sin credenciales en `datos/estado/logs/recuperacion.log` (tipo de excepción y motivo de validación; verificado con una prueba que reproduce el rechazo de un respaldo cuya base declarada no coincide: queda registrado «Base de origen incorrecta.»). No se cambiaron nombres de bases ni datos del catálogo. Para reproducir y resolver el caso real se necesita del respaldo de Punta Santa Rosa PV: la línea `USE ...`/`CREATE DATABASE ...` del SQL dentro del ZIP y el remitente exacto del correo que lo envía.

### Pruebas realizadas

- **Linux (Ubuntu, local): 170 pruebas automatizadas aprobadas** (161 anteriores + 9 nuevas), incluidas:
  - Pruebas gráficas nuevas (`tests/test_apertura_modulos.py`, bajo Xvfb): cada uno de los 6 módulos abre en modo embebido, regresa al menú y vuelve a abrirse sin excepciones. Con el código anterior, la misma prueba reproduce la traza exacta del error físico (`view_panel_general.py:701`, AttributeError).
  - Pruebas del logotipo (`tests/test_logo_y_causas.py`): las 20 inserciones a escala 0.10 y el tamaño resultante 216×73 px medido en un Excel real generado, con proporción 2158/729 conservada. Se generó además un reporte de muestra, se convirtió a PDF con LibreOffice y se comprobó visualmente que el logotipo queda en el encabezado sin cubrir la información.
  - Prueba del registro de causas de recuperación, sin contraseñas en el registro.
- **Windows (GitHub Actions, Windows Server 2022 x64):** compilación del EXE, pruebas automatizadas del paquete y verificación del instalador aprobadas en la ejecución citada. El instalador conserva los datos al desinstalar y reinstalar, como en la entrega anterior.
- Las correcciones son de código compartido (vistas y controladores) y la suite completa pasa en Linux; los paquetes DEB publicados no se regeneraron en esta entrega.

### Limitaciones pendientes

- Prueba física de la versión 2026.12.14.2 en el equipo Windows 11 de Jorge, realizada el 2026-12-14: confirmó que el error al abrir los 6 módulos ya no aparece y que el logotipo se ve correcto en Excel y PDF. En esa misma prueba detectó que los reportes por corte de Boletos/Ingresos y Diario no se generaban, lo que se corrigió en la 2026.12.14.3 (sección anterior).
- Punta Santa Rosa PV: pendiente de reproducir con la información del respaldo real indicada arriba; si vuelve a fallar con esta versión, `datos/estado/logs/recuperacion.log` de ese equipo contendrá la causa exacta.
- Persisten las limitaciones de la entrega anterior: instalador sin firma Authenticode, pruebas físicas en Raspberry Pi OS Trixie y en Lenovo con Ubuntu, y correo corporativo con credenciales reales en equipo físico.

## Estado de Windows nativo

GitHub volvió a aceptar la publicación en la rama oficial. El diagnóstico de Windows verificó MariaDB 11.4.14 con una instancia desechable, nombres de tablas conservados, cuentas restringidas, restauración por renombrado y persistencia al reiniciar el motor. [Diagnóstico nativo en Windows](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49367473558)

La nueva aplicación arranca MariaDB desde su propio directorio de programas. Los datos y perfiles quedan bajo la cuenta de Windows que usa el Panel. El motor escucha solamente en `127.0.0.1`, en un puerto asignado localmente. El instalador distribuye el motor y su biblioteca de ejecución de Microsoft en su carpeta privada y conserva los datos al desinstalar. El asistente cifra el perfil IMAP y las claves locales con DPAPI del usuario. La importación usa una cuenta limitada al esquema temporal. La activación comprueba la integridad, conserva un respaldo SQL de la base anterior, intercambia tablas mediante un único `RENAME TABLE` y verifica el resultado. [Distribución ZIP de MariaDB](https://mariadb.com/docs/server/server-management/install-and-upgrade-mariadb/installing-mariadb/binary-packages/installing-mariadb-windows-zip-packages)

### Descargar Windows 10/11 x64

**Versión 2026.12.14.1.** Instalador `PanelEstacionamientos-Windows-x64.exe`, **75 939 179 bytes**. Commit de compilación `f3e7ea3d89758518ed01cc131905f618989b680f`. El artefacto vence el **13 de enero de 2027**. [Descargar el instalador y sus manifiestos](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49371757021/artifacts/16801525261)

```text
6fa3c74848809c59c6b7391d0b60d7bcf92aaa8fe3d7064752e159bb559a3de1  PanelEstacionamientos-Windows-x64.exe
```

La prueba física de la entrega anterior 2026.12.10.1 había confirmado instalación, acceso, interfaz y catálogo, pero había fallado al conectar con MariaDB (2003 / WinError 10061), al usar el perfil de recuperación y al instalar WSL. La nueva entrega realiza la recuperación mediante MariaDB nativo.

### Pruebas de la versión nativa

- Windows Server 2022 x64 aprobó 125 pruebas unitarias, con siete saltos declarados. El EXE instalado pasó la prueba gráfica sin intervención con un PATH limitado a Windows. Se mantuvieron el login, el catálogo, la administración integrada y los accesos en Inicio.
- La prueba con el motor del EXE instalado migró un perfil ficticio y comprobó que el JSON original quedara idéntico y que la contraseña no apareciera en el archivo DPAPI. Procesó dos respaldos mediante IMAP ficticio, importó y activó ambos en MariaDB nativo, conservó un respaldo SQL anterior y evitó volver a importar los ZIP repetidos. Después de desinstalar y reinstalar, **el propio EXE volvió a iniciar MariaDB y consultó las dos filas restauradas**. [Compilación y prueba del EXE](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/49371757021)
- Pasaron 161 pruebas locales en Ubuntu con las dependencias fijadas. Los archivos de empaquetado de Ubuntu y Trixie quedaron idénticos a los de la entrega publicada. Volví a verificar los SHA-256 de ambos DEB. Sus pruebas nativas previas de instalación, interfaz y recuperación siguen registradas abajo.
- Las pruebas de Windows usaron un runner desechable. Quedan pendientes el reinicio completo en el equipo físico, la coexistencia con una instalación MariaDB ajena en esa computadora y el correo corporativo con credenciales reales. Los resultados de CI comprueban el reinicio del motor y la reinstalación del EXE.

## Instaladores anteriores · 2026.12.10.1

Versión `2026.12.10.1`, compilada en el commit `9377be3fd49eb67af691a174171ff96aefdaecae` de la rama oficial a partir de la entrega anterior `2b0b696`. [Ejecución de GitHub Actions](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/48487669073)

| Destino | Instalador | Tamaño exacto | Descarga |
| --- | --- | ---: | --- |
| Windows 10/11 x64 | `PanelEstacionamientos-Windows-x64.exe` | 31 090 001 bytes | [Descargar ZIP](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/48487669073/artifacts/16374525408) |
| Ubuntu 24.04 AMD64 | `panel-estacionamientos_2026.12.10.1+ubuntu24.04_amd64.deb` | 33 443 182 bytes | [Descargar ZIP](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/48487669073/artifacts/16373415953) |
| Raspberry Pi OS Trixie ARM64 | `panel-estacionamientos_2026.12.10.1+trixie_arm64.deb` | 30 621 324 bytes | [Descargar ZIP](https://github.com/AurelioGuarneros/panel-administracion-estacionamientos/actions/runs/48487669073/artifacts/16373069900) |

Descargué los tres artefactos y verifiqué sus sumas SHA-256. Hay copias locales en `dist/instaladores-recuperacion-verificados/9377be3/`. Los artefactos de Actions vencen el 9 de enero de 2027. El EXE de esa entrega usaba WSL2. Los dos DEB de esa tabla siguen vigentes.

```text
7638a9d3c44c17f3c4654c17f6fe78c1ae5954a3c85ae23fc4c146398612aafa  PanelEstacionamientos-Windows-x64.exe
49bb08076c07a9a69d328e88f73295604b74840a37cac01a4b1f5d4c4aee00bb  panel-estacionamientos_2026.12.10.1+ubuntu24.04_amd64.deb
73cb4fc76b21bd86d6fda6bfee75745c2a7338e1a94a27056a8d071aa28342ee  panel-estacionamientos_2026.12.10.1+trixie_arm64.deb
```

## Pruebas anteriores · 2026.12.10.1

- Ubuntu AMD64 y Debian Trixie ARM64 pasaron 161 pruebas unitarias por plataforma, más las pruebas gráficas de los DEB en Xvfb con un límite de 180 segundos. Windows Server 2022 x64 ejecutó 132 pruebas, con 125 aprobadas y siete saltos declarados. El EXE instalado pasó la prueba del panel con un PATH limitado a Windows, la comprobación de ambos accesos de Inicio y la conservación de configuraciones y un archivo testigo al reinstalar, desinstalar y volver a instalar.
- Cada DEB pasó el aprovisionamiento repetido del auxiliar instalado frente a MariaDB real en un contenedor desechable. Se verificaron el perfil sin cambios, sudoers sin contraseña para la estación autorizada, la descarga de un ZIP con correo ficticio, la importación, el resguardo de la base anterior, la activación y las consultas con la cuenta lectora. Repetir el mismo respaldo conservó la importación registrada. La segunda importación recorrió el transporte por tuberías y `socat` que usa Windows, sustituyendo únicamente el lanzador `wsl.exe` para ejecutarlo en Linux.
- Verifiqué la arquitectura de ambos binarios Linux descargados y que los auxiliares se entreguen en bytecode. El binario de Ubuntu descargado volvió a pasar la prueba gráfica local con Xvfb. Los paquetes distribuyen plantillas y catálogo público. Las cuentas, el perfil IMAP y las claves reales se configuran aparte.
- En Windows Server 2025 x64 se instaló Ubuntu 24.04 en WSL2 y se aprovisionó el DEB Ubuntu descargado de esta misma ejecución. El cliente Python nativo de Windows verificó el vínculo, descargó dos respaldos ficticios, los importó y activó en secuencia sin habilitar TCP en MariaDB. Validó las consultas con el lector y volvió a procesar cada respaldo para comprobar la deduplicación. La prueba del EXE instalado se ejecutó por separado en Windows Server 2022 x64.
- La compilación Windows de Inno Setup registró la versión 6.4.3 en la bitácora. El campo del manifiesto que lee el recurso de versión de ISCC devuelve `0.0.0.0`. El EXE se distribuye sin firma.

## Archivos modificados

- `.github/workflows/instaladores-windows.yml` compila y verifica los tres paquetes y ejecuta la prueba adicional de WSL2.
- `Models/configuracion_respaldos.py`, `Models/database.py`, `Models/transporte_wsl.py` y `actualizador_respaldos.py` conectan la recuperación y las consultas al mismo servidor por socket Unix. La restauración protege la base temporal con un bloqueo en MariaDB.
- `Tools/configurar_respaldos.py`, `Tools/configurar_wsl.py`, `Views/view_estado_actualizaciones.py`, `deployment/windows/arranque.py`, `deployment/windows/usuario.iss` y `deployment/windows/verificar_instalador.ps1` integran y verifican el vínculo de Windows y el aprovisionamiento del perfil.
- `deployment/linux/compilar.sh`, `deployment/linux/compilar_recuperacion.py`, `deployment/linux/panel-activar-seguro` y `deployment/linux/panel-estacionamientos-recuperacion` incorporan los auxiliares en bytecode, con el Python de cada distribución.
- `deployment/trixie/preparar_sistema.py`, `deployment/trixie/actualizar_autorizaciones.py`, `deployment/trixie/sincronizar_autorizaciones_jorge.py` y `deployment/trixie/perfil_wsl.py` conservan el auxiliar existente cuando coincide y habilitan la preparación empaquetada.
- `deployment/linux/verificar.sh`, `deployment/linux/prueba_recuperacion.sh`, `deployment/linux/prueba_recuperacion.py`, `deployment/windows/preparar_wsl_ci.sh`, `tests/test_recuperacion_respaldos.py` y `tests/test_transporte_wsl.py` verifican recuperación, permisos y transporte. Este documento registra los resultados.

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

### Recuperación privada en Ubuntu y Raspberry Pi

1. El DEB instala el cliente, el auxiliar de recuperación, PyMySQL del sistema, `sudo` y `socat`. Para una instalación de prueba que aún no tenga servidor, instala `mariadb-server` y habilita el servicio local. En un equipo con MariaDB, usa una instancia autorizada para el Panel y conserva la configuración existente. El comprobador exige MariaDB 10.6.1 o posterior y `lower_case_table_names=0`, y el auxiliar valida InnoDB.
2. Si ya existe `~/.config/panel-estacionamientos/recuperacion.json`, consérvalo con permisos `0600` y verifica que corresponda a la instancia y al usuario que la opera. En una instalación Linux de escritorio nueva, ejecuta `panel-estacionamientos --configurar-respaldos` como usuario del Panel después de importar o crear los JSON desde el primer inicio. El configurador solicita los datos IMAP TLS y genera las cuentas dedicadas únicamente al crear un perfil nuevo.
3. Desde la sesión del usuario que operará la recuperación, ejecuta la comprobación y luego aprovisiona el auxiliar. Las reglas quedan limitadas al usuario, la base autorizada y una huella de 64 caracteres. Si ya hay un auxiliar o reglas distintas, el preparador conserva los archivos y detiene el aprovisionamiento.

   ```bash
   perfil="$HOME/.config/panel-estacionamientos/recuperacion.json"
   sudo panel-estacionamientos-recuperacion preparar --usuario "$USER" --perfil "$perfil"
   sudo panel-estacionamientos-recuperacion preparar --usuario "$USER" --perfil "$perfil" --instalar
   sudo visudo -cf /etc/sudoers.d/panel-estacionamientos
   ```

   La ampliación de autorizaciones tiene un modo de diagnóstico. Con el Panel cerrado, ejecuta `sudo panel-estacionamientos-recuperacion ampliar --usuario "$USER" --perfil "$perfil" --catalogo /ruta/al/catalogo.json`. Usa `--aplicar` solo tras verificar las estaciones que se incorporarán. El catálogo es el JSON privado de conexiones vigente.
4. En **Estado de actualización**, usa primero **Consultar y descargar ZIP** con un catálogo de prueba o prueba una sola estación con **Importar seleccionado**. Luego abre **Cargar información**, comprueba los reportes de la base restaurada y repite el mismo respaldo para comprobar que se reconoce como ya importado. Prueba la importación masiva después de validar ese flujo.

### Computadora Windows de Edgar

1. Descarga el ZIP del EXE nativo, extrae los archivos y compara `Get-FileHash .\PanelEstacionamientos-Windows-x64.exe -Algorithm SHA256` con el manifiesto. Ejecuta el instalador desde la cuenta habitual de Edgar.
2. Abre el Panel y comprueba el acceso y el catálogo. En una instalación nueva puedes recuperar los cuatro JSON mediante la opción de primer inicio. En una reinstalación se conservan los datos de esa cuenta.
3. Cierra el Panel y, en Inicio, selecciona **Configurar recuperación de respaldos**. Elige el perfil de recuperación privado de una instalación anterior o ingresa el servidor IMAP TLS, el usuario, la contraseña, el puerto y la carpeta. Si importas un perfil, se conservan sus asociaciones vigentes que coincidan con el catálogo activo. El archivo de origen se conserva.
4. Abre de nuevo el Panel. En **Estado de actualización**, usa **Consultar y descargar ZIP** y luego **Importar seleccionado** con una estación de prueba. Tras la activación, usa **Cargar información** para consultar la base recuperada. Si vienes de WSL2, recupera las bases en la nueva instancia desde respaldos autorizados. Los datos de una distribución previa quedan en ella.
5. Repite la consulta después de un reinicio de Windows y de una reinstalación del EXE. La instancia privada arranca al usar la recuperación o abrir una base local. Los PDF continúan necesitando Microsoft Excel.

## Pruebas físicas pendientes

- Raspberry Pi con microSD adicional y Trixie de 64 bits. Verificar inicio, catálogo y usuarios migrados, descarga e importación con el perfil real y los permisos del auxiliar, consultas y reportes.
- Lenovo con Ubuntu. Verificar las mismas funciones de Linux, exportación a PDF con LibreOffice y conservación de datos tras reinstalación.
- Windows de Edgar. Verificar instalación y perfil desde su sesión habitual, descarga e importación con correo autorizado, consulta, reportes con Excel y conservación de datos tras reiniciar Windows y reinstalar.

## Limitaciones

La recuperación de la nueva versión de Windows usa la instancia MariaDB privada que entrega el EXE. El archivo de instalación se distribuye sin firma Authenticode. Si la aplicación pierde acceso al perfil cifrado por cambiar de usuario o de equipo, usa nuevamente el asistente con los datos privados autorizados. El alcance de las pruebas realizadas figura arriba. El asistente permite actualizar las credenciales IMAP de un perfil nativo conservando su conjunto de estaciones autorizadas. La modificación de ese conjunto en una instancia ya configurada queda fuera de esta entrega de Windows.

Las pruebas automatizadas usan un buzón ficticio. El correo IMAP corporativo, las credenciales privadas, las bases reales y los tres equipos físicos quedan pendientes. La compilación ARM64 usa Debian Trixie en CPU ARM64. La prueba en Raspberry Pi OS sobre la microSD sigue pendiente.

Se publicaron los cambios de esta entrega exclusivamente en la rama oficial. Los artefactos Linux se conservaron byte por byte.
