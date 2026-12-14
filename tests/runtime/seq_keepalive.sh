#!/usr/bin/env bash
# N sequential GET /health on ONE keep-alive connection from one curl (Pravaha serves one client).
# Usage: tests/runtime/seq_keepalive.sh [native|emu] [N=5000] [runs=3]
# Checks: the octets sent have the expected SHA-256 (N=5000: the same as data/health5000.events.gz).
. "$(dirname "$0")/lib.sh"
ENGINE="${1:-native}"; N="${2:-5000}"; RUNS="${3:-3}"
EXPECT_5000=7ce95e908b6617f217dbe7a8748da7199220b421c5b8e02aa3a8a7babd961a3d
port=18900
for r in $(seq 1 "$RUNS"); do
    port=$((port + 1))
    curl_config "$N" "http://127.0.0.1:$port/health" "$WORK/cfg"
    serve "$ENGINE" "$port" "$WORK/live.$port.log"
    t0=$(now); curl -s -K "$WORK/cfg"; t1=$(now)
    wait "$SERVER_PID" || true
    sha=$(sent_sha "$WORK/serve.$port.err")
    ok=ok; if [ "$N" = 5000 ] && [ "$sha" != "$EXPECT_5000" ]; then ok="WRONG OCTETS SENT"; fi
    echo "seq_keepalive $ENGINE n=$N run=$r: $(secs "$t0" "$t1") s  sent sha256 ${sha:0:16}  $ok"
    [ "$ok" = ok ] || exit 1
done
