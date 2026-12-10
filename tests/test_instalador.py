"""Regresiones de la instalación sin servicios externos."""
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from acceso_escritorio import abrir, crear_linux
from Config.credenciales_locales import PREFIJO, coincide, proteger
from configurar_instalacion import (
    crear_administrador, ErrorConfiguracion, INICIALES, inicializar, leer, revisar, USUARIOS,
)
from Controller.controller_login import ControllerLogin
import preparar_entorno


class ConfiguracionInstaladorTests(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory(prefix='Instalación ficticia ')
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name).resolve()
        self.carpeta = self.raiz / 'Config' / 'config_files'
        self.usuarios = self.carpeta / USUARIOS

    def test_instalacion_crea_json_compatibles_y_restaura_solo_faltantes(self):
        inicializar(self.raiz)
        self.assertEqual({p.name for p in self.carpeta.iterdir()}, set(INICIALES))
        self.assertEqual(revisar(self.raiz, exigir_todos=True)[USUARIOS][0], {'ussers': []})
        self.usuarios.unlink()
        with self.assertRaisesRegex(ErrorConfiguracion, f'Falta {USUARIOS}'):
            revisar(self.raiz, exigir_todos=True)
        inicializar(self.raiz)
        self.assertEqual(leer(self.usuarios)[0], {'ussers': []})

    def test_plantillas_publicadas_coinciden_con_generador(self):
        ejemplos = Path(__file__).resolve().parents[1] / 'Config' / 'config_files'
        for nombre, datos in INICIALES.items():
            self.assertEqual(json.loads((ejemplos / f'{nombre}.example').read_text(encoding='utf-8')), datos)

    def test_reinstalacion_conserva_bytes_permisos_y_sha256(self):
        inicializar(self.raiz)
        if os.name == 'posix':
            self.usuarios.chmod(0o640)
        existentes = {}
        for ruta in self.carpeta.iterdir():
            existentes[ruta] = (ruta.read_bytes(), ruta.stat())
        inicializar(self.raiz)
        for ruta, (contenido, info) in existentes.items():
            self.assertEqual(leer(ruta)[1], hashlib.sha256(contenido).hexdigest())
            self.assertEqual(ruta.read_bytes(), contenido)
            self.assertEqual(stat.S_IMODE(ruta.stat().st_mode), stat.S_IMODE(info.st_mode))
            self.assertTrue(os.path.samestat(ruta.stat(), info))

    def test_json_invalido_no_sobrescribe_ni_crea_otras_configuraciones(self):
        self.carpeta.mkdir(parents=True)
        for contenido in (b'{"ussers": [', b'{"ussers": null}', b'{"ussers": [{}]}', b'\xff'):
            with self.subTest(contenido=contenido):
                self.usuarios.write_bytes(contenido)
                with self.assertRaisesRegex(ErrorConfiguracion, USUARIOS):
                    inicializar(self.raiz)
                self.assertEqual(self.usuarios.read_bytes(), contenido)
                self.assertEqual(list(self.carpeta.iterdir()), [self.usuarios])

    def test_no_acepta_archivo_de_configuracion_redirigido(self):
        self.carpeta.mkdir(parents=True)
        otro = self.raiz / 'ficticio.json'
        otro.write_text('{"ussers":[]}', encoding='utf-8')
        try:
            self.usuarios.symlink_to(otro)
        except OSError:
            self.skipTest('La cuenta no tiene permiso para crear enlaces simbólicos.')
        with self.assertRaisesRegex(ErrorConfiguracion, 'regular local'):
            inicializar(self.raiz)
        self.assertEqual(otro.read_text(encoding='utf-8'), '{"ussers":[]}')

    def test_admin_con_hash_compatible_con_login_y_sin_duplicados(self):
        inicializar(self.raiz)
        password = 'Contraseña ficticia para esta prueba'
        crear_administrador(self.raiz, ' ficticio ', 'Nombre ficticio', password)
        contenido = self.usuarios.read_text(encoding='utf-8')
        self.assertNotIn(password, contenido)
        usuario, = json.loads(contenido)['ussers']
        self.assertEqual(usuario['UserName'], 'ficticio')
        guardada = usuario['Password']
        self.assertTrue(guardada.startswith(PREFIJO))
        self.assertNotEqual(proteger(password), guardada)
        self.assertFalse(coincide('otra ficticia', guardada))
        self.assertFalse(coincide(guardada, guardada))
        with patch('Controller.controller_login.View_Conect') as vista:
            with patch('Tools.proyect_tools.Tools.read_path_config_file', return_value=self.usuarios):
                login = ControllerLogin()
            with redirect_stdout(io.StringIO()) as salida:
                login.get_data('ficticio', password)
            vista.assert_called_once()
            self.assertNotIn(password, salida.getvalue())
        with self.assertRaisesRegex(ErrorConfiguracion, 'Ya existe'):
            crear_administrador(self.raiz, 'otro', 'Otro ficticio', password)
        self.assertEqual(self.usuarios.read_text(encoding='utf-8'), contenido)

    def test_admin_rechaza_password_corto_y_reemplazo_fallido_preserva_json(self):
        inicializar(self.raiz)
        anterior = self.usuarios.read_bytes()
        with self.assertRaisesRegex(ErrorConfiguracion, '15 caracteres'):
            crear_administrador(self.raiz, 'ficticio', 'Nombre ficticio', 'corta')
        with patch('configurar_instalacion.reemplazar', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                crear_administrador(self.raiz, 'ficticio', 'Nombre ficticio', 'Contraseña ficticia válida')
        self.assertEqual(self.usuarios.read_bytes(), anterior)
        self.assertEqual({p.name for p in self.carpeta.iterdir()}, set(INICIALES))

    def test_fallo_de_pip_no_crea_config_y_propaga_estado(self):
        with patch.object(preparar_entorno, 'RAIZ', self.raiz), patch.object(
            preparar_entorno.sys, 'prefix', str(self.raiz / '.venv'),
        ), patch('preparar_entorno.subprocess.run', return_value=subprocess.CompletedProcess([], 17)):
            self.assertEqual(preparar_entorno.main(), 17)
        self.assertFalse(self.carpeta.exists())

    def test_acceso_de_escritorio_no_reemplaza_y_notifica_fallos(self):
        destino = crear_linux(self.raiz, Path(sys.executable), self.raiz / 'Menú')
        ruta = str(self.raiz / "acceso_escritorio.py")
        ruta_xdg = ruta.replace(chr(92), chr(92) * 4).replace('%', '%%')
        self.assertIn(f'"{ruta_xdg}" abrir', destino.read_text(encoding='utf-8'))
        with self.assertRaisesRegex(ValueError, 'Ya existe'):
            crear_linux(self.raiz, Path(sys.executable), self.raiz / 'Menú')
        with patch('acceso_escritorio.mostrar_error') as mostrar:
            self.assertEqual(abrir(self.raiz), 1)
            self.assertIn('Falta', mostrar.call_args.args[0])
            inicializar(self.raiz)
            python = self.raiz / ('.venv/Scripts/python.exe' if os.name == 'nt' else '.venv/bin/python')
            python.parent.mkdir(parents=True)
            python.touch()
            with patch('acceso_escritorio.subprocess.run',
                       return_value=subprocess.CompletedProcess([], 37)) as proceso:
                self.assertEqual(abrir(self.raiz), 37)
            self.assertIn('37', mostrar.call_args.args[0])
            self.assertEqual(proceso.call_args.args[0][0], str(python))


if __name__ == '__main__':
    unittest.main()
