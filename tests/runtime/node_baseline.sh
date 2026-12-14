#!/usr/bin/env bash
# The same client (seq_keepalive's N sequential GET /health on one connection) against a Node.js
# node:http server (node/server.js), as a yardstick. Needs node.
# Usage: tests/runtime/node_baseline.sh [N=5000] [runs=3]
. "$(dirname "$0")/lib.sh"
N="${1:-5000}"; RUNS="${2:-3}"
port=19200
for r in $(seq 1 "$RUNS"); do
    port=$((port + 1))
    curl_config "$N" "http://127.0.0.1:$port/health" "$WORK/cfg"
    node tests/runtime/node/server.js "127.0.0.1:$port" 2> "$WORK/node.err" & pid=$!
    for _ in $(seq 1 100); do grep -q listening "$WORK/node.err" 2>/dev/null && break; sleep 0.05; done
    t0=$(now); curl -s -K "$WORK/cfg"; t1=$(now)
    rss=$( (ps -o rss= -p "$pid" || true) | awk '{printf "%.1f", $1/1024}')
    kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true
    echo "node $(node --version) n=$N run=$r: $(secs "$t0" "$t1") s  rss ${rss} MB"
done
