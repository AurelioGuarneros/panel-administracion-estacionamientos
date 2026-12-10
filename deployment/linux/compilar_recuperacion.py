"""Genera los módulos del auxiliar con la ABI del Python de la distribución."""
import hashlib
from pathlib import Path
import py_compile
import shutil
import sys

destino = Path(sys.argv[1])
recuperacion = destino / 'usr/lib/panel-estacionamientos/recuperacion'
modulos = [
    'Models/__init__.py', 'Tools/__init__.py', 'Models/configuracion_respaldos.py', 'Models/bloqueo_respaldos.py',
    'Tools/asociaciones_recuperacion.py', 'Tools/catalogo_inicial.py',
    'Tools/archivos_configuracion.py', 'Tools/recuperar_catalogo.py',
    'deployment/trixie/preparar_sistema.py', 'deployment/trixie/actualizar_autorizaciones.py',
    'deployment/trixie/sincronizar_autorizaciones_jorge.py', 'deployment/trixie/perfil_wsl.py',
    'deployment/trixie/panel-activar-seguro',
]
for modulo in modulos:
    relativo = Path(modulo).with_suffix('.pyc')
    py_compile.compile(modulo, str(recuperacion / relativo), dfile=str(relativo.with_suffix('.py')),
                       doraise=True, invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)

carpeta = recuperacion / 'deployment/trixie'
shutil.copyfile('deployment/linux/panel-activar-seguro', carpeta / 'panel-activar-seguro.sh')
original = Path('deployment/trixie/panel-activar-seguro').read_bytes()
(carpeta / 'panel-activar-seguro.sha256').write_text(hashlib.sha256(original).hexdigest(), encoding='ascii')
