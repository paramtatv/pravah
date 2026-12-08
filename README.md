# प्रवाह (Pravaha) v0.4 — A Node.js Alternative & Live HTTP/1.1 Keep-Alive Backend Runtime Built 100% in Sanskrit (Sassembly `v1.2.1`)

**प्रवाह (`Pravaha`)** is a **100% pure Sassembly** asynchronous, event-driven backend runtime, **live HTTP/1.1 Keep-Alive TCP server**, and **zero-`node_modules` verified crypto stdlib** — **zero Python, zero V8, zero OpenSSL, zero C/Rust runtime code**.

With **v0.4**, Pravaha ships **two 3-module Sassembly `v1.2.1` (`.t1`) binaries** sharing one pure-Sanskrit **FIPS 180-4 SHA-256 / RFC 2104 HMAC-SHA256** crypto library (`src/sha256.t1`) and **RFC-9112 HTTP/1.1 engine** (`src/http11.t1`):
1. **Live HTTP/1.1 Keep-Alive TCP Server + Deterministic Replay (`build/pravaha_tcp.elf` — `41.4 KB` ELF64):**
   - Serves **multiple sequential HTTP/1.1 requests over ONE persistent `Connection: keep-alive` TCP connection** directly on `127.0.0.1:PORT` (**zero Python bridge**).
   - Supports `GET`, **`POST` with `Content-Length` body framing**, **`Transfer-Encoding: chunked` streaming (`/api/stream`)**, **NIST-verified FIPS 180-4 SHA-256 (`POST /api/hash`)**, **RFC 2104 HMAC-SHA256 (`POST /api/hmac`)**, **Prometheus `/metrics`**, and `X-Auth: 108` middleware.
   - **Deterministic Production Replay (`प्रवाह-पुनरावृत्तिः`):** Records an entire multi-request Keep-Alive TCP session (`--record-events`) and replays it offline (`--events`) with **zero network, identical response SHA-256, and identical retired instruction count**!
2. **Native Apple Silicon `Mach-O arm64` Event Loop & Crypto CLI (`build/pravaha_t1.elf` — `50.4 KB` ELF64 → `1.0 MB` Mach-O arm64):**
   - Executes natively on Apple Silicon via `sassembly-run` (**zero emulator, zero V8 JIT warmup**).
   - Non-blocking Event Loop (`घटनाचक्रम्`, Microtasks before Macrotasks, Timer Wheel), native `SASARGV` CLI (`hash <text>`, `fib <n>`, `stats`), and persistent SSD telemetry journal (`YANTRA_FILES=./data` → `प्रवाहलेखः`).

---

## Node.js / Express Architecture → Pravaha v0.4 Mapping

| Node.js / Express Concept | Pravaha v0.4 (Sanskrit `.t1`) | Module |
|---|---|---|
| **`node:crypto` (SHA-256 / HMAC-SHA256)** | `गूढलेखः` (`शा२५६`, `प्रमाणीकरणम्`) | Bit-exact FIPS 180-4 SHA-256 & RFC 2104 HMAC-SHA256 — NIST/RFC verified, zero OpenSSL (`src/sha256.t1`) |
| **RFC-9112 HTTP/1.1 Keep-Alive, `POST` & Chunked** | `संवाहकः` (`निवेदनविश्लेषणम्`, `उत्तरनिर्माणम्`) | `Connection: keep-alive`, `Content-Length` bodies, `Transfer-Encoding: chunked`, `/metrics`, Auth Guard (`src/http11.t1`) |
| **`http.createServer().listen(port)`** | `प्रवाहजालम्` (`src/pravaha_tcp.t1`) | Multi-request persistent TCP server (`yantra-run --record-events ... --listen 127.0.0.1:PORT`) |
| **Deterministic Multi-Request Replay** | `yantra-run --events live.log` | Bit-exact offline replay of entire Keep-Alive TCP sessions (zero network, identical steps & SHA-256) |
| **libuv Event Loop + Microtasks + Timers** | `घटनाचक्रम्` / `सूक्ष्मकार्यपङ्क्तिः` / `कालसारणी` | Priority microtasks before macrotasks + timers + SSD telemetry journal (`src/pravaha.t1`) |

---

## Performance Comparison: Pravaha v0.4 (Native arm64 + Crypto + SSD) vs. Node.js (`v26.9.0`)

Measured head-to-head as **full cold OS processes** via `make bench` on **Apple M5 Max (Darwin arm64)**:

| Metric | प्रवाह (`Pravaha` v0.4 Native arm64 — **Measured**) | Node.js `v26.9.0` (**Measured, Same Host**) |
|---|---|---|
| **Source / ELF64 / Native Binary** | **`1,771` lines (3 `.t1` modules) → `50.4 KB` ELF64 → `1.0 MB` Mach-O arm64** (`41.4 KB` TCP ELF64) | **`73 MB`** Homebrew install (`V8` + `libuv` + OpenSSL) |
| **Cold OS Process + Event Loop + SSD Write** | **`4.0 ms`** avg (`0.08 s` / 20 runs, direct `image.native`) | **`81.5 ms`** avg (`1.63 s` / 20 runs — **`20.4×`** faster) |
| **Cold OS Process + FIPS 180-4 SHA-256(`"abc"`)** | **`3.5 ms`** avg (`0.07 s` / 20 runs, zero OpenSSL) | Included in `81.5 ms` Node startup |
| **Full OS Process Peak RSS** | **`2.44 MB`** (`1.63 MB` peak footprint) | **`42.55 MB`** (`13.53 MB` peak footprint — **`17.5×`** less RAM) |
| **From-Source Full Runtime Build** | **`0.50 s`** (native Stage 1 `sassembly-build`) | `~15–45 minutes` (C++ V8 + libuv + OpenSSL build) |
| **Dependency Tree (`node_modules`)** | **`0` packages** (zero supply-chain surface) | Typically `100–1,500+` transitive npm packages |

### Reproducing the Verification & Benchmark Suite
```bash
make test   # Verifies NIST SHA-256 & RFC HMAC-SHA256, 4-req Keep-Alive curl + Chunked + /metrics, and deterministic replay
make bench  # Side-by-side Pravaha v0.4 native arm64 vs Node.js v26.9.0
```

### Architectural Scope & Fairness Note
- **Wrapper vs. Direct Binary Timing:** `sassembly-run` is a POSIX `sh` wrapper that hashes the ELF (~`80 ms` shell overhead). The `3.5–4.0 ms` figures measure direct cold execution of the cached native Mach-O binary (`~/.cache/sassembly-native/.../image.native`).
- **Current v0.4 Networking Scope (per Sassembly `NETWORKING.md`):** Pravaha v0.4 serves **multiple sequential HTTP/1.1 requests (GET, POST bodies, Chunked streams, Crypto, Metrics) over one persistent Keep-Alive TCP connection** directly in pure Sassembly with zero Python and replays the full conversation deterministically offline. Per Sassembly's current socket window limits, `--listen` serves loopback (`127.0.0.1` / `[::1]`) and one TCP client connection per run (not yet concurrent multi-client `kqueue`/`io_uring`, TLS 1.3, HTTP/2, or multi-core worker pools). Those are tracked for Milestones `v0.5`–`v1.0` below.

---

## Project Structure (Zero Python — 100% Sassembly Core)

```text
pravaha/
├── Makefile                   # Native Sassembly v1.2.1 (.t1) build, run, cli, serve, replay, test & bench
├── CHANGELOG.md               # Release history (v0.1.0 -> v0.4.0)
├── src/
│   ├── sha256.t1              # Zero-dependency FIPS 180-4 SHA-256 & RFC 2104 HMAC-SHA256 stdlib
│   ├── http11.t1              # RFC-9112 Keep-Alive, POST Content-Length, Chunked encoding, Crypto & /metrics
│   ├── pravaha_tcp.t1         # Persistent Keep-Alive TCP HTTP/1.1 server + deterministic replay
│   ├── pravaha.t1             # Native Apple Silicon arm64 Event Loop, SASARGV CLI & SSD telemetry journal
│   └── *.sas                  # Legacy T0 RV64I pure Sassembly core (make build-t0 / make app)
├── build/
│   ├── pravaha_t1.elf         # Compiled 50.4 KB Sassembly v1.2.1 native runtime ELF64
│   ├── pravaha_tcp.elf        # Compiled 41.4 KB Sassembly v1.2.1 Keep-Alive TCP server ELF64
│   └── pravaha.elf            # Compiled 14.2 KB legacy T0 RV64I ELF64
└── tests/
    ├── run_tests.sh           # Automated native arm64 + 4-req Keep-Alive curl + NIST crypto + replay suite
    └── bench.sh               # Native arm64 benchmark (Pravaha v0.4 vs Node.js v26.9.0)
```

---

## Quickstart (Sassembly `v1.2.1` Native + Live Keep-Alive TCP Server)

```bash
make build                                # Compile pravaha_t1.elf & pravaha_tcp.elf
make run                                  # Run native arm64 Event Loop + persist SSD telemetry
make cli ARGS="hash abc"                  # Native arm64 FIPS 180-4 SHA-256 -> ba7816bf...20015ad
make cli ARGS="fib 12"                    # Native CLI -> HTTP/1.1 200 OK {"n":12,"fib":144}

# Live HTTP/1.1 Keep-Alive TCP Server (multiple requests over ONE TCP socket — zero Python!):
make serve PORT=8080                      # Terminal 1: listens on 127.0.0.1:8080 & records data/live.log
curl -si 'http://127.0.0.1:8080/health' 'http://127.0.0.1:8080/api/fib?n=12' \
         'http://127.0.0.1:8080/api/stream' 'http://127.0.0.1:8080/metrics'
curl -si -X POST -d 'abc' http://127.0.0.1:8080/api/hash
curl -si -X POST -d 'The quick brown fox jumps over the lazy dog' http://127.0.0.1:8080/api/hmac
make replay                               # Deterministic offline replay of entire live session (zero network!)

make test                                 # Run full verification suite
make bench                                # Run Pravaha v0.4 vs Node.js v26.9.0 benchmark
```

---

## Future Roadmap: Stepwise Enterprise Readiness → Agentic & AI-Native Backend Scale

- [x] **v0.2 — Native `v1.2.1` Compilation & Persistent Telemetry I/O**
- [x] **v0.3 — Live Loopback TCP HTTP/1.1 Server, Shared RFC-9112 Parser & Deterministic Replay**
- [x] **v0.4 — HTTP/1.1 Keep-Alive Multi-Request Persistence, `POST` + `Content-Length`, `Transfer-Encoding: chunked`, Prometheus `/metrics` & Zero-Dependency FIPS 180-4 SHA-256 / RFC 2104 HMAC-SHA256 Stdlib**

### Milestone v0.5 — Concurrent Kernel Reactor (`io_uring` / `kqueue`), Multi-Core Workers & Zero-Copy KoshaDB IPC (`बहुकेन्द्र-प्रवाहः`)
- **Multi-Connection OS Socket Reactor & `SO_REUSEPORT` Workers:** Scale across concurrent clients and CPU cores as OS networking lands in native Sassembly, with graceful `SIGTERM` draining.
- **Zero-Copy Shared-Memory Bridge to [KoshaDB](https://github.com/paramtatv/kosha):** Direct IPC between Pravaha HTTP handlers and KoshaDB MVCC pages.
- **TLS 1.3, HTTP/2 & WebSockets:** Native encrypted transport and real-time bidirectional streaming.

### Milestone v0.6 — Enterprise Security, Fuzzing & Load-Test Certification (`उद्यम-सुरक्षा`)
- Compile-time capability sandboxing, OpenTelemetry tracing, continuous parser fuzzing, and reproducible `wrk`/`oha` 100K+ RPS head-to-head load benchmarks against Node.js, Fastify, Bun, and Go.

### Milestone v1.0 (Enterprise GA) — Production Certification
- Production-hardened single-binary Linux/macOS/container releases, systemd/Kubernetes health & shutdown integration, and long-term ABI stability.

### Post-v1.0 (v1.5+): Reimagining Backend Runtimes for the Agentic & AI-Native Era
- Dual HTTP + Native MCP Route Compilation (`संपर्क-सेतु`), Sub-Millisecond Micro-Isolates for Untrusted AI Code (`सूक्ष्म-कोष्ठकम्`), and Durable Multi-Agent Workflow State Machines built on Pravaha's deterministic replay.

### Join the Sanskrit Systems Stack
Pravaha pairs directly with **[KoshaDB](https://github.com/paramtatv/kosha)** (our Postgres-inspired Sanskrit database) and **[Sassembly](https://github.com/paramtatv/sassembly)** — 100% open source and commercial-friendly. Build with us!
