#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then echo 'Ejecuta primero sh instalar-linux.sh'; exit 1; fi
exec .venv/bin/python studio.py gui
