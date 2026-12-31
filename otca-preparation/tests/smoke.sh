#!/usr/bin/env bash
# Run all positive and negative checks in a disposable working directory.
set -Eeuo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
WORK=$(mktemp -d "${TMPDIR:-/tmp}/otca-kc01.XXXXXX")
cp "$ROOT/kc-01-context-propagation/assets/"* "$WORK/"
cd "$WORK"
cleanup() {
    local status=$?
    if [[ $status -ne 0 ]]; then
        for logfile in .state/*.log; do
            [[ -f "$logfile" ]] && { echo "--- $logfile"; tail -n 30 "$logfile"; } || true
        done
    fi
    bash lab.sh stop || true
    cd /
    rm -rf -- "$WORK"
}
trap cleanup EXIT
if [[ "${1:-}" == --direct ]]; then
    export KC01_PYTHON=${KC01_PYTHON:-$(command -v python3)}
    "$KC01_PYTHON" -c 'import importlib.metadata as m; assert m.version("opentelemetry-sdk") == "1.42.1"; assert m.version("opentelemetry-exporter-otlp-proto-http") == "1.42.1"'
    mkdir -p .state/starter
    cp service_a.py service_b.py .state/starter/
    bash lab.sh start-direct
    PYTHON=$KC01_PYTHON
elif [[ -z "${1:-}" ]]; then
    unset KC01_PYTHON
    bash setup.sh
    PYTHON=.venv/bin/python
else
    echo 'Usage: bash tests/smoke.sh [--direct]' >&2; exit 2
fi
expect_failure() {
    if "$PYTHON" verify.py "$1"; then
        echo "ERROR: step $1 passed before its required repair." >&2; exit 1
    fi
}
"$PYTHON" verify.py 1
for step in 2 3 4 5; do
    expect_failure "$step"
    "$PYTHON" apply_solution.py "$step"
    bash lab.sh restart
    "$PYTHON" verify.py "$step"
done
for step in 2 3 4 5; do "$PYTHON" verify.py "$step"; done
"$PYTHON" quiz.py --answers AAAAAAAAAA >/dev/null
expect_failure 6
# Derive the answer key from the quiz rather than duplicate it.
ANSWERS=$("$PYTHON" -c 'from quiz import QUESTIONS; print("".join(q[2] for q in QUESTIONS))')
"$PYTHON" quiz.py --answers "$ANSWERS" >/dev/null
"$PYTHON" verify.py 6
bash lab.sh reset
"$PYTHON" verify.py 1
expect_failure 6
printf '\nAll smoke checks passed.\n'
