#!/bin/sh
# प्रवाह (Pravaha) — Native Cold OS Process Benchmark vs Node.js (ZERO Python!)
set -e

ELF="build/pravaha.elf"
FULL_SAS="build/pravaha_full.sas"
SIZE_B=$(wc -c < "$ELF" | tr -d ' ')
LINES=$(wc -l < "$FULL_SAS" | tr -d ' ')

echo "=== प्रवाह (Pravaha) Native ARM64 Benchmark vs Node.js ==="
echo "Host             : $(uname -sm)"
echo "Engine Source    : ${LINES} lines (100% pure .sas)"
echo "ELF64 Binary Size: ${SIZE_B} bytes"

echo ""
echo "--- 1. Native sadhana full compile (1 run) ---"
/usr/bin/time -p sadhana "$FULL_SAS" /tmp/pravaha_bench.elf 2>&1 | tail -n 4
rm -f /tmp/pravaha_bench.elf

echo ""
echo "--- 2. Native yantra-run FULL COLD OS PROCESS (1 run with RSS) ---"
/usr/bin/time -l yantra-run "$ELF" >/dev/null 2>/tmp/pravaha_rss.txt
grep -E 'real|maximum resident set size|peak memory footprint|instructions retired' /tmp/pravaha_rss.txt
rm -f /tmp/pravaha_rss.txt

echo ""
echo "--- 3. Native yantra-run 20 consecutive cold OS process runs ---"
/usr/bin/time -p sh -c 'i=0; while [ $i -lt 20 ]; do yantra-run build/pravaha.elf >/dev/null 2>&1; i=$((i+1)); done' 2>&1

if command -v node >/dev/null 2>&1; then
  echo ""
  echo "--- 4. Local Node.js $(node -v) FULL COLD OS PROCESS (1 run with RSS + 20 runs) ---"
  cat > /tmp/pravaha_node.js << 'JS'
let reqs = 0, ok = 0, e401 = 0, e404 = 0, micros = 0, timers = 0;
function fib(n) { let a = 0, b = 1; for (let i = 0; i < n; i++) [a, b] = [b, a + b]; return a; }
function route(rid, tok) {
  reqs++;
  if (rid === 4 && tok !== 108) { e401++; return '401'; }
  if (rid === 1) { ok++; return '{"engine":"Node"}'; }
  if (rid === 2) { ok++; return `{"ok":true,"requests":${reqs}}`; }
  if (rid === 3) { ok++; const v = fib(10); queueMicrotask(() => { micros++; }); return `{"n":10,"fib":${v}}`; }
  if (rid === 4) { ok++; return '{"access":"granted"}'; }
  e404++; return '404';
}
queueMicrotask(() => { micros++; });
setTimeout(() => { timers++; }, 0);
setTimeout(() => { timers++; }, 0);
const out = [route(1,0), route(3,0), route(4,0), route(4,108), route(9,0), route(2,0)];
setImmediate(() => { if (out.length !== 6) process.exit(1); });
JS
  /usr/bin/time -l node /tmp/pravaha_node.js >/dev/null 2>/tmp/node_rss.txt
  grep -E 'real|maximum resident set size|peak memory footprint' /tmp/node_rss.txt
  /usr/bin/time -p sh -c 'i=0; while [ $i -lt 20 ]; do node /tmp/pravaha_node.js >/dev/null; i=$((i+1)); done' 2>&1
  rm -f /tmp/pravaha_node.js /tmp/node_rss.txt
fi
