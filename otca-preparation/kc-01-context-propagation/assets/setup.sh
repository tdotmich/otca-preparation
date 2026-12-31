#!/usr/bin/env bash
set -Eeuo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$ROOT"
command -v docker >/dev/null || { echo 'Docker is required. Select the Killercoda ubuntu environment.' >&2; exit 1; }
command -v curl >/dev/null || { echo 'curl is required.' >&2; exit 1; }
docker info >/dev/null || { echo 'Docker daemon is not ready.' >&2; exit 1; }
mkdir -p .state/starter
for source in service_a.py service_b.py; do
    [[ -e ".state/starter/$source" ]] || cp "$source" ".state/starter/$source"
done
if [[ ! -x .venv/bin/python ]] || ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
    if ! python3 -m venv .venv; then
        if [[ $(id -u) != 0 ]]; then echo 'Install python3-venv and retry.' >&2; exit 1; fi
        apt-get update && apt-get install -y python3-venv
        python3 -m venv .venv
    fi
fi
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
.venv/bin/python -m pip check
chmod +x lab.sh
bash lab.sh start
