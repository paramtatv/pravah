#!/usr/bin/env bash
# pravaha-supervise.sh: keep a Pravaha application listening on 127.0.0.1:PORT.
#
# The Sassembly runtime serves one connection per run. The program ends when that connection
# ends; the built-in server also ends it after 1,000 requests. This script starts the program
# again at once, each time with a new event log, so a proxy in front (deploy/Caddyfile) always
# finds it listening. See docs/deploy.md.
#
# Usage:  deploy/pravaha-supervise.sh APP.elf [PORT]
#
# Environment (all optional):
#   PRAVAHA_RUN        the sassembly-run to use                  (default: sassembly-run on PATH)
#   PRAVAHA_FILES      the file root the program may use         (default: ./data)
#   PRAVAHA_LOG_DIR    where logs go                             (default: ./logs)
#   PRAVAHA_KEEP_LOGS  how many event logs to keep, newest first (default: 200; 0 keeps all)
#   PRAVAHA_STEPS      the instruction limit of one run          (default: 100000000000)
#
# In PRAVAHA_LOG_DIR:
#   requests.log   the program's output (one line per request), each line with the time
#   runtime.log    the runtime's notices, and a line for each run that ended with an error
#   events/        one event log per run; `sassembly-run --events LOG APP.elf` replays it
#
# The event logs hold every octet the clients sent, passwords and cookies included. The script
# creates its files readable by their owner only.
#
# Stop it with SIGTERM or SIGINT: the run in progress is stopped and the script ends.

set -u
umask 077

if [ $# -lt 1 ] || [ $# -gt 2 ]; then
    echo "usage: $0 APP.elf [PORT]" >&2
    exit 2
fi
ELF=$1
PORT=${2:-8080}
RUN=${PRAVAHA_RUN:-sassembly-run}
FILES=${PRAVAHA_FILES:-./data}
LOG_DIR=${PRAVAHA_LOG_DIR:-./logs}
KEEP=${PRAVAHA_KEEP_LOGS:-200}
STEPS=${PRAVAHA_STEPS:-100000000000}

case $PORT in
    ''|*[!0-9]*) echo "$0: PORT must be a number, not '$PORT'" >&2; exit 2 ;;
esac
if [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
    echo "$0: PORT must be 1..65535" >&2; exit 2
fi
case $KEEP in
    ''|*[!0-9]*) echo "$0: PRAVAHA_KEEP_LOGS must be a number" >&2; exit 2 ;;
esac
if [ ! -f "$ELF" ]; then
    echo "$0: no program at '$ELF'" >&2; exit 2
fi
if ! command -v "$RUN" > /dev/null 2>&1; then
    echo "$0: '$RUN' not found; set PRAVAHA_RUN to a sassembly-run that takes --listen (v1.2.2 or later)" >&2
    exit 2
fi
mkdir -p "$FILES" "$LOG_DIR/events" || exit 2
# the runtime wants absolute paths for the file root
FILES=$(cd "$FILES" && pwd)

now() { date -u +%Y-%m-%dT%H:%M:%SZ; }
note() { printf '%s supervise: %s\n' "$(now)" "$*" >> "$LOG_DIR/runtime.log"; }
stamp() { while IFS= read -r line; do printf '%s %s\n' "$(now)" "$line"; done; }

# Remove all but the newest $KEEP event logs. Their names hold no spaces (see below).
prune() {
    [ "$KEEP" -eq 0 ] && return
    ls -1t "$LOG_DIR/events" 2>/dev/null | grep '\.log$' | tail -n +"$((KEEP + 1))" |
        while IFS= read -r old; do rm -f "$LOG_DIR/events/$old"; done
}

STOP=0
CHILD=
on_signal() {
    STOP=1
    if [ -n "$CHILD" ]; then kill -TERM "$CHILD" 2> /dev/null; fi
}
trap on_signal TERM INT

# One reader stamps the program's output with the time, for all runs. Each run writes to it
# through descriptor 3, which stays open between runs.
FIFO="$LOG_DIR/.requests.$$.fifo"
rm -f "$FIFO"
mkfifo "$FIFO" || exit 2
stamp < "$FIFO" >> "$LOG_DIR/requests.log" &
STAMPER=$!
exec 3> "$FIFO"
rm -f "$FIFO"

note "serving $ELF on 127.0.0.1:$PORT (file root $FILES)"
RUNS=0
PAUSE=0
while [ "$STOP" -eq 0 ]; do
    RUNS=$((RUNS + 1))
    LOG="$LOG_DIR/events/$(date -u +%Y%m%dT%H%M%SZ)-$$-$RUNS.log"
    YANTRA_STEPS=$STEPS YANTRA_FILES=$FILES "$RUN" --record-events "$LOG" --listen "127.0.0.1:$PORT" "$ELF" \
        >&3 2>> "$LOG_DIR/runtime.log" &
    CHILD=$!
    # a signal interrupts wait; wait again until the run has really ended
    wait "$CHILD"; RC=$?
    while kill -0 "$CHILD" 2> /dev/null; do wait "$CHILD"; RC=$?; done
    CHILD=
    if [ "$RC" -eq 0 ]; then
        PAUSE=0
    elif [ "$STOP" -eq 0 ]; then
        # an error (the port is taken, the runtime refused something): wait before the next
        # run, longer each time, up to 5 seconds, so a fault does not spin
        note "run $RUNS ended with status $RC; event log $LOG"
        case $PAUSE in
            0) PAUSE=0.2 ;; 0.2) PAUSE=0.5 ;; 0.5) PAUSE=1 ;; 1) PAUSE=2 ;; *) PAUSE=5 ;;
        esac
        sleep "$PAUSE"
    fi
    prune
done
# let the reader write what is left
exec 3>&-
wait "$STAMPER" 2> /dev/null
note "stopped after $RUNS runs"
