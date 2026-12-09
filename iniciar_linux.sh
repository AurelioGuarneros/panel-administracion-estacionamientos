#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv_integracion/bin/python ]]; then
  echo "Falta .venv_integracion. Crea el entorno e instala requirements.txt antes de iniciar." >&2
  exit 1
fi
exec .venv_integracion/bin/python iniciar_integracion.py
