#!/bin/sh
# प्रवाह (Pravaha) v0.2 — Native Apple Silicon Mach-O Benchmark vs Node.js (ZERO Python!)
set -e

ELF="build/pravaha_t1.elf"
SIZE_B=$(wc -c < "$ELF" | tr -d ' ')
LINES=$(wc -l < src/pravaha.t1 | tr -d ' ')
TDIR="/tmp/pravaha_v02_bench_$$"
trap 'rm -rf "$TDIR" /tmp/p_b_rss.txt /tmp/n_b_rss.txt /tmp/n_b.js' EXIT
mkdir -p "$TDIR"

echo "=== प्रवाह (Pravaha) v0.2 Native Sassembly v1.2.1 (.t1) Benchmark ==="
echo "Host             : $(uname -sm)"
echo "Source           : ${LINES} lines (src/pravaha.t1)"
echo "Stage 1 ELF64    : ${SIZE_B} bytes"

echo ""
echo "--- 1. Native Stage 1 Compile (sassembly-build) ---"
/usr/bin/time -p sassembly-build -o "$TDIR/bench.elf" src/pravaha.t1 2>&1 | tail -n 3

YANTRA_FILES="$TDIR" sassembly-run "$ELF" >/dev/null 2>&1
HASH=$(shasum -a 256 "$ELF" | awk '{print $1}')
NAT=$(find "${SASSEMBLY_NATIVE_CACHE:-$HOME/.cache/sassembly-native}/$HASH" -name 'image.native' | head -n 1)

if [ -n "$NAT" ]; then
  echo ""
  echo "--- 2. Translated Native Mach-O Binary (Direct Execution, Persistent Event Log) ---"
  ls -lh "$NAT" | awk '{print "Native Mach-O    : " $5 " (" $9 ")"}'
  rm -f "$TDIR/प्रवाहलेखः"
  /usr/bin/time -l env YANTRA_FILES="$TDIR" "$NAT" >/dev/null 2>/tmp/p_b_rss.txt
  grep -E 'real|maximum resident set size|peak memory footprint' /tmp/p_b_rss.txt
  echo "20 consecutive cold OS process runs (with SSD telemetry write per run):"
  /usr/bin/time -p sh -c "i=0; while [ \$i -lt 20 ]; do rm -f '$TDIR/प्रवाहलेखः'; YANTRA_FILES='$TDIR' '$NAT' >/dev/null 2>&1; i=\$((i+1)); done" 2>&1
fi

if command -v node >/dev/null 2>&1; then
  echo ""
  echo "--- 3. Local Node.js $(node -v) (20 consecutive cold OS process runs) ---"
  cat > /tmp/n_b.js << 'JS'
const fs = require('fs');
let reqs = 0, ok = 0, e401 = 0, e404 = 0, micros = 0, timers = 0;
function fib(n) { let a = 0, b = 1; for (let i = 0; i < n; i++) [a, b] = [b, a + b]; return a; }
function route(rid, tok) {
  reqs++;
  if (rid === 4 && tok !== 108) { e401++; return '401'; }
  if (rid === 1) { ok++; return '200'; }
  if (rid === 2) { ok++; return '200'; }
  if (rid === 3) { ok++; const v = fib(10); queueMicrotask(() => { micros++; }); return String(v); }
  if (rid === 4) { ok++; return '200'; }
  e404++; return '404';
}
queueMicrotask(() => { micros++; });
setTimeout(() => { timers++; }, 0);
setTimeout(() => { timers++; }, 0);
[route(1,0), route(3,0), route(4,0), route(4,108), route(9,0), route(2,0)];
setImmediate(() => { fs.writeFileSync(process.env.LOG_FILE, Buffer.alloc(64)); });
JS
  /usr/bin/time -l env LOG_FILE="$TDIR/node.log" node /tmp/n_b.js >/dev/null 2>/tmp/n_b_rss.txt
  grep -E 'real|maximum resident set size|peak memory footprint' /tmp/n_b_rss.txt
  /usr/bin/time -p sh -c "i=0; while [ \$i -lt 20 ]; do rm -f '$TDIR/node.log'; LOG_FILE='$TDIR/node.log' node /tmp/n_b.js >/dev/null; i=\$((i+1)); done" 2>&1
fi
