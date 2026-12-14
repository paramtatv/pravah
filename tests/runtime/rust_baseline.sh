#!/usr/bin/env bash
# The same client (seq_keepalive's N sequential GET /health on one connection) against two Rust
# servers, as a yardstick: rust/stdsrv (std only, one thread, blocking, one client at a time, the
# same shape as Pravaha's server) and rust/axumsrv (axum 0.7 + tokio). Needs cargo.
# Usage: tests/runtime/rust_baseline.sh [N=5000] [runs=3]
. "$(dirname "$0")/lib.sh"
N="${1:-5000}"; RUNS="${2:-3}"
for s in stdsrv axumsrv; do (cd tests/runtime/rust/$s && cargo build --release -q --target-dir "$WORK/target-$s"); done
port=19100
for r in $(seq 1 "$RUNS"); do
    for s in stdsrv axumsrv; do
        port=$((port + 1))
        curl_config "$N" "http://127.0.0.1:$port/health" "$WORK/cfg"
        "$WORK/target-$s/release/$s" "127.0.0.1:$port" 2> "$WORK/$s.err" & pid=$!
        for _ in $(seq 1 100); do grep -q listening "$WORK/$s.err" 2>/dev/null && break; sleep 0.05; done
        t0=$(now); curl -s -K "$WORK/cfg"; t1=$(now)
        rss=$( (ps -o rss= -p "$pid" || true) | awk '{printf "%.1f", $1/1024}')
        kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true
        echo "rust $s n=$N run=$r: $(secs "$t0" "$t1") s  rss ${rss} MB"
    done
done
