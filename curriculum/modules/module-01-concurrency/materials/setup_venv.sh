#!/usr/bin/env bash
# Create an isolated virtual environment for the Module 1 lab scripts.
# Students MUST run this instead of installing packages into their system
# Python. Usage:  ./setup_venv.sh
set -euo pipefail

VENV_DIR=".venv"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "ERROR: $PYTHON_BIN not found. Install Python 3.11+ first." >&2
    exit 1
fi

"$PYTHON_BIN" - <<'PY'
import sys
if sys.version_info < (3, 11):
    sys.exit(f"ERROR: Python 3.11+ required, found {sys.version.split()[0]}")
print(f"Using {sys.executable} ({sys.version.split()[0]})")
PY

if [ ! -d "$VENV_DIR" ]; then
    if ! "$PYTHON_BIN" -m venv "$VENV_DIR" 2>/dev/null; then
        echo "ERROR: could not create the virtual environment." >&2
        echo "On Ubuntu/Debian install the venv support package first:" >&2
        echo "    sudo apt-get install -y python3-venv" >&2
        echo "then re-run this script." >&2
        exit 1
    fi
    echo "Created $VENV_DIR"
else
    echo "$VENV_DIR already exists — reusing it"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip >/dev/null
"$VENV_DIR/bin/python" -m pip install -r requirements.txt

echo
echo "Done. Activate with:  source $VENV_DIR/bin/activate"
echo "On Windows (PowerShell):  $VENV_DIR\\Scripts\\Activate.ps1"
