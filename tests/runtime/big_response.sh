#!/usr/bin/env bash
# Socket output volume: K requests for a 1 MiB file on one keep-alive connection.
# Each octet sent is one sendto() today, so this is dominated by system calls.
# Usage: tests/runtime/big_response.sh [native|emu] [K=10] [runs=3]
. "$(dirname "$0")/lib.sh"
ENGINE="${1:-native}"; K="${2:-10}"; RUNS="${3:-3}"
head -c 1048576 /dev/zero | tr '\0' 'p' > "$WORK/files/public/one-mib.bin"   # .bin: never gzipped
port=18950
for r in $(seq 1 "$RUNS"); do
    port=$((port + 1))
    : > "$WORK/cfg"
    for i in $(seq 1 "$K"); do printf 'url = "http://127.0.0.1:%s/files/one-mib.bin"\noutput = "%s/got.%s"\n' "$port" "$WORK" "$i" >> "$WORK/cfg"; done
    serve "$ENGINE" "$port" "$WORK/live.$port.log"
    t0=$(now); curl -s -K "$WORK/cfg"; t1=$(now)
    wait "$SERVER_PID" || true
    for i in $(seq 1 "$K"); do cmp -s "$WORK/got.$i" "$WORK/files/public/one-mib.bin" || { echo "response $i differs from the file" >&2; exit 1; }; done
    echo "big_response $ENGINE k=$K x 1 MiB run=$r: $(secs "$t0" "$t1") s  ($(python3 -c "print('%.1f' % ($K / ($t1 - $t0)))") MiB/s)  all $K responses equal the file"
done
