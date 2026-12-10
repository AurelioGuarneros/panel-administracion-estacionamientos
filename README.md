# Panel de Administración de Estacionamientos

Aplicación Python/Tkinter para consultar ingresos, boletos, pensionados y reportes, de manera independiente del sistema Entrada/TPV/Salida.

## Estado
El repositorio incluye la aplicación y los instaladores por plataforma. Consulta los requisitos, comandos y pruebas físicas en la [guía de instalación](INSTALACION_PRELIMINAR.md) y el avance en el [informe de la etapa 11](INFORME_ETAPA_11.md).

## Flujo que se debe conservar
1. Seleccionar estacionamiento.
2. Identificar su cuenta de correo asociada.
3. Pulsar el botón **Cargar información**.
4. Descargar el respaldo ZIP recibido por correo (IMAP).
5. Importar a la base local de consulta.
6. Mostrar claramente la **fecha del último corte disponible**, diferenciada de la fecha del correo.

## Compatibilidad prevista
Instalación y regresiones probadas en Ubuntu 24.04 x86_64 con Python 3.12. La validación física de Windows x86_64 con Python 3.12 y Raspberry Pi OS Trixie ARM64 con Python 3.13 está pendiente.

## Seguridad
No publicar contraseñas, tokens, archivos de configuración con credenciales, correos privados ni copias reales de bases de datos. Cada instalación debe configurar localmente sus secretos; consultar `.gitignore`.

Repositorio relacionado: [Sistema de Estacionamiento Raspberry](https://github.com/AurelioGuarneros/sistema-estacionamiento-raspberry).
