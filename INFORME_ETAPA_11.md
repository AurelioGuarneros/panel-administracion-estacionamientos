# Informe de la etapa 11

## Alcance y resultado

La rama `desarrollo/instalador-multiplataforma` conserva la referencia `adaadd3014e9998b68f2a5a989f43aebae71846f`. Los worktrees de desarrollo y resguardo son independientes. La aplicación comparte código, instalador Python, configuración y punto de entrada. En Ubuntu 24.04.5 x86_64 se verificaron la instalación limpia, la reinstalación y las regresiones en una copia externa. La apertura gráfica de Ubuntu y las pruebas físicas de Windows y Raspberry Pi siguen pendientes.

## Estado por actividad

| Actividad | Estado | Resultado, causa y solución |
| --- | --- | --- |
| 11.1 Diagnóstico | Aprobado en origen | Se conservaron las conclusiones sobre iniciadores divergentes, dependencias sin fijar y configuración manual. |
| 11.2 Rama y directorio | Probado | `git worktree list` y las referencias confirman que desarrollo y resguardo están separados y conservan el commit validado. |
| 11.3 Entorno e iniciadores | Probado en Ubuntu. Pendiente de validación física en Windows y Raspberry Pi. | `.venv` y `iniciar_integracion.py` son comunes. Bash comprueba Python 3.12 o 3.13 y prioriza 3.13 en ARM64. Los BAT seleccionan Python 3.12. Se verificaron rutas con espacios y acentos y propagación de fallos desde un directorio externo. |
| 11.4 Configuraciones | Probado en Ubuntu. Pendiente de validación física en Windows. | Las plantillas solo contenían avisos. El instalador crea cuatro JSON válidos y vacíos donde falten. Se conservan los nombres consumidos por el panel, incluida `ussers`. |
| 11.5 Primer administrador | Probado en Ubuntu. Pendiente de validación física en Windows. | La autenticación histórica comparaba texto. El alta confirma la contraseña con entrada oculta, exige al menos 15 caracteres y usa PBKDF2-SHA256 con sal por usuario. El login conserva el formato heredado y evita aceptar el verificador como contraseña. Se probó el alta interactiva con un TTY y el login con el selector simulado. |
| 11.6 Dependencias | Probado en Ubuntu. Pendiente de validación física en Windows y Raspberry Pi. | Versiones directas y transitivas fijadas con marcador de plataforma para `pywin32`. Las ruedas de la caché bastaron para instalar en un venv limpio de Ubuntu y pasar `pip check`. Se revisaron los artefactos de las dependencias nativas para CPython 3.13 ARM64 y CPython 3.12 Windows x64. |
| 11.7 Reinstalaciones | Probado en Ubuntu. Pendiente de validación física en Windows. | Se comparan SHA-256, identidad y modo de los archivos preexistentes. La creación exclusiva protege el destino. Se reprodujeron JSON faltante, corrupto, redirigido y fallo de reemplazo. La reinstalación real conservó contenido, inodos, permisos y administrador. |
| 11.8 Escritorio | Desarrollado. Validación estática en Ubuntu y validación física pendiente. | Se genera un acceso XDG por usuario y un `.lnk` por usuario en Windows. El iniciador gráfico muestra fallos mediante Tkinter. El archivo real Linux pasó `desktop-file-validate` en una ruta con acentos. Se probó el diálogo mediante simulación. |
| 11.9 Documentación | Desarrollado | La guía incluye requisitos, comandos, reinstalación, actualización, recuperación y pruebas físicas. Describe los requisitos de LibreOffice, Excel COM y la importación existente. |
| 11.10 Regresiones | Probado en Ubuntu. Pendiente de validación física en Windows y Raspberry Pi. | Pasaron 34 pruebas originales y 9 nuevas. Se probó la instalación independiente desde otro directorio, una reinstalación, errores de dependencias y arranque, y recuperación local. |

## Incidencias y seguimiento

| Actividad | Gravedad | Componente y causa | Solución y resultado | Riesgo o acción humana |
| --- | --- | --- | --- | --- |
| 11.3 | Alto | Los iniciadores originales usaban puntos de entrada y venv distintos. | Unifiqué el punto de entrada, el directorio de trabajo y las comprobaciones. Bash pasó sintaxis y ejecución. Se revisaron etiquetas, rutas, comillas y flujo de salida de los BAT. | Jorge debe ejecutar ambos BAT en Windows real. |
| 11.5 | Alto | El formato histórico usa `Password` en texto; el formulario de edición leía ese campo como contraseña. | Se admite el verificador nuevo en el login y el formulario conserva un verificador cuando la entrada queda vacía o genera uno nuevo cuando se cambia. El TTY de prueba ocultó ambas entradas. | Restringir los JSON antiguos. La migración general de cuentas históricas queda fuera del alta inicial. |
| 11.6 | Alto | El índice de paquetes no pudo resolverse desde el entorno de ejecución. | Se recuperaron ruedas de la caché local, se instaló una copia de cero y `pip check` pasó. También se comprobó que el instalador propaga el error sin un origen de paquetes y recupera la instalación cuando se repone la rueda. | Sigue pendiente probar la instalación desde un índice autorizado en cada plataforma y confirmar la construcción o disponibilidad de ttkthemes. |
| 11.7 | Alto | Un JSON corrupto podía llegar a los lectores del panel. | Validación de JSON y estructura antes de crear archivos faltantes, antes de arrancar y al comparar las huellas. El archivo corrupto quedó intacto en la prueba. | En Windows hay que confirmar comportamiento de NTFS y conservación de ACL durante el alta. En una instalación operativa, restaurar desde una copia privada si la validación falla. |
| 11.8, 11.10 | Medio | Tkinter se importa localmente, pero las pantallas `:0`, `:1`, `:1024` y `:1025` rechazaron la conexión. | Se verificaron sintaxis del archivo XDG, inicialización hasta el intento de apertura y diagnóstico de fallo sin sesión gráfica. | Abrir el panel y los accesos desde una sesión gráfica en Ubuntu, Windows y Raspberry Pi. |
| 11.8, 11.10 | Bajo | Una aserción nueva esperaba el argumento fijo del acceso XDG sin comillas. | El generador mantiene comillas para las rutas y emite el argumento fijo sin comillas. Se repitió la suite completa y pasó la validación XDG. | Pendiente ejecutar el acceso real desde el menú. |
| 11.9 | Alto | `actualizador_respaldos.py` usa el socket local de MariaDB de Linux y ejecuta el cliente `mariadb`. | Se documentó la dependencia para Ubuntu y Raspberry Pi. El código del importador se preservó. | La importación de respaldos en Windows queda bloqueada por el socket de Linux. Requiere una decisión sobre el importador antes de validar esa función en Windows. |
| 11.10 | Alto | El equipo es Ubuntu x86_64 con Python 3.12 y carece de ejecutores Windows y Python 3.13 ARM64. | Se prepararon los procedimientos físicos y se revisaron etiquetas de ruedas y código por plataforma. | Jorge debe registrar los resultados de Windows. Una persona con Raspberry Pi OS Trixie ARM64 debe ejecutar el procedimiento ARM64. |

## Decisiones técnicas y alcance de validación

- Los instaladores solo escriben en el proyecto y su `.venv`. Los accesos gráficos se crean por separado en ubicaciones del usuario.
- La publicación de un JSON nuevo usa un enlace local exclusivo. En Windows se requiere un volumen apto para enlaces duros, como NTFS. Para el reemplazo explícito durante el alta se conserva la DACL en Windows con `ReplaceFileW`; en Ubuntu se preservan modo, propietario, grupo y atributos extendidos al reemplazar el JSON.
- Los pines fijan las versiones de ejecución. Para fijar también los archivos binarios utilizados, la guía describe repetir la instalación con una colección de ruedas archivada. Los SHA-256 de configuración sirven para comparar contenido durante reinstalación y recuperación.
- Se confirmó en PyPI la rueda de Pillow CPython 3.13 manylinux ARM64, PyCryptodome ABI estable ARM64 compatible con CPython 3.13, charset-normalizer universal y la rueda de pywin32 para CPython 3.12 Windows x64. [Pillow](https://pypi.org/project/pillow/13.0.0/#files), [PyCryptodome](https://pypi.org/project/pycryptodome/4.2.0/#files), [charset-normalizer](https://pypi.org/project/charset-normalizer/3.5.2/#files), [pywin32](https://pypi.org/project/pywin32/311/#files).
- Las pruebas se ejecutaron con datos ficticios. No se ejecutaron importaciones, consultas reales ni envíos de correo. Las referencias Git y los módulos protegidos se conservaron.

## Inventario

**Creados** · `Config/credenciales_locales.py`, `configurar_instalacion.py`, `preparar_entorno.py`, `acceso_escritorio.py`, `tests/test_instalador.py` e `INFORME_ETAPA_11.md`.

**Modificados** · `.gitignore`, las cuatro plantillas JSON en `Config/config_files/`, `Controller/controller_login.py`, `Views/view_modificar_usuario_reportes.py`, `iniciar_integracion.py`, los dos scripts Linux y los dos BAT, `requirements.txt`, `README.md` e `INSTALACION_PRELIMINAR.md`.

Antes de integrar, adjuntar resultados de las pruebas físicas, registrar una instalación desde el origen de paquetes que se usará en producción y decidir el alcance de la importación de respaldos en Windows.

## 11.11 · Restauración multiplataforma y candidato Windows

**Estado:** desarrollado y probado por componentes. El flujo de actualización desde el selector y el EXE final están bloqueados por autorizaciones y validación. Los estados de 11.1 a 11.10 se mantienen.

### Causa y alcance

- **Alto · Conectividad.** `ActualizadorRespaldos.restaurar_temporal()` abre dos conexiones por `/run/mysqld/mysqld.sock` y ejecuta `mariadb --protocol=socket`. El estado y los ZIP se guardan bajo `~/.local/share/panel-estacionamientos`. Esa carpeta puede crearse en Windows, pero usa una convención de Linux y debe contemplarse al elegir una ubicación nativa o preservar el historial.
- **Alto · Enrutamiento de consultas.** Descargar el ZIP, restaurar y abrir consultas son operaciones separadas. El botón **Cargar información** abre de inmediato la base del catálogo. El restaurador existente crea `panel_stage_<base>`, y las consultas siguen buscando `<base>`. Si esa base no existe en la instancia configurada, MariaDB devuelve 1049. El socket exclusivo de Linux y el error 1049 son problemas distintos. El nombre real del registro operativo de Santa Rosa no se verificó porque la etapa usa datos ficticios.
- **Medio · Otros componentes.** `Models/database.py::load_db` usa `C:/xampp/mysql/bin/mysql.exe` en Windows y `mysql` en Linux. `Config/config_database.py::start_mysql_windows` presupone XAMPP. Son rutas específicas de plataforma. No se encontraron llamadas a `load_db` en el flujo actual. El nuevo buscador de clientes usa una ruta explícita, PATH y XAMPP como compatibilidad secundaria en Windows. La exportación PDF mantiene sus ramas LibreOffice y Excel COM.
- **Alto · Aislamiento de respaldos.** El SQL de entrada debe ejecutarse con una cuenta de importación dedicada, limitada a las bases de preparación. Una carpeta temporal y un nombre distinto por sí solos no limitan los permisos del SQL. Antes de conectar este componente a correos funcionales, confirmar los permisos y la compatibilidad de los dumps con el esquema de preparación. Las consultas históricas de reportes crean vistas auxiliares, por lo que la cuenta que abre esos reportes necesita los permisos correspondientes en la base validada.

### Cambios y pruebas

- `Models/mariadb_local.py` prepara un transporte TCP de bucle invertido compartido, configurable mediante host, puerto, cuenta y cliente. Usa los mismos parámetros en PyMySQL y en el cliente, sin contraseña en argumentos. Valida el ZIP, descomprime a un archivo temporal, crea un esquema de nombre único, importa y verifica las tablas. Ante un fallo conserva la base y los archivos existentes y devuelve un mensaje controlado. No se ha conectado aún este módulo al actualizador protegido.
- `Models/database.py` acepta el puerto opcional del catálogo y muestra un diagnóstico específico para 1049, fallo de autenticación e indisponibilidad. Las consultas ordinarias siguen usando el registro del estacionamiento seleccionado.
- **Probado.** Reproducción nativa de `ERROR 1049 Unknown database 'db_santa_rosa_ficticia'` en el modo bootstrap de MariaDB 10.11, con un directorio temporal y red deshabilitada. La prueba del flujo Windows simuló creación, restauración y verificación TCP de Santa Rosa y otro estacionamiento, y cubrió ZIP inválido, 1049, servidor inaccesible y tablas faltantes. Una prueba con IMAP simulado verificó la descarga real del método existente y la separación de archivos entre estacionamientos.
- **Bloqueado.** El entorno deniega enlaces de sockets UNIX y TCP de bucle invertido con `Operation not permitted`. La prueba MariaDB por TCP contra una instancia aislada requiere otro entorno. La apertura gráfica sigue pendiente por falta de acceso a una pantalla gráfica desde este proceso.
- **Probado.** Las 43 pruebas existentes y 8 nuevas pasaron en Ubuntu. Se conservó la prueba original de fallo de escritura, ajustando el punto de simulación para cubrir tanto el reemplazo POSIX como el reemplazo Windows. Se repitieron instalación limpia, reinstalación y `pip check` en una copia independiente de Ubuntu. Raspberry Pi deberá repetir la suite en Python 3.13 ARM64 y probar la conexión TCP local con el mismo escenario ficticio.

### Empaquetado y entrega

- **Desarrollado.** No se localizó una receta histórica del EXE en los commits, etiquetas o archivos locales examinados. Se preparó PyInstaller más Inno Setup, con acceso gráfico y alta desde la aplicación empaquetada. Se unificó el reemplazo de archivos que mantiene la DACL en Windows. El instalador carga solo el programa y recursos del paquete. El script compila el EXE, realiza instalación y reinstalación silenciosas en un destino temporal, compara SHA-256 y ACL de los JSON y emite el manifiesto con versión, fecha UTC, commit y hash. Estas pruebas de empaquetado aún no se ejecutaron. [PyInstaller](https://pyinstaller.org/en/stable/), [Inno Setup](https://jrsoftware.org/inno-setup/documentation/topic_setupsection.htm).
- **Bloqueado.** El equipo actual es Ubuntu y PyInstaller requiere Windows para producir el binario Windows. Se preparó el flujo de GitHub Actions, pendiente de autorización. Nombre previsto `PanelEstacionamientos-Setup-11.11.0-AAAAMMDD-COMMITCORTO-win-x64.exe`, en `dist/windows/` y como artefacto del trabajo. No hay EXE generado ni SHA-256 de binario.
- **Pendiente de validación física.** Verificar la migración desde el instalador anterior en el equipo de Jorge. El asistente debe apuntar a la carpeta del panel anterior para conservar la configuración. Confirmar también la instancia y el cliente MariaDB de pruebas que ya estarán disponibles en el equipo de Jorge. El EXE instala el panel y su intérprete.
- **Acciones que requieren intervención.** Autorizar el cambio puntual de `actualizador_respaldos.py` para usar el transporte TCP, restaurar el ZIP exacto recién descargado y devolver la base validada. Terminar la conexión entre actualización y selector, y validar la fecha del último corte por separado de la fecha del correo. Autorizar la compilación remota y su rama dedicada si el flujo no existe en GitHub. Entregar después el EXE validado con el [procedimiento de Jorge](empaquetado/windows/PRUEBAS_JORGE.md).

**Archivos añadidos en 11.11** · `Config/archivos_locales.py`, `Models/mariadb_local.py`, `tests/test_mariadb_local.py`, `.github/workflows/instalador-windows.yml` y los cinco archivos bajo `empaquetado/windows/`.

**Archivos actualizados en 11.11** · `Models/database.py`, `Models/estacionamientos_config.py`, `configurar_instalacion.py`, `iniciar_integracion.py`, `tests/test_admin_funcional.py` y este informe.

### Continuación tras la autorización

- **Desarrollado y probado por simulación.** El actualizador usa TCP local en las tres plataformas. Valida el nombre de base antes de descargar, importa el ZIP recién descargado y devuelve la base validada. **Actualizar respaldo** prepara esa base y **Cargar información** la abre para la estación seleccionada en esa sesión. El panel muestra el último inicio de corte leído de `Cortes.FechaIni`. Las demás estaciones conservan las consultas configuradas.
- **Probado.** La regresión completa pasó con 53 pruebas, incluidas las 43 anteriores. Se añadió la prueba de selección del ZIP exacto y la de apertura de consultas con la base y puerto usados en la importación.
- **Auditoría de publicación.** La lista permitida incluye fuente, pruebas y recursos gráficos. Se excluyeron configuraciones activas, bases, respaldos, entornos y archivos locales. Los JSON de ejemplo se comprobaron como estructuras vacías, salvo el mapa público de rutas. La revisión de patrones no detectó llaves privadas ni tokens. El código conserva la compatibilidad con el cifrado histórico de configuraciones existentes.

### Resultado final de la continuación

- **54 pruebas aprobadas en Ubuntu.** Se añadieron 11 a las 43 previas. La última comprueba que una cuenta con privilegios globales se rechaza antes de crear la base o ejecutar el cliente. El perfil dedicado debe usar permisos limitados al patrón de esquemas `panel\_stage\_%`. La validación completa de esos permisos y del SQL de respaldo sigue pendiente en una instancia TCP aislada.
- **Crítico · Compilación bloqueada.** La autorización del usuario ya está concedida. Git directo falla al resolver `github.com`; además, la credencial local de `gh` aparece como inválida. El conector autenticado permitió consultas de solo lectura y confirmó que la rama dedicada no existía. La primera escritura de un objeto Git fue rechazada con `MCP tool call requires approval, but approval policy is never`. La política del entorno impidió publicar el candidato por esa vía. No se creó la rama, no se ejecutó Actions y no existe EXE ni SHA-256 que verificar.
- **Intervención técnica.** Habilitar un entorno con acceso autenticado de escritura a la rama `compilacion/windows-11-11` y a su flujo de Actions, o ejecutar la receta desde un equipo Windows autorizado. Después hay que recuperar el artefacto, comparar su SHA-256 de forma independiente, conservar el resultado de instalación y reinstalación de Windows y entregar a Jorge únicamente el EXE verificado y su guía.
- **Validación física pendiente.** Confirmar que el cliente MariaDB y el buzón ficticio están disponibles en el equipo de prueba de Jorge. Validar descarga, importación, consulta de Santa Rosa y un segundo estacionamiento sin acceder a servicios operativos. Repetir el escenario con la cuenta dedicada en Ubuntu y Raspberry Pi.

## 11.11 · Persistencia y revisión de ramas

| Referencia remota revisada | Decisión |
| --- | --- |
| `main` · `360d074` | Se aplicó la corrección de `3c4c943` a la grilla y al llenado de tablas. El enlace general a `panel_mejoras` se omitió porque altera los métodos del selector y del actualizador que usa este candidato. |
| `desarrollo/consulta-windows-jorge` · `3d8eed2` | Se conservaron los casos de aislamiento de fallos y de diagnóstico como referencia para las pruebas. Su selector embebido y sus casos ligados al catálogo operativo quedan fuera de esta rama, que conserva el selector de la etapa 11 y usa datos ficticios. |
| `desarrollo/instalador-windows-completo` · `a8c2691` | Se adaptó el validador SQL al importador TCP actual. El aprovisionamiento de MariaDB como servicio, la activación y el catálogo de esa rama requieren un perfil de instalación distinto. |
| `desarrollo/instaladores-windows` · `60b5d7f` | Se reutilizaron las revisiones fijadas de las acciones. El flujo 402812738 llama a una receta de dos instaladores en `deployment/windows` y usa Python 3.13. Este candidato tiene su propia receta para un instalador y Python 3.12, con ejecución limitada a la rama de compilación. |

- El selector lee de SQLite la última base validada para la estación y el destino local. Usa la cuenta de consulta del catálogo. La contraseña de importación se pide únicamente al actualizar y no se guarda en SQLite.
- El actualizador prepara la generación nueva antes de cambiar la referencia activa. Retira únicamente generaciones que él mismo creó y registró en este candidato. Los esquemas anteriores a la etapa y los esquemas ajenos quedan fuera de la limpieza. Los fallos de limpieza se reintentan en la siguiente actualización.
- Pasaron 55 pruebas en Ubuntu, incluidas las 54 anteriores. Con servicios simulados se comprobaron la reapertura del selector, la consulta sin IMAP, el reemplazo exitoso, el rechazo de un respaldo defectuoso, el aislamiento de Santa Rosa y otra estación y el rechazo de SQL dirigido a otra base.
- El validador de SQL admite volcados UTF‑8 de tablas y datos InnoDB en el formato definido por la rama Windows. La prueba con el respaldo real queda a cargo de Jorge en el entorno autorizado de pruebas.
- Se revisaron el árbol y las plantillas antes de publicar. La compilación recibe código, plantillas sin credenciales, recursos gráficos y pruebas ficticias. Los archivos activos de configuración, los respaldos y las bases quedan fuera.

## 11.12 · Compilación de Windows

La compilación de prueba se solicita desde `compilacion/windows-11-11`. El instalador incluirá el panel y su intérprete. Quien prepare el entorno de Jorge debe dejar listos MariaDB local y el catálogo y buzón ficticios. [Instrucciones para Jorge](empaquetado/windows/PRUEBAS_JORGE.md)
