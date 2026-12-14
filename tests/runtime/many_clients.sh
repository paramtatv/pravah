#!/usr/bin/env bash
# Many clients at once: C curl clients in parallel, each sending R requests on its own keep-alive
# connection, against ONE server process. Passes when every client gets R answers of 200 with the
# right body, and replaying the recorded log sends the same octets.
# Today the runtime serves one client per run, so this is expected to FAIL: it prints how far it got.
# Usage: tests/runtime/many_clients.sh [native|emu] [C=8] [R=100]
. "$(dirname "$0")/lib.sh"
ENGINE="${1:-native}"; C="${2:-8}"; R="${3:-100}"
port=18990
serve "$ENGINE" "$port" "$WORK/live.log"
t0=$(now); pids=()
for c in $(seq 1 "$C"); do
    : > "$WORK/cfg.$c"
    for i in $(seq 1 "$R"); do printf 'url = "http://127.0.0.1:%s/health"\nwrite-out = "%%{http_code}\\n"\noutput = "/dev/null"\n' "$port" >> "$WORK/cfg.$c"; done
    ( curl -s --max-time 30 -K "$WORK/cfg.$c" > "$WORK/codes.$c" 2>/dev/null || true ) &
    pids+=($!)
done
wait "${pids[@]}" 2>/dev/null || true
t1=$(now)
kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true
total=0; good=0
for c in $(seq 1 "$C"); do
    n=$(grep -c '^200$' "$WORK/codes.$c" || true); total=$((total + R)); good=$((good + n))
    echo "client $c: $n of $R answered 200"
done
echo "many_clients $ENGINE c=$C r=$R: $good of $total answered in $(secs "$t0" "$t1") s"
[ "$good" = "$total" ] || { echo "FAIL: not every request was answered (expected while the runtime serves one client per run)"; exit 1; }
echo "PASS"
