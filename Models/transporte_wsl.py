"""Conexión al socket Unix del servidor del Panel mediante WSL, sin puerto TCP."""
from contextlib import suppress
import os
from pathlib import Path
import re
import socket
import subprocess
from threading import Thread


def comando_wsl(distribucion, *argumentos):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', distribucion):
        raise ValueError('Nombre de distribución WSL inválido.')
    ejecutable = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/wsl.exe'
    return [str(ejecutable), '--distribution', distribucion, '--exec', *argumentos]


def ejecutar_wsl(distribucion, *argumentos, timeout=45):
    return subprocess.run(comando_wsl(distribucion, *argumentos), stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=timeout,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=True)


def abrir_puente(comando, creationflags=0):
    """Expone a PyMySQL un socket local conectado a la entrada/salida de socat."""
    cliente, puente = socket.socketpair()
    try:
        proceso = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, bufsize=0, creationflags=creationflags)
    except BaseException:
        cliente.close()
        puente.close()
        raise

    def al_servidor():
        try:
            while datos := puente.recv(65536):
                vista = memoryview(datos)
                while vista:
                    escritos = proceso.stdin.write(vista)
                    if not escritos:
                        raise BrokenPipeError()
                    vista = vista[escritos:]
        except OSError:
            pass
        finally:
            with suppress(OSError):
                proceso.stdin.close()
            try:
                proceso.wait(timeout=5)
            except subprocess.TimeoutExpired:
                with suppress(OSError):
                    proceso.kill()
                proceso.wait()

    def al_cliente():
        try:
            while datos := proceso.stdout.read(65536):
                puente.sendall(datos)
        except OSError:
            pass
        finally:
            proceso.stdout.close()
            with suppress(OSError):
                puente.shutdown(socket.SHUT_RDWR)
            puente.close()

    Thread(target=al_servidor, daemon=True).start()
    Thread(target=al_cliente, daemon=True).start()
    return cliente


def conectar_wsl(perfil, opciones):
    import pymysql

    ruta = perfil['mariadb']['socket']
    if not re.fullmatch(r'/[A-Za-z0-9_./-]+\.sock', ruta):
        raise ValueError('Ruta de socket WSL inválida.')
    comando = comando_wsl(perfil['_distribucion_wsl'], '/usr/bin/socat', 'STDIO', 'UNIX-CONNECT:' + ruta)
    with_timeout = opciones.copy()
    with_timeout.pop('unix_socket')
    with_timeout['read_timeout'] = opciones['connect_timeout']
    conexion = pymysql.connect(defer_connect=True, **with_timeout)
    cliente = abrir_puente(comando, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        conexion.connect(sock=cliente)
    except BaseException:
        cliente.close()
        raise
    conexion._read_timeout = opciones['read_timeout']
    return conexion
