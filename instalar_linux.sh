#!/usr/bin/env bash
set -euo pipefail
CDPATH= cd -- "$(dirname -- "$0")"

if [[ ! -f iniciar_integracion.py ]]; then
  echo "Falta iniciar_integracion.py en el directorio del proyecto." >&2
  exit 1
fi

entorno=.venv/bin/python
version_admitida='(3, 12) <= sys.version_info[:2] <= (3, 13)'

if [[ -e .venv || -L .venv ]]; then
  if [[ ! -x "$entorno" ]] || ! "$entorno" -I -c "import sys; sys.exit(not (sys.prefix != sys.base_prefix and $version_admitida))"; then
    echo "El entorno .venv existente no es un entorno Linux válido con Python 3.12 o 3.13. Revisa o mueve .venv antes de repetir la instalación." >&2
    exit 1
  fi
  if ! "$entorno" -I -c 'import tkinter' >/dev/null 2>&1; then
    echo "Falta Tkinter para el Python de .venv. Instala el soporte Tkinter de esa versión y vuelve a intentarlo." >&2
    exit 1
  fi
  echo "Se conserva el entorno .venv existente."
  exec "$entorno" preparar_entorno.py
fi

interprete=''
candidatos=(python3.12 python3.13 python3)
if [[ $(uname -m) == aarch64 ]]; then
  candidatos=(python3.13 python3.12 python3)
fi
for candidato in "${candidatos[@]}"; do
  command -v "$candidato" >/dev/null 2>&1 || continue
  "$candidato" -I -c "import sys; sys.exit(not ($version_admitida))" >/dev/null 2>&1 || continue

  if ! "$candidato" -I -c 'import venv, ensurepip' >/dev/null 2>&1; then
    echo "Falta el soporte de venv con ensurepip para $candidato." >&2
    continue
  fi
  if ! "$candidato" -I -c 'import tkinter' >/dev/null 2>&1; then
    echo "Falta Tkinter para $candidato." >&2
    continue
  fi
  interprete=$candidato
  break
done

if [[ -z "$interprete" ]]; then
  echo "Se requiere Python 3.12 o 3.13 disponible en PATH, con venv y Tkinter." >&2
  exit 1
fi

"$interprete" -I -m venv .venv || {
  estado=$?
  echo "No se pudo crear .venv con $interprete. Revisa el error anterior y el soporte de venv para esa versión." >&2
  exit "$estado"
}
echo "Entorno .venv creado con $interprete."
exec "$entorno" preparar_entorno.py
