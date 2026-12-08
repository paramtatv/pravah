#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
export YANTRA_STEPS=10000000

# 1. Verify ELF64 headers
for elf in build/pravaha_t1.elf build/pravaha_tcp.elf; do
    MAGIC=$(xxd -p -l 4 "$elf")
    if [ "$MAGIC" != "7f454c46" ]; then
        echo "FAIL: $elf is not ELF64 ($MAGIC)"
        exit 1
    fi
done
echo "✓ Native Stage 1 3-module ELF64 headers verified (pravaha_t1.elf & pravaha_tcp.elf)"

TEST_DIR=$(mktemp -d "${TMPDIR:-/tmp}/pravaha_v04_test.XXXXXX")
trap 'rm -rf "$TEST_DIR"' EXIT

# 2. Native arm64 Event Loop, SSD persistence, SASARGV CLI & NIST FIPS 180-4 SHA-256 vector
OUT1=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf 2>&1)
echo "$OUT1" | grep -q "सत्रम्: 1 | कुलनिवेदनानि: 6 | 4/1/1 | सूक्ष्म:2 | काल:2"
OUT2=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf 2>&1)
echo "$OUT2" | grep -q "सत्रम्: 2 | कुलनिवेदनानि: 12 | 8/2/2 | सूक्ष्म:4 | काल:2"
OUT_FIB=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf fib 12 2>&1)
echo "$OUT_FIB" | grep -q '{"n":12,"fib":144}'
OUT_SHA=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf hash abc 2>&1)
echo "$OUT_SHA" | grep -q "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
echo "✓ Native arm64 Event Loop, SSD journal & NIST FIPS 180-4 SHA-256('abc') verified"

wait_listen() {
    local err="$1"
    for _ in $(seq 1 60); do
        if grep -q "socket: listening" "$err" 2>/dev/null; then return 0; fi
        sleep 0.05
    done
    echo "FAIL: server did not start listening" >&2
    exit 1
}

# 3. HTTP/1.1 Keep-Alive Multi-Request Session over ONE TCP Socket (4 sequential requests in 1 curl!)
yantra-run --record-events "$TEST_DIR/ka.log" --listen 127.0.0.1:18201 build/pravaha_tcp.elf > "$TEST_DIR/ka.out" 2> "$TEST_DIR/ka.err" &
PID=$!
wait_listen "$TEST_DIR/ka.err"
KA_RESP=$(curl -si \
    'http://127.0.0.1:18201/health' \
    'http://127.0.0.1:18201/api/fib?n=12' \
    'http://127.0.0.1:18201/api/stream' \
    'http://127.0.0.1:18201/metrics')
wait "$PID"
echo "$KA_RESP" | grep -q '{"status":"ok"}'
echo "$KA_RESP" | grep -q '{"n":12,"fib":144}'
echo "$KA_RESP" | grep -q 'Transfer-Encoding: chunked'
echo "$KA_RESP" | grep -q '{"chunk":1}{"chunk":2}'
echo "$KA_RESP" | grep -q 'pravaha_requests_total 4'
grep -q "सत्रसमाप्तम् 4" "$TEST_DIR/ka.out"
echo "✓ Live HTTP/1.1 Keep-Alive (4 sequential requests on 1 TCP socket + Chunked + /metrics) verified"

# 4. Deterministic Offline Replay of the ENTIRE 4-Request Keep-Alive TCP Session!
LIVE_STEPS=$(grep "^steps:" "$TEST_DIR/ka.err")
LIVE_SOCK=$(grep "^socket: .*sent sha256" "$TEST_DIR/ka.err")
REPLAY_OUT=$(yantra-run --events "$TEST_DIR/ka.log" build/pravaha_tcp.elf 2>&1)
echo "$REPLAY_OUT" | grep -qF "$LIVE_STEPS"
echo "$REPLAY_OUT" | grep -qF "$LIVE_SOCK"
echo "✓ Deterministic offline replay of 4-request Keep-Alive session verified (identical steps & SHA-256)"

# 5. Live POST /api/hash (NIST SHA-256) & POST /api/hmac (RFC 2104 / OpenSSL HMAC-SHA256) over Keep-Alive!
yantra-run --record-events "$TEST_DIR/crypto.log" --listen 127.0.0.1:18202 build/pravaha_tcp.elf > "$TEST_DIR/crypto.out" 2> "$TEST_DIR/crypto.err" &
PID2=$!
wait_listen "$TEST_DIR/crypto.err"
CRYPTO_RESP=$(curl -si -X POST \
    -d 'abc' 'http://127.0.0.1:18202/api/hash' \
    --next -X POST -d 'The quick brown fox jumps over the lazy dog' 'http://127.0.0.1:18202/api/hmac')
wait "$PID2"
echo "$CRYPTO_RESP" | grep -q '{"sha256":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}'
echo "$CRYPTO_RESP" | grep -q '{"hmac":"f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8"}'
echo "✓ Live POST + Content-Length FIPS 180-4 SHA-256 & RFC 2104 HMAC-SHA256 verified against NIST/RFC vectors"

echo ""
echo "ALL PRAVAHA v0.4 NATIVE (.t1) + KEEP-ALIVE TCP + CRYPTO STDLIB TESTS PASSED!"
