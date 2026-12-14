#!/usr/bin/env bash
# Shared by the runtime measurements in tests/runtime/. Engines:
#   native  $SASSEMBLY_RUN (default: sassembly-run), the translated runtime
#   emu     $YANTRA_RUN (default: yantra-run), the emulator
set -euo pipefail
cd "$(dirname "$0")/../.."
SASSEMBLY_RUN="${SASSEMBLY_RUN:-sassembly-run}"
YANTRA_RUN="${YANTRA_RUN:-yantra-run}"
ELF="${ELF:-build/pravaha_tcp.elf}"
export YANTRA_STEPS="${YANTRA_STEPS:-100000000000}"
WORK=$(mktemp -d "${TMPDIR:-/tmp}/pravaha_rt.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/files/public"

now() { python3 -c 'import time; print(time.time())'; }
secs() { python3 -c "import sys; print('%.2f' % (float(sys.argv[2]) - float(sys.argv[1])))" "$1" "$2"; }

# serve <engine> <port> <log>: start the server in the background; PID in $SERVER_PID
serve() {
    local err="$WORK/serve.$2.err"
    if [ "$1" = native ]; then
        YANTRA_FILES="$WORK/files" "$SASSEMBLY_RUN" --record-events "$3" --listen "127.0.0.1:$2" "$ELF" > "$WORK/serve.$2.out" 2> "$err" &
    else
        "$YANTRA_RUN" --files "$WORK/files" --record-events "$3" --listen "127.0.0.1:$2" "$ELF" > "$WORK/serve.$2.out" 2> "$err" &
    fi
    SERVER_PID=$!
    for _ in $(seq 1 600); do
        if grep -q "socket: listening" "$err" 2>/dev/null; then return 0; fi
        sleep 0.05
    done
    echo "the server did not start listening; its stderr:" >&2; cat "$err" >&2; exit 1
}

# replay <engine> <log>: run the server on a recorded log, no network; stderr to $WORK/replay.err
replay() {
    if [ "$1" = native ]; then
        YANTRA_FILES="$WORK/files" "$SASSEMBLY_RUN" --events "$2" "$ELF" > /dev/null 2> "$WORK/replay.err"
    else
        "$YANTRA_RUN" --files "$WORK/files" --events "$2" "$ELF" > /dev/null 2> "$WORK/replay.err"
    fi
}

sent_sha() { grep -a -o 'sent sha256 [0-9a-f]*' "$1" | awk '{print $3}'; }
steps_of() { grep -a -o 'steps: [0-9]*' "$1" | awk '{print $2}'; }

# a curl config: N sequential GETs of URL on one keep-alive connection
curl_config() {   # curl_config <n> <url> <file>
    : > "$3"
    for _ in $(seq 1 "$1"); do printf 'url = "%s"\noutput = "/dev/null"\n' "$2" >> "$3"; done
}
