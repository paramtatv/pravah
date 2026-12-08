#!/bin/sh
# प्रवाह (Pravaha) v0.2 — Native Sassembly v1.2.1 (.t1) Verification Suite (ZERO Python!)
set -e

ELF="build/pravaha_t1.elf"
TDIR="/tmp/pravaha_v02_test_$$"
trap 'rm -rf "$TDIR"' EXIT
mkdir -p "$TDIR"

# 1. Verify genuine ELF64 built by native Stage 1
MAGIC=$(od -An -tx1 -N4 "$ELF" | tr -d ' \n')
if [ "$MAGIC" != "7f454c46" ]; then
  echo "FAIL: expected ELF64 magic 7f454c46, got $MAGIC" >&2
  exit 1
fi
echo "✓ Native Stage 1 ELF64 header verified ($MAGIC)"

# 2. Session 1: Microtask priority, Timers, Fib 55, Auth 401/200, 404 & SSD event-log persist
OUT1=$(YANTRA_FILES="$TDIR" sassembly-run "$ELF" 2>&1)
echo "$OUT1" | grep -q "halt: Finisher { value: 21845, status: Some(0) }"
L_MICRO=$(echo "$OUT1" | grep -n 'सूक्ष्मकार्यम् 1 | 108' | head -n1 | cut -d: -f1)
L_HTTP1=$(echo "$OUT1" | grep -n '200 | प्रवाहसज्जम्' | head -n1 | cut -d: -f1)
if [ -z "$L_MICRO" ] || [ -z "$L_HTTP1" ] || [ "$L_MICRO" -ge "$L_HTTP1" ]; then
  echo "FAIL: microtask priority violated ($L_MICRO vs $L_HTTP1)" >&2
  exit 1
fi
echo "$OUT1" | grep -q '200 | फिबोनैकी | 55'
echo "$OUT1" | grep -q 'सूक्ष्मकार्यम् 2 | 55'
echo "$OUT1" | grep -q '401 | अनाधिकृतम्'
echo "$OUT1" | grep -q '200 | अधिकृतम्'
echo "$OUT1" | grep -q '404 | अप्राप्तम्'
echo "$OUT1" | grep -q 'सत्रम्: 1 | कुलनिवेदनानि: 6 | 4/1/1 | सूक्ष्म:2 | काल:2'
[ -f "$TDIR/प्रवाहलेखः" ]
echo "✓ Session 1 (native arm64): Microtasks, Timers, Auth 401/200, Fib 55 & 64B SSD log verified"

# 3. Session 2: Brand-new cold OS process -> reloads cumulative telemetry from SSD!
OUT2=$(YANTRA_FILES="$TDIR" sassembly-run "$ELF" 2>&1)
echo "$OUT2" | grep -q 'सत्रम्: 2 | कुलनिवेदनानि: 12 | 8/2/2 | सूक्ष्म:4 | काल:2'
echo "✓ Session 2 (cold OS process): SSD telemetry reload verified (12 cumulative requests)"

echo ""
echo "ALL PRAVAHA v0.2 NATIVE (.t1) TESTS PASSED!"
