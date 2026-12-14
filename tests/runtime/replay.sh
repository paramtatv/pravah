#!/usr/bin/env bash
# Replay the recorded 5,000-request session (data/health5000.events.gz) with no network:
# the server's own work, without socket I/O. Prints time, instructions (emulator) and checks the
# octets sent. Usage: tests/runtime/replay.sh [native|emu|both] [runs=3]
. "$(dirname "$0")/lib.sh"
WHICH="${1:-both}"; RUNS="${2:-3}"
EXPECT=7ce95e908b6617f217dbe7a8748da7199220b421c5b8e02aa3a8a7babd961a3d
gunzip -c tests/runtime/data/health5000.events.gz > "$WORK/health5000.events"
engines="native emu"; [ "$WHICH" = both ] || engines="$WHICH"
for e in $engines; do
    for r in $(seq 1 "$RUNS"); do
        t0=$(now); replay "$e" "$WORK/health5000.events" || true; t1=$(now)
        sha=$(sent_sha "$WORK/replay.err"); st=$(steps_of "$WORK/replay.err" || true)
        ok=ok; [ "$sha" = "$EXPECT" ] || ok="WRONG OCTETS SENT ($sha)"
        echo "replay $e run=$r: $(secs "$t0" "$t1") s  steps ${st:-n/a}  $ok"
        [ "$ok" = ok ] || exit 1
    done
done
