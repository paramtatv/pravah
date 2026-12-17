<img src="../assets/readme/banner-ops.png" alt="Operating Pravaha: build, test, measure, log and replay" width="100%">

# Operations

This guide covers building and testing Pravaha, the measurements and the conditions they were taken under, the access log, the native route, the legacy T0 interpreter, what Pravaha is not yet, and what it needs from the Sassembly runtime.

## Contents

1. [Building and testing](#1-building-and-testing)
2. [Measurements](#2-measurements)
3. [Access log, metrics and replay](#3-access-log-metrics-and-replay)
4. [The legacy T0 interpreter](#4-the-legacy-t0-interpreter)
5. [What Pravaha is not yet](#5-what-pravaha-is-not-yet)
6. [Runtime needs and roadmap](#6-runtime-needs-and-roadmap)

## 1. Building and testing

Nothing under `build/` is committed. Every ELF is built from `src/`.

You need:

- **Sassembly `v1.2.2`** native package (`sassembly-build`, `sassembly-run`) from the [Sassembly releases](https://github.com/paramtatv/sassembly/releases).
- **`yantra-run`** with the `--listen` socket device, for the TCP server under the emulator, which is what `make serve` and `make test` use unless told otherwise. The native package does not include it; build it from the Sassembly `v1.1.0` source (`crates/yantra`). It is not needed for the native route below.
- **`bash`, `curl`, `xxd`, `gunzip` and `python3`** for the tests (`python3` runs the WebSocket client `tests/ws_client.py` and the HTTP/2 client `tests/h2_client.py`, checks tokens, and writes KoshaDB recovery files with `tests/kosha_files.py`). A `curl` built with HTTP/2 (`curl -V` lists `HTTP2`) also runs the HTTP/2 checks with a real client; without it they are skipped and the suite says so. `make gen-check` runs `tools/gen/test_h2.py`, which talks to the HTTP/2 module with the Python package `h2` as the client when it is installed. The tests do not use `openssl`: signatures are computed by Pravaha's own `hmac` command, which the suite first checks against the RFC 4231 test vector.
- Optional: a built **KoshaDB** at `../kosha_db` (or `KOSHA_ELF=path`) for the integration test. Without it that test prints `SKIPPED` and the summary line says so. `PRAVAHA_REQUIRE_KOSHA=1` turns the skip into a failure.

```bash
make build                         # CLI, built-in demo server and the example application
make app APP=examples/namaste.t1   # build and serve an application of your own
make test                          # full suite (native; NATIVE=0 for the emulator)
make gen-check                     # the generated modules match tools/gen, and the Python models pass (needs python3)
make bench                         # the measurements in section 2

make cli ARGS="hash abc"           # SHA-256
make cli ARGS="hmac mykey hello"   # HMAC-SHA256
make cli ARGS="fib 20"             # {"n":20,"fib":6765}
make cli ARGS="fuzz"               # 100 generated connections through the framework, offline
# many connections, offline: each argument is one arrival, "<connection>:<octets>"
YANTRA_STEPS=200000000 sassembly-run build/pravaha_t1.elf bahu '1:GET /hea' $'2:GET /health HTTP/1.1\r\n\r\n' $'1:lth HTTP/1.1\r\n\r\n'

mkdir -p data && printf 'a-secret-of-16+-octets' > data/प्रवाहकुञ्जी
make serve PORT=8080               # one client, then the server exits (native)
make serve PORT=8080 NATIVE=0      # the same, under the yantra-run emulator
curl -si -H "traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01" http://127.0.0.1:8080/health
make replay                        # re-run the recorded session offline
```

**The native route (the default).** `make serve`, `make replay`, `make app` and `make test` run natively, with no emulator, through `sassembly-run --record-events LOG --listen 127.0.0.1:PORT` and `sassembly-run --events LOG`. The `sassembly-run` of the `v1.2.2` package takes these flags; the `v1.2.1` one refuses them, and `make test` then stops with a message saying so. Point `SASSEMBLY_RUN=<path>` (or, for `tests/run_tests.sh` alone, `PRAVAHA_NATIVE_RUN=<path>`) at a `v1.2.2` `sassembly-run` if the one on `PATH` is older. `NATIVE=0` (for `tests/run_tests.sh`, `PRAVAHA_ENGINE=emu`) uses the `yantra-run` emulator instead. The full suite passes on both engines. Natively the replay check compares the SHA-256 of the octets sent; the step-count check applies to the emulator only, so the emulator remains the tool for counting instructions. The native route is not faster yet: after the per-request work was cut in half, 5,000 sequential keep-alive requests took 3.68–3.94 s natively and 2.44–2.46 s emulated; the time goes to the runtime's socket output and native code, not to Pravaha's own instructions.

**The instruction budget.** The server halts after `YANTRA_STEPS` instructions (`make serve` and `make app` set `STEPS=1000000000`).

What `make test` checks:

1. SHA-256 and HMAC-SHA256 against published vectors; the fuzzer run (100 generated requests, of which the 25 traversal paths must get `403` and none may crash the parser).
2. One 22-request keep-alive session: the bucket drains and refills, the breaker opens and half-opens on real bridge faults, signed requests are accepted, and replayed or altered ones are refused.
3. The signed route without a key file answers `503`.
4. Replaying the recorded session gives the same instruction count and the same SHA-256 of the octets sent.
5. With KoshaDB present: rows are read through the bridge, and the breaker closes again once the database files appear.
6. Path validation (`403`), `X-Trace-Id` echo, `/metrics` counters. Then the built-in server in both scripts: hashing routes, the streamed response (chunked, HTTP/1.0, `HEAD`), `405`, exact replay.
7. The framework: the example application over 13 requests in both scripts, exact replay, content negotiation by `Accept` (JSON, text, HTML, `406`), pipelining (also after a body refused as not JSON), HTTP/1.0 close, and the `413`, `501` and `431` refusals. Then path parameters, chunked request bodies (extension, trailer, pipelining, `400` and `413` refusals) and `Expect: 100-continue`.
8. Static files over 26 requests: index files, content types, the `404`, `403` and dotfile refusals, files of 342 KB and 150 KB, an empty file, gzip responses checked with `gunzip`, and `ETag` / `If-None-Match` (`304`, a list, `*`, `HEAD`). `Range` over 8 more requests: a first range, a suffix, an open end, `416` past the end, several ranges, `If-Range` and `HEAD` (the whole file), and a `206` that is never compressed. Every file says `Cache-Control: public, max-age=0`. Then 27 traversal and dotfile attempts, none of which may return the signing key. Then the example application's own limits: a file of exactly `पत्रसीमा` octets is served and longer ones are `500`, also after a long written response has grown the buffer past `पत्रसीमा`; a written response of 168,923 octets is sent whole and one over `उत्तरसीमा` is `500`; a 300,041-octet JSON body is read whole under the example's `देहसीमा` of 1 MiB; downloads of an ASCII, a Devanagari and a quoted file name, with `filename*=` decoded as strict UTF-8 and checked against the name on disk; `Cache-Control: public, max-age=3600` from the example's `पत्रसञ्चयकालः`.
9. Request bodies and cookies over 18 requests: form fields in both scripts, a repeated field, a body that is not a form; JSON members with escapes, `\u` keys, nesting, and mistyped bodies; a body that is not JSON refused `400`, also under `application/problem+json`, and not checked under another type; cookies read, set with attributes and removed; exact replay.
10. Nested JSON, multipart forms and signed cookies over 20 requests: members inside objects and lists, fractions, exponents and numbers below zero; an upload in both scripts, a quoted boundary, a file with no name, a body cut short; a JSON body cut short refused `400`; signed cookies checked against Pravaha's own HMAC-SHA256, and six forgeries refused (altered value, another cookie's signature, upper-case digits, a short signature, no signature, no cookie); exact replay.
11. Many connections, offline: `bahu` feeds the built-in server octets in pieces on five connections at once (a split request line, a split body, a split chunked body, pipelined requests), and each request is answered on its own connection. With eight places open a ninth connection gets `503`, and is admitted once one closes; a `501` and an HTTP/1.0 request end only their own connection. This tests the framework's bookkeeping, not concurrency over sockets.
12. Sessions and uploads over 18 requests, with a file root for the session start number: a session found by its signed cookie alone; four cookies that must not open one (a signature moved to another session's number, a well-signed number for a session that is not kept, another start number, an ended session); uploads of 200,000 octets taken in pieces, by Content-Length and chunked; an upload the application refuses part-way (`413`, connection closed); a file name sent as `filename*=`, one in ISO-8859-1, and one with a broken encoding; exact replay, which writes the same sessions file. Then a restart: the sessions written by the first run are read back, its cookies still open them and new sessions go on from its serial numbers. Then a sessions file with one octet changed is refused and the run starts afresh with the next start number.
13. Uploads on many connections, offline: two uploads interleaved piece by piece on two connections while a third is served, a pipelined request after each, and two uploads that end early, each reported to the application once. Then 480,000 octets over the socket to the built-in server, by Content-Length and chunked, with the Adler-32 checked against the value zlib gives; exact replay.
14. A multipart form read as it arrives, over 10 requests: four parts with a 480,000-octet file, by Content-Length and chunked, with the counts and the sum of the file's octets exact; `PATCH`; `OPTIONS` answered `204` with `Allow`; `405` with `Allow`; no `Allow` on a `404`; exact replay. Then two runs of the example with a file root: the session start number rises, and the first run's cookie opens nothing in the second.
15. Offline: four connections announced as they open and as they close (by the client, by HTTP/1.0, at the end of input), with each connection's own request count adding up to the total; a body that is not JSON refused on one connection, with the request pipelined after it still answered; two multipart forms read piece by piece on two connections at once, cut inside a header line, inside a boundary, and inside content that begins like the boundary.
16. Redirects, other origins and `OPTIONS *` over 14 requests: `301` to a route in the script that was asked; origins listed in a file named back in `Access-Control-Allow-Origin` whatever their letter case, an unlisted one never; a preflight answered by the route's own `OPTIONS` answer with its methods and only the request headers it names, and none of that for a path that does not exist; `Access-Control-Expose-Headers` and the header it names on a `POST`; no CORS headers at all from a route closed to other origins; the protective headers and a `Content-Security-Policy` on every response a route or the routing answers, and one access-log line per response; `OPTIONS *` with every method; `GET *` refused; exact replay. Then the example with no file root: its session routes answer `503` and it says nothing about origins.
17. WebSockets: SHA-1 against four FIPS 180-4 vectors and the RFC 6455 sample key. Over the socket, with a Python client: the handshake and its `Sec-WebSocket-Accept`; text, binary and JSON messages; a fragmented message with a ping between its fragments; ping and pong; a 65,536-octet message each way; the close handshake; a `GET` without a handshake refused `426`; a close from the server; each protocol error (eight that close with `1002`, then `1007` and `1009`); one access-log line with `101`; exact replay. Then the extensions to the protocol:
    - A subprotocol chosen from the client's list by the server's order.
    - permessage-deflate agreed, and compressed messages inflated, whole and cut in three fragments.
    - A 3,000-octet answer sent compressed and a message sent in three fragments, with exact replay.
    - An offer the server cannot keep declined, so a compressed frame is then a `1002`.
    - RSV1 on a continuation or a ping closing with `1002`, data that is not DEFLATE with `1007`, and a message that inflates past `देहसीमा` with `1009`.

    Offline, three connections through `bahu`: a WebSocket in each script beside an ordinary request, with the handshake and frames split across records. Then three WebSockets with notices on: each gets its own subprotocol, a message goes to all three and one to the others in a room, a message goes out in fragments, and the close codes are `1000`, `1006` and `1006`.

18. Limits that need no clock, offline: a header still not complete in its 17th piece is answered `408` and closed while another connection is served, and one completed in its 17th piece is answered; 1,200 requests on one connection, of which the 1,000th says `Connection: close` and the rest are not read. Then auth, groups and hosts on the built-in server over 19 requests: a Bearer token read in either script and its claims answered; a tampered token, `alg: none`, HS512, `crit`, `exp` with no clock and a token signed with another key, each refused with `invalid_token`; Basic auth refused with a wrong password or none; a token issued for the right password and checked by Python; a route group behind its guard; virtual hosts by name, port, letter case, final dot and `*.subdomain`; exact replay.
19. HTTP/2 on the built-in server, with `tests/h2_client.py`: RFC 7541 C.4 (Huffman codes and the dynamic table across three requests), PING, a request with an uppercase field name reset while the connection goes on, two requests sent together and answered in turn, a Devanagari path, a 150,000-octet file through a window of 1,000 octets that the client opens as data arrives, and the client's GOAWAY; `GOAWAY` with `COMPRESSION_ERROR` for a block that cannot be decoded and with `PROTOCOL_ERROR` when SETTINGS does not follow the preface. With curl: prior knowledge (a 60,000-octet upload, a 150,000-octet file, a streamed answer, `405`) and `Upgrade: h2c` (`101`, then the answer on stream 1). Exact replay of each.
20. Behind a proxy, with `tests/proxy_client.py`: twelve sets of forwarded headers on one connection, with one proxy trusted, with two, and with none (the file `अग्रेषणविश्वासः` of the file root). They cover `X-Forwarded-For` lists and two header lines, IPv6 with and without brackets, ports, `Forwarded` with quotes and a comma inside them, `X-Forwarded-For` taking precedence over `Forwarded`, and refused addresses. The client's address in the log line; exact replay of each. Natively, `deploy/pravaha-supervise.sh` serves three connections with three runs, keeps two event logs (one of which replays), and stops on `SIGTERM` with no run left behind.

The fuzzer is a fixed-seed generator of 100 inputs. It is a regression check, not coverage-guided fuzzing.

There is no CI yet. Run `PRAVAHA_REQUIRE_KOSHA=1 make test` before a release so the KoshaDB test cannot be skipped.

## 2. Measurements

From `make bench` on one Apple M5 Max (Darwin arm64), run three times; a range is the lowest and highest of those runs, and both columns come from the same runs. Timings move with the load on the host (Node.js's own start-up has varied from about 90 ms to about 160 ms between sessions), so compare the two columns with each other, not with older numbers. This is not a benchmark study.

| What was measured | Pravaha v0.6 | Node.js `v26.9.0`, same host |
|---|---|---|
| Cold process start of a trivial program (event-loop demo + one 64-byte file write), 20 runs | `0.08 s` total in each run, about `4 ms` each | `1.67`–`2.24 s` total, about `85`–`110 ms` each |
| Peak resident memory of that process | `2.6 MB` | `44.5`–`44.6 MB` |
| Cold process start + 100-case fuzz of the framework, 20 runs | `0.10`–`0.12 s` total | not measured |
| 50 sequential `GET /health` from one `curl` on one keep-alive socket, under the emulator | `0.44`–`0.47 s` (`0.25`–`0.26 s` built with `v1.2.1`; see below) | not measured |
| Compile the 13 source files to an ELF | `3.35`–`3.39 s` | not applicable |
| Sizes | `276.6 KB` ELF, `260.1 KB` server ELF, `6.0 MB` translated host image | — |

How to read this:

- The Node.js column compares **process start-up of a trivial script**. A V8 start-up costs tens of milliseconds; a 6.0 MB static image does not. This says nothing about which is faster at serving HTTP. No Node.js server was measured.
- The 50-request figure is one sequential client talking to an emulated server. It is a smoke test that keep-alive works, not a throughput number. Most of its rise with Sassembly `v1.2.2` is the emulator starting up, not serving: the `v1.2.2` compiler reserves a 1 GiB record region in every ELF (`v1.2.1`: 512 MiB), and `yantra-run` maps all of it, so a run starts about 0.4 s later and peaks at about 1.09 GB instead of 557 MB. The same 50-request session replays in the same 11,462,768 instructions either way. A native run is not affected.
- The Pravaha start-up figure runs the cached translated image directly. Going through the `sassembly-run` wrapper is slower, because the wrapper hashes the ELF to find the cached image on every run.

Two more figures from the reference. gzip is DEFLATE with hash chains, lazy matching and a Huffman code built per block: the 27,092-octet test file becomes 1,186 octets, a 342,455-octet one 23,788 (`gzip -6`: 23,730), and 56,298 octets of this repository's Markdown and source 17,300 (`gzip -6`: 17,177). It costs instructions: about 51 million to compress that 56 KB under the emulator.

## 3. Access log, metrics and replay

**Access log.** Set `प्रवेशपत्रकम्` to `१`: one line on standard output per response when serving a socket: method, target as sent, status, octets sent with the headers (`GET /namaste 200 334`). Off unless set; offline, standard output is the wire and nothing is logged. The example application turns it on.

**Metrics.** The built-in server answers `GET /metrics` (`/मापनानि`) with counters in Prometheus text format (metric names are ASCII in both scripts). The counters come from `निरीक्षणम्` (`src/otel.t1`).

**Trace id.** A request carrying a W3C `traceparent` header is answered with an `X-Trace-Id` header; the tests check the echo. The `curl -si -H "traceparent: ..."` line in [section 1](#1-building-and-testing) shows it.

**Recorded replay.** `make serve` records the session with `--record-events data/live.log`; `make replay` re-runs it offline. Replaying gives the same instruction count and the same SHA-256 of the octets sent (natively, the SHA-256 check only).

## 4. The legacy T0 interpreter

`src/*.sas` is the original v0.1 assembly-level prototype, kept for reference. `make build-t0` assembles it with `sadhana`; `make app-t0 FILE=examples/api_server.prv` runs a `.prv` script through it. It shares no code with the `.t1` server.

## 5. What Pravaha is not yet

- **Not yet a Node.js counterpart.** One TCP client per run, loopback only. `yantra-run --listen` accepts a single connection; the server handles that client's requests one after another and exits when the connection closes. There are no concurrent clients and no TLS. HTTP/2 is spoken in the clear (h2c), one stream at a time, and not yet on the offline many-connection path. [Deploying](deploy.md) puts Caddy in front for a public address with TLS: Caddy takes every client and passes their requests to Pravaha one at a time.
- **Not natively compiled end to end.** `sassembly-build` produces an RV64 ELF. For the CLI, `sassembly-run` translates that ELF to host machine code, caches it and runs it. The TCP server runs natively by default, with no emulator, with the released `v1.2.2` package's `sassembly-run`; it also runs under the `yantra-run` emulator (`NATIVE=0`, see [Building and testing](#1-building-and-testing)). One native fault was seen and is not explained: after a response that ends the connection (`413`, `431`, `501`), the client sometimes never saw the close, though the response had arrived whole and the server process was gone. It appeared in about half the suite runs one afternoon and in none of 14 suite runs and 300 single runs afterwards, on the same host and binaries. The emulator has never shown it. The suite waits 10 s for such a close and, if it does not come, prints the processes and loopback sockets it finds.
- **Not FIPS validated.** `गूढलेखः` implements the FIPS 180-4 SHA-256 algorithm and passes its published test vectors. It has not been through FIPS 140 validation and has had no side-channel review.
- **Not a file-system sandbox.** The framework refuses request paths that contain `..` (also percent-encoded), a backslash or a control octet with `403`. It checks the path only, not headers or the query. How static files are confined is in the [Security guide](security.md#2-path-checks-and-static-files).
- **Not load tested.** See the [measurements](#2-measurements).
- **Bounded by an instruction budget.** The server halts after `YANTRA_STEPS` instructions (`make serve` and `make app` set `STEPS=1000000000`).
- **No job manager.** Pravaha has none.

## 6. Runtime needs and roadmap

Done:

- **v0.2** — `.t1` compilation, persistent telemetry file
- **v0.3** — loopback TCP server, shared parser, recorded replay
- **v0.4** — keep-alive, `POST` + `Content-Length`, chunked responses, `/metrics`, SHA-256 / HMAC-SHA256
- **v0.5** — KoshaDB bridge, first versions of the limiter, breaker and auth check
- **v0.6** — path validation, trace-id echo, parser fuzzer; limiter, breaker and signed requests reworked as described in the [Security guide](security.md#1-the-three-रक्षकः-mechanisms)
- **Unreleased** — the application framework (`प्रवाहसेवा`) with Devanagari and Latin names; the built-in server rewritten as an application on it; native serving

Next in this repository:

- Connect the connection table to a socket device that serves many clients, once the runtime has one. The framework side is written and tested offline; what is missing is where the octets come from and where a response is written
- A file longer than `पत्रसीमा` sent in parts, and `Range` on it, once the runtime can read a file from an offset. (`Range` on a file up to `पत्रसीमा` works now: the file is read whole and the part is cut from it.)

Needed from the Sassembly runtime before this is a server runtime (none of it can be done from this repository; [RUNTIME_NEEDS.md](RUNTIME_NEEDS.md) says what each is for and its smallest useful form):

- More than one client: a socket device with connection ids, natively (today it is one loopback client, emulator only, and threads cannot be combined with sockets)
- Listening on a non-loopback address, and outbound TCP
- A clock device for socket programs, so limits and breaker cool-downs can use real time
- TLS 1.3, HTTP/2
- File append, delete and list; environment variables
- Per-client keys and persistent sequence numbers for signed requests
- Throughput measured with a real load generator against other servers

These depend on OS networking support in Sassembly.

---

[Guides](README.md) · [README](../README.md) · [Full reference](reference.md)
