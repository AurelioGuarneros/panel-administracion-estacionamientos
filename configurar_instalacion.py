"""Preparación local del panel sin conexiones de red ni a bases de datos."""
import argparse
from getpass import GetPassWarning, getpass
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from tempfile import NamedTemporaryFile
import warnings

from Config.archivos_locales import reemplazar
from Config.credenciales_locales import PREFIJO, partes, proteger
from iniciar_integracion import CONFIGURACIONES, IMAGENES, RAIZ

USUARIOS = CONFIGURACIONES['user_settings_file']
MAPA = 'path_files_settings.json'
REPORTES = (
    'Reporte_General', 'Reporte_Pensionados', 'Reporte_Boletos_Ingresos',
    'Reporte_Dias', 'Reporte_Ingresos_Pension', 'Reporte_Cambios_Sistema',
)
INICIALES = {
    CONFIGURACIONES['database_config_file']: {'settings': []},
    CONFIGURACIONES['system_settings_file']: {'system_config': []},
    USUARIOS: {'ussers': []},
    MAPA: {'path_files': [{
        'config_files': [{k: f'Config/config_files/{v}' for k, v in CONFIGURACIONES.items()}],
        'images': [{k: f'Public/Images/{v}' for k, v in IMAGENES.items()}],
    }]},
}


class ErrorConfiguracion(Exception):
    """Error apto para mostrar sin exponer datos de configuración."""


def validar(nombre, datos):
    try:
        if nombre == MAPA:
            mapa = datos['path_files'][0]
            for categoria, claves in (('config_files', CONFIGURACIONES), ('images', IMAGENES)):
                for clave in claves:
                    valor = mapa[categoria][0][clave]
                    if not isinstance(valor, str) or not valor.strip():
                        raise ValueError
            return

        clave = next(iter(INICIALES[nombre]))
        registros = datos[clave]
        if not isinstance(registros, list):
            raise ValueError
        for registro in registros:
            if clave == 'ussers':
                campos = ('UserName', 'Name', 'Password', 'Permits')
                if not isinstance(registro['Reportes'], dict):
                    raise ValueError
                if registro['Permits'] not in ('admin', 'normal'):
                    raise ValueError
                if registro['Permits'] == 'normal' and not isinstance(registro['DefaultConection'], str):
                    raise ValueError
                if registro['Password'].startswith(PREFIJO):
                    partes(registro['Password'])
            elif clave == 'settings':
                campos = ('name_config', 'database')
                if 'activo' in registro and not isinstance(registro['activo'], bool):
                    raise ValueError
                if any(campo in registro and not isinstance(registro[campo], str)
                       for campo in ('host', 'user', 'password', 'iv', 'email')):
                    raise ValueError
            else:
                campos = ('email', 'password', 'iv')
            if not all(isinstance(registro[campo], str) for campo in campos):
                raise ValueError
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as error:
        raise ErrorConfiguracion(f'{nombre}: estructura inválida.') from error


def carpeta_config(raiz):
    carpeta = raiz / 'Config' / 'config_files'
    if carpeta.resolve() != carpeta:
        raise ErrorConfiguracion('La carpeta de configuración debe ser local y no redirigida.')
    return carpeta


def leer(ruta):
    info = ruta.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ErrorConfiguracion(f'{ruta.name}: se requiere un archivo regular local.')
    contenido = ruta.read_bytes()
    try:
        datos = json.loads(contenido.decode('utf-8'))
    except (UnicodeError, ValueError) as error:
        raise ErrorConfiguracion(f'{ruta.name}: JSON UTF-8 inválido.') from error
    validar(ruta.name, datos)
    return datos, sha256(contenido).hexdigest(), info


def revisar(raiz, *, exigir_todos):
    carpeta = carpeta_config(raiz)
    encontrados = {}
    for nombre in INICIALES:
        try:
            encontrados[nombre] = leer(carpeta / nombre)
        except FileNotFoundError:
            if exigir_todos:
                raise ErrorConfiguracion(f'Falta {nombre}. Ejecuta el instalador.') from None
    return encontrados


def escribir(ruta, datos, original=None):
    temporal = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=ruta.parent, delete=False) as archivo:
            temporal = Path(archivo.name)
            json.dump(datos, archivo, ensure_ascii=False, indent=2)
            archivo.write('\n')
            archivo.flush()
            if original is not None and os.name != 'nt':
                info = original[2]
                actual = os.fstat(archivo.fileno())
                if (actual.st_uid, actual.st_gid) != (info.st_uid, info.st_gid):
                    os.fchown(archivo.fileno(), info.st_uid, info.st_gid)
                os.fchmod(archivo.fileno(), stat.S_IMODE(info.st_mode))
                atributos = os.listxattr(ruta)
                for atributo in os.listxattr(temporal):
                    if atributo not in atributos:
                        os.removexattr(temporal, atributo)
                for atributo in atributos:
                    os.setxattr(temporal, atributo, os.getxattr(ruta, atributo))
            os.fsync(archivo.fileno())
        if original is None:
            # Publicación atómica y exclusiva. El destino existente queda intacto.
            os.link(temporal, ruta)
        else:
            actual = leer(ruta)
            if actual[1] != original[1] or not os.path.samestat(actual[2], original[2]):
                raise ErrorConfiguracion(f'{ruta.name} cambió durante el alta.')
            reemplazar(ruta, temporal)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def inicializar(raiz):
    anteriores = revisar(raiz, exigir_todos=False)
    carpeta = carpeta_config(raiz)
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, datos in INICIALES.items():
        if nombre not in anteriores:
            try:
                escribir(carpeta / nombre, datos)
            except FileExistsError:
                # Otra instalación publicó el archivo. Se valida en la lectura final.
                pass
    actuales = revisar(raiz, exigir_todos=True)
    for nombre, (_, resumen, atributos) in anteriores.items():
        _, nuevo, info = actuales[nombre]
        if resumen != nuevo or not os.path.samestat(atributos, info) or atributos.st_mode != info.st_mode:
            raise ErrorConfiguracion(f'{nombre} cambió durante la reinstalación.')


def crear_administrador(raiz, usuario, nombre, password):
    if not usuario.strip() or not nombre.strip() or len(password) < 15 or not password.strip():
        raise ErrorConfiguracion('Indica usuario, nombre y una contraseña de al menos 15 caracteres.')
    ruta = carpeta_config(raiz) / USUARIOS
    bloqueo = ruta.with_name('.alta-administrador.lock')
    try:
        bloqueo.mkdir()
    except FileExistsError:
        raise ErrorConfiguracion('Hay un alta en curso o interrumpida. Revisa el directorio de bloqueo.') from None
    try:
        original = leer(ruta)
        datos = original[0]
        if any(u['Permits'] == 'admin' for u in datos['ussers']):
            raise ErrorConfiguracion('Ya existe un administrador local.')
        if any(u['UserName'].casefold() == usuario.strip().casefold() for u in datos['ussers']):
            raise ErrorConfiguracion('El nombre de usuario ya está registrado.')
        datos['ussers'].append({
            'UserName': usuario.strip(), 'Name': nombre.strip(), 'Password': proteger(password),
            'Permits': 'admin', 'DefaultConection': 'N/A',
            'Reportes': dict.fromkeys(REPORTES, True),
        })
        escribir(ruta, datos, original)
    finally:
        bloqueo.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('accion', choices=('inicializar', 'validar', 'sha256', 'crear-admin'))
    accion = parser.parse_args().accion
    try:
        if accion == 'inicializar':
            inicializar(RAIZ)
            print('Configuraciones inicializadas y archivos existentes verificados.')
        else:
            archivos = revisar(RAIZ, exigir_todos=True)
            if accion == 'sha256':
                for nombre, (_, resumen, _) in archivos.items():
                    print(f'{resumen}  {nombre}')
            elif accion == 'validar':
                print('Configuraciones válidas.')
            else:
                if any(u['Permits'] == 'admin' for u in archivos[USUARIOS][0]['ussers']):
                    raise ErrorConfiguracion('Ya existe un administrador local.')
                usuario = input('Usuario: ')
                nombre = input('Nombre completo: ')
                with warnings.catch_warnings():
                    warnings.simplefilter('error', GetPassWarning)
                    password = getpass('Contraseña: ')
                    confirmacion = getpass('Confirma la contraseña: ')
                if password != confirmacion:
                    raise ErrorConfiguracion('Las contraseñas no coinciden.')
                crear_administrador(RAIZ, usuario, nombre, password)
                print('Primer administrador creado.')
    except ErrorConfiguracion as error:
        parser.exit(1, f'{error}\n')
    except (GetPassWarning, EOFError, KeyboardInterrupt):
        parser.exit(1, 'Alta cancelada. Se requiere una terminal con entrada oculta.\n')
    except OSError:
        parser.exit(1, 'No se pudo acceder a la configuración local. Revisa los permisos y el sistema de archivos.\n')


if __name__ == '__main__':
    main()
