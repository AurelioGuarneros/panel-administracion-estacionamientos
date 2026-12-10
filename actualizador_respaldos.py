"""
Actualizador de respaldos del Panel de Estacionamientos.

Primera etapa:
- Identificar los estacionamientos configurados.
- Registrar fechas de actualización.
- Evitar comprobaciones innecesarias.
- No modificar bases de datos.
"""

import json
import os
import imaplib
import email
from email.utils import parsedate_to_datetime
import sqlite3
import time
from contextlib import closing

import pymysql
from pathlib import Path

from Config.config_database import DatabaseConfig
from Tools.proyect_tools import Tools
from Models.mariadb_local import (
    ConexionLocal, ErrorRespaldo, eliminar_generacion, nombre_base, restaurar_zip,
)


def directorio_actualizaciones():
    anterior = Path.home() / ".local" / "share" / "panel-estacionamientos"
    datos_windows = os.environ.get("LOCALAPPDATA") if os.name == "nt" else None
    if datos_windows and not anterior.exists():
        return Path(datos_windows) / "panel-estacionamientos"
    return anterior


def consulta_restaurada(registro):
    archivo = directorio_actualizaciones() / "actualizaciones.sqlite3"
    if not archivo.is_file():
        return None
    with closing(sqlite3.connect(archivo)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'consultas_restauradas'").fetchone():
            return None
        filas = db.execute("""
            SELECT esquema, host, puerto FROM consultas_restauradas
            WHERE estacionamiento = ? AND base = ? AND activa = 1
        """, (registro["name_config"], registro["database"])).fetchall()
    if not filas:
        return None
    opciones = registro.get("importacion_local", {})
    destino = ConexionLocal(
        opciones.get("host", registro["host"]), opciones.get("port", registro.get("port", 3306)),
        opciones.get("user", "importador_panel"), "",
    )
    fila = next((fila for fila in filas if fila[1:] == (destino.host, destino.port)), None)
    if fila is None:
        return None
    return conexion_consulta(registro, destino), fila[0]


def conexion_consulta(registro, destino):
    password = Tools().descifrar_AES(registro["password"], registro["iv"])
    return ConexionLocal(destino.host, destino.port, registro["user"], password)



class ActualizadorRespaldos:

    INTERVALO_COMPROBACION = 1800  # 30 minutos

    def __init__(self):
        self.configuracion = DatabaseConfig()

        self.directorio = directorio_actualizaciones()

        self.directorio.mkdir(
            parents=True,
            exist_ok=True
        )

        self.archivo_estado = (
            self.directorio / "actualizaciones.sqlite3"
        )

        self.inicializar_registro()

    def conectar_registro(self):
        return sqlite3.connect(self.archivo_estado)

    def inicializar_registro(self):
        with closing(self.conectar_registro()) as conexion, conexion:
            conexion.execute("""
                CREATE TABLE IF NOT EXISTS actualizaciones (
                    estacionamiento TEXT PRIMARY KEY,
                    ultimo_respaldo TEXT,
                    ultima_comprobacion REAL DEFAULT 0,
                    estado TEXT DEFAULT 'Sin actualizar'
                )
            """)

            conexion.execute("""
                CREATE TABLE IF NOT EXISTS consultas_restauradas (
                    esquema TEXT PRIMARY KEY,
                    estacionamiento TEXT NOT NULL,
                    base TEXT NOT NULL,
                    host TEXT NOT NULL,
                    puerto INTEGER NOT NULL,
                    activa INTEGER NOT NULL DEFAULT 0
                )
            """)
            conexion.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS consulta_activa_por_estacion
                ON consultas_restauradas(estacionamiento, base, host, puerto) WHERE activa = 1
            """)

    def listar_estacionamientos(self):
        archivo = self.configuracion.database_config_file

        with open(archivo, "r", encoding="utf-8") as f:
            datos = json.load(f)

        return [
            {
                "nombre": item["name_config"],
                "database": item["database"],
                "email": item["email"]
            }
            for item in datos["settings"]
            if item["name_config"] != "Admin" and item.get("activo", True)
        ]

    def obtener_estado(self, estacionamiento):
        with self.conectar_registro() as conexion:
            fila = conexion.execute("""
                SELECT
                    ultimo_respaldo,
                    ultima_comprobacion,
                    estado
                FROM actualizaciones
                WHERE estacionamiento = ?
            """, (estacionamiento,)).fetchone()

        if fila is None:
            return {
                "ultimo_respaldo": None,
                "ultima_comprobacion": None,
                "estado": "Sin actualizar"
            }

        return {
            "ultimo_respaldo": fila[0],
            "ultima_comprobacion": fila[1],
            "estado": fila[2]
        }

    def necesita_comprobacion(self, estacionamiento):
        estado = self.obtener_estado(estacionamiento)

        ultima = estado["ultima_comprobacion"]

        if ultima is None:
            return True

        return (
            time.time() - ultima
            >= self.INTERVALO_COMPROBACION
        )


    def consultar_respaldos_correo(self):
        """
        Consulta los últimos respaldos de todos los estacionamientos.
        No descarga adjuntos ni modifica bases de datos.
        """

        herramientas = Tools()

        configuracion_correo = (
            self.configuracion.obtener_email_configuracion(
                "reportes.panel@pasesa.com.mx"
            )
        )

        password = herramientas.descifrar_AES(
            configuracion_correo["password"],
            configuracion_correo["iv"]
        )

        resultados = {}

        conexion = imaplib.IMAP4_SSL(
            "pop.pasesa.com.mx", 993
        )

        try:
            conexion.login(
                configuracion_correo["email"],
                password
            )

            conexion.select("INBOX", readonly=True)

            for estacionamiento in self.listar_estacionamientos():

                nombre = estacionamiento["nombre"]
                remitente = estacionamiento["email"]

                estado, datos = conexion.uid(
                    "search",
                    None,
                    "FROM",
                    f'"{remitente}"'
                )

                if estado != "OK" or not datos or not datos[0]:
                    resultados[nombre] = {
                        "estado": "Sin respaldos",
                        "fecha": None,
                        "uid": None
                    }
                    continue

                identificadores = datos[0].split()

                uid = identificadores[-1]

                estado, mensajes = conexion.uid(
                    "fetch",
                    uid,
                    "(BODY.PEEK[HEADER.FIELDS (DATE SUBJECT FROM)])"
                )

                if estado != "OK":
                    resultados[nombre] = {
                        "estado": "Error al consultar",
                        "fecha": None,
                        "uid": None
                    }
                    continue

                cabecera = next(
                    (
                        elemento[1]
                        for elemento in mensajes
                        if isinstance(elemento, tuple)
                    ),
                    None
                )

                if cabecera is None:
                    resultados[nombre] = {
                        "estado": "Sin cabecera",
                        "fecha": None,
                        "uid": None
                    }
                    continue

                mensaje = email.message_from_bytes(cabecera)

                fecha = mensaje.get("Date", "")

                try:
                    fecha = parsedate_to_datetime(
                        fecha
                    ).isoformat()
                except Exception:
                    pass

                resultados[nombre] = {
                    "estado": "Encontrado",
                    "fecha": fecha,
                    "uid": uid.decode()
                }

        finally:
            try:
                conexion.logout()
            except Exception:
                pass

        return resultados



    def registrar_comprobacion(self, estacionamiento, estado):
        """
        Registra una consulta al correo.
        No significa que el respaldo esté instalado.
        """
        with self.conectar_registro() as conexion:
            conexion.execute("""
                INSERT INTO actualizaciones (
                    estacionamiento,
                    ultima_comprobacion,
                    estado
                )
                VALUES (?, ?, ?)
                ON CONFLICT(estacionamiento)
                DO UPDATE SET
                    ultima_comprobacion = excluded.ultima_comprobacion,
                    estado = excluded.estado
            """, (
                estacionamiento,
                time.time(),
                estado
            ))

    def comprobar_todos(self):
        """
        Consulta el correo de los estacionamientos activos
        y registra los resultados.
        No descarga ni restaura bases de datos.
        """
        resultados = self.consultar_respaldos_correo()

        for nombre, informacion in resultados.items():
            estado = informacion["estado"]

            if estado == "Encontrado":
                estado = "Correo encontrado; pendiente de importar"

            self.registrar_comprobacion(nombre, estado)

        return resultados


    def descargar_respaldo(self, nombre):
        """
        Descarga el ZIP más reciente de un estacionamiento activo.
        No importa ni modifica bases de datos.
        """
        import tempfile
        import os
        import zipfile
        from email.utils import parseaddr

        estaciones = {
            e["nombre"]: e
            for e in self.listar_estacionamientos()
        }

        if nombre not in estaciones:
            raise ValueError("Estacionamiento no activo o desconocido")

        estacion = estaciones[nombre]
        nombre_base(estacion["database"])
        remitente = estacion["email"].lower()

        with open(self.configuracion.system_config_file, encoding="utf-8") as archivo:
            cuentas = json.load(archivo)["system_config"]
        configuracion = next(
            (cuenta for cuenta in cuentas if cuenta["email"] == "reportes.panel@pasesa.com.mx"), None
        )
        if configuracion is None:
            raise ErrorRespaldo("Falta el perfil del buzón de respaldos.")

        password = Tools().descifrar_AES(
            configuracion["password"],
            configuracion["iv"]
        )

        conexion = imaplib.IMAP4_SSL(
            "pop.pasesa.com.mx", 993, timeout=30
        )

        try:
            conexion.login(configuracion["email"], password)
            conexion.select("INBOX", readonly=True)

            estado, datos = conexion.uid(
                "search", None, "FROM", f'"{remitente}"'
            )

            if estado != "OK" or not datos or not datos[0]:
                raise RuntimeError("No se encontraron correos")

            # Revisar los mensajes recientes hasta hallar un ZIP válido.
            for uid in reversed(datos[0].split()[-20:]):
                estado, mensajes = conexion.uid(
                    "fetch", uid, "(BODY.PEEK[])"
                )

                if estado != "OK":
                    continue

                contenido = next(
                    (x[1] for x in mensajes if isinstance(x, tuple)),
                    None
                )

                if not contenido:
                    continue

                mensaje = email.message_from_bytes(contenido)

                origen = parseaddr(mensaje.get("From", ""))[1].lower()

                if origen != remitente:
                    continue

                for parte in mensaje.walk():
                    nombre_archivo = parte.get_filename()

                    if not nombre_archivo:
                        continue

                    if not nombre_archivo.lower().endswith(".zip"):
                        continue

                    datos_zip = parte.get_payload(decode=True)

                    if not datos_zip:
                        continue

                    directorio = (
                        self.directorio
                        / "respaldos"
                        / estacion["database"]
                    )
                    directorio.mkdir(parents=True, exist_ok=True)

                    destino = directorio / (
                        "respaldo_uid_" + uid.decode() + ".zip"
                    )

                    with tempfile.NamedTemporaryFile(
                        dir=directorio,
                        prefix=".descarga_",
                        suffix=".zip",
                        delete=False
                    ) as temporal:
                        ruta_temporal = Path(temporal.name)
                        temporal.write(datos_zip)

                    try:
                        with zipfile.ZipFile(ruta_temporal) as z:
                            archivos = [
                                x for x in z.infolist()
                                if not x.is_dir()
                            ]

                            if (
                                len(archivos) != 1
                                or not archivos[0].filename.lower().endswith(".sql")
                            ):
                                raise ValueError(
                                    "El ZIP debe contener un único SQL"
                                )

                            if z.testzip() is not None:
                                raise ValueError("ZIP dañado")

                        os.replace(ruta_temporal, destino)

                    finally:
                        ruta_temporal.unlink(missing_ok=True)

                    return {
                        "estacionamiento": nombre,
                        "database": estacion["database"],
                        "uid": uid.decode(),
                        "archivo": str(destino),
                        "fecha": mensaje.get("Date", "")
                    }

            raise RuntimeError(
                "No se encontró un ZIP válido entre los últimos 20 correos"
            )

        finally:
            try:
                conexion.logout()
            except Exception:
                pass


    def registro_estacion(self, nombre):
        with open(self.configuracion.database_config_file, encoding="utf-8") as archivo:
            registros = json.load(archivo)["settings"]
        for registro in registros:
            if registro["name_config"] == nombre and nombre != "Admin" and registro.get("activo", True):
                return registro
        raise ErrorRespaldo("Estacionamiento no activo o desconocido.")

    def parametros_locales(self, nombre, password_importador):
        registro = self.registro_estacion(nombre)
        opciones = registro.get("importacion_local", {})
        if not isinstance(opciones, dict):
            raise ErrorRespaldo("La configuración de importación local es inválida.")
        return ConexionLocal(
            opciones.get("host", registro.get("host", "127.0.0.1")),
            opciones.get("port", registro.get("port", 3306)),
            opciones.get("user", "importador_panel"),
            password_importador,
            opciones.get("cliente"),
        )

    def limpiar_generaciones(self, db, destino, clave):
        pendientes = db.execute("""
            SELECT esquema FROM consultas_restauradas
            WHERE estacionamiento = ? AND base = ? AND host = ? AND puerto = ? AND activa = 0
        """, clave).fetchall()
        for (esquema,) in pendientes:
            eliminar_generacion(destino, esquema)
            with db:
                db.execute("DELETE FROM consultas_restauradas WHERE esquema = ?", (esquema,))

    def actualizar_respaldo(self, nombre, password_importador):
        conexion = self.parametros_locales(nombre, password_importador)
        registro = self.registro_estacion(nombre)
        base = nombre_base(registro["database"])
        lector = conexion_consulta(registro, conexion)
        clave = (nombre, base, conexion.host, conexion.port)

        # El bloqueo se libera al cerrar el proceso. El diario usa otra conexión
        # para registrar las generaciones antes de ejecutar el SQL del respaldo.
        with closing(sqlite3.connect(self.directorio / "importacion.lock.sqlite3")) as bloqueo:
            bloqueo.execute("BEGIN EXCLUSIVE")
            with closing(self.conectar_registro()) as db:
                self.limpiar_generaciones(db, conexion, clave)
                descargado = self.descargar_respaldo(nombre)

                def registrar(esquema):
                    with db:
                        db.execute("""
                            INSERT INTO consultas_restauradas (esquema, estacionamiento, base, host, puerto)
                            VALUES (?, ?, ?, ?, ?)
                        """, (esquema, *clave))

                try:
                    restaurado = self.restaurar_temporal(
                        nombre, password_importador, archivo=descargado["archivo"],
                        conexion=conexion, registrar=registrar,
                    )
                    esquema = restaurado["base_temporal"]
                    with lector.conectar(esquema) as lectura, lectura.cursor() as cursor:
                        cursor.execute("SELECT MAX(FechaIni) FROM Cortes")
                    with db:
                        db.execute("""
                            UPDATE consultas_restauradas SET activa = 0
                            WHERE estacionamiento = ? AND base = ? AND host = ? AND puerto = ?
                        """, clave)
                        activada = db.execute(
                            "UPDATE consultas_restauradas SET activa = 1 WHERE esquema = ?", (esquema,)
                        )
                        if activada.rowcount != 1:
                            raise ErrorRespaldo("No se pudo registrar la base validada.")
                finally:
                    try:
                        self.limpiar_generaciones(db, conexion, clave)
                    except (pymysql.MySQLError, ErrorRespaldo):
                        # Se reintenta antes de la siguiente actualización.
                        pass
        return restaurado, lector

    def restaurar_temporal(self, nombre, password_importador, *, archivo=None, conexion=None, registrar=None):
        """Restaura el ZIP de la estación en una base TCP nueva y validada."""
        estaciones = {e["nombre"]: e for e in self.listar_estacionamientos()}
        if nombre not in estaciones:
            raise ErrorRespaldo("Estacionamiento no activo o desconocido.")
        base = nombre_base(estaciones[nombre]["database"])
        carpeta = (self.directorio / "respaldos" / base).resolve()
        if archivo is None:
            archivos = sorted(carpeta.glob("respaldo_uid_*.zip"),
                              key=lambda p: p.stat().st_mtime, reverse=True)
            if not archivos:
                raise ErrorRespaldo("No existe respaldo descargado.")
            archivo = archivos[0]
        archivo = Path(archivo).resolve()
        if archivo.parent != carpeta or not archivo.is_file():
            raise ErrorRespaldo("El ZIP no corresponde al directorio de la estación.")
        conexion = conexion or self.parametros_locales(nombre, password_importador)
        temporal, tablas, ultimo_corte = restaurar_zip(archivo, base, conexion, registrar=registrar)
        return {
            "estacionamiento": nombre,
            "base_temporal": temporal,
            "tablas": tablas,
            "archivo": str(archivo),
            "ultimo_inicio_corte": ultimo_corte,
            "estado": "Restauración validada",
        }


if __name__ == "__main__":

    actualizador = ActualizadorRespaldos()

    estacionamientos = (
        actualizador.listar_estacionamientos()
    )

    print("\nACTUALIZADOR DE RESPALDOS")
    print("=" * 45)

    print(
        f"Estacionamientos configurados: "
        f"{len(estacionamientos)}"
    )

    for estacionamiento in estacionamientos:

        nombre = estacionamiento["nombre"]

        estado = actualizador.obtener_estado(nombre)

        print(f"\n{nombre}")
        print(
            f"  Base: {estacionamiento['database']}"
        )
        print(
            f"  Estado: {estado['estado']}"
        )
        print(
            f"  Comprobar: "
            f"{actualizador.necesita_comprobacion(nombre)}"
        )
