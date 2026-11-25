#!/bin/sh
set -e
cd "$(dirname "$0")"
if [ ! -f .venv/.ready ]; then
  echo "Setting up. This happens once."
  python3 -m venv .venv
  .venv/bin/python -m pip install -q --disable-pip-version-check --no-deps -r requirements.txt
  .venv/bin/python setup_models.py
  touch .venv/.ready
fi
exec .venv/bin/python server.py "$@"
