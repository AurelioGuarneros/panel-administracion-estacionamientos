"""Entrega el perfil ya validado al cliente Windows mediante una tubería privada."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Models.configuracion_respaldos import leer_perfil


if __name__ == '__main__':
    if os.geteuid() == 0 or sys.stdout.isatty() or len(sys.argv) != 1:
        raise SystemExit('La lectura del perfil requiere una tubería y la sesión del usuario del Panel.')
    try:
        json.dump(leer_perfil(), sys.stdout, ensure_ascii=True)
    except (OSError, ValueError, KeyError):
        raise SystemExit('El perfil privado falta o no es válido.') from None
