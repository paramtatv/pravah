#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
export YANTRA_STEPS=100000000

# Which engine serves the socket device:
#   default                      native: sassembly-run on PATH, or PRAVAHA_NATIVE_RUN=<path>. It must take
#                                the socket flags (--record-events LOG --listen ADDR, and --events LOG), as
#                                v1.2.2's does. No emulator at all.
#   PRAVAHA_ENGINE=emu           yantra-run (the emulator); the replay check then compares step counts too
case "${PRAVAHA_ENGINE:-native}" in
    native) NATIVE_RUN="${PRAVAHA_NATIVE_RUN:-sassembly-run}"
            # v1.2.1 and older refuse the flags ("the package has no yantra-run flags")
            probe=$("$NATIVE_RUN" --events /nonexistent/pravaha-probe.log /nonexistent/pravaha-probe.elf 2>&1 || true)
            if ! command -v "$NATIVE_RUN" > /dev/null || grep -q "no yantra-run flags" <<< "$probe"; then
                echo "✗ $NATIVE_RUN cannot serve the socket device natively: it needs the socket flags of Sassembly v1.2.2 or later."
                echo "  It said: $probe"
                echo "  Point PRAVAHA_NATIVE_RUN at a v1.2.2 sassembly-run, or run under the emulator with PRAVAHA_ENGINE=emu."
                exit 1
            fi ;;
    emu)    NATIVE_RUN="" ;;
    *)      echo "✗ PRAVAHA_ENGINE must be native or emu, not '${PRAVAHA_ENGINE}'"; exit 1 ;;
esac
live() {    # live <files dir or ""> <log> <port> <elf>
    if [ -n "$NATIVE_RUN" ]; then
        if [ -n "$1" ]; then YANTRA_FILES="$1" "$NATIVE_RUN" --record-events "$2" --listen "127.0.0.1:$3" "$4"
        else "$NATIVE_RUN" --record-events "$2" --listen "127.0.0.1:$3" "$4"; fi
    else
        if [ -n "$1" ]; then yantra-run --files "$1" --record-events "$2" --listen "127.0.0.1:$3" "$4"
        else yantra-run --record-events "$2" --listen "127.0.0.1:$3" "$4"; fi
    fi
}
replay() {  # replay <files dir or ""> <log> <elf>
    if [ -n "$NATIVE_RUN" ]; then
        if [ -n "$1" ]; then YANTRA_FILES="$1" "$NATIVE_RUN" --events "$2" "$3"
        else "$NATIVE_RUN" --events "$2" "$3"; fi
    else
        if [ -n "$1" ]; then yantra-run --files "$1" --events "$2" "$3"
        else yantra-run --events "$2" "$3"; fi
    fi
}
same_run() {  # same_run <live stderr file> <replay output>: same octets sent; under the emulator, same step count too
    local sock steps
    sock=$(grep -a "^socket: .*sent sha256" "$1")
    grep -a -qF "$sock" <<< "$2"
    if [ -z "$NATIVE_RUN" ]; then
        steps=$(grep -a "^steps:" "$1")
        grep -a -qF "$steps" <<< "$2"
    fi
}
if [ -n "$NATIVE_RUN" ]; then ENGINE="native ($NATIVE_RUN)"; else ENGINE="yantra-run (emulator)"; fi
echo "Socket engine: $ENGINE"

# 1. Verify ELF64 headers
for elf in build/pravaha_t1.elf build/pravaha_tcp.elf; do
    MAGIC=$(xxd -p -l 4 "$elf")
    if [ "$MAGIC" != "7f454c46" ]; then
        echo "FAIL: $elf is not ELF64 ($MAGIC)"
        exit 1
    fi
done
echo "✓ ELF64 headers verified (pravaha_t1.elf & pravaha_tcp.elf, built from src/ by sassembly-build)"

TEST_DIR=$(mktemp -d "${TMPDIR:-/tmp}/pravaha_v06_test.XXXXXX")
trap 'rm -rf "$TEST_DIR"' EXIT

# 2. Event-loop demo, SHA-256 (FIPS 180-4 "abc" vector), HMAC-SHA256 (RFC 4231 test case 2) & parser fuzzer
OUT1=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf 2>&1)
grep -q "सत्रम्: 1 | कुलनिवेदनानि: 6 | 4/1/1 | सूक्ष्म:2 | काल:2" <<< "$OUT1"
OUT_SHA=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf hash abc 2>&1)
grep -q "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad" <<< "$OUT_SHA"
OUT_HMAC=$(sassembly-run build/pravaha_t1.elf hmac Jefe "what do ya want for nothing?" 2>&1)
grep -q "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843" <<< "$OUT_HMAC"
OUT_FUZZ=$(YANTRA_FILES="$TEST_DIR" sassembly-run build/pravaha_t1.elf fuzz 2>&1)
grep -q "प्रहारपरीक्षा | कुलम् 100 | बाधिताः 25" <<< "$OUT_FUZZ"
echo "✓ Event-loop demo, SHA-256 & HMAC-SHA256 published test vectors, 100-case parser fuzzer (25/25 traversal paths refused) verified"

wait_listen() {
    local err="$1"
    # up to 30 s: the first native run of an image translates it before it can bind
    for _ in $(seq 1 600); do
        if grep -q "socket: listening" "$err" 2>/dev/null; then return 0; fi
        sleep 0.05
    done
    echo "FAIL: server did not start listening (is the port already in use?). Its stderr:" >&2
    cat "$err" >&2 || true
    exit 1
}

# Everything the server sends on fd 3 until it closes the connection. Gives up after 10 s and says so:
# on the native engine a client has sometimes never seen the close after a response that ends the
# connection (the 413 / 501 / 431 cases; never under the emulator, and not reproduced since). If it
# happens again, the processes and loopback sockets found at that moment are printed.
read_fd3() {
    cat <&3 &
    local cp=$!
    ( sleep 10
      { echo "--- no close after 10 s; processes and loopback sockets at that moment:"
        ps -axo pid,ppid,stat,etime,command | grep -i 'image\.native\|sassembly-run\|yantra-run' | grep -v grep
        lsof -nP -iTCP@127.0.0.1 2>/dev/null | grep ':183[0-9][0-9]'; } >&2
      kill "$cp" ) >/dev/null 2>&1 &
    local wp=$!
    local rc=0
    wait "$cp" 2>/dev/null || rc=$?
    # 143: the watchdog ended it. Any other failure is a reset after the response, which is a close.
    if [ "$rc" = 143 ]; then
        echo "⚠ the connection was not closed within 10 s of the response (checking what did arrive)" >&2
    fi
    kill "$wp" 2>/dev/null || true
}

# Status codes of every response, in order, as one line: "200 200 429 ..."
codes() { printf '%s\n' "$1" | grep -a -o 'HTTP/1\.1 [0-9][0-9][0-9]' | awk '{printf "%s%s", sep, $2; sep=" "}'; }
expect_codes() {
    local got; got=$(codes "$1")
    if [ "$got" != "$2" ]; then
        echo "FAIL: $3" >&2; echo "  expected: $2" >&2; echo "  got:      $got" >&2
        exit 1
    fi
}

# Request signature, computed by Pravaha's own HMAC-SHA256 (checked above against RFC 4231):
#   HMAC(key, "<METHOD> <target>" LF <X-Seq> LF <body>)
SIGN_KEY='pravaha-test-key-0123456789'
sign() { sassembly-run build/pravaha_t1.elf hmac "$SIGN_KEY" "$1" 2>/dev/null; }

# 3. Rate limiter, circuit breaker and signed requests over one live keep-alive connection.
#    The data dir holds the signing key but NO KoshaDB files, so /api/db/* is a failing upstream.
printf '%s\n' "$SIGN_KEY" > "$TEST_DIR/प्रवाहकुञ्जी"
SIG1=$(sign $'GET /api/signed\n1\n')
SIG2=$(sign $'POST /api/signed?n=5\n2\nhello')
SIG3=$(sign $'GET /api/signed\n3\n')
live "$TEST_DIR" "$TEST_DIR/res.log" 18301 build/pravaha_tcp.elf > "$TEST_DIR/res.out" 2> "$TEST_DIR/res.err" &
PID=$!
wait_listen "$TEST_DIR/res.err"
U='http://127.0.0.1:18301'
RES_RESP=$(curl -si \
    "$U/api/limited" "$U/api/limited" "$U/api/limited" "$U/api/limited" "$U/api/limited" \
    "$U/api/db/status" "$U/api/db/status" \
    "$U/api/limited" \
    "$U/api/db/row?id=102" "$U/api/db/status" "$U/api/db/status" \
    "$U/api/cb/status" \
    "$U/api/db/status" "$U/api/db/status" \
    "$U/api/signed" \
    --next -si -H "X-Sig: ${SIG1}" -H 'X-Seq: 1' "$U/api/signed" \
    --next -si -H "X-Sig: ${SIG1}" -H 'X-Seq: 1' "$U/api/signed" \
    --next -si -H "X-Sig: ${SIG2}" -H 'X-Seq: 2' -d 'hello' "$U/api/signed?n=5" \
    --next -si -H "X-Sig: ${SIG2}" -H 'X-Seq: 4' -d 'hello' "$U/api/signed?n=5" \
    --next -si -H "X-Sig: ${SIG3}" -H 'X-Seq: 3' "$U/api/signed?admin=1" \
    --next -si -H "X-Sig: ${SIG3}" -H 'X-Seq: 3' -d 'tampered' "$U/api/signed" \
    --next -si -H "X-Sig: ${SIG3}" -H 'X-Seq: 3' "$U/api/signed")
wait "$PID"
#  1-5   bucket of 4 drains, 5th is refused          200 200 200 200 429
#  6-7   two catalog faults open the breaker         502 502
#  8     8th request served: one token has returned  200
#  9-11  breaker OPEN fast-fails three calls         503 503 503
#  12    /api/cb/status reports state 1, faults 2    200
#  13    HALF-OPEN trial reaches the disk, fails     502
#  14    OPEN again                                  503
#  15    no signature                                401
#  16    valid signature, seq 1                      200
#  17    same request replayed                       401
#  18    valid POST with body, seq 2                 200
#  19    seq changed, signature not                  401
#  20    target changed, signature not               401
#  21    method/body changed, signature not          401
#  22    the untampered seq-3 request                200
expect_codes "$RES_RESP" "200 200 200 200 429 502 502 200 503 503 503 200 502 503 401 200 401 200 401 401 401 200" \
    "rate limiter / circuit breaker / signed-request sequence"
grep -a -q '{"rate":429}' <<< "$RES_RESP"
grep -a -q '{"db":502}' <<< "$RES_RESP"
grep -a -q '{"cb":503}' <<< "$RES_RESP"
grep -a -q '{"state":1,"faults":2}' <<< "$RES_RESP"
grep -a -q '{"sig":401}' <<< "$RES_RESP"
grep -a -q '{"sig":"ok"}' <<< "$RES_RESP"
echo "✓ Live keep-alive session verified (22 reqs): bucket drains then refills, breaker opens/half-opens on real bridge faults, signed requests refuse replay and tampering"

# 3b. Without a key file the signed route is unavailable (no built-in default key)
NOKEY_DIR="$TEST_DIR/nokey"; mkdir -p "$NOKEY_DIR"
live "$NOKEY_DIR" "$TEST_DIR/nokey.log" 18304 build/pravaha_tcp.elf > "$TEST_DIR/nokey.out" 2> "$TEST_DIR/nokey.err" &
PID4=$!
wait_listen "$TEST_DIR/nokey.err"
NOKEY_RESP=$(curl -si -H "X-Sig: ${SIG1}" -H 'X-Seq: 1' -H 'Connection: close' 'http://127.0.0.1:18304/api/signed')
wait "$PID4"
expect_codes "$NOKEY_RESP" "503" "signed route without a key file"
echo "✓ Signed route answers 503 when no key file (प्रवाहकुञ्जी) is present"

# 4. Deterministic offline replay of the 22-request session
REPLAY_OUT=$(replay "$TEST_DIR" "$TEST_DIR/res.log" build/pravaha_tcp.elf 2>&1)
same_run "$TEST_DIR/res.err" "$REPLAY_OUT"
echo "✓ Offline replay of the 22-request session verified (identical SHA-256 of sent octets; identical step count under the emulator)"

# 5. KoshaDB integration: bridge reads real KoshaDB pages, and the breaker recovers when the DB appears.
#    Needs a built KoshaDB (default ../kosha_db/build/kosha_t1.elf, override with KOSHA_ELF).
#    Set PRAVAHA_REQUIRE_KOSHA=1 to make its absence a failure instead of a skip.
KOSHA_ELF="${KOSHA_ELF:-../kosha_db/build/kosha_t1.elf}"
KOSHA_SKIPPED=0
if [ -f "$KOSHA_ELF" ]; then
    DB_SEED="$TEST_DIR/db_seed"; DB_DIR="$TEST_DIR/shared_db"
    mkdir -p "$DB_SEED" "$DB_DIR"
    # KoshaDB writes its demo database; newer KoshaDB builds need well over the default step budget
    if ! YANTRA_STEPS=4000000000 YANTRA_FILES="$DB_SEED" sassembly-run "$KOSHA_ELF" > "$TEST_DIR/kosha_seed.out" 2>&1 || [ ! -s "$DB_SEED/कोषसूची" ]; then
        echo "FAIL: $KOSHA_ELF did not write its database (its output follows)" >&2; tail -5 "$TEST_DIR/kosha_seed.out" >&2; exit 1
    fi

    live "$DB_DIR" "$TEST_DIR/db.log" 18302 build/pravaha_tcp.elf > "$TEST_DIR/db.out" 2> "$TEST_DIR/db.err" &
    PID2=$!
    wait_listen "$TEST_DIR/db.err"
    req() { printf 'GET %s HTTP/1.1\r\nHost: 127.0.0.1\r\n%s\r\n' "$1" "${2:-}"; }
    exec 3<>/dev/tcp/127.0.0.1/18302
    # Phase 1: the DB dir is empty -> 2 faults open the breaker, 3 calls fast-fail
    { req /api/db/status; req /api/db/status; req /api/db/status; req /api/db/status; req /api/db/status; } >&3
    for _ in $(seq 1 60); do
        if [ "$(grep -a -c 'स्थितिः' "$TEST_DIR/db.out" 2>/dev/null || true)" -ge 5 ]; then break; fi
        sleep 0.05
    done
    # The upstream comes back: KoshaDB's files appear in the shared dir
    cp "$DB_SEED"/* "$DB_DIR"/
    # Phase 2: HALF-OPEN trial succeeds -> CLOSED
    { req /api/db/status; req /api/cb/status; req '/api/db/row?id=102' $'Connection: close\r\n'; } >&3
    DB_RESP=$(read_fd3)
    exec 3<&- 3>&-
    wait "$PID2"
    expect_codes "$DB_RESP" "502 502 503 503 503 200 200 200" "breaker recovery against a real KoshaDB"
    grep -a -q '{"rows":3,"sum":75500,"crc":1}' <<< "$DB_RESP"
    grep -a -q '{"state":0,"faults":0}' <<< "$DB_RESP"
    grep -a -q '{"id":102,"val1":26500,"val2":1}' <<< "$DB_RESP"
    echo "✓ KoshaDB integration verified: CRC-32C pages read through the bridge; breaker OPEN -> HALF-OPEN -> CLOSED once the DB appears"

    # A larger directory, written by KoshaDB itself: 3,000 more rows over all 64 pages, two updates.
    # KoshaDB's bench inserts key 103+k with val1 = 10000 + 15k and val2 = 1 + k % 5 (k = 1..3000), so
    # the bridge must see 3,003 rows summing to 75,500 + 30,000,000 + 67,522,500 - 15,948 - 26,499.
    for args in "bench 3000" "update 500 7" "update 102 1"; do
        # shellcheck disable=SC2086
        YANTRA_STEPS=40000000000 YANTRA_FILES="$DB_SEED" sassembly-run "$KOSHA_ELF" $args > "$TEST_DIR/kosha_more.out" 2>&1 \
            || { echo "FAIL: KoshaDB '$args' failed" >&2; tail -5 "$TEST_DIR/kosha_more.out" >&2; exit 1; }
    done
    kosha_ask() {  # kosha_ask <dir> <port> <path>...: the bodies and codes of GETs on one connection
        # (a status scan of 3,003 rows, and a lookup that misses, read all 64 pages: about 36M instructions each)
        local dir=$1 port=$2 p last; shift 2
        YANTRA_STEPS=400000000 live "$dir" "$TEST_DIR/kosha_ask.log" "$port" build/pravaha_tcp.elf > /dev/null 2> "$TEST_DIR/kosha_ask.err" &
        local pid=$!
        wait_listen "$TEST_DIR/kosha_ask.err"
        exec 3<>/dev/tcp/127.0.0.1/"$port"
        for p in "$@"; do last=""; [ "$p" = "${*: -1}" ] && last=$'Connection: close\r\n'; req "$p" "$last"; done >&3
        read_fd3; exec 3<&- 3>&-
        wait "$pid"
    }
    DB_BIG="$TEST_DIR/kosha_big"; mkdir -p "$DB_BIG"; cp "$DB_SEED"/* "$DB_BIG"/
    BIG=$(kosha_ask "$DB_BIG" 18303 /api/db/status '/api/db/row?id=500' '/api/db/row?id=3103' '/api/db/row?id=102' '/api/db/row?id=99999')
    expect_codes "$BIG" "200 200 200 200 404" "a 3,003-row KoshaDB directory"
    grep -a -q '{"rows":3003,"sum":97555553,"crc":1}' <<< "$BIG"
    grep -a -q '{"id":500,"val1":7,"val2":3}' <<< "$BIG"
    grep -a -q '{"id":3103,"val1":55000,"val2":1}' <<< "$BIG"
    grep -a -q '{"id":102,"val1":1,"val2":1}' <<< "$BIG"
    # One flipped bit in an active page: a fault (502), as KoshaDB itself refuses the directory
    DB_BAD="$TEST_DIR/kosha_bad"; mkdir -p "$DB_BAD"; cp "$DB_SEED"/* "$DB_BAD"/
    python3 -c 'import sys; b = bytearray(open(sys.argv[1], "rb").read()); b[40] ^= 1; open(sys.argv[1], "wb").write(b)' "$DB_BAD/कोषपृष्ठम्२०"
    # (key 148 is on page 20 = 148 % 64; a key on an undamaged page is still answered)
    BAD=$(kosha_ask "$DB_BAD" 18304 /api/db/status '/api/db/row?id=148')
    expect_codes "$BAD" "502 502" "a KoshaDB directory with a damaged page"
    echo "✓ KoshaDB v0.9 format verified: 3,003 rows over 64 pages and two updates read as KoshaDB wrote them (format-2 manifest, about 47 rows a page, more than the old 32); a damaged page is a fault"

    # Recovery files: what a KoshaDB process leaves when it stops before its checkpoint, read as KoshaDB's
    # next start would (each expected answer below is what KoshaDB's own `recover` / `find` report).
    # (a) KoshaDB's crash-sim: insert 201 committed, insert 202 not, a torn tail. Key 201 is already in the
    #     table, so it then has two rows: both are counted, and its row route has no single answer (502).
    DB_CRASH="$TEST_DIR/kosha_crash"; mkdir -p "$DB_CRASH"; cp "$DB_SEED"/* "$DB_CRASH"/
    YANTRA_STEPS=40000000000 YANTRA_FILES="$DB_CRASH" sassembly-run "$KOSHA_ELF" crash-sim > "$TEST_DIR/kosha_more.out" 2>&1 \
        || { echo "FAIL: KoshaDB 'crash-sim' failed" >&2; tail -5 "$TEST_DIR/kosha_more.out" >&2; exit 1; }
    CRASH=$(kosha_ask "$DB_CRASH" 18305 /api/db/status '/api/db/row?id=202' '/api/db/row?id=201' '/api/db/row?id=500')
    expect_codes "$CRASH" "200 200 502 200" "a KoshaDB directory left by crash-sim"
    grep -a -q '{"rows":3004,"sum":97654553,"crc":1}' <<< "$CRASH"
    grep -a -q '{"id":202,"val1":11485,"val2":5}' <<< "$CRASH"
    grep -a -q '{"id":500,"val1":7,"val2":3}' <<< "$CRASH"
    # (b) a log with an update, a delete and an insert committed, an update never committed, an insert aborted
    DB_WAL="$TEST_DIR/kosha_wal"; mkdir -p "$DB_WAL"; cp "$DB_SEED"/* "$DB_WAL"/
    python3 -I tests/kosha_files.py wal "$DB_WAL"
    WAL=$(kosha_ask "$DB_WAL" 18306 /api/db/status '/api/db/row?id=102' '/api/db/row?id=5000' '/api/db/row?id=103' '/api/db/row?id=101' '/api/db/row?id=5001')
    expect_codes "$WAL" "200 200 200 200 404 404" "a KoshaDB write-ahead log with records after the checkpoint"
    grep -a -q '{"rows":3003,"sum":97532329,"crc":1}' <<< "$WAL"
    grep -a -q '{"id":102,"val1":777,"val2":1}' <<< "$WAL"
    grep -a -q '{"id":5000,"val1":1000,"val2":4}' <<< "$WAL"
    grep -a -q '{"id":103,"val1":24000,"val2":2}' <<< "$WAL"
    # the same log with one bit flipped in a whole record: a fault
    python3 -c 'import sys; b = bytearray(open(sys.argv[1], "rb").read()); b[60] ^= 1; open(sys.argv[1], "wb").write(b)' "$DB_WAL/कोषअग्रलेखः"
    WALBAD=$(kosha_ask "$DB_WAL" 18307 /api/db/status)
    expect_codes "$WALBAD" "502" "a KoshaDB write-ahead log with a damaged record"
    # (c) a commit that reached its journal but not its files: the journal's images are read instead
    DB_NEW="$TEST_DIR/kosha_new"; mkdir -p "$DB_NEW"; cp "$DB_SEED"/* "$DB_NEW"/
    for args in "update 3103 42" "bench 10"; do
        # shellcheck disable=SC2086
        YANTRA_STEPS=40000000000 YANTRA_FILES="$DB_NEW" sassembly-run "$KOSHA_ELF" $args > "$TEST_DIR/kosha_more.out" 2>&1 \
            || { echo "FAIL: KoshaDB '$args' failed" >&2; tail -5 "$TEST_DIR/kosha_more.out" >&2; exit 1; }
    done
    DB_JN="$TEST_DIR/kosha_journal"; mkdir -p "$DB_JN"; cp "$DB_SEED"/* "$DB_JN"/
    python3 -I tests/kosha_files.py journal "$DB_JN" "$DB_NEW" > /dev/null
    JN=$(kosha_ask "$DB_JN" 18308 /api/db/status '/api/db/row?id=3103')
    expect_codes "$JN" "200 200" "a KoshaDB commit journal not yet written out"
    grep -a -q '{"rows":3013,"sum":97601420,"crc":1}' <<< "$JN"
    grep -a -q '{"id":3103,"val1":42,"val2":1}' <<< "$JN"
    # the same journal cut short by one octet: KoshaDB drops it, and the files are read as they are
    python3 -c 'import sys; b = open(sys.argv[1], "rb").read(); open(sys.argv[1], "wb").write(b[:-1])' "$DB_JN/कोषदैनिकी"
    JNCUT=$(kosha_ask "$DB_JN" 18309 /api/db/status '/api/db/row?id=3103')
    expect_codes "$JNCUT" "200 200" "a KoshaDB commit journal cut short"
    grep -a -q '{"rows":3003,"sum":97555553,"crc":1}' <<< "$JNCUT"
    grep -a -q '{"id":3103,"val1":55000,"val2":1}' <<< "$JNCUT"
    echo "✓ KoshaDB recovery files verified: write-ahead log replayed (crash-sim, committed / uncommitted / aborted records), a pending commit journal read, a journal cut short dropped, a damaged log record a fault"
else
    KOSHA_SKIPPED=1
    if [ "${PRAVAHA_REQUIRE_KOSHA:-0}" = "1" ]; then
        echo "FAIL: KoshaDB integration test required (PRAVAHA_REQUIRE_KOSHA=1) but $KOSHA_ELF was not found" >&2
        exit 1
    fi
    echo "⚠ SKIPPED: KoshaDB integration test — $KOSHA_ELF not found (clone and build https://github.com/paramtatv/kosha next to this repo, or set KOSHA_ELF)"
fi

# 6. Request-target validation (403), W3C trace-id echo (X-Trace-Id) & /metrics counters
TRACE_ID="4bf92f3577b34da6a3ce929d0e0e4736"
live "$TEST_DIR" "$TEST_DIR/sec.log" 18303 build/pravaha_tcp.elf > "$TEST_DIR/sec.out" 2> "$TEST_DIR/sec.err" &
PID3=$!
wait_listen "$TEST_DIR/sec.err"
SEC_RESP=$(curl -si --path-as-is \
    -H "traceparent: 00-${TRACE_ID}-00f067aa0ba902b7-01" 'http://127.0.0.1:18303/health' \
    --next -si --path-as-is 'http://127.0.0.1:18303/../../etc/passwd' \
    --next -si 'http://127.0.0.1:18303/api/%2e%2e/secret' \
    --next -si 'http://127.0.0.1:18303/metrics')
wait "$PID3"
grep -q "X-Trace-Id: ${TRACE_ID}" <<< "$SEC_RESP"
grep -q 'HTTP/1.1 403 Forbid' <<< "$SEC_RESP"
grep -q '{"error":403}' <<< "$SEC_RESP"
grep -q 'pravaha_blocked 2' <<< "$SEC_RESP"
grep -q 'pravaha_traces 1' <<< "$SEC_RESP"
echo "✓ Request-target validation (2x 403 for traversal paths), X-Trace-Id echo & /metrics counters verified"

# 6b. The built-in server is an application on the framework: Devanagari and Latin names for the same
#     routes, a streamed response (chunked; plain for HTTP/1.0; headers only for HEAD), 405, exact replay
live "$TEST_DIR" "$TEST_DIR/fw.log" 18311 build/pravaha_tcp.elf > "$TEST_DIR/fw.out" 2> "$TEST_DIR/fw.err" &
PID5=$!
wait_listen "$TEST_DIR/fw.err"
B='http://127.0.0.1:18311'
FW_RESP=$(curl -si --raw "$B/स्वास्थ्यम्" \
    --next -si --raw "$B/सेवा/फिबोनाची?सङ्ख्या=10" \
    --next -si --raw "$B/api/fib?n=10" \
    --next -si --raw "$B/api/stream" \
    --next -si --raw -d abc "$B/सेवा/सारणम्" \
    --next -si --raw -d hello "$B/api/hmac" \
    --next -si --raw -H 'X-Auth: 108' "$B/api/secret" \
    --next -si --raw "$B/api/secret" \
    --next -si --raw "$B/api/hash" \
    --next -sI --raw "$B/api/stream" \
    --next -si --raw --http1.0 "$B/api/stream")
wait "$PID5"
expect_codes "$FW_RESP" "200 200 200 200 200 200 200 401 405 200 200" "built-in server on the framework"
grep -a -q '{"स्थितिः":"कुशलम्"}' <<< "$FW_RESP"
grep -a -q '{"सङ्ख्या":10,"फिबोनाची":55}' <<< "$FW_RESP"
grep -a -q '{"n":10,"fib":55}' <<< "$FW_RESP"
grep -a -q '{"सारः":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}' <<< "$FW_RESP"
grep -a -q '{"hmac":"9307b3b915efb5171ff14d8cb55fbcc798c6c0ef1456d66ded1a6aa723a58b7b"}' <<< "$FW_RESP"
grep -a -q '{"auth":"ok","token":108}' <<< "$FW_RESP"
grep -a -q '{"error":"unauth"}' <<< "$FW_RESP"
grep -a -q '{"error":405}' <<< "$FW_RESP"
# chunked for the HTTP/1.1 GET and HEAD; two 11-octet chunks and the end mark; one plain body for HTTP/1.0
[ "$(echo "$FW_RESP" | grep -a -c 'Transfer-Encoding: chunked')" = 2 ]
[ "$(echo "$FW_RESP" | tr -d '\r' | grep -a -c '^b$')" = 2 ]
[ "$(echo "$FW_RESP" | tr -d '\r' | grep -a -c '^0$')" = 1 ]
grep -a -q '^{"chunk":1}{"chunk":2}$' <<< "$FW_RESP"
FW_REPLAY=$(replay "$TEST_DIR" "$TEST_DIR/fw.log" build/pravaha_tcp.elf 2>&1)
same_run "$TEST_DIR/fw.err" "$FW_REPLAY"
echo "✓ Built-in server on the framework verified (11 reqs): both scripts, SHA-256/HMAC routes, streamed response (chunked, HTTP/1.0, HEAD), 405, exact replay"

# 7. Framework (प्रवाहसेवा): the example application examples/namaste.t1, in both scripts
serve_app() {  # serve_app <port> <tag>: start build/namaste.elf and wait until it listens
    live "" "$TEST_DIR/$2.log" "$1" build/namaste.elf > "$TEST_DIR/$2.out" 2> "$TEST_DIR/$2.err" &
    APP_PID=$!
    wait_listen "$TEST_DIR/$2.err"
}
A='http://127.0.0.1:18305'
serve_app 18305 app
APP_RESP=$(curl -si "$A/" \
    --next -si "$A/namaste" \
    --next -si "$A/नमस्ते" \
    --next -si "$A/gananaa/vargah?sankhyaa=12" \
    --next -si "$A/गणना/वर्गः?सङ्ख्या=9" \
    --next -si -d 40 "$A/gananaa/yogah" \
    --next -si -d 2 "$A/गणना/योगः" \
    --next -si "$A/suuchii" \
    --next -si "$A/सूची/" \
    --next -si "$A/nope" \
    --next -si -X DELETE "$A/namaste" \
    --next -si --path-as-is "$A/a/../b" \
    --next -si -H 'Connection: close' "$A/gananaa/vargah?sankhyaa=99999999")
wait "$APP_PID"
expect_codes "$APP_RESP" "200 200 200 200 200 201 201 200 200 404 405 403 400" "framework example application"
grep -a -q '{"sandeshah":"नमस्ते विश्व"}' <<< "$APP_RESP"
grep -a -q '{"सन्देशः":"नमस्ते विश्व"}' <<< "$APP_RESP"
grep -a -q '{"sankhyaa":12,"vargah":144}' <<< "$APP_RESP"
grep -a -q '{"सङ्ख्या":9,"वर्गः":81}' <<< "$APP_RESP"
grep -a -q '{"kula_yogah":40}' <<< "$APP_RESP"
grep -a -q '{"कुल योगः":42}' <<< "$APP_RESP"
grep -a -q '{"फलानि":\["आम्रम्","कदली",108,true\]}' <<< "$APP_RESP"
grep -a -q '{"doshah":405}' <<< "$APP_RESP"
APP_REPLAY=$(replay "" "$TEST_DIR/app.log" build/namaste.elf 2>&1)
same_run "$TEST_DIR/app.err" "$APP_REPLAY"
echo "✓ Framework app verified (13 reqs): Devanagari and Latin routes, query, body, JSON lists, 404/405/403/400, exact replay"

# 7b. Framing: pipelined requests, and the three refusals that end a connection
raw_session() {  # raw_session <port> <tag> <request octets>: prints everything the server sent
    serve_app "$1" "$2"
    exec 3<>"/dev/tcp/127.0.0.1/$1"
    printf '%s' "$3" >&3
    read_fd3
    exec 3<&- 3>&-
    wait "$APP_PID"
}
PIPE_RESP=$(raw_session 18306 pipe $'GET /namaste HTTP/1.1\r\nHost: x\r\n\r\nPOST /gananaa/yogah HTTP/1.1\r\nHost: x\r\nContent-Length: 2\r\n\r\n41GET /suuchii HTTP/1.0\r\n\r\n')
expect_codes "$PIPE_RESP" "200 201 200" "three pipelined requests (the last one HTTP/1.0)"
grep -a -q '{"kula_yogah":41}' <<< "$PIPE_RESP"
# a JSON body that is not JSON is refused by the framework, and the request after it is still answered
JPIPE_RESP=$(raw_session 18329 jpipe $'POST /vastu HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: 8\r\n\r\n{"a":1,}GET /suuchii HTTP/1.0\r\n\r\n')
expect_codes "$JPIPE_RESP" "400 200" "a body that is not JSON, then a pipelined request"
grep -a -q '{"doshah":400}' <<< "$JPIPE_RESP"
# content negotiation: /namaste answers JSON, plain text or HTML by Accept, 406 for none of them
NG='http://127.0.0.1:18330'
serve_app 18330 neg
NEG_RESP=$(curl -si "$NG/namaste" \
    --next -si -H 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' "$NG/नमस्ते" \
    --next -si -H 'Accept: text/plain' "$NG/namaste" \
    --next -si -H 'Accept: image/png' "$NG/namaste" \
    --next -si -H 'Accept: text/html' "$NG/namaste?naama=%3Cb%3E%22a%26b%27%3C%2Fb%3E%20%E0%A4%B0%E0%A4%BE%E0%A4%AE" \
    --next -si -H 'Accept: TEXT/*;q=0.5, application/json;q=0' -H 'Connection: close' "$NG/namaste" | tr -d '\r')
wait "$APP_PID"
expect_codes "$NEG_RESP" "200 200 200 406 200 200" "content negotiation"
grep -a -q '^{"sandeshah":"नमस्ते विश्व"}' <<< "$NEG_RESP"
grep -a -q '<p>नमस्ते विश्व</p>' <<< "$NEG_RESP"
grep -a -q '{"doshah":406}' <<< "$NEG_RESP"
[ "$(grep -a -c '^Content-Type: text/plain' <<< "$NEG_RESP")" = "2" ]
[ "$(grep -a -c '^Vary: Accept$' <<< "$NEG_RESP")" = "6" ]
grep -a -q '<p>&lt;b&gt;&quot;a&amp;b&#39;&lt;/b&gt; राम</p>' <<< "$NEG_RESP"   # request text escaped for HTML
NEG_REPLAY=$(replay "" "$TEST_DIR/neg.log" build/namaste.elf 2>&1)
same_run "$TEST_DIR/neg.err" "$NEG_REPLAY"
BIG_RESP=$(raw_session 18307 big $'POST /gananaa/yogah HTTP/1.1\r\nHost: x\r\nContent-Length: 1048577\r\n\r\n')   # the example's देहसीमा is 1 MiB
expect_codes "$BIG_RESP" "413" "request body over the limit"
CHUNK_RESP=$(raw_session 18308 chunk $'POST /gananaa/yogah HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: gzip\r\n\r\n')
expect_codes "$CHUNK_RESP" "501" "a transfer coding other than chunked"
LONG_HDR=$(printf 'a%.0s' $(seq 1 9000))
HDR_RESP=$(raw_session 18309 hdr "GET /namaste HTTP/1.1"$'\r\n'"X-Long: ${LONG_HDR}"$'\r\n\r\n')
expect_codes "$HDR_RESP" "431" "header block over the limit"
echo "✓ Framework framing verified: content negotiation by Accept (JSON, text, HTML, 406), request text escaped for HTML, pipelining (also after a body refused as not JSON), HTTP/1.0 close, 413 body limit, 501 unknown transfer coding, 431 header limit"

# 7c. Path parameters (in either script, with values in either script), chunked request bodies, Expect: 100-continue
P='http://127.0.0.1:18312'
serve_app 18312 par
PAR_RESP=$(curl -si "$P/janah/राम" \
    --next -si "$P/जनः/sita%20devi" \
    --next -si "$P/gunanam/6/7" \
    --next -si "$P/गुणनम्/6/x" \
    --next -si "$P/janah/" \
    --next -si "$P/janah/a/b" \
    --next -si -X POST "$P/janah/x" \
    --next -si -H 'Transfer-Encoding: chunked' -d 40 "$P/gananaa/yogah" \
    --next -si -H 'Expect: 100-continue' -H 'Connection: close' -d 2 "$P/gananaa/yogah")
wait "$APP_PID"
expect_codes "$PAR_RESP" "200 200 200 400 404 404 405 201 100 201" "path parameters, chunked upload, Expect"
grep -a -q '{"naama":"राम"}' <<< "$PAR_RESP"
grep -a -q '{"नाम":"sita devi"}' <<< "$PAR_RESP"
grep -a -q '{"phalam":42}' <<< "$PAR_RESP"
grep -a -q '{"kula_yogah":40}' <<< "$PAR_RESP"
grep -a -q '{"kula_yogah":42}' <<< "$PAR_RESP"
PAR_REPLAY=$(replay "" "$TEST_DIR/par.log" build/namaste.elf 2>&1)
same_run "$TEST_DIR/par.err" "$PAR_REPLAY"
# a chunked body in three chunks with an extension and a trailer, then a pipelined request
CK_RESP=$(raw_session 18313 ck $'POST /gananaa/yogah HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n1;x=y\r\n4\r\n1\r\n0\r\n0\r\nX-T: 1\r\n\r\nGET /suuchii HTTP/1.0\r\n\r\n')
expect_codes "$CK_RESP" "201 200" "chunked body with extension and trailer, then a pipelined request"
grep -a -q '{"kula_yogah":40}' <<< "$CK_RESP"
CKL_RESP=$(raw_session 18314 ckl $'POST /gananaa/yogah HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\nContent-Length: 3\r\n\r\n')
expect_codes "$CKL_RESP" "400" "Transfer-Encoding together with Content-Length"
CKB_RESP=$(raw_session 18315 ckb $'POST /gananaa/yogah HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\nzz\r\n')
expect_codes "$CKB_RESP" "400" "a chunk size that is not hexadecimal"
CKH_RESP=$(raw_session 18316 ckh $'POST /gananaa/yogah HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n100001\r\n')   # past the example's 1 MiB
expect_codes "$CKH_RESP" "413" "a chunk past the body limit"
echo "✓ Path parameters, chunked request bodies (extension, trailer, pipelining, 400 / 413 refusals) and Expect: 100-continue verified"

# 8. Static files (the rest-of-path route /files/..., /पत्राणि/...), gzip, large files, ETag / 304
PUB="$TEST_DIR/public"; mkdir -p "$PUB/sub"
printf '<!doctype html><title>प्रवाह</title><p>नमस्ते</p>\n' > "$PUB/index.html"
printf 'nested index\n' > "$PUB/sub/index.html"
for i in $(seq 1 400); do printf 'प्रवाह serves line %s of this file; नमस्ते\n' "$i"; done > "$PUB/big.txt"
head -c 3000 /dev/urandom > "$PUB/rand.bin"
# larger than the framework's starting buffer (65,536): the buffer grows to fit
for i in $(seq 1 4000); do printf 'row %s | %s | the quick brown fox jumps over the lazy dog | प्रवाहः\n' "$i" "$((i * 7919 % 10007))"; done > "$PUB/huge.txt"
head -c 150000 /dev/urandom > "$PUB/huge.bin"
: > "$PUB/empty.txt"
printf 'hidden\n' > "$PUB/.secret"
[ "$(wc -c < "$PUB/huge.txt")" -gt 200000 ]
# what the ETag of a file must be: W/"<CRC-32, hex>-<length>" (the CRC is read from a gzip trailer)
etag_of() {
    local le; le=$(gzip -c < "$1" | tail -c 8 | head -c 4 | xxd -p)
    printf 'W/"%s%s%s%s-%s"' "${le:6:2}" "${le:4:2}" "${le:2:2}" "${le:0:2}" "$(wc -c < "$1" | tr -d ' ')"
}
ETAG_BIG=$(etag_of "$PUB/big.txt")
export YANTRA_STEPS=1000000000
live "$TEST_DIR" "$TEST_DIR/st.log" 18317 build/pravaha_tcp.elf > "$TEST_DIR/st.out" 2> "$TEST_DIR/st.err" &
PID6=$!
wait_listen "$TEST_DIR/st.err"
S='http://127.0.0.1:18317'; O="$TEST_DIR/st"
curl -s -D "$O.h1" -o "$O.r1" "$S/files/" \
    --next -s -D "$O.h2" -o "$O.r2" "$S/files/sub" \
    --next -s -D "$O.h3" -o "$O.r3" "$S/पत्राणि/big.txt" \
    --next -s -D "$O.h4" -o "$O.r4" -H 'Accept-Encoding: gzip, br' "$S/files/big.txt" \
    --next -s -D "$O.h5" -o "$O.r5" -H 'Accept-Encoding: gzip' "$S/files/rand.bin" \
    --next -s -D "$O.h6" -o "$O.r6" "$S/files/huge.txt" \
    --next -s -D "$O.h7" -o "$O.r7" "$S/files/.secret" \
    --next -s -D "$O.h8" -o "$O.r8" "$S/files/nope.txt" \
    --next -s -D "$O.h9" -o "$O.r9" --path-as-is "$S/files/../प्रवाहकुञ्जी" \
    --next -s -D "$O.h10" -o "$O.r10" -H 'Accept-Encoding: gzip' "$S/files/huge.txt" \
    --next -s -D "$O.h11" -o "$O.r11" "$S/files/huge.bin" \
    --next -s -D "$O.h12" -o "$O.r12" "$S/files/empty.txt" \
    --next -s -D "$O.h13" -o "$O.r13" -H "If-None-Match: $ETAG_BIG" "$S/files/big.txt" \
    --next -s -D "$O.h14" -o "$O.r14" -H 'If-None-Match: "other", W/"00000000-1"' "$S/files/big.txt" \
    --next -s -D "$O.h15" -o "$O.r15" -H "If-None-Match: \"other\", ${ETAG_BIG#W/}" -H 'Accept-Encoding: gzip' "$S/files/big.txt" \
    --next -s -D "$O.h16" -o "$O.r16" -H 'If-None-Match: *' "$S/files/huge.bin" \
    --next -s -D "$O.h17" -o "$O.r17" -I -H "If-None-Match: $ETAG_BIG" "$S/files/big.txt" \
    --next -s -D "$O.h18" -o "$O.r18" -H 'Range: bytes=0-99' "$S/files/big.txt" \
    --next -s -D "$O.h19" -o "$O.r19" -H 'Range: bytes=-50' "$S/files/huge.bin" \
    --next -s -D "$O.h20" -o "$O.r20" -H 'Range: bytes=100000-' "$S/files/huge.bin" \
    --next -s -D "$O.h21" -o "$O.r21" -H 'Range: bytes=999999999-' "$S/files/big.txt" \
    --next -s -D "$O.h22" -o "$O.r22" -H 'Range: bytes=0-1, 5-6' "$S/files/big.txt" \
    --next -s -D "$O.h23" -o "$O.r23" -H 'Range: bytes=10-19' -H 'Accept-Encoding: gzip' "$S/files/big.txt" \
    --next -s -D "$O.h24" -o "$O.r24" -H 'Range: bytes=0-9' -H "If-Range: $ETAG_BIG" "$S/files/big.txt" \
    --next -s -D "$O.h25" -o "$O.r25" -I -H 'Range: bytes=0-9' "$S/files/big.txt" \
    --next -s -D "$O.h26" -o "$O.r26" -H 'Connection: close' "$S/files"
wait "$PID6"
ST_CODES=$(for i in $(seq 1 26); do head -n 1 "$O.h$i"; done)
expect_codes "$ST_CODES" "200 200 200 200 200 200 404 404 403 200 200 200 304 200 304 304 304 206 206 206 416 200 206 200 200 200" "static files"
cmp -s "$O.r1" "$PUB/index.html"; cmp -s "$O.r26" "$PUB/index.html"; cmp -s "$O.r2" "$PUB/sub/index.html"
cmp -s "$O.r3" "$PUB/big.txt"; cmp -s "$O.r5" "$PUB/rand.bin"
cmp -s "$O.r6" "$PUB/huge.txt"; cmp -s "$O.r11" "$PUB/huge.bin"; [ ! -s "$O.r12" ]
grep -a -q 'Content-Type: text/html; charset=utf-8' "$O.h1"
grep -a -q 'Content-Type: application/octet-stream' "$O.h5"
grep -a -q 'Vary: Accept-Encoding' "$O.h3"
if grep -a -q 'Content-Encoding' "$O.h3" "$O.h5" "$O.h6" "$O.h11"; then echo "FAIL: compressed without being asked, or a binary type" >&2; exit 1; fi
# the gzip responses: say so, are smaller, and a real gunzip gives back the file
grep -a -q 'Content-Encoding: gzip' "$O.h4"; grep -a -q 'Content-Encoding: gzip' "$O.h10"
[ "$(wc -c < "$O.r4")" -lt "$(wc -c < "$PUB/big.txt")" ]
gunzip -c < "$O.r4" | cmp -s - "$PUB/big.txt"
gunzip -c < "$O.r10" | cmp -s - "$PUB/huge.txt"
# ETag: the expected value on the 200 and on the 304s; a 304 has no body and no Content-Length
tr -d '\r' < "$O.h3" | grep -a -q -F "ETag: $ETAG_BIG"
tr -d '\r' < "$O.h4" | grep -a -q -F "ETag: $ETAG_BIG"
tr -d '\r' < "$O.h13" | grep -a -q -F "ETag: $ETAG_BIG"
tr -d '\r' < "$O.h6" | grep -a -q -F "ETag: $(etag_of "$PUB/huge.txt")"
for i in 13 15 16 17; do
    # (curl -I writes the header block to the body file too)
    [ "$i" = 17 ] || [ ! -s "$O.r$i" ]
    if grep -a -q -i 'Content-Length\|Content-Encoding' "$O.h$i"; then echo "FAIL: a 304 with a length or an encoding" >&2; exit 1; fi
done
cmp -s "$O.r14" "$PUB/big.txt"
# Range: one range gives 206 and exactly those octets, never compressed; past the end is 416;
# several ranges, an If-Range (the tags are weak) and HEAD give the whole file
BIG_LEN=$(wc -c < "$PUB/big.txt" | tr -d ' ')
head -c 100 "$PUB/big.txt" | cmp -s - "$O.r18"
tail -c 50 "$PUB/huge.bin" | cmp -s - "$O.r19"
tail -c +100001 "$PUB/huge.bin" | cmp -s - "$O.r20"
head -c 20 "$PUB/big.txt" | tail -c 10 | cmp -s - "$O.r23"
cmp -s "$O.r22" "$PUB/big.txt"; cmp -s "$O.r24" "$PUB/big.txt"
H=$(tr -d '\r' < "$O.h18"); grep -q -x "Content-Range: bytes 0-99/$BIG_LEN" <<< "$H"; grep -q -x 'Content-Length: 100' <<< "$H"
H=$(tr -d '\r' < "$O.h19"); grep -q -x 'Content-Range: bytes 149950-149999/150000' <<< "$H"
H=$(tr -d '\r' < "$O.h20"); grep -q -x 'Content-Range: bytes 100000-149999/150000' <<< "$H"
H=$(tr -d '\r' < "$O.h21"); grep -q -x "Content-Range: bytes \*/$BIG_LEN" <<< "$H"
H=$(tr -d '\r' < "$O.h23"); grep -q -x "Content-Range: bytes 10-19/$BIG_LEN" <<< "$H"
H=$(tr -d '\r' < "$O.h25"); grep -q -x "Content-Length: $BIG_LEN" <<< "$H"
for i in 3 11 22 24 25; do H=$(tr -d '\r' < "$O.h$i"); grep -q -x 'Accept-Ranges: bytes' <<< "$H"; done
for i in 3 13 18 21; do H=$(tr -d '\r' < "$O.h$i"); grep -q -x 'Cache-Control: public, max-age=0' <<< "$H"; done
for i in 18 19 20 23; do tr -d '\r' < "$O.h$i" | grep -q -F "ETag:" || { echo "FAIL: a 206 without the file's ETag" >&2; exit 1; }; done
if grep -a -q -i 'Content-Encoding\|Content-Range' "$O.h22" "$O.h24" "$O.h25"; then echo "FAIL: a range applied where it must not be" >&2; exit 1; fi
if grep -a -q -i 'Content-Encoding' "$O.h23"; then echo "FAIL: a 206 compressed" >&2; exit 1; fi
ST_REPLAY=$(replay "$TEST_DIR" "$TEST_DIR/st.log" build/pravaha_tcp.elf 2>&1)
same_run "$TEST_DIR/st.err" "$ST_REPLAY"
GZ_BIG="$(wc -c < "$PUB/big.txt" | tr -d ' ') -> $(wc -c < "$O.r4" | tr -d ' ')"
GZ_HUGE="$(wc -c < "$PUB/huge.txt" | tr -d ' ') -> $(wc -c < "$O.r10" | tr -d ' '), gzip -6 gives $(gzip -6 -c < "$PUB/huge.txt" | wc -c | tr -d ' ')"
echo "✓ Static files verified (26 reqs): index files, both scripts, content types, 404 / 403 / dotfile refusals, files of 342 KB and 150 KB, an empty file; gzip checked with gunzip ($GZ_BIG; $GZ_HUGE); ETag and If-None-Match (304, list, *, HEAD); Range (206, suffix, open end, 416, several ranges, If-Range, HEAD, not compressed); exact replay"

# 8b. Nothing outside public/ can be fetched. The signing key is public/'s sibling in the same file root.
live "$TEST_DIR" "$TEST_DIR/tr.log" 18318 build/pravaha_tcp.elf > "$TEST_DIR/tr.out" 2> "$TEST_DIR/tr.err" &
PID7=$!
wait_listen "$TEST_DIR/tr.err"
S='http://127.0.0.1:18318'; O="$TEST_DIR/tr"
TRAVERSALS=(
    '/files/../प्रवाहकुञ्जी' '/files/%2e%2e/प्रवाहकुञ्जी' '/files/%2E%2E/%e0%a4%aa%e0%a5%8d%e0%a4%b0%e0%a4%b5%e0%a4%be%e0%a4%b9%e0%a4%95%e0%a5%81%e0%a4%9e%e0%a5%8d%e0%a4%9c%e0%a5%80'
    '/files/sub/../../प्रवाहकुञ्जी' '/files/sub/%2e%2e/%2e%2e/प्रवाहकुञ्जी' '/files/..%2fप्रवाहकुञ्जी' '/files/%2e%2e%2fप्रवाहकुञ्जी'
    '/files/.%2e/प्रवाहकुञ्जी' '/files/%2e./प्रवाहकुञ्जी' '/files/%252e%252e/प्रवाहकुञ्जी' '/files/..%5cप्रवाहकुञ्जी' '/files/..\प्रवाहकुञ्जी'
    '/files//../प्रवाहकुञ्जी' '/files/....//प्रवाहकुञ्जी' '/files/sub/..' '/files/%00' '/files/sub%00/../../प्रवाहकुञ्जी'
    '/files/./../प्रवाहकुञ्जी' '/files/sub/./../../प्रवाहकुञ्जी' '//files/../प्रवाहकुञ्जी' '/files/..;/प्रवाहकुञ्जी' '/files/%c0%ae%c0%ae/प्रवाहकुञ्जी'
    '/पत्राणि/../प्रवाहकुञ्जी' '/पत्राणि/%2e%2e/प्रवाहकुञ्जी' '/files/.secret' '/files/sub/.%2e/.secret' '/files/%2esecret'
)
TR_ARGS=(); n=0
for t in "${TRAVERSALS[@]}"; do
    n=$((n + 1))
    [ "$n" -gt 1 ] && TR_ARGS+=(--next)
    TR_ARGS+=(-s --path-as-is -D "$O.h$n" -o "$O.r$n" "$S$t")
done
curl "${TR_ARGS[@]}" --next -s -D "$O.hlast" -o "$O.rlast" -H 'Connection: close' "$S/files/sub/"
wait "$PID7"
for i in $(seq 1 "$n"); do
    code=$(head -n 1 "$O.h$i" | awk '{print $2}')
    case "$code" in 400|403|404) ;; *) echo "FAIL: traversal attempt ${TRAVERSALS[$((i - 1))]} answered $code" >&2; exit 1 ;; esac
    if grep -a -q -F "$SIGN_KEY" "$O.r$i" || grep -a -q hidden "$O.r$i"; then echo "FAIL: ${TRAVERSALS[$((i - 1))]} leaked a file outside public/" >&2; exit 1; fi
done
cmp -s "$O.rlast" "$PUB/sub/index.html"
echo "✓ Confinement verified: $n traversal and dotfile attempts (encoded, double-encoded, backslash, NUL, overlong UTF-8, both scripts) all refused, none returned the signing key"

# 8c. An application's own limits (examples/namaste.t1 sets पत्रसीमा to 131,072 and उत्तरसीमा to 524,288):
#     a longer file is 500, also once a long written response has grown the buffer past पत्रसीमा;
#     a written response longer than 64 KiB is sent whole, one longer than उत्तरसीमा is 500
live "$TEST_DIR" "$TEST_DIR/lim.log" 18319 build/namaste.elf > "$TEST_DIR/lim.out" 2> "$TEST_DIR/lim.err" &
PID8=$!
wait_listen "$TEST_DIR/lim.err"
S='http://127.0.0.1:18319'; O="$TEST_DIR/lim"; J='Content-Type: application/json'
printf '{"naama":"diirgha","aayuh":7,"suuchii":[%s0]}' "$(printf '0,%.0s' $(seq 1 149999))" > "$TEST_DIR/long.json"
[ "$(wc -c < "$TEST_DIR/long.json" | tr -d ' ')" = "300041" ]
head -c 131072 "$PUB/huge.bin" > "$PUB/fits.bin"
printf 'नमस्ते\n' > "$PUB/नमस्ते.txt"; printf 'quoted\n' > "$PUB/q\"x.txt"
curl -s -D "$O.h1" -o "$O.r1" "$S/पत्राणि/fits.bin" \
    --next -s -D "$O.h2" -o "$O.r2" "$S/gananaa/kramah?sankhyaa=30000" \
    --next -s -D "$O.h3" -o "$O.r3" "$S/patraani/huge.bin" \
    --next -s -D "$O.h4" -o "$O.r4" "$S/patraani/huge.txt" \
    --next -s -D "$O.h5" -o "$O.r5" "$S/गणना/क्रमः?सङ्ख्या=100000" \
    --next -s -D "$O.h6" -o "$O.r6" -H "$J" --data-binary "@$TEST_DIR/long.json" "$S/vastu" \
    --next -s -D "$O.h8" -o "$O.r8" "$S/avataranam/big.txt" \
    --next -s -D "$O.h9" -o "$O.r9" "$S/अवतरणम्/नमस्ते.txt" \
    --next -s -D "$O.h10" -o "$O.r10" "$S/avataranam/q%22x.txt" \
    --next -s -D "$O.h11" -o "$O.r11" "$S/avataranam/nope.txt" \
    --next -s -D "$O.h7" -o "$O.r7" -H 'Connection: close' "$S/patraani/big.txt"
wait "$PID8"
LIM_CODES=$(for i in 1 2 3 4 5 6 8 9 10 11 7; do head -n 1 "$O.h$i"; done)
expect_codes "$LIM_CODES" "200 200 500 500 500 200 200 200 200 404 200" "an application's file, response and request body limits, downloads"
# downloads: the name a client takes from Content-Disposition as RFC 6266 asks, filename*= before
# filename=; filename*= may hold only RFC 8187 attr-chars and %HH, and must decode as strict UTF-8
disp_name() { python3 -c 'import sys,re,urllib.parse as u
v=[l.split(":",1)[1].strip() for l in open(sys.argv[1],encoding="latin-1").read().splitlines() if l.lower().startswith("content-disposition:")]
v=v[0] if v else ""
m=re.fullmatch(r"(attachment); filename=\"([ -!#-\[\]-~]*)\"(?:; filename\*=UTF-8\x27\x27((?:[A-Za-z0-9!#$&+.^_`|~-]|%[0-9A-F]{2})*))?", v)
if not m: print("malformed:", v); sys.exit()
print(m.group(1), u.unquote(m.group(3), errors="strict") if m.group(3) is not None else m.group(2))' "$1"; }
[ "$(disp_name "$O.h8")" = "attachment big.txt" ]
[ "$(disp_name "$O.h9")" = "attachment नमस्ते.txt" ]
[ "$(disp_name "$O.h10")" = 'attachment q"x.txt' ]
H=$(tr -d '\r' < "$O.h8"); grep -q -x 'Content-Disposition: attachment; filename="big.txt"' <<< "$H"
H=$(tr -d '\r' < "$O.h10"); grep -q -F 'filename="q_x.txt"; filename*=UTF-8'"''"'q%22x.txt' <<< "$H"
cmp -s "$O.r8" "$PUB/big.txt"; cmp -s "$O.r9" "$PUB/नमस्ते.txt"
if grep -a -q -i 'Content-Disposition' "$O.h11" "$O.h7"; then echo "FAIL: a Content-Disposition where there is no download" >&2; exit 1; fi
for i in 1 7 8 9; do H=$(tr -d '\r' < "$O.h$i"); grep -q -x 'Cache-Control: public, max-age=3600' <<< "$H"; done
grep -a -q -F '{"naama":"diirgha","aayuh":7,"prakaarah":4}' "$O.r6"     # a 300,041-octet JSON body read whole
cmp -s "$O.r1" "$PUB/fits.bin"; cmp -s "$O.r7" "$PUB/big.txt"
[ "$(wc -c < "$O.r2" | tr -d ' ')" = "168923" ]                     # {"sankhyaa":30000,"kramah":[1,...,30000]}
grep -a -q -F ',29999,30000]}' "$O.r2"
grep -a -q -F '{"दोषः":500}' "$O.r5"
echo "✓ File and response limits verified: a file of exactly पत्रसीमा octets is served, longer ones are 500 (also after the buffer grew past पत्रसीमा); a written response of 168,923 octets is sent whole, one over उत्तरसीमा is 500; a 300,041-octet JSON body is read whole under a देहसीमा of 1 MiB; downloads named in Content-Disposition (ASCII, Devanagari, a quote), filename*= decoded as strict UTF-8; Cache-Control: max-age from पत्रसञ्चयकालः; and the server carries on"
export YANTRA_STEPS=100000000

# 9. Request bodies and cookies (examples/namaste.t1): form fields, JSON members, cookies read and set
F='http://127.0.0.1:18320'
serve_app 18320 form
J='Content-Type: application/json'
FORM_RESP=$(curl -si -d 'naama=राम+शर्मा&aayuh=42' "$F/prapatram" \
    --next -si --data-urlencode 'नाम=सीता & गीता = 100%' --data-urlencode 'आयुः=7' "$F/प्रपत्रम्" \
    --next -si -d 'aayuh=9&naama=a%2Bb%22c&naama=second' "$F/prapatram" \
    --next -si -H 'Content-Type: text/plain' -d 'naama=x&aayuh=1' "$F/prapatram" \
    --next -si -H "$J" -d '{"नाम":"गीता \"x\" क😀","आयुः":30,"सूची":[1,{"a":"]"}]}' "$F/वस्तु" \
    --next -si -H "$J" -d '{ "aayuh" : 5 , "naama" : "a\tb\\c" , "suuchii" : {"naama":"inner"} }' "$F/vastu" \
    --next -si -H "$J" -d '{"नाम":"x","आयुः":9,"सूची":null}' "$F/वस्तु" \
    --next -si -H "$J" -d '{"अन्यत्":{"नाम":"भीतर","आयुः":1},"नाम":"बाहर","आयुः":2}' "$F/वस्तु" \
    --next -si -H "$J" -d '{"नाम":' "$F/वस्तु" \
    --next -si -H 'Content-Type: Application/Problem+JSON; charset=utf-8' -d '{"नाम":"x",}' "$F/वस्तु" \
    --next -si -H 'Content-Type: application/jsonl' -d '{"नाम":' "$F/वस्तु" \
    --next -si -H "$J" -d '{"आयुः":-3,"नाम":17}' "$F/वस्तु" \
    --next -si -H "$J" -d '["नाम","आयुः"]' "$F/वस्तु" \
    --next -si "$F/आगमनम्" \
    --next -si -H 'Cookie: x=1; aagamanaani=41; y=2' "$F/aagamanam?naama=राम%20%3B%3D" \
    --next -si -H 'Cookie: naama=%E0%A4%B0%E0%A4%BE%E0%A4%AE%20%3B%3D;aagamanaani=7' "$F/आगमनम्" \
    --next -si -H 'Cookie: xaagamanaani=5; aagamanaani' "$F/aagamanam" \
    --next -si -H 'Connection: close' "$F/विस्मरणम्" | tr -d '\r')
wait "$APP_PID"
expect_codes "$FORM_RESP" "200 200 200 200 200 200 200 200 400 400 200 200 200 200 200 200 200 200" "forms, JSON bodies and cookies"
has() { grep -a -q -F -- "$1" <<< "$FORM_RESP" || { echo "missing in the form/JSON/cookie responses: $1"; exit 1; }; }
has '{"naama":"राम शर्मा","aayuh":42}'
has '{"नाम":"सीता & गीता = 100%","आयुः":7}'
has '{"naama":"a+b\"c","aayuh":9}'                   # the first of two fields with one name
has '{"naama":"","aayuh":0}'                          # not a form: no fields
has '{"नाम":"गीता \"x\" क😀","आयुः":30,"प्रकारः":4}'      # escapes and a surrogate pair; a list
has '{"naama":"a\u0009b\\c","aayuh":5,"prakaarah":3}' # an object; its inner "naama" is not the answer
has '{"नाम":"x","आयुः":9,"प्रकारः":7}'                  # keys written as \u escapes; null
has '{"नाम":"बाहर","आयुः":2,"प्रकारः":0}'               # members of an inner object are not top-level
[ "$(printf '%s\n' "$FORM_RESP" | grep -a -c -F '{"दोषः":400}')" = "2" ]   # not JSON: refused before the route (also a +json type)
[ "$(printf '%s\n' "$FORM_RESP" | grep -a -c -F '{"नाम":"","आयुः":0,"प्रकारः":0}')" = "2" ]   # not an object; not a JSON type, so not checked
has '{"नाम":"","आयुः":-3,"प्रकारः":0}'                    # a number where text was asked for; a number below zero
has 'Set-Cookie: aagamanaani=1; Path=/; Max-Age=3600; HttpOnly; SameSite=Lax'
has '{"आगमनानि":1,"नाम":""}'
has 'Set-Cookie: aagamanaani=42; Path=/; Max-Age=3600; HttpOnly; SameSite=Lax'
has 'Set-Cookie: naama=%E0%A4%B0%E0%A4%BE%E0%A4%AE%20%3B%3D; Path=/; HttpOnly; Secure; SameSite=Strict'
has '{"आगमनानि":8,"नाम":"राम ;="}'
has '{"aagamanaani":1,"naama":""}'                    # a longer cookie name and a bare name are not it
has 'Set-Cookie: aagamanaani=; Path=/; Max-Age=0; SameSite=Lax'
FORM_REPLAY=$(replay "" "$TEST_DIR/form.log" build/namaste.elf 2>&1)
same_run "$TEST_DIR/form.err" "$FORM_REPLAY"
echo "✓ Request bodies and cookies verified (18 reqs): form fields in both scripts, JSON members (escapes, \\u keys, nesting), a body that is not JSON refused 400 (also for a +json type, not for another type), cookies read, set and removed, exact replay"

# 10. Nested JSON and numbers, multipart forms and uploads, signed cookies (examples/namaste.t1)
N='http://127.0.0.1:18321'
serve_app 18321 nest
UP="$TEST_DIR/up.bin"
printf 'PNG\000\001\002\r\n--not the boundary\r\nend' > "$UP"
# multipart bodies written by hand: a quoted boundary and a file with an empty name; a body cut short
printf -- '--x y\r\nContent-Disposition: form-data; name="shiirshakam"\r\n\r\nquoted\r\n--x y\r\ncontent-disposition: form-data; name="patram"; filename=""\r\n\r\n\r\n--x y--\r\n' > "$TEST_DIR/mp1.bin"
printf -- '--B\r\nContent-Disposition: form-data; name="shiirshakam"\r\n\r\nwhole\r\n--B\r\nContent-Disposition: form-data; name="patram"; filename="a.txt"\r\n\r\ncut off he' > "$TEST_DIR/mp2.bin"
CK='नमस्तेसेवायाःगुप्तकुञ्जी'   # the example's key
hm() { sassembly-run build/pravaha_t1.elf hmac "$CK" "$1" 2>/dev/null; }
NAME_PCT='%E0%A4%B0%E0%A4%BE%E0%A4%AE%20%E0%A4%B6%E0%A4%B0%E0%A5%8D%E0%A4%AE%E0%A4%BE'   # राम शर्मा
S_NAME=$(hm 'satram=राम शर्मा'); S_0=$(hm 'kramah=0'); S_41=$(hm 'kramah=41'); S_42=$(hm 'kramah=42'); S_1=$(hm 'kramah=1')
[ ${#S_NAME} = 64 ]
S_UP=$(printf '%s' "$S_NAME" | tr 'a-f' 'A-F')
NEST_RESP=$(curl -si -H "$J" -d '{"ग्राहकः":{"नाम":"राम","नगरम्":"काशी"},"वस्तूनि":[{"नाम":"आम्रम्","मूल्यम्":12.5,"गणना":2},{"नाम":"कदली","मूल्यम्":0.75,"गणना":4},{"मूल्यम्":1e1}],"अपचयः":-1.25}' "$N/क्रयः" \
    --next -si -H "$J" -d '{"graahakah":{"naama":"Sita"},"vastuuni":[{"muulyam":3,"gananaa":3}],"apachayah":-10.005}' "$N/krayah" \
    --next -si -H "$J" -d '{"वस्तूनि":[{"मूल्यम्":"12","गणना":2},{"मूल्यम्":1.999,"गणना":1E+2},{"मूल्यम्":250e-2,"गणना":2.5},7,[{"मूल्यम्":9}]],"ग्राहकः":{"नाम":{"नाम":"भीतर"}}}' "$N/क्रयः" \
    --next -si -H "$J" -d '{"वस्तूनि":7,"ग्राहकः":"x","अपचयः":"-1"}' "$N/क्रयः" \
    --next -si -H "$J" -d '{"ग्राहकः":{"नाम":"कटा","वस्तूनि":[{"मूल्यम्":5}]' "$N/क्रयः" \
    --next -si -F 'शीर्षकम्=मम चित्रम् 100% & more' -F "पत्रम्=@$UP;type=image/png;filename=चित्रम्.png" "$N/पत्रदानम्" \
    --next -si -F "patram=@$UP;filename=up.bin" -F 'shiirshakam=plain' "$N/patradaanam" \
    --next -si -F 'शीर्षकम्=no file' "$N/पत्रदानम्" \
    --next -si -H 'Content-Type: multipart/form-data; boundary="x y"' --data-binary "@$TEST_DIR/mp1.bin" "$N/patradaanam" \
    --next -si -H 'Content-Type: multipart/form-data; boundary=B' --data-binary "@$TEST_DIR/mp2.bin" "$N/patradaanam" \
    --next -si -d 'shiirshakam=a+form' "$N/patradaanam" \
    --next -si "$N/प्रवेशः?नाम=$NAME_PCT" \
    --next -si -H "Cookie: satram=$NAME_PCT.$S_NAME; kramah=41.$S_41" "$N/सत्रम्" \
    --next -si -H "Cookie: kramah=42.$S_41; satram=$NAME_PCT.$S_NAME" "$N/satram" \
    --next -si -H "Cookie: satram=$NAME_PCT%21.$S_NAME" "$N/satram" \
    --next -si -H "Cookie: satram=41.$S_41" "$N/satram" \
    --next -si -H "Cookie: satram=$NAME_PCT.$S_UP" "$N/satram" \
    --next -si -H "Cookie: satram=$NAME_PCT.${S_NAME%?}" "$N/satram" \
    --next -si -H "Cookie: satram=$NAME_PCT" "$N/satram" \
    --next -si -H 'Connection: close' "$N/satram" | tr -d '\r')
wait "$APP_PID"
expect_codes "$NEST_RESP" "200 200 200 200 400 200 200 400 400 400 400 200 200 200 401 401 401 401 401 401" "nested JSON, multipart forms and signed cookies"
has() { grep -a -q -F -- "$1" <<< "$NEST_RESP" || { echo "missing in the nested JSON / multipart / signed cookie responses: $1"; exit 1; }; }
has '{"ग्राहकः":"राम","वस्तूनि":3,"अपचयः":-1.25,"योगः":36.75}'     # 25.00 + 3.00 + 10.00 - 1.25
has '{"graahakah":"Sita","vastuuni":1,"apachayah":-10.00,"yogah":-1.00}'   # below a hundredth is dropped; below zero
has '{"ग्राहकः":"","वस्तूनि":5,"अपचयः":0.00,"योगः":201.50}'        # text is not a price; 1.99 x 100; 2.5 is not a count
has '{"ग्राहकः":"","वस्तूनि":0,"अपचयः":0.00,"योगः":0.00}'          # wrong kinds
has '{"दोषः":400}'                                                  # a body cut short is not JSON
has '{"शीर्षकम्":"मम चित्रम् 100% & more","पत्रनाम":"चित्रम्.png","प्रकारः":"image/png","दैर्घ्यम्":31,"योगः":2269}'
has '{"shiirshakam":"plain","patranaama":"up.bin","prakaarah":"application/octet-stream","dairghyam":31,"yogah":2269}'
has '{"शीर्षकम्":"no file"}'
has '{"shiirshakam":"quoted"}'       # a quoted boundary; an empty file name is no file
has '{"shiirshakam":"whole"}'        # the part before the cut is read, the cut one is not
has '{"shiirshakam":"a form"}'       # the same reader takes a urlencoded form
has "Set-Cookie: satram=$NAME_PCT.$S_NAME; Path=/; HttpOnly; SameSite=Strict"
has "Set-Cookie: kramah=0.$S_0; Path=/; HttpOnly; SameSite=Strict"
has '{"नाम":"राम शर्मा","क्रमः":42}'
has "Set-Cookie: kramah=42.$S_42; Path=/; HttpOnly; SameSite=Strict"
has '{"naama":"राम शर्मा","kramah":1}'                              # an altered count is not believed
has "Set-Cookie: kramah=1.$S_1; Path=/; HttpOnly; SameSite=Strict"
[ "$(printf '%s\n' "$NEST_RESP" | grep -a -c -F '{"doshah":401}')" = "6" ]   # altered, another cookie's signature, upper case, short, unsigned, absent
NEST_REPLAY=$(replay "" "$TEST_DIR/nest.log" build/namaste.elf 2>&1)
same_run "$TEST_DIR/nest.err" "$NEST_REPLAY"
echo "✓ Nested JSON, multipart forms and signed cookies verified (20 reqs): members inside objects and lists, fractions, exponents and numbers below zero; uploads in both scripts, a quoted boundary, a cut body; signatures checked against HMAC-SHA256, six forgeries refused; exact replay"

# 11. Many connections at once, offline: `bahu` feeds the built-in server octets as they would arrive
#     on several connections, in pieces and interleaved. No socket: the socket device serves one client.
CR=$'\r\n'
H="GET /health HTTP/1.1${CR}${CR}"
many() {  # many <arrival>...: the responses on one line per connection switch, headers dropped
    YANTRA_STEPS=200000000 sassembly-run build/pravaha_t1.elf bahu "$@" 2>/dev/null | tr -d '\r' \
        | grep -a -v '^Content-\|^Connection\|^X-\|^Retry\|^Transfer\|^$' | paste -sd' ' - | sed 's/ #/\n#/g'
}
# a request line, a body with a length and a chunked body each arrive in pieces while other connections are served
M1=$(many "1:GET /health HT" \
    "2:GET /api/fib?n=10 HTTP/1.1${CR}${CR}" \
    "3:POST /api/hash HTTP/1.1${CR}Content-Length: 3${CR}${CR}a" \
    "1:TP/1.1${CR}${CR}GET /api/fib?n=20 HTTP/1.1${CR}" \
    "4:POST /api/hash HTTP/1.1${CR}Transfer-Encoding: chunked${CR}${CR}1${CR}a${CR}" \
    "3:b" \
    "4:2${CR}bc${CR}0" \
    "1:${CR}" \
    "3:c" \
    "4:${CR}${CR}GET /health HTTP/1.1${CR}Connection: close${CR}${CR}" \
    "5:GET /nope HTTP/1.1${CR}${CR}" \
    "5:" \
    "2:GET /स्वास्थ्यम् HTTP/1.1${CR}${CR}")
ABC='{"sha256":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}'
M1_WANT='#2 HTTP/1.1 200 OK {"n":10,"fib":55}
#1 HTTP/1.1 200 OK {"status":"ok"}HTTP/1.1 200 OK {"n":20,"fib":6765}
#3 HTTP/1.1 200 OK '"$ABC"'
#4 HTTP/1.1 200 OK '"$ABC"'HTTP/1.1 200 OK {"status":"ok"}
#5 HTTP/1.1 404 Not Found {"error":404}
#2 HTTP/1.1 200 OK {"स्थितिः":"कुशलम्"} बहुसम्पर्कः | सेविताः 8 | अस्वीकृताः 0'
[ "$M1" = "$M1_WANT" ] || { echo "many connections, interleaved pieces: got"; echo "$M1"; exit 1; }
# eight places: a ninth connection is refused (503) until one closes; a refused request (501) and an
# HTTP/1.0 request end their own connection only; a freed place is used again
M2=$(many "1:GET /hea" "2:GET /hea" "3:GET /hea" "4:GET /hea" "5:GET /hea" "6:GET /hea" "7:GET /hea" "8:GET /hea" \
    "9:$H" \
    "3:" \
    "9:$H" \
    "5:lth HTTP/1.1${CR}Transfer-Encoding: gzip${CR}${CR}" \
    "8:lth HTTP/1.1${CR}${CR}" \
    "5:$H" \
    "1:lth HTTP/1.0${CR}${CR}" "1:$H" \
    "2:lth HTTP/1.1${CR}${CR}" "7:lth HTTP/1.1${CR}${CR}" "6:lth HTTP/1.1${CR}${CR}" "4:lth HTTP/1.1${CR}${CR}")
OK='HTTP/1.1 200 OK {"status":"ok"}'
M2_WANT='#9 HTTP/1.1 503 Service Unavailable {"error":503}'"$OK"'
#5 HTTP/1.1 501 Not Implemented {"error":501}
#8 '"$OK"'
#5 '"$OK"'
#1 '"$OK$OK"'
#2 '"$OK"'
#7 '"$OK"'
#6 '"$OK"'
#4 '"$OK"' बहुसम्पर्कः | सेविताः 9 | अस्वीकृताः 1'
[ "$M2" = "$M2_WANT" ] || { echo "many connections, eight places: got"; echo "$M2"; exit 1; }
echo "✓ Many connections verified offline: requests arriving in pieces on five connections at once (a split request line, a split body, a split chunked body, pipelining) each answered on its own connection; a ninth connection refused with 503 while eight are open, and admitted once one closes"

# 12. Sessions, uploads taken in pieces, a file name sent as filename*= (examples/namaste.t1)
export YANTRA_STEPS=1000000000
Z='http://127.0.0.1:18322'
Z2='http://127.0.0.1:18338'
Z3='http://127.0.0.1:18339'
# sessions need a start number, and that needs a file root the counter can be kept in
SROOT="$TEST_DIR/sroot"; mkdir -p "$SROOT"
live "$SROOT" "$TEST_DIR/sess.log" 18322 build/namaste.elf > "$TEST_DIR/sess.out" 2> "$TEST_DIR/sess.err" &
APP_PID=$!; wait_listen "$TEST_DIR/sess.err"
ck() { hm "satrachihnam=$1"; }   # the signature the example's key gives a session cookie
C1=$(ck 1-1-0); C9=$(ck 1-9-0); CY=$(ck 0-1-0)
[ ${#C1} = 64 ]
printf 'a\nb\nc' > "$TEST_DIR/small.txt"
awk 'BEGIN{for(i=0;i<8000;i++) print "पङ्क्तिः"}' > "$TEST_DIR/lines.txt"      # 8,000 lines, 200,000 octets
[ "$(wc -c < "$TEST_DIR/lines.txt" | tr -d ' ')" = "200000" ]
FN_PCT='%E0%A4%9A%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%B0%E0%A4%AE%E0%A5%8D.png'   # चित्रम्.png
printf -- '--B\r\nContent-Disposition: form-data; name="shiirshakam"\r\n\r\nextended\r\n--B\r\nContent-Disposition: form-data; name="patram"; filename="fallback.txt"; filename*=UTF-8'"''"'%s\r\nContent-Type: image/png\r\n\r\nabc\r\n--B--\r\n' "$FN_PCT" > "$TEST_DIR/mp3.bin"
printf -- '--B\r\nContent-Disposition: form-data; name="shiirshakam"\r\n\r\nbroken\r\n--B\r\nContent-Disposition: form-data; name="patram"; filename*=utf-8'"'hi'"'%%ZZ.png\r\n\r\nabc\r\n--B--\r\n' > "$TEST_DIR/mp4.bin"
printf -- '--B\r\nContent-Disposition: form-data; name="shiirshakam"\r\n\r\nlatin\r\n--B\r\nContent-Disposition: form-data; name="patram"; filename="cafe.txt"; filename*=ISO-8859-1'"'fr'"'caf%%E9.txt\r\n\r\nabc\r\n--B--\r\n' > "$TEST_DIR/mp5.bin"
SESS_RESP=$(curl -si "$Z/smaranam?naama=%E0%A4%B0%E0%A4%BE%E0%A4%AE" \
    --next -si -H "Cookie: satrachihnam=1-1-0.$C1" "$Z/स्मरणम्" \
    --next -si "$Z/smaranam" \
    --next -si -H "Cookie: satrachihnam=1-2-1.$C1" "$Z/smaranam" \
    --next -si -H "Cookie: satrachihnam=1-9-0.$C9" "$Z/smaranam" \
    --next -si -H "Cookie: satrachihnam=0-1-0.$CY" "$Z/smaranam" \
    --next -si -H "Cookie: other=1; satrachihnam=1-1-0.$C1" "$Z/smaranam" \
    --next -si -H "Cookie: satrachihnam=1-1-0.$C1" "$Z/nirgamah" \
    --next -si -H "Cookie: satrachihnam=1-1-0.$C1" "$Z/nirgamah" \
    --next -si -H "Cookie: satrachihnam=1-1-0.$C1" "$Z/smaranam" \
    --next -si --data-binary "@$TEST_DIR/small.txt" "$Z/aarohanam" \
    --next -si --data-binary "@$TEST_DIR/lines.txt" "$Z/aarohanam" \
    --next -si -H 'Transfer-Encoding: chunked' --data-binary "@$TEST_DIR/lines.txt" "$Z/आरोहणम्" \
    --next -si -H 'Content-Type: multipart/form-data; boundary=B' --data-binary "@$TEST_DIR/mp3.bin" "$Z/patradaanam" \
    --next -si -H 'Content-Type: multipart/form-data; boundary=B' --data-binary "@$TEST_DIR/mp4.bin" "$Z/patradaanam" \
    --next -si -H 'Content-Type: multipart/form-data; boundary=B' --data-binary "@$TEST_DIR/mp5.bin" "$Z/patradaanam" \
    --next -si "$Z/namaste" \
    --next -si --data-binary "@$TEST_DIR/lines.txt" "$Z/aarohanam?siimaa=1000" | tr -d '\r')
wait "$APP_PID"
expect_codes "$SESS_RESP" "200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 413" "sessions, uploads in pieces and filename*="
has() { grep -a -q -F -- "$1" <<< "$SESS_RESP" || { echo "missing in the session / upload responses: $1"; exit 1; }; }
has '{"navam":true,"aagamanaani":1,"naama":"राम","satraani":1}'
has "Set-Cookie: satrachihnam=1-1-0.$C1; Path=/; HttpOnly; SameSite=Lax"
has '{"नवम्":false,"आगमनानि":2,"नाम":"राम","सत्राणि":1}'            # the same visitor, by the cookie alone
has '{"navam":true,"aagamanaani":1,"naama":"","satraani":2}'         # no cookie: another visitor
has '{"navam":true,"aagamanaani":1,"naama":"","satraani":3}'         # the second session's number under the first's signature
has '{"navam":true,"aagamanaani":1,"naama":"","satraani":4}'         # well signed, but no such session is kept
has '{"navam":true,"aagamanaani":1,"naama":"","satraani":5}'         # well signed, for another start number
has '{"navam":false,"aagamanaani":3,"naama":"राम","satraani":5}'     # the first visitor's session is untouched by all that
has '{"samaaptam":true}'
has 'Set-Cookie: satrachihnam=; Path=/; Max-Age=0'
has '{"samaaptam":false}'                                           # ended already
has "Set-Cookie: satrachihnam=1-6-0.$(ck 1-6-0); Path=/; HttpOnly; SameSite=Lax"   # an ended session's cookie starts a new one, in the freed place
[ "$(printf '%s\n' "$SESS_RESP" | grep -a -c '^Set-Cookie: satrachihnam=1-')" = "6" ]   # set only when a session starts
has '{"dairghyam":5,"panktayah":2}'
has '{"dairghyam":200000,"panktayah":8000}'                          # three times the body limit, by Content-Length
has '{"दैर्घ्यम्":200000,"पङ्क्तयः":8000}'                              # and chunked
has '{"shiirshakam":"extended","patranaama":"चित्रम्.png","prakaarah":"image/png","dairghyam":3,"yogah":294}'   # filename*= is preferred and decoded
has '{"shiirshakam":"broken","patranaama":"","prakaarah":"","dairghyam":3,"yogah":294}'                        # a broken encoding gives no name
has '{"shiirshakam":"latin","patranaama":"café.txt","prakaarah":"","dairghyam":3,"yogah":294}'                  # ISO-8859-1, turned into UTF-8
has '{"doshah":413}'                                                # the application refused the rest of an upload
awk '/^HTTP\/1\.1 /{b=""} {b=b $0 "\n"} END{printf "%s", b}' <<< "$SESS_RESP" | grep -a -c '^Connection: close' | grep -q '^1$'   # in the last response
[ "$(cat "$SROOT/सत्रयुगम्")" = "1" ]
[ "$(head -c 8 "$SROOT/सत्राणि")" = "PRVSATR1" ]   # the sessions, written as they changed
cp "$SROOT/सत्राणि" "$TEST_DIR/satraani.saved"
rm -f "$SROOT/सत्रयुगम्" "$SROOT/सत्राणि"   # the replay must find the files as the first run did: absent
SESS_REPLAY=$(replay "$SROOT" "$TEST_DIR/sess.log" build/namaste.elf 2>&1)
same_run "$TEST_DIR/sess.err" "$SESS_REPLAY"
cmp "$SROOT/सत्राणि" "$TEST_DIR/satraani.saved"   # the replay wrote the same sessions
# a restart: the sessions written by the first run are read back with its start number, so its
# cookies still open them, and new sessions go on from its serial numbers
live "$SROOT" "$TEST_DIR/sess2.log" 18338 build/namaste.elf > "$TEST_DIR/sess2.out" 2> "$TEST_DIR/sess2.err" &
APP_PID=$!; wait_listen "$TEST_DIR/sess2.err"
C2=$(ck 1-2-1)
SESS2=$(curl -si -H "Cookie: satrachihnam=1-2-1.$C2" "$Z2/smaranam" \
    --next -si -H "Cookie: satrachihnam=1-6-0.$(ck 1-6-0)" "$Z2/smaranam" \
    --next -si -H 'Connection: close' "$Z2/smaranam" | tr -d '\r')
wait "$APP_PID"
# both sessions of the first run are found, each on its second visit
[ "$(grep -a -o -F '{"navam":false,"aagamanaani":2,"naama":"","satraani":5}' <<< "$SESS2" | wc -l | tr -d ' ')" = "2" ] || { echo "restart: the sessions of the first run were not kept"; echo "$SESS2"; exit 1; }
grep -a -q -F "Set-Cookie: satrachihnam=1-7-5.$(ck 1-7-5); Path=/; HttpOnly; SameSite=Lax" <<< "$SESS2" || { echo "restart: the serial numbers did not go on"; echo "$SESS2"; exit 1; }
grep -a -q -F '{"navam":true,"aagamanaani":1,"naama":"","satraani":6}' <<< "$SESS2"
[ "$(cat "$SROOT/सत्रयुगम्")" = "1" ]   # the counter was not needed
# a file that was altered is not read: the run starts afresh, with the next start number
python3 -c 'import sys; p=sys.argv[1]; b=bytearray(open(p,"rb").read()); b[60]^=1; open(p,"wb").write(b)' "$SROOT/सत्राणि"
live "$SROOT" "$TEST_DIR/sess3.log" 18339 build/namaste.elf > "$TEST_DIR/sess3.out" 2> "$TEST_DIR/sess3.err" &
APP_PID=$!; wait_listen "$TEST_DIR/sess3.err"
SESS3=$(curl -si -H 'Connection: close' -H "Cookie: satrachihnam=1-2-1.$C2" "$Z3/smaranam" | tr -d '\r')
wait "$APP_PID"
grep -a -q -F "Set-Cookie: satrachihnam=2-1-0.$(ck 2-1-0); Path=/; HttpOnly; SameSite=Lax" <<< "$SESS3" || { echo "an altered session file was read"; echo "$SESS3"; exit 1; }
grep -a -q -F '{"navam":true,"aagamanaani":1,"naama":"","satraani":1}' <<< "$SESS3"
[ "$(cat "$SROOT/सत्रयुगम्")" = "2" ]
echo "✓ Sessions and uploads verified (18 reqs): a session found by its signed cookie alone, four cookies that must not open one (moved signature, unknown session, other start number, ended session), 200,000-octet uploads taken in pieces by Content-Length and chunked, an upload refused part-way (413, connection closed), filename*= decoded in UTF-8 and in ISO-8859-1; sessions kept in a file across a restart (cookies of the first run still open them, serial numbers go on) and an altered file refused; exact replay"

# 13. Uploads in pieces on many connections at once (offline), and a 480,000-octet upload over the socket
U="POST /api/upload HTTP/1.1${CR}"
M3=$(many "1:${U}Content-Length: 10${CR}${CR}abc" \
    "2:${U}Transfer-Encoding: chunked${CR}${CR}3${CR}abc${CR}" \
    "1:defg" \
    "2:4${CR}defg${CR}3${CR}h" \
    "3:$H" \
    "1:hij$H" \
    "2:ij${CR}0${CR}${CR}$H" \
    "4:${U}Content-Length: 10${CR}${CR}abcdefghij" \
    "5:${U}Content-Length: 0${CR}${CR}" \
    "6:${U}Content-Length: 5${CR}${CR}ab" \
    "6:" \
    "7:${U}Transfer-Encoding: chunked${CR}${CR}3${CR}abc${CR}" \
    "7:zz${CR}")
SUM='"adler32":361104376}'     # Adler-32 of "abcdefghij"
M3_WANT='#3 '"$OK"'
#1 HTTP/1.1 200 OK {"length":10,"pieces":3,'"$SUM$OK"'
#2 HTTP/1.1 200 OK {"length":10,"pieces":3,'"$SUM$OK"'
#4 HTTP/1.1 200 OK {"length":10,"pieces":1,'"$SUM"'
#5 HTTP/1.1 200 OK {"length":0,"pieces":1,"adler32":1}
#7 HTTP/1.1 400 Bad Request {"error":400} बहुसम्पर्कः | सेविताः 7 | अस्वीकृताः 0 | भग्नाः 2'
[ "$M3" = "$M3_WANT" ] || { echo "uploads in pieces on many connections: got"; echo "$M3"; exit 1; }
awk 'BEGIN{for(i=0;i<12000;i++) printf "%05d प्रवाहः upload line\n", i}' > "$TEST_DIR/big.txt"   # 480,000 octets
[ "$(wc -c < "$TEST_DIR/big.txt" | tr -d ' ')" = "480000" ]
live "" "$TEST_DIR/big.log" 18323 build/pravaha_tcp.elf > "$TEST_DIR/big.out" 2> "$TEST_DIR/big.err" &
BIG_PID=$!
wait_listen "$TEST_DIR/big.err"
BIG_RESP=$(curl -s --data-binary "@$TEST_DIR/big.txt" http://127.0.0.1:18323/api/upload \
    --next -s -H 'Transfer-Encoding: chunked' --data-binary "@$TEST_DIR/big.txt" http://127.0.0.1:18323/सेवा/आरोहणम् \
    --next -s -H 'Connection: close' http://127.0.0.1:18323/health)
wait "$BIG_PID"
# both uploads whole (Adler-32 3768974371 is what zlib gives for the file), each in more than one piece
grep -a -q '^{"length":480000,"pieces":[0-9]*,"adler32":3768974371}{"दैर्घ्यम्":480000,"खण्डाः":[0-9]*,"योगचिह्नम्":3768974371}{"status":"ok"}$' <<< "$BIG_RESP" || { echo "large upload: got $BIG_RESP"; exit 1; }
! grep -a -q '"pieces":1,' <<< "$BIG_RESP"
BIG_REPLAY=$(replay "" "$TEST_DIR/big.log" build/pravaha_tcp.elf 2>&1)
same_run "$TEST_DIR/big.err" "$BIG_REPLAY"
echo "✓ Uploads in pieces verified: two uploads interleaved piece by piece on two connections while a third is served, pipelined requests after each, two uploads that end early reported once each; 480,000 octets over the socket by Content-Length and chunked, checksum exact; exact replay"

# 14. A multipart form read as it arrives, PATCH and OPTIONS, Allow (examples/namaste.t1)
G='http://127.0.0.1:18324'
serve_app 18324 mps
BIG_SUM=$(od -An -v -tu1 "$TEST_DIR/big.txt" | awk '{for(i=1;i<=NF;i++) s+=$i} END{print s}')   # the sum of the file's octets
MPS_RESP=$(curl -si -F 'shiirshakam=hello world' -F "patram=@$TEST_DIR/big.txt;filename=चित्रम्.txt" -F "dvitiiyam=@$TEST_DIR/small.txt" -F 'antah=x' "$G/sangrahah" \
    --next -si -H 'Transfer-Encoding: chunked' -F "पत्रम्=@$TEST_DIR/big.txt" "$G/सङ्ग्रहः" \
    --next -si -d 'not a form' "$G/sangrahah" \
    --next -si -X PATCH -d 42 "$G/gananaa/yogah" \
    --next -si -d 8 "$G/gananaa/yogah" \
    --next -si -X OPTIONS "$G/गणना/योगः" \
    --next -si "$G/gananaa/yogah" \
    --next -si -X OPTIONS "$G/nope" \
    --next -si -X PATCH -d 1 "$G/namaste" \
    --next -si -H 'Connection: close' -X OPTIONS "$G/janah/x" | tr -d '\r')
wait "$APP_PID"
expect_codes "$MPS_RESP" "200 200 200 200 201 204 405 404 405 204" "a multipart form in pieces, PATCH, OPTIONS"
has() { grep -a -q -F -- "$1" <<< "$MPS_RESP" || { echo "missing in the multipart-in-pieces / method responses: $1"; exit 1; }; }
# four parts, two of them files: 480,000 + 5 octets, far past the body limit; the text fields are 11 + 1 octets; "small.txt" is 9
has '{"khandaah":4,"patraani":2,"dairghyam":480005,"yogah":'"$((BIG_SUM + 314))"',"paathadairghyam":12,"naamadairghyam":9}'
has '{"खण्डाः":1,"पत्राणि":1,"दैर्घ्यम्":480000,"योगः":'"$BIG_SUM"',"पाठदैर्घ्यम्":0,"नामदैर्घ्यम्":7}'      # the same file, chunked
has '{"khandaah":0,"patraani":0,"dairghyam":0,"yogah":0,"paathadairghyam":0,"naamadairghyam":0}'             # not a form: no parts
has '{"kula_yogah":42}'      # PATCH sets
has '{"kula_yogah":50}'      # POST adds
[ "$(printf '%s\n' "$MPS_RESP" | grep -a -c '^Allow: POST, PATCH, OPTIONS$')" = "2" ]     # on the 204 and on the 405
[ "$(printf '%s\n' "$MPS_RESP" | grep -a -c '^Allow: GET, HEAD, OPTIONS$')" = "2" ]       # PATCH /namaste, OPTIONS /janah/x
[ "$(printf '%s\n' "$MPS_RESP" | grep -a -c '^Allow:')" = "4" ]                           # none on the 404
# a 204 says nothing about a length
! printf '%s\n' "$MPS_RESP" | awk '/^HTTP\/1.1 204/{f=1} /^$/{f=0} f' | grep -a -q '^Content-Length'
MPS_REPLAY=$(replay "" "$TEST_DIR/mps.log" build/namaste.elf 2>&1)
same_run "$TEST_DIR/mps.err" "$MPS_REPLAY"

# 14b. Without a file of kept sessions, the session start number comes from a counter in a file: a cookie
#     from one run then opens nothing in the next
YUGA="$TEST_DIR/yuga"; mkdir -p "$YUGA"
live "$YUGA" "$TEST_DIR/y1.log" 18325 build/namaste.elf > "$TEST_DIR/y1.out" 2> "$TEST_DIR/y1.err" &
Y_PID=$!; wait_listen "$TEST_DIR/y1.err"
Y1=$(curl -si -H 'Connection: close' 'http://127.0.0.1:18325/smaranam' | tr -d '\r'); wait "$Y_PID"
rm "$YUGA/सत्राणि"   # with no sessions kept from before, the run starts afresh
live "$YUGA" "$TEST_DIR/y2.log" 18326 build/namaste.elf > "$TEST_DIR/y2.out" 2> "$TEST_DIR/y2.err" &
Y_PID=$!; wait_listen "$TEST_DIR/y2.err"
Y2=$(curl -si -H "Cookie: satrachihnam=1-1-0.$(ck 1-1-0)" -H 'Connection: close' 'http://127.0.0.1:18326/smaranam' | tr -d '\r'); wait "$Y_PID"
grep -a -q -F "Set-Cookie: satrachihnam=1-1-0.$(ck 1-1-0); Path=/; HttpOnly; SameSite=Lax" <<< "$Y1"
grep -a -q -F "Set-Cookie: satrachihnam=2-1-0.$(ck 2-1-0); Path=/; HttpOnly; SameSite=Lax" <<< "$Y2"
grep -a -q -F '{"navam":true,"aagamanaani":1,"naama":"","satraani":1}' <<< "$Y2"    # the first run's cookie was not taken
[ "$(cat "$YUGA/सत्रयुगम्")" = "2" ]
echo "✓ Multipart in pieces, methods and the session start number verified (12 reqs): a form of four parts with a 480,000-octet file read as it arrives, by Content-Length and chunked, counts and sums exact; PATCH; OPTIONS answered 204 with Allow, 405 with Allow, no Allow on a 404; exact replay; a start number that rises with each run, so a cookie from the run before opens nothing"

# 15. Offline: notices when a connection opens and closes; two multipart forms interleaved on two connections
M4=$(many n "1:$H" "2:GET /hea" "1:$H" "3:$H" "3:" "1:GET /health HTTP/1.0${CR}${CR}" \
    "4:${U}Content-Length: 9${CR}${CR}abc" "2:lth HTTP/1.1${CR}${CR}")
M4_WANT='#1 '"$OK$OK"'
#3 '"$OK"'
#1 '"$OK"'
#2 '"$OK"' बहुसम्पर्कः | सेविताः 5 | अस्वीकृताः 0 | भग्नाः 1 | उद्घाटिताः 4 | समापिताः 4 | तेषु निवेदनानि 5'
[ "$M4" = "$M4_WANT" ] || { echo "connection notices: got"; echo "$M4"; exit 1; }
F1="--AA${CR}Content-Disposition: form-data; name=\"t\"${CR}${CR}text${CR}--AA${CR}Content-Disposition: form-data; name=\"f\"; filename=\"a.bin\"${CR}${CR}0123456789${CR}--AA--${CR}"
F2="--BB${CR}Content-Disposition: form-data; name=\"f\"; filename=\"b.bin\"${CR}${CR}xy${CR}--B${CR}--BzB${CR}--BB${CR}Content-Disposition: form-data; name=\"g\"; filename=\"c\"${CR}${CR}${CR}--BB--${CR}"
FH="POST /api/form HTTP/1.1${CR}Content-Type: multipart/form-data; boundary="
HD1="${FH}AA${CR}Content-Length: ${#F1}${CR}${CR}"
HD2="${FH}BB${CR}Content-Length: ${#F2}${CR}${CR}"
# cuts inside a header line, inside a boundary, and inside content that begins like the boundary but is not it
M5=$(many "1:$HD1${F1:0:30}" "2:$HD2${F2:0:71}" "1:${F1:30:100}" "2:${F2:71:3}" "1:${F1:130:7}" "2:${F2:74:5}" "2:${F2:79}" "1:${F1:137}" "3:$HD1$F1" \
    "4:OPTIONS /api/form HTTP/1.1${CR}${CR}" "4:GET /api/form HTTP/1.1${CR}${CR}")
M5_WANT='#2 HTTP/1.1 200 OK {"parts":2,"length":14}
#1 HTTP/1.1 200 OK {"parts":2,"length":10}
#3 HTTP/1.1 200 OK {"parts":2,"length":10}
#4 HTTP/1.1 204 No Content Allow: POST, OPTIONS HTTP/1.1 405 Method Not Allowed Allow: POST, OPTIONS {"error":405} बहुसम्पर्कः | सेविताः 5 | अस्वीकृताः 0'
[ "$M5" = "$M5_WANT" ] || { echo "multipart forms interleaved: got"; echo "$M5"; exit 1; }
# a body that is not JSON refused on one connection, the request pipelined after it still answered
JH="POST /api/hash HTTP/1.1${CR}Content-Type: application/json${CR}Content-Length:"
M6=$(many "1:$JH 3${CR}${CR}{x}$H" "2:$H" "1:$JH 2${CR}${CR}{}")
M6_WANT='#1 HTTP/1.1 400 Bad Request {"error":400}'"$OK"'
#2 '"$OK"'
#1 HTTP/1.1 200 OK {"sha256":"44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"} बहुसम्पर्कः | सेविताः 3 | अस्वीकृताः 0'
[ "$M6" = "$M6_WANT" ] || { echo "JSON refused on many connections: got"; echo "$M6"; exit 1; }
echo "✓ Notices and interleaved forms verified offline: four connections announced as they open and as they close (by the client, by HTTP/1.0, and at the end of input), their own request counts adding up; a body that is not JSON refused with the request after it still answered; two multipart forms read piece by piece on two connections at once, cut inside a header line and inside a boundary"

# 16. Redirects, pages of other origins (CORS) and their preflight, "OPTIONS *", no sessions without a start number
XR="$TEST_DIR/xroot"; mkdir -p "$XR"
printf '# pages that may read\nhttps://app.example.com\n  HTTP://Localhost:5173 \n' > "$XR/परमूलानि"
X='http://127.0.0.1:18327'
live "$XR" "$TEST_DIR/x.log" 18327 build/namaste.elf > "$TEST_DIR/x.out" 2> "$TEST_DIR/x.err" &
X_PID=$!; wait_listen "$TEST_DIR/x.err"
X_RESP=$(curl -si "$X/abhivaadanam" \
    --next -si "$X/अभिवादनम्" \
    --next -si -X OPTIONS --request-target '*' "$X" \
    --next -si -H 'Origin: https://app.example.com' "$X/namaste" \
    --next -si -H 'Origin: https://evil.example' "$X/namaste" \
    --next -si -X OPTIONS -H 'Origin: http://localhost:5173' -H 'Access-Control-Request-Method: PATCH' -H 'Access-Control-Request-Headers: content-type, x-token' "$X/gananaa/yogah" \
    --next -si -X OPTIONS -H 'Origin: https://evil.example' -H 'Access-Control-Request-Method: PATCH' "$X/gananaa/yogah" \
    --next -si -X OPTIONS -H 'Origin: http://localhost:5173' -H 'Access-Control-Request-Method: GET' "$X/no/such" \
    --next -si -H 'Origin: https://app.example.com' -d 5 "$X/gananaa/yogah" \
    --next -si -H 'Origin: https://app.example.com' "$X/प्रवेशः?नाम=x" \
    --next -si -X GET --request-target '*' "$X" | tr -d '\r')
wait "$X_PID"
expect_codes "$X_RESP" "301 301 204 200 200 204 204 404 201 200 400" "redirects, other origins, OPTIONS *"
xn() { [ "$(printf '%s\n' "$X_RESP" | grep -a -c -x -F -- "$1")" = "$2" ] || { echo "expected $2 of: $1"; printf '%s\n' "$X_RESP"; exit 1; }; }
xn 'HTTP/1.1 301 Moved Permanently' 2
xn 'Location: /namaste' 1                                              # asked in Latin, sent on in Latin
xn 'Location: /%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87' 1   # asked in Devanagari: /नमस्ते
xn 'Allow: GET, HEAD, POST, PATCH, OPTIONS' 1                           # OPTIONS *: every method some route has
xn 'Access-Control-Allow-Origin: https://app.example.com' 2            # not on /प्रवेशः, which refuses other origins
xn 'Access-Control-Allow-Origin: http://localhost:5173' 2              # listed in other letter case; also on the 404
xn 'Access-Control-Allow-Methods: POST, PATCH, OPTIONS' 1               # only the preflight of a path that exists
xn 'Access-Control-Allow-Headers: Content-Type' 1                     # the route's own list, not the x-token asked for
xn 'Access-Control-Expose-Headers: X-Total' 2                          # on real requests a page may read, not on preflights
xn 'X-Total: 5' 1
xn 'Access-Control-Max-Age: 600' 1
xn 'Allow: POST, PATCH, OPTIONS' 2
xn 'Vary: Origin' 9                                                    # every response but /प्रवेशः and the 400
[ "$(printf '%s\n' "$X_RESP" | grep -a -c 'Access-Control-Allow-Origin: https://evil')" = "0" ]
[ "$(printf '%s\n' "$X_RESP" | grep -a -c '^Access-Control-')" = "9" ]
# the protective headers on every response a route or the framework's routing answers (not on GET *)
xn 'X-Content-Type-Options: nosniff' 10
xn 'Cross-Origin-Resource-Policy: same-origin' 10
xn "Content-Security-Policy: default-src 'self'; frame-ancestors 'self'; object-src 'none'" 10
# one access-log line per response on standard output: method, target as sent, status, octets sent
[ "$(grep -a -c -E '^[A-Z]+ [^ ]+ [0-9]{3} [0-9]+$' "$TEST_DIR/x.out")" = "10" ] || { echo "access log:"; cat "$TEST_DIR/x.out"; exit 1; }
grep -a -q -E '^GET /abhivaadanam 301 [0-9]+$' "$TEST_DIR/x.out"
grep -a -q -E '^OPTIONS \* 204 [0-9]+$' "$TEST_DIR/x.out"
grep -a -q -E '^POST /gananaa/yogah 201 [0-9]+$' "$TEST_DIR/x.out"
rm -f "$XR/सत्रयुगम्"             # as the first run found it
X_REPLAY=$(replay "$XR" "$TEST_DIR/x.log" build/namaste.elf 2>&1)
same_run "$TEST_DIR/x.err" "$X_REPLAY"
# with no file root there is no start number: the example keeps no sessions, and says nothing about origins
serve_app 18328 nosess
NS_RESP=$(curl -si 'http://127.0.0.1:18328/smaranam' --next -si 'http://127.0.0.1:18328/nirgamah' \
    --next -si -H 'Origin: https://app.example.com' -H 'Connection: close' 'http://127.0.0.1:18328/namaste' | tr -d '\r')
wait "$APP_PID"
expect_codes "$NS_RESP" "503 503 200" "sessions without a start number"
[ "$(printf '%s\n' "$NS_RESP" | grep -a -c 'Set-Cookie\|Vary: Origin\|Access-Control')" = "0" ]
echo "✓ Redirects, other origins and OPTIONS * verified (14 reqs): 301 to a route in the script that was asked; origins listed in a file named back (in any letter case), an unlisted one never; a route's own preflight answer with its methods and its request headers; a header the page may read; a route closed to other origins; protective headers and an access-log line for each response; OPTIONS * with every method; GET * refused; no sessions when the start number cannot be kept; identical replay"

# 17. WebSocket (RFC 6455) on the built-in server, /api/ws. SHA-1 first: the handshake's accept value
#     is the base64 of a SHA-1. FIPS 180-4 vectors, one of two blocks, and the RFC 6455 sample key.
sha1_is() { [ "$(sassembly-run build/pravaha_t1.elf sha1 "$1" 2>/dev/null)" = "$2" ] || { echo "sha1 '$1': got $(sassembly-run build/pravaha_t1.elf sha1 "$1" 2>/dev/null)"; exit 1; }; }
sha1_is abc 'a9993e364706816aba3e25717850c26c9cd0d89d qZk+NkcGgWq6PiVxeFDCbJzQ2J0='
sha1_is '' 'da39a3ee5e6b4b0d3255bfef95601890afd80709 2jmj7l5rSw0yVb/vlWAYkK/YBwk='
sha1_is abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq '84983e441c3bd26ebaae4aa1f95129e5e54670f1 hJg+RBw70m66rkqh+VEp5eVGcPE='
sha1_is 'dGhlIHNhbXBsZSBub25jZQ==258EAFA5-E914-47DA-95CA-C5AB0DC85B11' 'b37a4f2cc0624f1690f64606cf385945b2bec4ea s3pPLMBiTxaQ9kYGzzhZRbK+xOo='
ws_live() {  # ws_live <port> <tag> <step>...: serve the built-in server, talk WebSocket (tests/ws_client.py), wait for it to end
    live "" "$TEST_DIR/$2.log" "$1" build/pravaha_tcp.elf > "$TEST_DIR/$2.out" 2> "$TEST_DIR/$2.err" &
    local pid=$!
    wait_listen "$TEST_DIR/$2.err"
    python3 tests/ws_client.py "$1" "${@:3}"
    wait "$pid"
}
# messages: text in Devanagari, binary, JSON in both scripts of key, a message in three fragments with a
# ping between them, a ping, a 300-octet message (16-bit length), one of 65,536 (64-bit length, the
# longest देहसीमा allows), then the close handshake
WS1=$(ws_live 18331 ws1 hs text=नमस्ते bin=00ff10 'text={"n":10}' 'text={"सङ्ख्या":20}' frag=ab,cd,ef ping=hi big=300 big=65536 close=1000)
WS1_WANT='HTTP/1.1 101 Switching Protocols s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
text नमस्ते
binary 00ff10
text {"n":10,"fib":55}
text {"n":20,"fib":6765}
pong mid
text abcdef
pong hi
text 300 octets aaa...
text 65536 octets aaa...
close 1000'
[ "$WS1" = "$WS1_WANT" ] || { echo "WebSocket messages: got"; echo "$WS1"; exit 1; }
grep -a -q -x 'प्रवाहजालम् 1 | मार्गः 23 | स्थितिः 101' "$TEST_DIR/ws1.out"
WS1_REPLAY=$(replay "" "$TEST_DIR/ws1.log" build/pravaha_tcp.elf 2>&1)
same_run "$TEST_DIR/ws1.err" "$WS1_REPLAY"
# a request without a key is refused 426 with the headers RFC 6455 asks for; the server closes the
# WebSocket itself on "bye", and what arrives after its close is not answered
ws_live 18332 ws2 get > "$TEST_DIR/ws2.txt"
grep -a -q -x 'HTTP/1.1 426 Upgrade Required' "$TEST_DIR/ws2.txt"
grep -a -q -x '{"error":426}' "$TEST_DIR/ws2.txt"
WS3=$(ws_live 18333 ws3 hs text=bye text=after close=1000)
[ "$WS3" = $'HTTP/1.1 101 Switching Protocols s3pPLMBiTxaQ9kYGzzhZRbK+xOo=\nclose 1000' ] || { echo "server close: got $WS3"; exit 1; }
# each protocol fault closes with its code (RFC 6455, 7.4.1): an unmasked frame, RSV1 set, opcode 3, a
# continuation with nothing begun, a fragmented ping, a 126-octet ping, a close of one octet, close
# code 999 -> 1002; text that is not UTF-8 -> 1007; a message longer than देहसीमा -> 1009.
# A close with no code is answered with none.
WSF=0
ws_fault() {  # ws_fault <port> <want> <step>...: each run its own files, so wait_listen sees only its own server
    WSF=$((WSF + 1))
    local got; got=$(ws_live "$1" "wsf$WSF" hs "${@:3}" | tail -1)
    [ "$got" = "$2" ] || { echo "WebSocket fault ${*:3}: want '$2', got '$got'"; exit 1; }
}
ws_fault 18334 'close 1002' raw=8105414243444546
ws_fault 18334 'close 1002' raw=c185373a213d7f9f4d5158
ws_fault 18334 'close 1002' raw=8385373a213d7f9f4d5158
ws_fault 18334 'close 1002' raw=8085373a213d7f9f4d5158
ws_fault 18334 'close 1002' raw=098037fa213d
ws_fault 18334 'close 1002' raw=89fe007e37fa213d
ws_fault 18334 'close 1002' raw=888137fa213d00
ws_fault 18334 'close 1002' close=999
ws_fault 18334 'close 1007' raw=818237fa213df745
ws_fault 18334 'close 1009' big=65537
ws_fault 18334 'close' close
# offline, many connections (bahu): two WebSockets and a plain connection interleaved; a handshake and a
# fragmented message arrive in pieces; a Devanagari path answers with Devanagari keys
fr() { FR=$(python3 tests/ws_client.py --frames "$@"; printf x); FR=${FR%x}; }
fr hs; HS=$FR; fr hs=/सेवा/वार्ता; HSD=$FR; fr text=one; T1=$FR; fr 'text={"n":12}'; J=$FR; fr bin=c0ffee; B=$FR; fr close=1000; C=$FR
fr frag=abc,x; FG=$FR   # first fragment, a ping, the last fragment: frames of 9, 9 and 7 octets; the ping is answered at once
WSM=$(YANTRA_STEPS=400000000 sassembly-run build/pravaha_t1.elf bahu \
    "1:$HS" "2:GET /health HTTP/1.1${CR}${CR}" "1:$T1" "3:${HSD:0:40}" "1:${FG:0:18}" "3:${HSD:40}$B" \
    "2:GET /api/fib?n=5 HTTP/1.1${CR}${CR}" "1:${FG:18}" "3:$J$C" "1:$C" "2:" 2>/dev/null | python3 -c '
import sys
d = sys.stdin.buffer.read().replace(b"\r", b"").decode("utf-8", "surrogateescape")
print("".join(c if c == "\n" or " " <= c < "\x7f" or "ऀ" <= c < "ঀ" else "\\x%02x" % (ord(c) & 255) for c in d), end="")' \
    | grep -a -v '^Content-\|^Connection: keep\|^Upgrade\|^Connection: Upgrade\|^$')
WSM_WANT='#1
HTTP/1.1 101 Switching Protocols
Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
#2
HTTP/1.1 200 OK
{"status":"ok"}
#1
\x81\x03one\x8a\x03mid
#3
HTTP/1.1 101 Switching Protocols
Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
\x82\x03\xc0\xff\xee
#2
HTTP/1.1 200 OK
{"n":5,"fib":5}
#1
\x81\x04abcx
#3
\x81;{"सङ्ख्या":12,"फिबोनाची":144}\x88\x02\x03\xe8
#1
\x88\x02\x03\xe8
बहुसम्पर्कः | सेविताः 4 | अस्वीकृताः 0'
[ "$WSM" = "$WSM_WANT" ] || { echo "WebSocket on many connections: got"; echo "$WSM"; exit 1; }
# subprotocols and permessage-deflate (RFC 7692): the server picks the first of its own names the client
# offers; it agrees to compression, inflates what the client compressed (whole, and cut in fragments) and
# compresses a long answer; "stream" is answered in three fragments
WS4=$(ws_live 18335 ws4 proto=chat,pravaha.v1 'ext=permessage-deflate; client_max_window_bits' hs text=hello ztext=नमस्ते 'ztext={"n":10}' text=stream zbig=3000 zfrag=alpha,beta,gamma close=1000)
WS4_WANT='HTTP/1.1 101 Switching Protocols s3pPLMBiTxaQ9kYGzzhZRbK+xOo= | pravaha.v1 | permessage-deflate; server_no_context_takeover; client_no_context_takeover
text hello
text नमस्ते
text {"n":10,"fib":55}
text NOT-FIN one 
op0 NOT-FIN two 
op0 three
text (deflate) 3000 octets agn...
text alpha,beta,gamma
close 1000'
[ "$WS4" = "$WS4_WANT" ] || { echo "WebSocket subprotocol and compression: got"; echo "$WS4"; exit 1; }
WS4_REPLAY=$(replay "" "$TEST_DIR/ws4.log" build/pravaha_tcp.elf 2>&1)
same_run "$TEST_DIR/ws4.err" "$WS4_REPLAY"
# an offer the server cannot keep (a window under 15 bits) is declined, so a compressed frame is then a fault
WS5=$(ws_live 18336 ws5 proto=chat 'ext=permessage-deflate; server_max_window_bits=10' hs ztext=x)
[ "$WS5" = $'HTTP/1.1 101 Switching Protocols s3pPLMBiTxaQ9kYGzzhZRbK+xOo= | chat\nclose 1002' ] || { echo "declined offer: got $WS5"; exit 1; }
# compressed-message faults: RSV1 on a continuation or a ping -> 1002; data that is not DEFLATE -> 1007;
# a message that inflates past देहसीमा -> 1009
ws_zfault() {  # ws_zfault <port> <want> <step>...: as ws_fault, after a handshake that agrees to compression
    WSF=$((WSF + 1))
    local got; got=$(ws_live "$1" "wsf$WSF" ext=permessage-deflate hs "${@:3}" | tail -1)
    [ "$got" = "$2" ] || { echo "WebSocket compression fault ${*:3}: want '$2', got '$got'"; exit 1; }
}
ws_zfault 18337 'close 1002' raw=418137fa213d56c08137fa213d55
ws_zfault 18337 'close 1002' raw=c98037fa213d
ws_zfault 18337 'close 1007' raw=c18337fa213d30fd26
ws_zfault 18337 'close 1009' zbig=70000
# offline, many connections, with notices: three WebSockets and their subprotocols; a message to all of them;
# a room (connection word ४१) where only the others in it hear; a message in fragments; one closes with 1000,
# two go away with no close frame (1006). No frame here holds a zero octet: an argument cannot carry one.
fr proto=chat,pravaha.v1 hs; P1=$FR; fr proto=chat hs; P2=$FR; fr text=join:7; JN=$FR; fr text=all:hi; AL=$FR; fr text=room:yo; RM=$FR; fr text=stream; ST=$FR
WSB=$(YANTRA_STEPS=400000000 sassembly-run build/pravaha_t1.elf bahu n "1:$P1" "2:$P2" "3:$HS" "1:$JN" "2:$JN" "1:$AL" "1:$RM" "3:$ST" "2:$C" "1:" "3:" 2>/dev/null | python3 -c '
import sys
d = sys.stdin.buffer.read().replace(b"\r", b"").decode("utf-8", "surrogateescape")
print("".join(c if c == "\n" or " " <= c < "\x7f" or "ऀ" <= c < "ঀ" else "\\x%02x" % (ord(c) & 255) for c in d), end="")' \
    | grep -a -v '^Upgrade\|^Connection: Upgrade\|^Sec-WebSocket-Accept\|^$')
WSB_WANT='#1
HTTP/1.1 101 Switching Protocols
Sec-WebSocket-Protocol: pravaha.v1
#2
HTTP/1.1 101 Switching Protocols
Sec-WebSocket-Protocol: chat
#3
HTTP/1.1 101 Switching Protocols
#1
\x81\x02hi
#2
\x81\x02hi
#3
\x81\x02hi
#2
\x81\x02yo
#3
\x01\x04one \x00\x04two \x80\x05three
#2
\x88\x02\x03\xe8
बहुसम्पर्कः | सेविताः 3 | अस्वीकृताः 0 | उद्घाटिताः 3 | समापिताः 3 | तेषु निवेदनानि 3 | वार्तासमापनानि 1000 1006 1006'
[ "$WSB" = "$WSB_WANT" ] || { echo "WebSocket broadcast offline: got"; echo "$WSB"; exit 1; }
echo "✓ WebSocket verified: SHA-1 (FIPS 180-4 vectors) and the RFC 6455 handshake key; text, binary, JSON, fragments with a ping between, pings, 16- and 64-bit lengths, the close handshake from either side; a refused upgrade (426); each protocol fault closed with its code (1002, 1007, 1009); a subprotocol chosen; permessage-deflate agreed or declined, compressed messages inflated (whole and in fragments) and a long answer compressed, with its faults; a message sent in fragments; two WebSockets and a plain connection interleaved offline; a broadcast to all and to a room; close codes 1000 and 1006; exact replay"

# 18. Limits that need no clock (offline). The built-in server allows a request header 16 pieces and a
#     connection 1,000 requests: a header still not complete in its 17th piece is answered 408 and the
#     connection closed; the 1,000th request is answered with Connection: close and the rest are not read.
S=(); for c in G E T " " / h e a l t h " " H T T P /; do S+=("1:$c"); done    # 17 pieces, no end of header
L1=$(many "${S[@]}" "2:GET /health HTTP/1.1${CR}${CR}")
L1_WANT='#1 HTTP/1.1 408 Request Timeout {"error":408}
#2 HTTP/1.1 200 OK {"status":"ok"} बहुसम्पर्कः | सेविताः 1 | अस्वीकृताः 0'
[ "$L1" = "$L1_WANT" ] || { echo "slow header (408): got"; echo "$L1"; exit 1; }
L2=$(many "${S[@]:0:16}" "1:/1.1${CR}${CR}")    # the 17th piece completes it: answered
L2_WANT='#1 HTTP/1.1 200 OK {"status":"ok"} बहुसम्पर्कः | सेविताः 1 | अस्वीकृताः 0'
[ "$L2" = "$L2_WANT" ] || { echo "header complete in its 17th piece: got"; echo "$L2"; exit 1; }
R400=""; for i in $(seq 400); do R400+="GET /health HTTP/1.1${CR}${CR}"; done
L3=$(YANTRA_STEPS=4000000000 sassembly-run build/pravaha_t1.elf bahu "1:$R400" "1:$R400" "1:$R400" 2>/dev/null | tr -d '\r')
[ "$(grep -a -c '^Connection: keep-alive' <<< "$L3")" = 999 ] && [ "$(grep -a -c '^Connection: close' <<< "$L3")" = 1 ] \
    && [ "$(grep -a -A3 '^Connection: close' <<< "$L3" | tail -1)" = 'बहुसम्पर्कः | सेविताः 1000 | अस्वीकृताः 0' ] \
    || { echo "1,000 requests on one connection: got"; grep -a -c '^Connection: keep-alive' <<< "$L3"; tail -5 <<< "$L3"; exit 1; }
echo "✓ Limits verified offline: a header in more pieces than allowed answered 408 and closed while another connection is served; 1,000 requests on one connection, the last with Connection: close"

# 18b. Bearer tokens (JWT HS256) and Basic auth, a route group behind a guard, and virtual hosts, on the
#      built-in server. Its token key is HMAC-SHA256(प्रवाहकुञ्जी, "pravaha-jwt"); POST /api/token takes
#      Basic auth with the password in प्रवेशकूटम्. Tokens are made and checked here with Python.
AUTH="$TEST_DIR/auth"; mkdir -p "$AUTH"
printf '%s\n' "$SIGN_KEY" > "$AUTH/प्रवाहकुञ्जी"
printf '%s\n' 'गुप्तम्-pass' > "$AUTH/प्रवेशकूटम्"
jwt() {  # jwt <claims JSON> [header JSON] [key]: a token signed HS256 with the server's key (or with key)
    python3 - "$SIGN_KEY" "$@" <<'PYEOF'
import sys, json, hmac, hashlib, base64
b = lambda x: base64.urlsafe_b64encode(x).rstrip(b'=').decode()
fk, claims = sys.argv[1], sys.argv[2]
head = sys.argv[3] if len(sys.argv) > 3 else '{"alg":"HS256","typ":"JWT"}'
k = sys.argv[4].encode() if len(sys.argv) > 4 else hmac.new(fk.encode(), b"pravaha-jwt", hashlib.sha256).digest()
t = b(head.encode()) + '.' + b(claims.encode())
print(t + '.' + b(hmac.new(k, t.encode(), hashlib.sha256).digest()))
PYEOF
}
GOOD=$(jwt '{"sub":"सीता","role":"reader"}')
TAMP="${GOOD%%.*}.$(printf '%s' '{"sub":"x","role":"admin"}' | base64 | tr '+/' '-_' | tr -d '=').${GOOD##*.}"
NONE="$(jwt '{"sub":"a"}' '{"alg":"none"}' | cut -d. -f1-2)."
H512=$(jwt '{"sub":"a"}' '{"alg":"HS512","typ":"JWT"}')
CRIT=$(jwt '{"sub":"a"}' '{"alg":"HS256","crit":["x"]}')
EXPT=$(jwt '{"sub":"a","exp":4102444800}')
WKEY=$(jwt '{"sub":"a"}' '{"alg":"HS256","typ":"JWT"}' 'another-key-another-key-another!')
live "$AUTH" "$TEST_DIR/auth.log" 18340 build/pravaha_tcp.elf > "$TEST_DIR/auth.out" 2> "$TEST_DIR/auth.err" &
PID18=$!
wait_listen "$TEST_DIR/auth.err"
B='http://127.0.0.1:18340'
AU=$(curl -si "$B/api/admin/me" \
    --next -si -H "Authorization: Bearer $GOOD" "$B/api/admin/me" \
    --next -si -H "Authorization: bearer   $GOOD  " "$B/सेवा/प्रबन्धः/अहम्" \
    --next -si -H "Authorization: Bearer $GOOD" "$B/api/admin" \
    --next -si -H "Authorization: Bearer $TAMP" "$B/api/admin" \
    --next -si -H "Authorization: Bearer $NONE" "$B/api/admin" \
    --next -si -H "Authorization: Bearer $H512" "$B/api/admin" \
    --next -si -H "Authorization: Bearer $CRIT" "$B/api/admin" \
    --next -si -H "Authorization: Bearer $EXPT" "$B/api/admin" \
    --next -si -H "Authorization: Bearer $WKEY" "$B/api/admin" \
    --next -si -X POST -u 'प्रबन्धकः:wrong' "$B/api/token" \
    --next -si -X POST "$B/api/token" \
    --next -si -X POST -u 'प्रबन्धकः:गुप्तम्-pass' "$B/api/token" \
    --next -si -H 'Host: STATUS.Pravaha.Test:8080' "$B/" \
    --next -si -H 'Host: a.pravaha.test' "$B/" \
    --next -si -H 'Host: deep.x.pravaha.test.' "$B/" \
    --next -si -H 'Host: pravaha.test' "$B/" \
    --next -si -H 'Host: .pravaha.test' "$B/" \
    --next -si -H 'Connection: close' -H 'Host: [::1]:80' "$B/" | tr -d '\r')
wait "$PID18"
expect_codes "$AU" "401 200 200 200 401 401 401 401 401 401 401 401 200 200 200 200 200 200 200" "auth, groups and hosts"
AUB=$(awk '{gsub(/HTTP\/1\.1 /, "\nHTTP/1.1 ")} 1' <<< "$AU" | grep -a -o '^{.*\|^WWW-Authenticate: .*' | sed 's/^{"token":"[^"]*"}/{"token":…}/' | paste -sd'|' -)
BR='WWW-Authenticate: Bearer realm="pravaha"'; BAD="$BR"', error="invalid_token"|{"error":401}'
BA='WWW-Authenticate: Basic realm="pravaha", charset="UTF-8"|{"error":401}'
ROOT='{"runtime":"pravaha","ver":"0.6"}'
AUB_WANT="$BR"'|{"error":401}|{"sub":"सीता","role":"reader"}|{"विषयः":"सीता","भूमिका":"reader"}|{"admin":true}|'"$BAD|$BAD|$BAD|$BAD|$BAD|$BAD|$BA|$BA"'|{"token":…}|{"host":"status"}|{"host":"subdomain"}|{"host":"subdomain"}|'"$ROOT|$ROOT|$ROOT"
[ "$AUB" = "$AUB_WANT" ] || { echo "auth, groups and hosts: got"; echo "$AUB"; exit 1; }
ISSUED=$(grep -a -o '"token":"[^"]*"' <<< "$AU" | cut -d'"' -f4)
python3 - "$SIGN_KEY" "$ISSUED" <<'PYEOF'
import sys, json, hmac, hashlib, base64
d = lambda x: base64.urlsafe_b64decode(x + '=' * (-len(x) % 4))
k = hmac.new(sys.argv[1].encode(), b"pravaha-jwt", hashlib.sha256).digest()
h, p, s = sys.argv[2].split('.')
assert hmac.compare_digest(d(s), hmac.new(k, (h + '.' + p).encode(), hashlib.sha256).digest()), "issued token: bad signature"
assert json.loads(d(h)) == {"alg": "HS256", "typ": "JWT"}, d(h)
assert json.loads(d(p)) == {"sub": "प्रबन्धकः", "role": "admin"}, d(p)
PYEOF
AU_REPLAY=$(replay "$AUTH" "$TEST_DIR/auth.log" build/pravaha_tcp.elf 2>&1)
same_run "$TEST_DIR/auth.err" "$AU_REPLAY"
echo "✓ Auth verified (19 reqs): a Bearer token read in either script and its claims answered; tampered, alg none, HS512, crit, exp without a clock and wrong-key tokens refused with invalid_token; Basic refused without the right password; a token issued and checked by Python; a route group behind its guard; virtual hosts by name, port, case, trailing dot and *.subdomain; exact replay"

# 19. HTTP/2 (RFC 9113) on the built-in server, with HPACK (RFC 7541). tests/h2_client.py speaks it
#     frame by frame; curl, when it has HTTP/2, is a real client (prior knowledge and Upgrade: h2c).
H2ROOT="$TEST_DIR/h2root"; mkdir -p "$H2ROOT/public"
head -c 150000 /dev/urandom > "$H2ROOT/public/huge.bin"
HUGE_SUM=$(shasum -a 256 "$H2ROOT/public/huge.bin" | cut -c1-16)
h2_run() {  # h2_run <port> <scenario>: serve the built-in server, talk HTTP/2, replay
    live "$H2ROOT" "$TEST_DIR/h2_$2.log" "$1" build/pravaha_tcp.elf > "$TEST_DIR/h2_$2.out" 2> "$TEST_DIR/h2_$2.err" &
    local pid=$!
    wait_listen "$TEST_DIR/h2_$2.err"
    H2OUT=$(python3 tests/h2_client.py "$1" "$2")
    wait "$pid"
    same_run "$TEST_DIR/h2_$2.err" "$(replay "$H2ROOT" "$TEST_DIR/h2_$2.log" build/pravaha_tcp.elf 2>&1)"
}
ROOTJ=$(printf '{"runtime":"pravaha","ver":"0.6"}' | shasum -a 256 | cut -c1-16)
h2_run 18341 main
H2_WANT="settings ack
1 200 33 $ROOTJ
3 200 33 $ROOTJ
5 404 13 $(printf '{"error":404}' | shasum -a 256 | cut -c1-16)
pong pravaha!
rst 7 1
9 200 17 $(printf '{"n":10,"fib":55}' | shasum -a 256 | cut -c1-16)
11 200 58 $(printf '{"सङ्ख्या":10,"फिबोनाची":55}' | shasum -a 256 | cut -c1-16)
settings ack
13 200 150000 $HUGE_SUM
closed"
[ "$H2OUT" = "$H2_WANT" ] || { echo "HTTP/2 frame by frame: got"; echo "$H2OUT"; exit 1; }
h2_run 18342 hpack
[ "$H2OUT" = "goaway 9
closed" ] || { echo "HTTP/2, a block that cannot be decoded: got"; echo "$H2OUT"; exit 1; }
h2_run 18343 preface
[ "$H2OUT" = "goaway 1
closed" ] || { echo "HTTP/2, no SETTINGS after the preface: got"; echo "$H2OUT"; exit 1; }
if curl -V | grep -q HTTP2; then
    head -c 60000 /dev/urandom > "$TEST_DIR/h2up.bin"
    live "$H2ROOT" "$TEST_DIR/h2c.log" 18344 build/pravaha_tcp.elf > "$TEST_DIR/h2c.out" 2> "$TEST_DIR/h2c.err" &
    PID19=$!; wait_listen "$TEST_DIR/h2c.err"
    B='http://127.0.0.1:18344'
    H2C=$(curl -s -m 60 --http2-prior-knowledge -w ' %{http_version} %{http_code}\n' "$B/health" \
        --next -s -m 60 --http2-prior-knowledge -w ' %{http_version} %{http_code}\n' --data-binary "@$TEST_DIR/h2up.bin" "$B/api/hash" \
        --next -s -m 60 --http2-prior-knowledge -w '%{http_version} %{http_code} %{size_download}\n' -o "$TEST_DIR/h2huge.bin" "$B/files/huge.bin" \
        --next -s -m 60 --http2-prior-knowledge -w ' %{http_version} %{http_code}\n' "$B/api/stream" \
        --next -s -m 60 --http2-prior-knowledge -w ' %{http_version} %{http_code}\n' -X DELETE "$B/api/hash")
    wait "$PID19"
    H2C_WANT='{"status":"ok"} 2 200
{"sha256":"'"$(shasum -a 256 "$TEST_DIR/h2up.bin" | cut -c1-64)"'"} 2 200
2 200 150000
{"chunk":1}{"chunk":2} 2 200
{"error":405} 2 405'
    [ "$H2C" = "$H2C_WANT" ] || { echo "HTTP/2 with curl (prior knowledge): got"; echo "$H2C"; exit 1; }
    cmp "$TEST_DIR/h2huge.bin" "$H2ROOT/public/huge.bin"
    same_run "$TEST_DIR/h2c.err" "$(replay "$H2ROOT" "$TEST_DIR/h2c.log" build/pravaha_tcp.elf 2>&1)"
    live "" "$TEST_DIR/h2u.log" 18345 build/pravaha_tcp.elf > "$TEST_DIR/h2u.out" 2> "$TEST_DIR/h2u.err" &
    PID19=$!; wait_listen "$TEST_DIR/h2u.err"
    H2U=$(curl -si -m 60 --http2 "http://127.0.0.1:18345/स्वास्थ्यम्" --next -s -m 60 --http2 -w ' %{http_version} %{http_code}\n' "http://127.0.0.1:18345/api/fib?n=20" | tr -d '\r')
    wait "$PID19"
    grep -q '^HTTP/1.1 101 Switching Protocols$' <<< "$H2U" && grep -q '^Upgrade: h2c$' <<< "$H2U" && grep -q '^HTTP/2 200 $' <<< "$H2U" \
        && grep -q -F '{"स्थितिः":"कुशलम्"}' <<< "$H2U" && grep -q -F '{"n":20,"fib":6765} 2 200' <<< "$H2U" \
        || { echo "HTTP/2 with curl (Upgrade: h2c): got"; echo "$H2U"; exit 1; }
    same_run "$TEST_DIR/h2u.err" "$(replay "" "$TEST_DIR/h2u.log" build/pravaha_tcp.elf 2>&1)"
    H2CURL="; with curl: prior knowledge (a 60,000-octet upload, a 150,000-octet file, a streamed answer, 405) and Upgrade: h2c (101, then stream 1)"
else
    H2CURL="; curl here has no HTTP/2, so the curl checks were skipped"
fi
echo "✓ HTTP/2 verified: HPACK with Huffman codes and the dynamic table (RFC 7541 C.4), PING, a malformed request reset while the connection goes on, two requests sent together answered in turn, a Devanagari path, a 150,000-octet file through a window of 1,000 octets, the client's GOAWAY; GOAWAY for a block that cannot be decoded and for a missing SETTINGS${H2CURL}; exact replay"

# 20. Behind a proxy. The client's address and scheme from X-Forwarded-For / X-Forwarded-Proto
#     and Forwarded (RFC 7239), read only when the file root's अग्रेषणविश्वासः says how many proxies
#     are trusted; and deploy/pravaha-supervise.sh, which starts the server again after each connection.
PXROOT="$TEST_DIR/pxroot"; mkdir -p "$PXROOT"
px_run() {  # px_run <port> <trusted proxies, or "none">: the forwarded-header cases, then replay
    rm -f "$PXROOT/अग्रेषणविश्वासः"
    [ "$2" = none ] || printf '%s\n' "$2" > "$PXROOT/अग्रेषणविश्वासः"
    live "$PXROOT" "$TEST_DIR/px_$2.log" "$1" build/pravaha_tcp.elf > "$TEST_DIR/px_$2.out" 2> "$TEST_DIR/px_$2.err" &
    local pid=$!
    wait_listen "$TEST_DIR/px_$2.err"
    PXOUT=$(python3 tests/proxy_client.py headers "$1")
    wait "$pid"
    same_run "$TEST_DIR/px_$2.err" "$(replay "$PXROOT" "$TEST_DIR/px_$2.log" build/pravaha_tcp.elf 2>&1)"
}
px_ans() { printf '200 {"ip":"%s","secure":%s,"proxied":%s}\n' "$@"; }
px_run 18346 1
PX_WANT=$(px_ans "" false false; px_ans 203.0.113.7 true true; px_ans 198.51.100.2 false true
    px_ans 9.9.9.9 false true; px_ans 2001:db8::1 true true; px_ans 2001:db8::2 false true
    px_ans 2001:db8:cafe::17 true true; px_ans 5.5.5.5 true true; px_ans _hidden true true
    px_ans 7.7.7.7 false true; px_ans "" false true; px_ans "" false true)
[ "$PXOUT" = "$PX_WANT" ] || { echo "Forwarded headers, one proxy trusted: got"; echo "$PXOUT"; exit 1; }
grep -q -F 'मार्गः 35 | स्थितिः 200 | ग्राहकः 203.0.113.7' "$TEST_DIR/px_1.out" || { echo "Forwarded headers: no client in the log line"; exit 1; }
px_run 18347 2
PX_WANT=$(px_ans "" false false; px_ans 203.0.113.7 true true; px_ans 10.0.0.1 false true
    px_ans 9.9.9.9 false true; px_ans 2001:db8::1 true true; px_ans 2001:db8::2 false true
    px_ans 192.0.2.60 false true; px_ans 5.5.5.5 false true; px_ans _hidden true true
    px_ans "" true true; px_ans "" false true; px_ans "" false true)
[ "$PXOUT" = "$PX_WANT" ] || { echo "Forwarded headers, two proxies trusted: got"; echo "$PXOUT"; exit 1; }
px_run 18348 none
[ "$(grep -c -F '200 {"ip":"","secure":false,"proxied":false}' <<< "$PXOUT")" = 12 ] || { echo "Forwarded headers, no proxy trusted: got"; echo "$PXOUT"; exit 1; }
if [ -n "$NATIVE_RUN" ]; then
    # three connections one after another, each served by a new run; two event logs kept
    printf '1\n' > "$PXROOT/अग्रेषणविश्वासः"
    PRAVAHA_RUN="$NATIVE_RUN" PRAVAHA_FILES="$PXROOT" PRAVAHA_LOG_DIR="$TEST_DIR/svlogs" PRAVAHA_KEEP_LOGS=2 \
        deploy/pravaha-supervise.sh build/pravaha_tcp.elf 18349 &
    SVPID=$!
    SVOUT=$(python3 tests/proxy_client.py connections 18349 3)
    kill -TERM "$SVPID"; wait "$SVPID"
    [ "$SVOUT" = "$(px_ans 198.51.100.1 false true; px_ans 198.51.100.2 false true; px_ans 198.51.100.3 false true)" ] \
        || { echo "Supervisor: got"; echo "$SVOUT"; exit 1; }
    [ "$(grep -c 'ग्राहकः 198.51.100.' "$TEST_DIR/svlogs/requests.log")" = 3 ] || { echo "Supervisor: requests.log"; cat "$TEST_DIR/svlogs/requests.log"; exit 1; }
    grep -q 'supervise: stopped after' "$TEST_DIR/svlogs/runtime.log" || { echo "Supervisor: did not stop"; cat "$TEST_DIR/svlogs/runtime.log"; exit 1; }
    if pgrep -f 'listen 127.0.0.1:18349' > /dev/null; then echo "Supervisor: a run outlived it"; exit 1; fi
    [ "$(ls "$TEST_DIR/svlogs/events" | wc -l | tr -d ' ')" -le 2 ] || { echo "Supervisor: old event logs kept"; ls "$TEST_DIR/svlogs/events"; exit 1; }
    SVLOG=$(ls "$TEST_DIR"/svlogs/events/*-3.log)
    grep -a -q 'ग्राहकः 198.51.100.3' <<< "$(replay "$PXROOT" "$SVLOG" build/pravaha_tcp.elf 2>&1)" \
        || { echo "Supervisor: the third run's event log did not replay"; exit 1; }
    SVNOTE="; the supervisor served three connections with three runs, kept two event logs, one of which replays, and stopped cleanly"
else
    SVNOTE="; the supervisor check runs natively only"
fi
echo "✓ Behind a proxy verified: the client's address and scheme from X-Forwarded-For, X-Forwarded-Proto and Forwarded with one and two proxies trusted (IPv6, ports, quotes, lists across lines, refused addresses), nothing read when none is trusted, the address in the log line; exact replay${SVNOTE}"

echo ""
if [ "$KOSHA_SKIPPED" = "1" ]; then
    echo "PRAVAHA v0.6 TESTS PASSED — with 1 SKIPPED (KoshaDB integration, see above)"
else
    echo "ALL PRAVAHA v0.6 TESTS PASSED"
fi
