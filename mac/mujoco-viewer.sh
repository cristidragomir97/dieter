#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
if [[ ! -x .venv/bin/mjpython ]]; then
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python -r mac/requirements-viewer.txt
fi
exec .venv/bin/mjpython mac/viewer.py --follow base_link "$@"
