#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "=== प्रवाह (Pravaha) v0.3 Native Sassembly v1.2.1 (.t1) Benchmark ==="
echo "Host             : $(uname -s) $(uname -m)"
echo "Source           : $(cat src/http11.t1 src/pravaha.t1 | wc -l | tr -d ' ') lines (src/http11.t1 + src/pravaha.t1) + $(wc -l < src/pravaha_tcp.t1 | tr -d ' ') lines TCP server"
echo "Stage 1 ELF64    : $(wc -c < build/pravaha_t1.elf | tr -d ' ') bytes (runtime) | $(wc -c < build/pravaha_tcp.elf | tr -d ' ') bytes (live TCP server)"

echo ""
echo "--- 1. Native Stage 1 Multi-Module Compile (sassembly-build) ---"
/usr/bin/time -p sassembly-build --entry प्रवाहः मुख्यम् -o build/pravaha_t1.elf src/http11.t1 src/pravaha.t1 2>&1 | grep -E "^(real|user|sys)"

# Warm translation cache & locate native Mach-O arm64 binary
BENCH_DIR=$(mktemp -d "${TMPDIR:-/tmp}/pravaha_v03_bench.XXXXXX")
trap 'rm -rf "$BENCH_DIR"' EXIT
YANTRA_FILES="$BENCH_DIR" sassembly-run build/pravaha_t1.elf >/dev/null 2>&1

ELF_SHA=$(shasum -a 256 < build/pravaha_t1.elf | cut -d' ' -f1)
NATIVE_BIN=$(ls -1 "$HOME/.cache/sassembly-native/$ELF_SHA"/*/image.native | head -n 1)

echo ""
echo "--- 2. Pravaha v0.3 Native Mach-O arm64 (Event Loop + RFC-9112 + SSD Telemetry Write) ---"
echo "Native Mach-O    : $(du -h "$NATIVE_BIN" | cut -f1) ($NATIVE_BIN)"
/usr/bin/time -l sh -c "YANTRA_FILES='$BENCH_DIR' '$NATIVE_BIN' >/dev/null 2>&1" 2>&1 | grep -E "real|maximum resident set size|peak memory footprint"

echo "20 consecutive cold OS process runs (with SSD telemetry write per run):"
/usr/bin/time -p sh -c '
  for i in $(seq 1 20); do
    YANTRA_FILES="'"$BENCH_DIR"'" "'"$NATIVE_BIN"'" >/dev/null 2>&1
  done
' 2>&1 | grep -E "^(real|user|sys)"

if command -v node >/dev/null 2>&1; then
    echo ""
    echo "--- 3. Local Node.js $(node -v) (20 consecutive cold OS process runs) ---"
    NODE_SCRIPT="$BENCH_DIR/pravaha_node.js"
    cat > "$NODE_SCRIPT" << 'EOF'
const fs = require('fs');
const path = require('path');
const fib = n => { let a = 0, b = 1; for (let i = 2; i <= n; i++) [a, b] = [b, a + b]; return b; };
let ok = 0, unauth = 0, notf = 0;
queueMicrotask(() => {});
setTimeout(() => {}, 0);
setTimeout(() => {}, 0);
const reqs = [
  ['/', 0], ['/api/fib', 0], ['/api/secret', 0], ['/api/secret', 108], ['/missing', 0], ['/health', 0]
];
for (const [r, tok] of reqs) {
  if (r === '/' || r === '/health') ok++;
  else if (r === '/api/fib') { fib(10); ok++; queueMicrotask(() => {}); }
  else if (r === '/api/secret') { if (tok === 108) ok++; else unauth++; }
  else notf++;
}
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
