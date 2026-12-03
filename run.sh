#!/usr/bin/env bash
# Start DAPPP (macOS / Linux).
# The first run creates the .venv virtual environment and installs dependencies.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

if ! "$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    echo "DAPPP needs Python 3.11 or newer (found: $("$PYTHON" --version 2>&1))."
    echo "Install it with: brew install python@3.12"
    exit 1
fi

if [ ! -d .venv ]; then
    echo "Creating virtual environment .venv ..."
    "$PYTHON" -m venv .venv
fi

# Reinstall dependencies only when requirements.txt changed.
if [ ! -f .venv/.installed ] || [ requirements.txt -nt .venv/.installed ]; then
    echo "Installing dependencies ..."
    .venv/bin/python -m pip install --quiet --upgrade pip
    .venv/bin/python -m pip install --quiet -r requirements.txt
    touch .venv/.installed
fi

exec .venv/bin/python -m dappp "$@"
