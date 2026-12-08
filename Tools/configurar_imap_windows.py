"""Formulario de correo en la vista existente de respaldos."""
import queue
import re
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from Models.recuperacion_windows import guardar_correo, leer_correo, ruta_correo


def configurar(parent):
    from actualizador_respaldos import abrir_correo

    ruta = ruta_correo()
    try:
        anterior = leer_correo(ruta) if ruta.is_file() else {}
    except Exception:
        anterior = {}
    ventana = tk.Toplevel(parent)
    ventana.title('Configurar correo IMAP')
    ventana.transient(parent.winfo_toplevel())
    variables = {}
    campos = (('host', 'Servidor', ''), ('puerto', 'Puerto TLS', 993),
              ('usuario', 'Usuario', ''), ('carpeta', 'Carpeta', 'INBOX'),
              ('password', 'Contraseña', ''))
    for fila, (clave, etiqueta, defecto) in enumerate(campos):
        variables[clave] = tk.StringVar(ventana, value=anterior.get(clave, defecto) if clave != 'password' else '')
        ttk.Label(ventana, text=etiqueta).grid(row=fila, column=0, sticky='w', padx=8, pady=4)
        ttk.Entry(ventana, textvariable=variables[clave], show='*' if clave == 'password' else '',
                  width=36).grid(row=fila, column=1, padx=8, pady=4)
    resultados = queue.Queue()

    def guardar():
        datos = {clave: valor.get() for clave, valor in variables.items()}
        try:
            for clave in ('host', 'usuario', 'carpeta'):
                datos[clave] = datos[clave].strip()
            datos['puerto'] = int(datos['puerto'])
            datos['password'] = datos['password'] or anterior.get('password', '')
            if not (1 <= datos['puerto'] <= 65535 and re.fullmatch(r'[A-Za-z0-9.-]+', datos['host'])
                    and all(datos[k] and not any(c in datos[k] for c in '\r\n\0')
                            for k in ('usuario', 'carpeta', 'password'))):
                raise ValueError
        except ValueError:
            messagebox.showerror('Correo IMAP', 'Revisa los campos y el puerto TLS.', parent=ventana)
            return

        def probar():
            try:
                conexion = abrir_correo(datos)
                conexion.logout()
                resultados.put(datos)
            except Exception:
                resultados.put(None)

        boton.state(['disabled'])
        threading.Thread(target=probar, daemon=True).start()
        ventana.after(100, recibir)

    def recibir():
        try:
            datos = resultados.get_nowait()
        except queue.Empty:
            ventana.after(100, recibir)
            return
        boton.state(['!disabled'])
        if datos is None:
            messagebox.showerror('Correo IMAP', 'No se pudo abrir la carpeta mediante IMAP TLS. Revisa servidor, credenciales y carpeta.', parent=ventana)
            return
        try:
            guardar_correo(ruta, datos)
        except Exception:
            messagebox.showerror('Correo IMAP', 'No se pudo guardar la configuración protegida.', parent=ventana)
            return
        ventana.destroy()

    boton = ttk.Button(ventana, text='Probar y guardar', command=guardar)
    boton.grid(row=len(campos), column=1, sticky='e', padx=8, pady=8)
    ventana.grab_set()
    parent.wait_window(ventana)
