#!/usr/bin/env bash
set -euo pipefail
CDPATH= cd -- "$(dirname -- "$0")"

if [[ ! -f iniciar_integracion.py ]]; then
  echo "Falta iniciar_integracion.py en el directorio del proyecto." >&2
  exit 1
fi

entorno=.venv/bin/python
if [[ ! -x "$entorno" ]]; then
  echo "Falta el intérprete .venv/bin/python. Ejecuta bash instalar_linux.sh desde el directorio del proyecto." >&2
  exit 1
fi
if ! "$entorno" -I -c 'import sys; sys.exit(not (sys.prefix != sys.base_prefix and (3, 12) <= sys.version_info[:2] <= (3, 13)))'; then
  echo "Se requiere un entorno virtual .venv con Python 3.12 o 3.13." >&2
  exit 1
fi
if ! "$entorno" -I -c 'import tkinter' >/dev/null 2>&1; then
  echo "Falta Tkinter para el Python de .venv. Instala el soporte Tkinter de esa versión." >&2
  exit 1
fi

exec "$entorno" iniciar_integracion.py
