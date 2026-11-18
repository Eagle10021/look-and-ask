#!/usr/bin/env bash
# Starts the Look & Ask services that config/config.yaml places on this laptop (Linux / macOS).
#   ./run.sh            create .venv and install on first run, then start
#   ./run.sh --install  reinstall the requirements, then start
#   ./run.sh --list     show the layout and service URLs only
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -x .venv/bin/python ]]; then
    if command -v python3.12 >/dev/null; then
        python3.12 -m venv .venv
    elif command -v uv >/dev/null; then
        uv venv --seed -p 3.12 .venv          # downloads Python 3.12 if needed
    else
        echo "Python 3.12 not found (install python3.12 or uv)." >&2; exit 1
    fi
    fresh=1
fi
PY=.venv/bin/python

if [[ "${1:-}" == "--list" ]]; then
    "$PY" -m pip install -q -r requirements/base.txt
    exec "$PY" -m services.launch --list
fi
if [[ -n "${fresh:-}" || "${1:-}" == "--install" ]]; then
    "$PY" -m pip install -q -r requirements/base.txt
    "$PY" -m services.launch --install
fi
exec "$PY" -m services.launch
