# प्रवाह (Pravaha) v0.3 — A Node.js Alternative & Live TCP HTTP/1.1 Backend Runtime Built 100% in Sanskrit (Sassembly `v1.2.1`)

**प्रवाह (`Pravaha`)** is a **100% pure Sassembly** asynchronous, event-driven backend runtime and **live TCP HTTP/1.1 server** — **zero Python, zero V8, zero `node_modules`, zero C/Rust runtime code**.

With **v0.3**, Pravaha ships **two multi-module Sassembly `v1.2.1` (`.t1`) binaries** sharing one pure-Sanskrit RFC-9112 HTTP/1.1 engine (`src/http11.t1`):
1. **Live Loopback TCP HTTP/1.1 Server + Deterministic Replay (`build/pravaha_tcp.elf` — `16.0 KB` ELF64):**
   - Binds real loopback TCP (`127.0.0.1:PORT`) directly via Sassembly's socket window (`0x1000_0110`) and `अष्टकॱघटनाप्रतीक्षा` — **zero Python bridge**.
   - Answers real `curl` HTTP/1.1 requests (`GET /`, `GET /health`, `GET /api/fib?n=12` → `{"n":12,"fib":144}`, `GET /api/secret` with `X-Auth: 108` `401`/`200` middleware, `404`) with valid RFC-9112 headers and JSON bodies.
   - **Deterministic Production Replay (`प्रवाह-पुनरावृत्तिः`):** Every live TCP session is recorded to `live.log` (`--record-events`) and replays offline (`--events live.log`) with **zero network, identical response SHA-256, and identical retired instruction count** (`480,100` instructions verified!).
2. **Native Apple Silicon `Mach-O arm64` Event Loop & CLI (`build/pravaha_t1.elf` — `24.4 KB` ELF64 → `520 KB` Mach-O arm64):**
   - Executes natively on Apple Silicon via `sassembly-run` (**zero emulator, zero V8 JIT warmup**).
   - Non-blocking Event Loop (`घटनाचक्रम्`, Microtasks before Macrotasks, Timer Wheel), native `SASARGV` CLI (`fib <n>`, `stats`), and real cross-process SSD telemetry journal (`YANTRA_FILES=./data` → `प्रवाहलेखः`).

The original **T0 pure RV64I `.sas`** modular runtime (`src/*.sas`, including the native `.prv` parser) also remains available via `make build-t0` / `make run-t0` / `make app`.

---

## Node.js / Express Architecture → Pravaha v0.3 Mapping

| Node.js / Express Concept | Pravaha v0.3 (Sanskrit `.t1`) | Implementation |
|---|---|---|
| **RFC-9112 Streaming HTTP/1.1 Parser** | `संवाहकः` (`निवेदनविश्लेषणम्`) | Parses method, path, `?n=N` query params, case-insensitive `X-Auth:` headers & `\r\n\r\n` framing (`src/http11.t1`) |
| **`http.createServer().listen(port)`** | `प्रवाहजालम्` (`src/pravaha_tcp.t1`) | Real loopback TCP socket server (`yantra-run --record-events ... --listen 127.0.0.1:PORT`) — answers `curl` natively! |
| **Deterministic Incident Replay** | `yantra-run --events live.log` | Bit-exact offline replay of live HTTP sessions (identical stdout, response SHA-256 & instruction count) |
| **libuv Event Loop + Microtasks + Timers** | `घटनाचक्रम्` / `सूक्ष्मकार्यपङ्क्तिः` / `कालसारणी` | Priority microtasks before macrotasks + tick-scheduled timers (`src/pravaha.t1`) |
| **Express Auth Middleware & JSON Router** | `संवाहकःॱउत्तरनिर्माणम्` | `X-Auth: 108` guard (`401`/`200`) + RFC-9112 JSON responses (`200`, `401`, `404`) |
| **Persistent Telemetry Journal & CLI** | `प्रवाहलेखः` + `SASARGV` | Cross-process SSD journal (`YANTRA_FILES`) + native CLI (`fib <n>`, `stats`) |

---

## Performance Comparison: Pravaha v0.3 (Native arm64 + SSD) vs. Node.js (`v26.9.0`)

Measured head-to-head as **full cold OS processes with real SSD telemetry writes** via `make bench` on **Apple M5 Max (Darwin arm64)** running the identical 6-request Event Loop + Microtask + Timer + Auth Middleware + Fibonacci API + disk write workload:

| Metric | प्रवाह (`Pravaha` v0.3 Native arm64 — **Measured**) | Node.js `v26.9.0` (**Measured, Same Host**) |
|---|---|---|
| **Source / ELF64 / Native Binary** | **`1,109` lines (2 `.t1` modules) → `24.4 KB` ELF64 → `520 KB` Mach-O arm64** (`16.0 KB` live TCP ELF64) | **`73 MB`** Homebrew install (`V8` + `libuv` + ICU) |
| **Cold OS Process + 6-Req + SSD Write** | **`4.0 ms`** avg (`0.08 s` / 20 runs, direct `image.native`) | **`77.0 ms`** avg (`1.54 s` / 20 runs — **`19.3×`** faster) |
| **Full OS Process Peak RSS** | **`2.44 MB`** (`1.63 MB` peak footprint) | **`39.14 MB`** (`11.80 MB` peak footprint — **`16.1×`** less RAM) |
| **From-Source Full Runtime Build** | **`0.26 s`** (native Stage 1 `sassembly-build`) | `~15–45 minutes` (C++ V8 + libuv source build) |
| **Dependency Tree (`node_modules`)** | **`0` packages** (zero supply-chain surface) | Typically `100–1,500+` transitive npm packages |
| **Deterministic HTTP Session Replay** | **Built-in** (`--record-events` / `--events`, exact instruction count & SHA-256) | Not native |

### Reproducing the Verification & Benchmark Suite
```bash
make test   # Verifies native arm64 Event Loop + CLI, 4 LIVE curl TCP HTTP/1.1 routes, and offline deterministic replay
make bench  # Side-by-side Pravaha v0.3 native arm64 vs Node.js v26.9.0
```

### Architectural Scope & Fairness Note
- **Wrapper vs. Direct Binary Timing:** `sassembly-run` is a POSIX `sh` wrapper that hashes the ELF (~`80 ms` shell overhead). The `4.0 ms` figure measures direct cold execution of the cached native Mach-O binary (`~/.cache/sassembly-native/.../image.native`) with `YANTRA_FILES` set and real SSD telemetry writes on every run.
- **Current v0.3 Networking Scope (per Sassembly `NETWORKING.md`):** Pravaha v0.3 serves **real live loopback TCP HTTP/1.1 requests (`127.0.0.1:PORT`) directly in pure Sassembly with zero Python** via `yantra-run --record-events ... --listen`, and replays live sessions deterministically offline. Per Sassembly's current socket device limits, `--listen` serves **loopback only, one TCP client per run** (not yet a multi-connection `kqueue`/`io_uring` reactor, TLS 1.3, HTTP/2, or multi-core worker pool). Expanding to concurrent OS networking and production protocols is the core focus of Milestones `v0.4`–`v1.0` below.

---

## Project Structure (Zero Python — 100% Sassembly Core)

```text
pravaha/
├── Makefile                   # Native Sassembly v1.2.1 (.t1) build, run, cli, serve, replay, test & bench
├── src/
│   ├── http11.t1              # Shared pure-Sassembly RFC-9112 streaming HTTP/1.1 parser & JSON wire builder
│   ├── pravaha_tcp.t1         # Live loopback TCP HTTP/1.1 server + deterministic event-log replay
│   ├── pravaha.t1             # Native Apple Silicon arm64 Event Loop, SASARGV CLI & SSD telemetry journal
│   ├── main.sas / io.sas / event_loop.sas / router.sas / parser.sas / data_layout.sas  # Legacy T0 RV64I core
├── build/
│   ├── pravaha_t1.elf         # Compiled 24.4 KB Sassembly v1.2.1 native runtime ELF64
│   ├── pravaha_tcp.elf        # Compiled 16.0 KB Sassembly v1.2.1 live TCP HTTP/1.1 server ELF64
│   └── pravaha.elf            # Compiled 14.2 KB legacy T0 RV64I ELF64
├── examples/
│   └── api_server.prv         # Sample Sanskrit backend app parsed natively in T0 RV64I
└── tests/
    ├── run_tests.sh           # Automated native arm64 + live curl TCP HTTP/1.1 + deterministic replay suite
    └── bench.sh               # Native arm64 benchmark (Pravaha v0.3 vs Node.js v26.9.0)
```

---

## Quickstart (Sassembly `v1.2.1` Native + Live TCP Server)

Requires `sassembly-build` and `sassembly-run` (`v1.2.1`) and `yantra-run` (`v1.1.0-alpha+`) from [paramtatv/sassembly](https://github.com/paramtatv/sassembly) on `PATH`.

```bash
make build                                # Compile pravaha_t1.elf (native arm64) & pravaha_tcp.elf (live TCP)
make run                                  # Run native arm64 Event Loop + persist SSD telemetry in ./data/प्रवाहलेखः
make cli ARGS="fib 12"                    # Native CLI -> outputs RFC-9112 HTTP/1.1 JSON {"n":12,"fib":144}
make cli ARGS="stats"                     # Read cumulative cross-process telemetry from SSD

# Live Loopback TCP HTTP/1.1 Server (pure Sassembly — zero Python!):
make serve PORT=8080                      # Terminal 1: listens on 127.0.0.1:8080 & records data/live.log
curl -i 'http://127.0.0.1:8080/api/fib?n=12'               # Terminal 2: live 200 OK {"n":12,"fib":144}
curl -i -H 'X-Auth: 108' http://127.0.0.1:8080/api/secret  # Auth Middleware 200 OK {"auth":"ok","token":108}
make replay                               # Deterministic offline replay of data/live.log (zero network!)

make test                                 # Run full native + live curl TCP + deterministic replay test suite
make bench                                # Run Pravaha v0.3 native arm64 vs Node.js v26.9.0 benchmark
```

---

## Future Roadmap: Stepwise Enterprise Readiness → Agentic & AI-Native Backend Scale

### Milestone v0.2 — Native `v1.2.1` Compilation & Persistent Telemetry I/O — *Completed*
- [x] Port Event Loop (`घटनाचक्रम्`), Microtask Queue, Timer Wheel, Auth Middleware & Router to Sassembly `v1.2.1` (`.t1`) native Mach-O arm64.
- [x] Capability-granted persistent telemetry journal (`YANTRA_FILES` → `प्रवाहलेखः`).

### Milestone v0.3 — Live Loopback TCP HTTP/1.1 Server, Shared RFC-9112 Parser & Deterministic Replay — *Completed*
- [x] Shared pure-Sassembly RFC-9112 streaming HTTP/1.1 parser & JSON response builder (`src/http11.t1`: method, path, `?n=N` query params, case-insensitive `X-Auth:` headers, `\r\n\r\n` framing).
- [x] Real loopback TCP HTTP/1.1 server (`src/pravaha_tcp.t1`) serving live `curl` clients directly with zero Python.
- [x] Bit-exact deterministic offline replay (`--record-events` / `--events`, identical retired instruction count & response SHA-256).
- [x] Native `SASARGV` CLI (`fib <n>`, `stats`).

### Milestone v0.4 — Multi-Connection Kernel Async Reactor (`io_uring` / `kqueue`), TLS 1.3 & HTTP/2
- **Concurrent OS Socket Reactor:** Upgrade from single-client loopback TCP to multi-connection non-blocking `kqueue`/`io_uring`/`epoll` as OS networking lands in native Sassembly, supporting HTTP/1.1 keep-alive, chunked transfer encoding, and request bodies.
- **Modern Transport Stack & Signed Stdlib:** Native TLS 1.3, HTTP/2 multiplexing, WebSockets, SSE, and zero-`node_modules` JSON/UTF-8/JWT/HMAC modules.

### Milestone v0.5 — Multi-Core Worker Scaling & Zero-Copy KoshaDB IPC (`बहुकेन्द्र-प्रवाहः`)
- **Multi-Core `SO_REUSEPORT` Worker Pool:** Shared-nothing multi-core scaling with graceful `SIGTERM` draining.
- **Zero-Copy Shared-Memory Bridge to [KoshaDB](https://github.com/paramtatv/kosha):** Direct IPC between Pravaha HTTP handlers and KoshaDB MVCC pages.
- **Production Resilience Primitives:** Native timeouts, circuit breakers, token-bucket rate limiting, and per-route memory budgets.

### Milestone v0.6 — Enterprise Security, Fuzzing & Load-Test Certification (`उद्यम-सुरक्षा`)
- Compile-time capability sandboxing, OpenTelemetry tracing, Prometheus `/metrics`, continuous parser fuzzing, and reproducible `wrk`/`oha` 100K+ RPS head-to-head load benchmarks against Node.js, Fastify, Bun, and Go.

### Milestone v1.0 (Enterprise GA) — Production Certification
- Production-hardened single-binary Linux/macOS/container releases, systemd/Kubernetes health & shutdown integration, and long-term ABI stability.

---

### Post-v1.0 (v1.5+): Reimagining Backend Runtimes for the Agentic & AI-Native Era
Built *on top of* the multi-core, TLS-secured, kernel-async v1.0 enterprise core:
- **Dual HTTP + Native MCP Route Compilation (`संपर्क-सेतु`):** Every route automatically exposes both a REST/SSE endpoint *and* a typed **Model Context Protocol (MCP)** tool with machine-verifiable schemas and spend/rate budgets.
- **Sub-Millisecond Micro-Isolates for Untrusted AI Code (`सूक्ष्म-कोष्ठकम्`):** Isolated, memory-safe sandboxes for executing AI-generated agent tools without Docker cold-start lag.
- **Durable Multi-Agent Workflow Primitives:** Native event-loop state machines for retries, human-in-the-loop pause/resume, and fan-out/fan-in agent swarms (building on v0.3's deterministic replay).

### Join the Sanskrit Systems Stack
Pravaha pairs directly with **[KoshaDB](https://github.com/paramtatv/kosha)** (our Postgres-inspired Sanskrit database) and **[Sassembly](https://github.com/paramtatv/sassembly)** — 100% open source and commercial-friendly. Build with us!
