"""Entrada gráfica con preparación local para la edición empaquetada."""
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog

from configurar_instalacion import (
    ErrorConfiguracion, USUARIOS, crear_administrador, inicializar, revisar,
)
from iniciar_integracion import RAIZ, main as abrir_panel


def solicitar_administrador(ventana):
    preguntas = (
        ('Usuario del primer administrador', None),
        ('Nombre completo', None),
        ('Contraseña de al menos 15 caracteres', '*'),
        ('Confirma la contraseña', '*'),
    )
    respuestas = []
    for mensaje, mascara in preguntas:
        respuesta = simpledialog.askstring('Primer administrador', mensaje,
                                          show=mascara, parent=ventana)
        if respuesta is None:
            return False
        respuestas.append(respuesta)
    usuario, nombre, password, confirmacion = respuestas
    if password != confirmacion:
        raise ErrorConfiguracion('Las contraseñas no coinciden.')
    crear_administrador(RAIZ, usuario, nombre, password)
    return True


def main():
    if sys.argv[1:] == ['--verificar-instalacion']:
        try:
            inicializar(RAIZ)
        except (OSError, ErrorConfiguracion):
            return 1
        return 0

    ventana = tk.Tk()
    ventana.withdraw()
    try:
        inicializar(RAIZ)
        usuarios = revisar(RAIZ, exigir_todos=True)[USUARIOS][0]['ussers']
        if not any(usuario['Permits'] == 'admin' for usuario in usuarios):
            if not solicitar_administrador(ventana):
                return 1
    except ErrorConfiguracion as error:
        messagebox.showerror('Panel de estacionamientos', str(error), parent=ventana)
        return 1
    except OSError:
        messagebox.showerror('Panel de estacionamientos',
                             'Revisa los permisos de la carpeta de instalación.', parent=ventana)
        return 1
    finally:
        ventana.destroy()
    try:
        abrir_panel()
    except Exception:
        messagebox.showerror('Panel de estacionamientos', 'No se pudo abrir el panel.')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
