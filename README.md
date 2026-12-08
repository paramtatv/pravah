# प्रवाह (Pravaha) v0.2 — A Node.js Alternative & Async Backend Runtime Built 100% in Sanskrit (Sassembly `v1.2.1`)

**प्रवाह (`Pravaha`)** is a **100% pure Sassembly** asynchronous, event-driven backend runtime — **zero Python, zero V8, zero `node_modules`, zero emulator**.

With **v0.2**, Pravaha upgrades to **[Sassembly `v1.2.1`](https://github.com/paramtatv/sassembly)** high-level Sanskrit (`.t1`):
- Compiled by the self-hosting native Stage 1 compiler (`sassembly-build`) into a **`10.7 KB` (`10,955 B`) RISC-V ELF64 binary**.
- Translated ahead-of-time (`anuvada`) and executed directly as a **native Apple Silicon `Mach-O 64-bit arm64` binary (`258 KB`)** via `sassembly-run` — **no emulator, no V8 JIT warmup**.
- **Real cross-process persistent telemetry journal** via capability-granted file I/O (`YANTRA_FILES=./data` → file `प्रवाहलेखः`), persisting cumulative session count, HTTP 200/401/404 metrics, microtasks, and timers across cold OS restarts.
- **Built-in Sassembly `v1.2.1` memory & bounds safety** — array bounds and capability-confined paths are verified at runtime (`..` and symlink escapes refused).

The original **T0 pure RV64I `.sas`** modular runtime (`src/*.sas`, including the native `.prv` & URL path parser) also remains in the repository via `make build-t0` / `make run-t0` / `make app`.

---

## Node.js / Express Architecture → Pravaha Mapping

| Node.js / Express Concept | Pravaha (Sanskrit `.t1` & `.sas`) | Implementation |
|---|---|---|
| **libuv Event Loop** | `घटनाचक्रम्` | Non-blocking tick scheduler (`src/pravaha.t1`) |
| **Microtask Queue** (`Promise.then` / `queueMicrotask`) | `सूक्ष्मकार्यपङ्क्तिः` | Priority queue drained completely before every macrotask |
| **Macrotask / I/O Queue** | `स्थूलकार्यपङ्क्तिः` | Typed HTTP request & callback queue |
| **Timers** (`setTimeout`) | `कालसारणी` | Tick-scheduled async callbacks (`कालयोजनम्` / `कालपरीक्षा`) |
| **Express Middleware** (Logger + Auth Guard) | `मध्यस्थशृङ्खला` | Request telemetry + Auth-Token `108` (`401`/`200`) guard |
| **Express Router** (`app.get(...)`) | `मार्गदर्शकः` | HTTP/JSON dispatcher (`/`, `/health`, `/api/fib` → `F(10)=55`, `404`) |
| **Persistent Access / Telemetry Journal** | `अभिलेखरक्षणम्` / `अभिलेखपुनर्प्राप्तिः` | Real capability-granted SSD file (`YANTRA_FILES` → `प्रवाहलेखः`, 64B) |
| **Native `.prv` & URL Parser (T0)** | `प्रवाहविश्लेषकः` | Pure RV64I UTF-8 parser (`src/parser.sas`, via `make app`) |

---

## Performance Comparison: Pravaha v0.2 (Native arm64 + SSD) vs. Node.js (`v26.9.0`)

Measured head-to-head as **full cold OS processes with real SSD telemetry writes** via `make bench` on **Apple M5 Max (Darwin arm64)** running the identical 6-request Event Loop + Microtask + Timer + Auth Middleware + Fibonacci API + disk write workload:

| Metric | प्रवाह (`Pravaha` v0.2 Native arm64 — **Measured**) | Node.js `v26.9.0` (**Measured, Same Host**) |
|---|---|---|
| **Source / ELF64 / Native Binary** | **`438` lines `.t1` → `10.7 KB` ELF64 → `258 KB` Mach-O arm64** | **`73 MB`** Homebrew install (`V8` + `libuv` + ICU) |
| **Cold OS Process + 6-Req + SSD Write** | **`6.0 ms`** avg (`0.12 s` / 20 runs, direct `image.native`) | **`77.0 ms`** avg (`1.54 s` / 20 runs — **`12.8×`** faster) |
| **Full OS Process Peak RSS** | **`2.02 MB`** (`1.45 MB` peak footprint) | **`37.80 MB`** (`11.72 MB` peak footprint — **`18.7×`** less RAM) |
| **From-Source Full Runtime Build** | **`0.14 s`** (native Stage 1 `sassembly-build`) | `~15–45 minutes` (C++ V8 + libuv source build) |
| **Dependency Tree (`node_modules`)** | **`0` packages** (zero supply-chain surface) | Typically `100–1,500+` transitive npm packages |
| **Language & Memory Model** | **100% Pure Sassembly `v1.2.1`** (bounds + capability checked, zero GC pauses) | V8 Garbage Collector + C++ native addon boundary |

### Reproducing the Native Benchmark
```bash
make test   # Verifies ELF64, Session 1 event loop + 64B SSD log, Session 2 cold reload (12 cumulative reqs)
make bench  # Side-by-side Pravaha v0.2 native arm64 vs Node.js v26.9.0
```

### Architectural Scope & Fairness Note
- **Wrapper vs. Direct Binary Timing:** `sassembly-run` is a POSIX `sh` wrapper that computes `shasum` on the ELF and checks the translation cache (~`80 ms` shell overhead per call). The `6.0 ms` figure measures direct cold execution of the cached native Mach-O binary (`~/.cache/sassembly-native/.../image.native`) with `YANTRA_FILES` set and real SSD writes on every run, matching how a deployed binary executes.
- **Current v0.2 Scope:** Pravaha v0.2 runs natively on Apple Silicon arm64 with real cross-process SSD file I/O (`YANTRA_FILES`) — however, per Sassembly `v1.2.1`'s `NETWORKING.md`, native `sassembly-run` does **not yet** expose OS TCP/IP sockets (`kqueue`/`epoll`/`io_uring`), TLS 1.3, HTTP/2, WebSockets, or multi-core worker pools (`yantra-run` supports single-client loopback TCP and `spec/net/` provides raw Ethernet/ARP/IPv4/UDP). Closing each of those gaps step by step is the core focus of Milestones `v0.3`–`v1.0` below.

---

## Project Structure (Zero Python — 100% Sassembly Core)

```text
pravaha/
├── Makefile                   # Native Sassembly v1.2.1 (.t1) + legacy T0 (.sas) build, run, test & bench
├── src/
│   ├── pravaha.t1             # Primary v0.2 async Event Loop + persistent SSD journal (Sassembly v1.2.1)
│   ├── main.sas               # Legacy T0 RV64I boot & .prv app entrypoint
│   ├── io.sas                 # Legacy T0 RV64I UART response writer & decimal formatter
│   ├── event_loop.sas         # Legacy T0 Event Loop, Microtask Queue, Macrotask Queue & Timers
│   ├── router.sas             # Legacy T0 Auth Middleware, Telemetry & HTTP/1.1 JSON Router
│   ├── parser.sas             # Legacy T0 UTF-8 .prv directive & URL path parser
│   └── data_layout.sas        # Legacy T0 static Event Queues, Timers, HTTP buffers & Stack
├── build/
│   ├── pravaha_t1.elf         # Compiled 10.7 KB Sassembly v1.2.1 Stage 1 ELF64 binary
│   ├── pravaha_full.sas       # Linked T0 pure Sassembly runtime
│   └── pravaha.elf            # Compiled 14.2 KB T0 RV64I ELF64 binary
├── examples/
│   └── api_server.prv         # Sample Sanskrit backend app parsed natively in T0 RV64I
└── tests/
    ├── run_tests.sh           # Native v0.2 verification suite (ELF64, Session 1 SSD log, Session 2 cold reload)
    └── bench.sh               # Native arm64 benchmark (Pravaha v0.2 vs Node.js v26.9.0)
```

---

## Quickstart (Sassembly `v1.2.1` Native)

Requires `sassembly-build` and `sassembly-run` from [paramtatv/sassembly `v1.2.1`](https://github.com/paramtatv/sassembly) on `PATH`.

```bash
make build                                # Compile src/pravaha.t1 -> build/pravaha_t1.elf via native Stage 1
make run                                  # Run natively on arm64 (Session 1 -> persists ./data/प्रवाहलेखः)
make run                                  # Run a 2nd time -> reloads SSD journal (Session 2: 12 cumulative reqs)
make test                                 # Run automated 2-session event-loop & persistence suite
make bench                                # Run Pravaha v0.2 native arm64 vs Node.js v26.9.0 benchmark

# Legacy T0 (.sas) targets (requires sadhana + yantra-run):
make build-t0                             # Assemble src/*.sas -> build/pravaha.elf
make app FILE=examples/api_server.prv     # Parse & run any custom .prv backend app in T0 RV64I
```

---

## Future Roadmap: Stepwise Enterprise Readiness → Agentic & AI-Native Backend Scale

Pravaha **v0.2** runs natively on Apple Silicon arm64 via Sassembly `v1.2.1` (`.t1`) with real cross-process SSD file I/O (`YANTRA_FILES`) and built-in bounds safety. To become a truly scalable, production-grade Node.js replacement — and then advance backend runtimes for the **Agentic & AI-Native** era — development follows a strict milestone-gated engineering ladder:

### Milestone v0.2 — Native `v1.2.1` Compilation & Persistent Telemetry I/O (`स्थायी-प्रवाहः`) — *Completed*
- [x] Port Event Loop (`घटनाचक्रम्`), Microtask Queue, Timer Wheel, Auth Middleware, and HTTP/JSON Router to Sassembly `v1.2.1` (`.t1`) running as a native Mach-O arm64 binary with zero emulator.
- [x] Capability-granted persistent telemetry journal (`YANTRA_FILES` → `प्रवाहलेखः`) verified across cold OS process restarts.

### Milestone v0.3 — Kernel Async I/O Reactor (`io_uring` / `kqueue` / `epoll`) & Native TCP Sockets (`प्रणाली-आह्वानम्`)
- **Direct OS Socket Runtime:** Bind real TCP ports directly from compiled native Sassembly binaries as OS networking primitives land in Sassembly (`socket`, `bind`, `listen`, `accept`, `kqueue`/`io_uring`, hardware monotonic timers).
- **Zero-Copy Streaming HTTP/1.1 Parser:** Full RFC 9112 streaming parser supporting keep-alive, chunked transfer encoding, headers, query strings, bodies, and backpressure.
- **Async File & Stream I/O (`धारा-प्रवाहः`):** Non-blocking disk reads/writes and static asset serving (`sendfile`).

### Milestone v0.4 — Production Protocols (TLS 1.3, HTTP/2, WebSockets, SSE) & Verified Stdlib
- **Modern Transport Stack:** Native TLS 1.3 termination, HTTP/2 multiplexing, full-duplex WebSockets, and Server-Sent Events (SSE) for real-time streaming.
- **Zero-`node_modules` Signed Standard Library:** Memory-safe, zero-dependency Sassembly modules for JSON, UTF-8, cryptographic hashing/JWT/HMAC, URL routing, and structured logging.

### Milestone v0.5 — Multi-Core Worker Scaling & Zero-Copy KoshaDB IPC (`बहुकेन्द्र-प्रवाहः`)
- **Multi-Core `SO_REUSEPORT` Worker Pool:** Shared-nothing multi-core scaling across all CPU cores with graceful `SIGTERM` draining and zero-downtime restarts.
- **Zero-Copy Shared-Memory Bridge to [KoshaDB](https://github.com/paramtatv/kosha):** Direct IPC between Pravaha HTTP handlers and KoshaDB MVCC pages.
- **Production Resilience Primitives:** Native timeouts, circuit breakers, token-bucket rate limiting, and per-route memory budgets.

### Milestone v0.6 — Enterprise Security, Fuzzing & Load-Test Certification (`उद्यम-सुरक्षा`)
- Compile-time capability sandboxing (filesystem & outbound allowlists), OpenTelemetry tracing, Prometheus `/metrics`, continuous parser fuzzing, and reproducible `wrk`/`oha` 100K+ RPS head-to-head load benchmarks against Node.js, Fastify, Bun, and Go.

### Milestone v1.0 (Enterprise GA) — Production Certification
- Production-hardened single-binary Linux/macOS/container releases, systemd/Kubernetes health & shutdown integration, and long-term ABI stability.

---

### Post-v1.0 (v1.5+): Reimagining Backend Runtimes for the Agentic & AI-Native Era
Built *on top of* the multi-core, TLS-secured, kernel-async v1.0 enterprise core:
- **Dual HTTP + Native MCP Route Compilation (`संपर्क-सेतु`):** Every route automatically exposes both a REST/SSE endpoint *and* a typed **Model Context Protocol (MCP)** tool with machine-verifiable schemas and spend/rate budgets.
- **Sub-Millisecond Micro-Isolates for Untrusted AI Code (`सूक्ष्म-कोष्ठकम्`):** Isolated, memory-safe sandboxes to execute AI-generated agent tools without Docker cold-start lag.
- **Durable Multi-Agent Workflow Primitives & Deterministic Tick-Log Replay (`प्रवाह-पुनरावृत्तिः`):** Native event-loop state machines for retries, human-in-the-loop pause/resume, and deterministic replay of production incidents.

### Join the Sanskrit Systems Stack
Pravaha pairs directly with **[KoshaDB](https://github.com/paramtatv/kosha)** (our Postgres-inspired Sanskrit database) and **[Sassembly](https://github.com/paramtatv/sassembly)** — 100% open source and commercial-friendly. Build with us!
