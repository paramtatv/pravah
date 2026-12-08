#!/bin/sh
# प्रवाह (Pravaha) — 100% Native Verification Suite (ZERO Python!)
set -e

ELF="build/pravaha.elf"

# 1. Verify genuine ELF64 header
MAGIC=$(od -An -tx1 -N4 "$ELF" | tr -d ' \n')
if [ "$MAGIC" != "7f454c46" ]; then
  echo "FAIL: expected ELF64 magic 7f454c46, got $MAGIC" >&2
  exit 1
fi
echo "✓ ELF64 header verified ($MAGIC)"

# 2. Execute natively on yantra-run
OUT=$(yantra-run "$ELF" 2>&1)

echo "$OUT" | grep -q "halt: Finisher { value: 21845, status: Some(0) }"
echo "✓ Native RV64I execution exited cleanly (status 0)"

# 3. Verify Microtask priority (fires BEFORE first HTTP 200 response!)
L_MICRO=$(echo "$OUT" | grep -n '\[MICROTASK\] Promise/Callback #1 -> value=108' | head -n1 | cut -d: -f1)
L_HTTP1=$(echo "$OUT" | grep -n '{"engine":"Pravaha"' | head -n1 | cut -d: -f1)
if [ -z "$L_MICRO" ] || [ -z "$L_HTTP1" ] || [ "$L_MICRO" -ge "$L_HTTP1" ]; then
  echo "FAIL: microtask priority violated ($L_MICRO vs $L_HTTP1)" >&2
  exit 1
fi
echo "✓ Microtask #1 fired before Tick 1 HTTP request (line $L_MICRO < $L_HTTP1)"

# 4. Verify dynamic Fibonacci route + post-response microtask
echo "$OUT" | grep -q '{"n":10,"fib":55}'
echo "$OUT" | grep -q '\[MICROTASK\] Promise/Callback #2 -> value=55'
echo "✓ GET /api/fib computed F(10)=55 + spawned post-response microtask"

# 5. Verify Auth Middleware (401 without token, 200 with token 108) & 404 & Timers
echo "$OUT" | grep -q 'HTTP/1.1 401 Unauthorized'
echo "$OUT" | grep -q '{"access":"granted","role":"architect","auth":"karaka-verified"}'
echo "$OUT" | grep -q 'HTTP/1.1 404 Not Found'
echo "$OUT" | grep -q '\[TIMER\] setTimeout #1 fired at tick=2'
echo "$OUT" | grep -q '\[TIMER\] setTimeout #2 fired at tick=4'
echo "$OUT" | grep -q 'Total Reqs: 6 | 200 OK: 4 | 401 Auth: 1 | 404 Miss: 1 | Microtasks: 2 | Timers: 2'
echo "✓ Auth 401/200, 404, Timers, and exact Event-Loop Telemetry verified"

echo ""
echo "ALL PRAVAHA NATIVE TESTS PASSED!"
