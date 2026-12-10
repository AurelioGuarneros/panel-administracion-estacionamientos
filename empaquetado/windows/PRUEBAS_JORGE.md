# Pruebas del instalador con Jorge

Este procedimiento corresponde al candidato 11.11. El equipo que entrega la compilación debe adjuntar el EXE, su SHA-256 y el resultado de la prueba de instalación.

## Preparación a cargo de quien entrega el EXE

- Preparar un equipo Windows x64 con una instancia MariaDB de pruebas escuchando por TCP local, datos ficticios y una cuenta de pruebas. Proveer el buzón y un ZIP ficticio de Santa Rosa. Preparar también un segundo estacionamiento ficticio como control. Comprobar que existe un cliente MariaDB compatible con el servidor. La cuenta local de consulta del catálogo debe poder leer las tablas y crear las vistas de reportes. La cuenta de importación debe tener permisos limitados al patrón de esquemas `panel\_stage\_%`, sin privilegios globales ni delegación de permisos.
- Identificar la carpeta de instalación anterior de Jorge, si existe, para que el asistente use la misma ruta. Conservar un respaldo privado de la configuración y de los datos de prueba antes de la validación.
- Proporcionar a Jorge el nombre completo del EXE y su SHA-256, además de las instrucciones específicas para el ambiente ficticio. La instalación contiene el intérprete y las dependencias de Python.

## Instalación

1. Descargar el EXE que entregue el equipo y abrirlo. Cerrar el panel anterior si el asistente lo solicita.
2. En una actualización, confirmar la carpeta del panel anterior. En una primera instalación, aceptar la ruta sugerida. Seleccionar el acceso en el Escritorio si se desea.
3. Abrir **Panel de estacionamientos** desde el menú Inicio. En una instalación existente, iniciar sesión con la cuenta de pruebas de esa instalación. En una instalación limpia, seguir el cuadro de alta y usar una contraseña ficticia exclusiva de al menos 15 caracteres.
4. Confirmar que se abre el selector. En una reinstalación deben conservarse los usuarios y el catálogo ficticios.

## Escenario de aceptación de Santa Rosa

Ejecutar con el EXE verificado y la instancia ficticia preparada por el equipo.

1. Confirmar que Santa Rosa aparece activa en el catálogo. Seleccionarla.
2. Pulsar **Actualizar respaldo**. Confirmar que el panel indica el último inicio de corte contenido en el respaldo. Introducir la contraseña de la cuenta de importación ficticia si el panel la solicita.
3. Pulsar **Cargar información** para abrir las consultas de Santa Rosa y ejecutar un reporte con un rango del respaldo ficticio. Comprobar que se muestran los datos esperados del segundo paso.
4. Cambiar al segundo estacionamiento ficticio y comprobar que conserva su selección y sus propios datos.
5. Cerrar por completo el panel y abrirlo de nuevo. Seleccionar Santa Rosa y pulsar **Cargar información** directamente. Repetir el mismo reporte y comprobar que coincide con el anterior. Repetir la consulta en el segundo estacionamiento.
6. Reinstalar el mismo EXE en la carpeta de prueba. Abrir el panel y comprobar nuevamente el catálogo y una consulta. Si aparece un error, registrar estación, paso, descripción visible y código. Omitir contraseñas y contenido privado al devolver los resultados.
