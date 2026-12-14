# Three runtime changes Pravaha asks of Sassembly

This page is for the Sassembly maintainers. It asks for three runtime changes. For each, it gives the measurements that show the need, how to reproduce them, and the test Pravaha will run to accept the change. The design of each change is the runtime's to decide; where this page proposes an interface, it is only a proposal.

The measurements were taken on 2026-12-14 on an Apple M5 Max (Darwin arm64) with the Sassembly `v1.2.2` aarch64-macos package. The raw output is in [tests/runtime/results/2026-12-14-aarch64-macos.txt](../tests/runtime/results/2026-12-14-aarch64-macos.txt).

## How to run the measurements

```bash
make build                                      # build/pravaha_tcp.elf with the sassembly-build on PATH
tests/runtime/seq_keepalive.sh native 5000 3    # 5,000 sequential requests, one keep-alive connection
tests/runtime/replay.sh both 3                  # the same session replayed with no network
tests/runtime/big_response.sh native 5 3        # 5 responses of 1 MiB on one connection
tests/runtime/many_clients.sh native 8 100      # 8 clients at once, 100 requests each
tests/runtime/rust_baseline.sh 5000 3           # the same client against two Rust servers (needs cargo)
```

Every script takes `native` (the translated runtime, `$SASSEMBLY_RUN`, default `sassembly-run`) or `emu` (`$YANTRA_RUN`, default `yantra-run`). `ELF=` selects another server image. Each script checks what the server sent, not only how long it took:

- `seq_keepalive.sh` and `replay.sh` compare the SHA-256 of the octets sent with the expected value.
- `big_response.sh` compares every response with the file.
- `many_clients.sh` counts the `200` answers each client received.

`tests/runtime/data/health5000.events.gz` is the recorded 5,000-request session that `replay.sh` uses. It holds 5,001 socket records, 420,000 octets received and 625,000 sent. Its sent SHA-256 is `7ce95e908b6617f217dbe7a8748da7199220b421c5b8e02aa3a8a7babd961a3d`.

## What was measured

| Measurement | native (`v1.2.2` `sassembly-run`) | emulator (`yantra-run`) | Rust, std only, one thread | Rust, axum + tokio |
|---|---|---|---|---|
| 5,000 sequential `GET /health`, one connection | 3.79–3.85 s | 3.03–3.11 s | 0.48–0.50 s | 0.50–0.52 s |
| The same session replayed, no network (382,940,341 instructions) | 2.26–2.34 s | 1.92–1.94 s | — | — |
| 5 responses of 1 MiB, one connection | 28.6–28.8 s (0.2 MiB/s) | 10.8–11.4 s (0.4–0.5 MiB/s) | — | — |
| 8 clients at once, 100 requests each | 100 of 800 answered | 100 of 800 answered | — | — |
| Peak memory of the server | 5.7 MB | about 1.09 GB (see the note below) | 1.9 MB | 3.1 MB |

The Rust servers answer the same requests from the same client; their sources are in `tests/runtime/rust/`. The std-only server has the same shape as Pravaha's: one thread, blocking, one client at a time. The axum server also served 50 clients at once at about 157,000 requests per second; Pravaha cannot be measured that way.

The emulator's memory is not Pravaha's own: the `v1.2.2` compiler reserves a 1 GiB record region in every image (`v1.2.1`: 512 MiB), and `yantra-run` maps all of it, so each run also starts about 0.4 s later. The instruction count is the same under both compilers.

## 1. Buffered socket output

**The need.** Each octet a program stores to the W-377 TX register is one `sendto()` system call, in `yantra-run` and in the native runtime (`tools/native-spike/SOCKET.md` §4). A 1 MiB response is therefore about a million system calls. Natively it takes about 5.7 s, which is 0.2 MiB/s. A `GET /health` response of 125 octets costs 125 system calls. Of the 3.8 s that 5,000 such requests take natively, the replay with no network accounts for 2.3 s. Most of the rest is socket I/O.

Pravaha writes every response through the TX register one octet at a time and cannot batch them itself. KoshaDB has asked for the same change.

**Proposal.** Keep the meaning of W-377 octet for octet. Add each TX store to a host buffer, and send the buffer with one `write`/`sendto` in four cases: when the guest next waits for input (a read of the RX register with nothing queued, or a wait), when the connection closes, when the program halts, and when the buffer fills (for example at 64 KiB). The socket log, the `YANTRA_SOCK_SENT` side file and the `sent sha256` line should stay as they are. A send failure is then reported for the flush.

**How Pravaha will test it.**

1. `PRAVAHA_NATIVE_RUN=<new sassembly-run> make test` and `make test` with the new `yantra-run` pass. This is the full suite, which checks every response octet for octet, and replays every recorded session to the same SHA-256 of the octets sent.
2. `tests/runtime/big_response.sh native 5 3`: all five responses still equal the file, and the time falls from about 28.7 s to under 1 s. One MiB a second is not enough; the target is the speed of the file read itself.
3. `tests/runtime/seq_keepalive.sh native 5000 3`: the octets sent are unchanged, and the time falls toward the no-network replay time, about 2.3 s.
4. `tests/runtime/replay.sh both 3`: a log recorded before the change still replays to the same SHA-256.
5. On Linux, `strace -f -c -e trace=sendto,write` over `big_response.sh native 1 1` shows a few dozen send calls, not about a million.

## 2. Faster native code

**The need.** The translated runtime is meant to run an image faster than the emulator. For Pravaha's server it runs slower. It replays the 5,000-request session, 382,940,341 RV64 instructions, in 2.26–2.34 s, against 1.92–1.94 s for `yantra-run`. That is about 166 million instructions a second natively and 199 million emulated. Live, the native server also takes longer: 3.8 s against 3.1 s.

Pravaha's per-request work is its own to reduce, and it is working on that (about 76,600 instructions a request today). The rate at which an instruction runs is the runtime's. Pravaha reads and writes the socket one octet at a time through device registers, so the cost may lie in device access rather than in the translated code. A report that separates the two would help: the replay with the socket device stubbed out, or a profile.

**How Pravaha will test it.**

1. The full suite passes natively, as above.
2. `tests/runtime/replay.sh both 3`: the octets sent are unchanged, and native is faster than the emulator. The target is at least three times faster, about 0.65 s or less for the 5,000-request replay.
3. `tests/runtime/seq_keepalive.sh native 5000 3` improves by about the same amount, once socket output is buffered (request 1).

## 3. Many connections

**The need.** A server runtime must serve more than one client at a time. Today `--listen` accepts one loopback client, and the run ends when that client closes. With eight clients at once, the first gets all 100 of its answers, and the other seven get none.

**What Pravaha already has.** The framework keeps a connection table of up to 64 places (`सम्पर्कस्थितिः`, `src/seva.t1`). Each place holds what has arrived on one connection and how far its request has been read. Requests may arrive in pieces on several connections at once. The CLI command `bahu` feeds the table offline, and tests 11, 13 and 15 of `make test` check it: split requests, pipelining, uploads interleaved on two connections, a full table answered `503`, and connections that close early. Only the source of the octets is missing.

**Proposal.** The smallest form Pravaha could use is in [RUNTIME_NEEDS.md](RUNTIME_NEEDS.md#1-a-socket-device-that-serves-many-clients):

- read the next event: a connection id with *opened*, *octets arrived* (with the octets) or *closed*;
- write octets to a connection id;
- close a connection id;
- wait without spinning when no event is ready.

Every event should go into the socket log, so that a run with many clients replays exactly, as a one-client run does today.

**How Pravaha will test it.** Acceptance has two steps, because Pravaha must connect its table to the new device:

1. The runtime's own test of the device, which is the Sassembly side's to write.
2. Once the interface is released, Pravaha adds the adapter. Then:
   - `tests/runtime/many_clients.sh native 8 100` and `... emu 8 100` print `PASS`: all 800 requests are answered `200`;
   - replaying the recorded log sends the same octets;
   - the full suite passes on both engines;
   - with 64 clients, the 65th is answered `503` and is admitted once another closes, as test 11 checks offline today.

## Notes for the reviewer

- All scripts are bash and need `curl` and `python3` (for the clock). `rust_baseline.sh` also needs `cargo`. Nothing else is installed.
- The ports used are 18901–18999 and 19101–19199 on 127.0.0.1.
- The numbers above vary from run to run with the load on the host by about 10%. Compare the engines with each other within one run of the scripts.
