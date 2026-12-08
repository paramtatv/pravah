#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

# 1. Verify ELF64 headers for both native arm64 runtime and TCP HTTP/1.1 server
for elf in build/pravaha_t1.elf build/pravaha_tcp.elf; do
    MAGIC=$(xxd -p -l 4 "$elf")
    if [ "$MAGIC" != "7f454c46" ]; then
        echo "FAIL: $elf is not ELF64 ($MAGIC)"
        exit 1
    fi
done
echo "✓ Native Stage 1 ELF64 headers verified (pravaha_t1.elf & pravaha_tcp.elf)"

TEST_DIR=$(mktemp -d "${TMPDIR:-/tmp}/pravaha_v03_test.XXXXXX")
trap 'rm -rf "$TEST_DIR"' EXIT

# 2. Native arm64 Event Loop: Session 1 + Session 2 SSD persistence + SASARGV CLI
OUT1=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf 2>&1)
echo "$OUT1" | grep -q "सूक्ष्मकार्यम् 1 | 108"
echo "$OUT1" | grep -q "200 | फिबोनैकी | 55"
echo "$OUT1" | grep -q "सत्रम्: 1 | कुलनिवेदनानि: 6 | 4/1/1 | सूक्ष्म:2 | काल:2"
[ -s "$TEST_DIR/प्रवाहलेखः" ]

OUT2=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf 2>&1)
echo "$OUT2" | grep -q "सत्रम्: 2 | कुलनिवेदनानि: 12 | 8/2/2 | सूक्ष्म:4 | काल:2"

OUT3=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf fib 12 2>&1)
echo "$OUT3" | grep -q 'HTTP/1.1 200 OK'
echo "$OUT3" | grep -q '{"n":12,"fib":144}'

OUT4=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf stats 2>&1)
echo "$OUT4" | grep -q "सत्रम्: 2 | कुलनिवेदनानि: 12"
echo "✓ Native arm64 Event Loop, SSD persistence & SASARGV CLI (fib 12, stats) verified"

# 3. Real Live Loopback TCP HTTP/1.1 Server (pure Sassembly — zero Python!) + Deterministic Replay
run_tcp_case() {
    local port="$1"
    local path="$2"
    local hdr="$3"
    local expect_status="$4"
    local expect_body="$5"
    local log="$TEST_DIR/live_${port}.log"
    local out="$TEST_DIR/live_${port}.out"
    local err="$TEST_DIR/live_${port}.err"

    yantra-run --record-events "$log" --listen "127.0.0.1:${port}" build/pravaha_tcp.elf > "$out" 2> "$err" &
    local pid=$!
    for _ in $(seq 1 40); do
        if grep -q "socket: listening" "$err" 2>/dev/null; then break; fi
        sleep 0.05
    done
    local resp
    if [ -n "$hdr" ]; then
        resp=$(curl -si -H "$hdr" "http://127.0.0.1:${port}${path}")
    else
        resp=$(curl -si "http://127.0.0.1:${port}${path}")
    fi
    wait "$pid"
    echo "$resp" | grep -q "HTTP/1.1 ${expect_status}"
    echo "$resp" | grep -q "$expect_body"
}

run_tcp_case 18101 "/api/fib?n=12" "" "200 OK" '{"n":12,"fib":144}'
run_tcp_case 18102 "/api/secret" "" "401 Unauth" '{"error":"unauth"}'
run_tcp_case 18103 "/api/secret" "X-Auth: 108" "200 OK" '{"auth":"ok","token":108}'
run_tcp_case 18104 "/unknown" "" "404 Not" '{"error":"not_found"}'
echo "✓ Live TCP HTTP/1.1 curl tests verified (200 /api/fib?n=12, 401/200 Auth Middleware, 404)"

# 4. Deterministic Offline Replay (zero network, identical steps & sent SHA-256!)
LIVE_STEPS=$(grep "^steps:" "$TEST_DIR/live_18101.err")
LIVE_SOCK=$(grep "^socket: .*sent sha256" "$TEST_DIR/live_18101.err")
REPLAY_OUT=$(yantra-run --events "$TEST_DIR/live_18101.log" build/pravaha_tcp.elf 2>&1)
echo "$REPLAY_OUT" | grep -qF "$LIVE_STEPS"
echo "$REPLAY_OUT" | grep -qF "$LIVE_SOCK"
echo "✓ Deterministic offline replay verified (identical instruction count & response SHA-256)"

echo ""
echo "ALL PRAVAHA v0.3 NATIVE (.t1) + LIVE TCP HTTP/1.1 TESTS PASSED!"
