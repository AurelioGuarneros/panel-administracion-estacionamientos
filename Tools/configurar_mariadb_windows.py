"""Asistente de cuentas MariaDB para el ejecutable Windows."""
import json
import socket
from tkinter import messagebox, simpledialog

from Models import mariadb_windows as mariadb
from Tools.entorno_windows import datos_usuario


def configurar(raiz):
    ruta = mariadb.ruta_perfil()
    if ruta.exists():
        messagebox.showinfo('MariaDB', 'La configuración de esta cuenta de Windows ya existe.', parent=raiz)
        return

    puertos = []
    for candidato in (mariadb.PUERTO_PANEL, 3306):
        try:
            with socket.create_connection((mariadb.HOST, candidato), timeout=1):
                puertos.append(candidato)
        except OSError:
            pass
    detectados = ', '.join(map(str, puertos)) or 'ninguno en los puertos habituales'
    puerto = simpledialog.askinteger('MariaDB local', f'Puertos locales abiertos: {detectados}.\nPuerto de MariaDB:',
                                    initialvalue=puertos[0] if puertos else 3306,
                                    minvalue=1, maxvalue=65535, parent=raiz)
    if puerto is None:
        return
    usuario = simpledialog.askstring('MariaDB local', 'Cuenta autorizada para crear usuarios y otorgar permisos:',
                                    initialvalue='root', parent=raiz)
    if not usuario:
        return
    clave = simpledialog.askstring('MariaDB local', 'Contraseña de esa cuenta:', show='*', parent=raiz)
    if clave is None:
        return
    try:
        catalogo = datos_usuario() / 'Config/config_files/database_connection_configuration.json'
        registros = json.loads(catalogo.read_text(encoding='utf-8'))['settings']
        bases = [r['database'] for r in registros if r['name_config'] != 'Admin' and r.get('activo', True)]
        with mariadb.conexion(puerto, usuario, clave, autocommit=True) as admin:
            version = mariadb.comprobar_servidor(admin)
            if not messagebox.askyesno(
                'Autorizar cuentas del panel',
                f'{version} en 127.0.0.1:{puerto}.\n\n'
                f'¿Autorizas crear dos cuentas con permisos limitados para {len(bases)} bases del catálogo? '
                'Este paso no modifica servicios, tablas ni cuentas existentes.',
                parent=raiz,
            ):
                return
            cuentas = mariadb.aprovisionar(admin, bases)
            try:
                for cuenta in cuentas.values():
                    with mariadb.conexion(puerto, cuenta['user'], cuenta['password']) as verificacion:
                        verificacion.ping(reconnect=False)
                mariadb.guardar_perfil(ruta, puerto, bases, cuentas)
            except Exception:
                mariadb.eliminar_cuentas(admin, [cuenta['user'] for cuenta in cuentas.values()])
                raise
    except Exception as error:
        mensaje = 'Se requiere MariaDB 10.11 LTS y un catálogo local válido.' if isinstance(error, (ValueError, KeyError)) else mariadb.mensaje_conexion(error)
        messagebox.showerror('MariaDB local', mensaje, parent=raiz)
        return
    finally:
        del clave

    messagebox.showinfo('MariaDB local', 'Cuentas verificadas y protegidas para este usuario de Windows.', parent=raiz)
