#!/usr/bin/env bash
set -Eeuo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
STATE="$ROOT/.state"
PYTHON=${KC01_PYTHON:-"$ROOT/.venv/bin/python"}
CONTAINER=otca-kc01-collector
IMAGE=otel/opentelemetry-collector:0.128.0
mkdir -p "$STATE"

wait_http() {
    local port=$1
    for attempt in {1..50}; do
        if curl -fsS --max-time 1 "http://127.0.0.1:$port/health" >/dev/null 2>&1; then return 0; fi
        sleep 0.2
    done
    echo "Service on port $port is not ready. See $STATE/*.log" >&2
    return 1
}
stop_process() {
    local name=$1 pid command_line
    if [[ -f "$STATE/$name.pid" ]]; then
        read -r pid < "$STATE/$name.pid"
        if [[ "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
            command_line=$(ps -p "$pid" -o args= || true)
            if [[ "$command_line" == *"$ROOT/$name.py"* ]]; then
                kill "$pid" 2>/dev/null || true
                for attempt in {1..30}; do
                    if ! kill -0 "$pid" 2>/dev/null || [[ $(ps -p "$pid" -o stat= || true) == Z* ]]; then break; fi
                    sleep 0.1
                done
            fi
        fi
        rm -f "$STATE/$name.pid"
    fi
}
start_process() {
    local name=$1 port=$2
    stop_process "$name"
    if curl -fsS --max-time 1 "http://127.0.0.1:$port/health" >/dev/null 2>&1; then
        echo "Port $port already in use; refusing to reuse an unknown process." >&2; return 1
    fi
    nohup env OTEL_PROPAGATORS=tracecontext,baggage \
        KC01_OTLP_ENDPOINT="$ENDPOINT" "$PYTHON" -u "$ROOT/$name.py" \
        > "$STATE/$name.log" 2>&1 < /dev/null &
    echo "$!" > "$STATE/$name.pid"
    wait_http "$port"
}
read_mode() {
    MODE=$(cat "$STATE/mode" 2>/dev/null || echo collector)
    if [[ "$MODE" == direct ]]; then
        ENDPOINT=http://127.0.0.1:8766/v1/traces
    else
        ENDPOINT=http://127.0.0.1:4318/v1/traces
    fi
}
stop_collector() {
    if command -v docker >/dev/null && docker inspect "$CONTAINER" >/dev/null 2>&1; then
        local owner
        owner=$(docker inspect --format '{{index .Config.Labels "otca.kc01.root"}}' "$CONTAINER")
        if [[ "$owner" != "$ROOT" ]]; then
            echo "Container $CONTAINER belongs to a different lab directory; not removing it." >&2; return 1
        fi
        docker rm -f "$CONTAINER" >/dev/null
    fi
}
start_collector() {
    docker info >/dev/null
    stop_collector
    docker run -d --name "$CONTAINER" --label "otca.kc01.root=$ROOT" --network host \
        -v "$ROOT/collector.yaml:/etc/otelcol/config.yaml:ro" \
        "$IMAGE" --config=/etc/otelcol/config.yaml >/dev/null
    # Send an empty, valid OTLP Protobuf request to verify receiver readiness.
    for attempt in {1..40}; do
        if curl -fsS --max-time 1 -X POST -H 'Content-Type: application/x-protobuf' \
            --data-binary '' "$ENDPOINT" >/dev/null 2>&1; then return 0; fi
        sleep 0.5
    done
    docker logs "$CONTAINER" >&2 || true
    echo "Collector receiver did not become ready." >&2; return 1
}
start_apps() {
    start_process service_b 8765
    start_process service_a 8764
}
case "${1:-status}" in
    start|start-direct)
        [[ -x "$PYTHON" ]] || { echo "Run bash $ROOT/setup.sh first" >&2; exit 1; }
        if [[ ${1} == start-direct ]]; then echo direct > "$STATE/mode"; else echo collector > "$STATE/mode"; fi
        read_mode
        stop_process service_a; stop_process service_b
        start_process capture 8766
        if [[ "$MODE" == collector ]]; then start_collector; fi
        start_apps
        echo "KC-01 ready ($MODE mode)."
        ;;
    restart)
        read_mode
        wait_http 8766
        start_apps
        echo "Applications restarted; capture buffer retained."
        ;;
    status)
        read_mode
        echo "Mode: $MODE"
        for port in 8764 8765 8766; do
            echo -n "$port: "; curl -fsS --max-time 1 "http://127.0.0.1:$port/health" || true; echo
        done
        if [[ "$MODE" == collector ]]; then docker ps -a --filter "name=^/${CONTAINER}$" || true; fi
        ;;
    stop)
        read_mode
        stop_process service_a; stop_process service_b; stop_process capture
        if [[ "$MODE" == collector ]]; then stop_collector; fi
        ;;
    reset)
        [[ -f "$STATE/starter/service_a.py" && -f "$STATE/starter/service_b.py" ]] || { echo 'No starter backup; run setup first.'; exit 1; }
        cp "$STATE/starter/service_a.py" "$STATE/starter/service_b.py" "$ROOT/"
        rm -f "$STATE/quiz-result.json"
        bash "$ROOT/lab.sh" restart
        ;;
    *) echo "Usage: $0 {start|restart|status|stop|reset}" >&2; exit 2 ;;
esac
