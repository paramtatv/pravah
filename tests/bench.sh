#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
export YANTRA_STEPS=10000000
# the same sources as T1_SRCS in the Makefile
T1_SRCS="src/sha256.t1 src/sha1.t1 src/kosha_bridge.t1 src/resilience.t1 src/otel.t1 src/lipi.t1 src/sankocha.t1 src/vistara.t1 src/vastupathana.t1 src/pramanapatra.t1 src/dvaya.t1 src/bahukhanda.t1 src/satrakosha.t1 src/svikriti.t1 src/seva.t1 src/sevaka.t1 src/pravaha.t1"

echo "=== प्रवाह (Pravaha) v0.6 — Sassembly v1.2.2 (.t1) measurements ==="
echo "What this measures: cold process start of small programs, and one sequential"
echo "keep-alive client on loopback. It does NOT measure server throughput under"
echo "concurrent load (the runtime accepts one TCP client per run)."
echo "Host             : $(uname -s) $(uname -m)"
echo "Source           : $(cat $T1_SRCS | wc -l | tr -d ' ') lines ($(echo $T1_SRCS | wc -w | tr -d ' ') .t1 modules) + $(wc -l < src/pravaha_tcp.t1 | tr -d ' ') lines server entry point"
echo "Stage 1 ELF64    : $(wc -c < build/pravaha_t1.elf | tr -d ' ') bytes (runtime) | $(wc -c < build/pravaha_tcp.elf | tr -d ' ') bytes (keep-alive TCP server)"

echo ""
echo "--- 1. Compile the $(echo $T1_SRCS | wc -w | tr -d ' ') source files to an RV64 ELF (sassembly-build) ---"
/usr/bin/time -p sassembly-build --entry प्रवाहः मुख्यम् -o build/pravaha_t1.elf $T1_SRCS > "${TMPDIR:-/tmp}/pravaha_bench_build.log" 2>&1 || { cat "${TMPDIR:-/tmp}/pravaha_bench_build.log"; exit 1; }
grep -E "^(real|user|sys)" "${TMPDIR:-/tmp}/pravaha_bench_build.log"

BENCH_DIR=$(mktemp -d "${TMPDIR:-/tmp}/pravaha_v06_bench.XXXXXX")
trap 'rm -rf "$BENCH_DIR"' EXIT
YANTRA_FILES="$BENCH_DIR" sassembly-run build/pravaha_t1.elf >/dev/null 2>&1

ELF_SHA=$(shasum -a 256 < build/pravaha_t1.elf | cut -d' ' -f1)
NATIVE_BIN=$(ls -1 "$HOME/.cache/sassembly-native/$ELF_SHA"/*/image.native | head -n 1)

echo ""
echo "--- 2. Pravaha v0.6: the RV64 ELF translated to host code by sassembly-run (cached) ---"
echo "Translated image : $(du -h "$NATIVE_BIN" | cut -f1) ($NATIVE_BIN)"
/usr/bin/time -l sh -c "YANTRA_STEPS=10000000 YANTRA_FILES='$BENCH_DIR' '$NATIVE_BIN' >/dev/null 2>&1" 2>&1 | grep -E "real|maximum resident set size|peak memory footprint"

echo "20 consecutive cold process starts (event-loop demo + 64-byte telemetry file write):"
/usr/bin/time -p sh -c '
  for i in $(seq 1 20); do
    YANTRA_STEPS=10000000 YANTRA_FILES="'"$BENCH_DIR"'" "'"$NATIVE_BIN"'" >/dev/null 2>&1
  done
' 2>&1 | grep -E "^(real|user|sys)"

echo "20 consecutive cold process starts (SHA-256('abc')):"
/usr/bin/time -p sh -c '
  for i in $(seq 1 20); do
    YANTRA_STEPS=10000000 "'"$NATIVE_BIN"'" hash abc >/dev/null 2>&1
  done
' 2>&1 | grep -E "^(real|user|sys)"

echo "20 consecutive cold process starts (100-case parser fuzzer):"
/usr/bin/time -p sh -c '
  for i in $(seq 1 20); do
    YANTRA_STEPS=10000000 "'"$NATIVE_BIN"'" fuzz >/dev/null 2>&1
  done
' 2>&1 | grep -E "^(real|user|sys)"

echo "50 sequential GET /health on ONE keep-alive socket, one curl client, under the yantra-run emulator (not a load test):"
YANTRA_STEPS=50000000 yantra-run --files "$BENCH_DIR" --record-events "$BENCH_DIR/load.log" --listen 127.0.0.1:18399 build/pravaha_tcp.elf >/dev/null 2> "$BENCH_DIR/load.err" &
LPID=$!
for _ in $(seq 1 60); do
    if grep -q "socket: listening" "$BENCH_DIR/load.err" 2>/dev/null; then break; fi
    sleep 0.05
done
URLS=""
for i in $(seq 1 50); do URLS="$URLS http://127.0.0.1:18399/health"; done
/usr/bin/time -p sh -c "curl -s $URLS >/dev/null" 2>&1 | grep -E "^(real|user|sys)"
wait "$LPID"

if command -v node >/dev/null 2>&1; then
    echo ""
    echo "--- 3. Local Node.js $(node -v): cold process start of an equivalent trivial script (20 runs) ---"
    echo "(process-start comparison only; no Node.js HTTP server is benchmarked)"
    NODE_SCRIPT="$BENCH_DIR/pravaha_node.js"
    cat > "$NODE_SCRIPT" << 'EOF'
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const fib = n => { let a = 0, b = 1; for (let i = 2; i <= n; i++) [a, b] = [b, a + b]; return b; };
queueMicrotask(() => {});
setTimeout(() => {}, 0);
setTimeout(() => {}, 0);
fib(10);
crypto.createHash('sha256').update('abc').digest('hex');
fs.writeFileSync(path.join(process.env.BENCH_DIR, 'node_log.bin'), Buffer.alloc(64));
EOF
    /usr/bin/time -l env BENCH_DIR="$BENCH_DIR" node "$NODE_SCRIPT" >/dev/null 2> "$BENCH_DIR/node.err"
    grep -E "real|maximum resident set size|peak memory footprint" "$BENCH_DIR/node.err"
    /usr/bin/time -p sh -c '
      for i in $(seq 1 20); do
        BENCH_DIR="'"$BENCH_DIR"'" node "'"$NODE_SCRIPT"'" >/dev/null
      done
    ' 2>&1 | grep -E "^(real|user|sys)"
fi
