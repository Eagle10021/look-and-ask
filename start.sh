#!/usr/bin/env bash
# One-command start (Linux / macOS):  ./start.sh            everything on this laptop
#                                     ./start.sh two rtx3060 | ./start.sh three apu ...
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
    if command -v python3.12 >/dev/null; then python3.12 -m venv .venv
    elif command -v uv >/dev/null; then uv venv --seed -p 3.12 .venv
    else echo "Python 3.12 not found (install python3.12 or uv)." >&2; exit 1; fi
    fresh=1
fi
PY=.venv/bin/python
if [[ -n "${fresh:-}" || ! -f .venv/.deps-v2 ]]; then
    "$PY" -m pip install -q -r requirements/base.txt
    "$PY" -m pip install -q -r requirements/llm_vision.txt -r requirements/stt.txt -r requirements/ocr.txt \
        -r requirements/orchestrator.txt -r requirements/webui.txt -r requirements/piper.txt
    touch .venv/.deps-v2
fi
exec "$PY" -m scripts.start "$@"
