#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
export YANTRA_STEPS=10000000

echo "=== प्रवाह (Pravaha) v0.6 Native Sassembly v1.2.1 (.t1) Benchmark ==="
echo "Host             : $(uname -s) $(uname -m)"
echo "Source           : $(cat src/sha256.t1 src/kosha_bridge.t1 src/resilience.t1 src/otel.t1 src/sandbox.t1 src/http11.t1 src/pravaha.t1 | wc -l | tr -d ' ') lines (7 pure .t1 modules) + $(wc -l < src/pravaha_tcp.t1 | tr -d ' ') lines Keep-Alive server"
echo "Stage 1 ELF64    : $(wc -c < build/pravaha_t1.elf | tr -d ' ') bytes (runtime) | $(wc -c < build/pravaha_tcp.elf | tr -d ' ') bytes (Keep-Alive TCP + Security/OTel)"

echo ""
echo "--- 1. Native Stage 1 7-Module Compile (sassembly-build) ---"
/usr/bin/time -p sassembly-build --entry प्रवाहः मुख्यम् -o build/pravaha_t1.elf src/sha256.t1 src/kosha_bridge.t1 src/resilience.t1 src/otel.t1 src/sandbox.t1 src/http11.t1 src/pravaha.t1 2>&1 | grep -E "^(real|user|sys)"

BENCH_DIR=$(mktemp -d "${TMPDIR:-/tmp}/pravaha_v05_bench.XXXXXX")
trap 'rm -rf "$BENCH_DIR"' EXIT
YANTRA_FILES="$BENCH_DIR" sassembly-run build/pravaha_t1.elf >/dev/null 2>&1

ELF_SHA=$(shasum -a 256 < build/pravaha_t1.elf | cut -d' ' -f1)
NATIVE_BIN=$(ls -1 "$HOME/.cache/sassembly-native/$ELF_SHA"/*/image.native | head -n 1)

echo ""
echo "--- 2. Pravaha v0.6 Native Mach-O arm64 (Event Loop + FIPS Crypto + Sandbox + OTel + KoshaDB Bridge) ---"
echo "Native Mach-O    : $(du -h "$NATIVE_BIN" | cut -f1) ($NATIVE_BIN)"
/usr/bin/time -l sh -c "YANTRA_STEPS=10000000 YANTRA_FILES='$BENCH_DIR' '$NATIVE_BIN' >/dev/null 2>&1" 2>&1 | grep -E "real|maximum resident set size|peak memory footprint"

echo "20 consecutive cold OS process runs (Event Loop + SSD telemetry write):"
/usr/bin/time -p sh -c '
  for i in $(seq 1 20); do
    YANTRA_STEPS=10000000 YANTRA_FILES="'"$BENCH_DIR"'" "'"$NATIVE_BIN"'" >/dev/null 2>&1
  done
' 2>&1 | grep -E "^(real|user|sys)"

echo "20 consecutive cold OS process runs (Native arm64 FIPS 180-4 SHA-256('abc')):"
/usr/bin/time -p sh -c '
  for i in $(seq 1 20); do
    YANTRA_STEPS=10000000 "'"$NATIVE_BIN"'" hash abc >/dev/null 2>&1
  done
' 2>&1 | grep -E "^(real|user|sys)"

echo "20 consecutive cold OS process runs (Native arm64 100-Case Adversarial Parser Fuzzer):"
/usr/bin/time -p sh -c '
  for i in $(seq 1 20); do
    YANTRA_STEPS=10000000 "'"$NATIVE_BIN"'" fuzz >/dev/null 2>&1
  done
' 2>&1 | grep -E "^(real|user|sys)"

echo "50 sequential HTTP/1.1 Keep-Alive requests on 1 live TCP socket (pravaha_tcp.elf):"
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
    echo "--- 3. Local Node.js $(node -v) (20 consecutive cold OS process runs) ---"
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
