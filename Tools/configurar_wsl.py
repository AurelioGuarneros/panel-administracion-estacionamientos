"""Vincula el panel Windows a la recuperación privada aprovisionada en WSL."""
import json
import os
import tempfile

from Models.configuracion_respaldos import conectar_local, leer_perfil_wsl, ruta_vinculo_wsl
from Models.transporte_wsl import ejecutar_wsl


def vincular(distribucion, destino=None):
    perfil = leer_perfil_wsl(distribucion)
    if not perfil['estaciones']:
        raise ValueError('El perfil WSL no tiene estaciones autorizadas.')
    for rol in ('lector', 'importador'):
        conectar_local(perfil, rol).close()
    for estacion in perfil['estaciones']:
        ejecutar_wsl(distribucion, '/usr/bin/sudo', '-n', '-l', '--',
                     '/usr/local/sbin/panel-activar-seguro', estacion['database'], '0' * 64)
    destino = destino or ruta_vinculo_wsl()
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=destino.parent,
                                         delete=False, prefix='.recuperacion-wsl-') as archivo:
            temporal = archivo.name
            json.dump({'distribucion': distribucion}, archivo)
        os.replace(temporal, destino)
    finally:
        if temporal and os.path.exists(temporal):
            os.unlink(temporal)
