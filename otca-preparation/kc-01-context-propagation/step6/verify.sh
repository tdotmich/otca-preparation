#!/usr/bin/env bash
set -euo pipefail
ROOT=/opt/otca-kc01
if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
    echo "Run bash $ROOT/setup.sh first."
    exit 1
fi
exec "$ROOT/.venv/bin/python" "$ROOT/verify.py" 6
