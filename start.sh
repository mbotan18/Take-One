#!/bin/sh
set -e
cd "$(dirname "$0")"
if [ ! -f .venv/.ready ]; then
  # The python3 that comes with a Mac's developer tools is often too old, so look for a suitable one by name first.
  for p in python3.13 python3.12 python3.11 python3; do
    if command -v "$p" > /dev/null 2>&1 && "$p" -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 13))' 2> /dev/null; then
      PY=$p
      break
    fi
  done
  if [ -z "${PY:-}" ]; then
    echo "Take One needs Python 3.11, 3.12 or 3.13: https://www.python.org/downloads/"
    exit 1
  fi
  echo "Setting up. This happens once."
  rm -rf .venv
  "$PY" -m venv .venv
  .venv/bin/python -m pip install -q --disable-pip-version-check --no-deps -r requirements.txt
  .venv/bin/python setup_models.py
  touch .venv/.ready
fi
exec .venv/bin/python server.py "$@"
