"""Configuración local de estacionamientos, sin conexiones ni descifrado."""
import copy
import json
import os
import stat
from pathlib import Path
import tempfile


class ErrorValidacion(ValueError):
    """Mensaje controlado, sin valores procedentes de la configuración."""


def exigir_admin(permiso):
    if permiso != 'admin':
        raise PermissionError('Se requieren permisos de administrador.')


class EstacionamientosConfig:
    def __init__(self, ruta, permiso=None):
        self.permiso = permiso
        self.raiz = Path(__file__).resolve().parents[1]
        self.ruta = Path(ruta).resolve()
        if self.raiz not in self.ruta.parents:
            raise ErrorValidacion('La configuración debe estar dentro de integración.')

    def _leer(self):
        with self.ruta.open(encoding='utf-8') as archivo:
            datos = json.load(archivo)
        if not isinstance(datos, dict) or not isinstance(datos.get('settings'), list):
            raise ErrorValidacion('Se esperaba una lista settings.')
        for registro in datos['settings']:
            if not isinstance(registro, dict) or not isinstance(registro.get('name_config'), str) or not isinstance(registro.get('database'), str):
                raise ErrorValidacion('Registro de estacionamiento inválido.')
            if 'activo' in registro and type(registro['activo']) is not bool:
                raise ErrorValidacion('El estado activo debe ser booleano.')
        return datos

    def listar(self):
        return [r for r in self._leer()['settings'] if r['name_config'] != 'Admin']

    def activos(self):
        return [r for r in self.listar() if r['name_config'] and r.get('activo', True)]

    def _buscar(self, datos, nombre):
        if nombre == 'Admin':
            raise ErrorValidacion('El registro Admin está reservado.')
        encontrados = [r for r in datos['settings'] if r['name_config'] == nombre]
        if len(encontrados) != 1:
            raise ErrorValidacion('El estacionamiento no existe o su nombre es ambiguo.')
        return encontrados[0]

    def _campos(self, datos, nombre, email, database, original=None):
        if not all(isinstance(v, str) and v.strip() for v in (nombre, email, database)):
            raise ErrorValidacion('Nombre, remitente y base de datos son obligatorios.')
        nombre, email, database = nombre.strip(), email.strip(), database.strip()
        if nombre.casefold() == 'admin':
            raise ErrorValidacion('El nombre Admin está reservado.')
        if any(r is not original and r['name_config'].strip().casefold() == nombre.casefold() for r in datos['settings']):
            raise ErrorValidacion('Ya existe un estacionamiento con ese nombre.')
        return dict(name_config=nombre, email=email, database=database)

    def _guardar(self, datos):
        # Reemplazo en el mismo directorio: un fallo no trunca el archivo original.
        temporal = None
        original = self.ruta.stat()
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=self.ruta.parent, delete=False) as archivo:
                temporal = archivo.name
                json.dump(datos, archivo, ensure_ascii=False, indent=2)
                archivo.flush()
                if os.name != 'nt':
                    actual = os.fstat(archivo.fileno())
                    if (actual.st_uid, actual.st_gid) != (original.st_uid, original.st_gid):
                        os.fchown(archivo.fileno(), original.st_uid, original.st_gid)
                    os.fchmod(archivo.fileno(), stat.S_IMODE(original.st_mode))
                    # En Linux, conservar también las ACL y atributos del original.
                    if hasattr(os, 'listxattr'):
                        atributos = os.listxattr(self.ruta)
                        for atributo in os.listxattr(temporal):
                            if atributo not in atributos:
                                os.removexattr(temporal, atributo)
                        for atributo in atributos:
                            os.setxattr(temporal, atributo, os.getxattr(self.ruta, atributo))
                os.fsync(archivo.fileno())
            if os.name == 'nt':
                # ReplaceFileW conserva la DACL del destino; no ignorar fallos
                # al combinar los metadatos de seguridad.
                import ctypes
                from ctypes import wintypes
                reemplazar = ctypes.WinDLL('kernel32', use_last_error=True).ReplaceFileW
                reemplazar.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                       wintypes.DWORD, wintypes.LPVOID, wintypes.LPVOID]
                reemplazar.restype = wintypes.BOOL
                if not reemplazar(str(self.ruta), temporal, None, 0, None, None):
                    raise ctypes.WinError(ctypes.get_last_error())
            else:
                os.replace(temporal, self.ruta)
        finally:
            if temporal and os.path.exists(temporal):
                os.unlink(temporal)

    def agregar(self, nombre, email, database, plantilla):
        exigir_admin(self.permiso)
        if not plantilla:
            raise ErrorValidacion('Selecciona una plantilla para agregar el estacionamiento.')
        datos = self._leer()
        origen = self._buscar(datos, plantilla)
        if not all(c in origen for c in ('host', 'user', 'password', 'iv')):
            raise ErrorValidacion('La plantilla no contiene todos los campos de conexión.')
        campos = self._campos(datos, nombre, email, database)
        nuevo = copy.deepcopy(origen)
        nuevo.update(campos, activo=True)
        datos['settings'].append(nuevo)
        self._guardar(datos)

    def editar(self, original, nombre, email, database):
        exigir_admin(self.permiso)
        datos = self._leer()
        registro = self._buscar(datos, original)
        registro.update(self._campos(datos, nombre, email, database, registro))
        self._guardar(datos)

    def cambiar_estado(self, nombre, activo):
        exigir_admin(self.permiso)
        if type(activo) is not bool:
            raise ErrorValidacion('Estado inválido.')
        datos = self._leer()
        self._buscar(datos, nombre)['activo'] = activo
        self._guardar(datos)
