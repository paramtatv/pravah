# प्रवाह (Pravaha) — A Node.js Alternative & Async Backend Runtime Built Entirely in Sanskrit (Sassembly)

**प्रवाह (`Pravaha`)** is a native 64-bit RISC-V (`RV64I`) asynchronous, event-driven backend runtime written in pure **Sassembly** — implementing Node.js's core **Event Loop, Microtask Queue, Timer Wheel, Middleware Pipeline, and Express-Style HTTP Router** directly in Devanagari assembly using Pāṇinian Kāraka sigils (`म्`, `न`, `त्`, `य्`).

It compiles via `SadhanaAssembler` into an **`11.4 KB` genuine ELF64 binary (`7f 45 4c 46`)** with zero V8, zero `node_modules`, and zero garbage-collector pauses — executing natively on `YantraMachine` and serving real HTTP requests via `tools/pravaha_cli.py serve`.

---

## Node.js / Express Architecture → Pravaha Mapping

| Node.js / Express Concept | Pravaha (Sanskrit) | Implementation in Sassembly (`src/`) |
|---|---|---|
| **libuv Event Loop** | `घटनाचक्रम्` | Non-blocking tick scheduler (`event_loop.sas`) |
| **Microtask Queue** (`Promise.then` / `queueMicrotask`) | `सूक्ष्मकार्यपङ्क्तिः` | Priority queue drained completely before every macrotask (`सूक्ष्मप्रवाहः`) |
| **Macrotask / I/O Queue** | `स्थूलकार्यपङ्क्तिः` | 32-byte task ring buffer for HTTP requests & callbacks |
| **Timers** (`setTimeout`) | `कालचक्रम्` (`कालसारणी`) | Tick-scheduled async callbacks (`कालयोजनम्` / `कालपरीक्षा`) |
| **Express Middleware** (Logger + Auth Guard) | `मध्यस्थशृङ्खला` | Request telemetry + Auth-Token `401` guard (`router.sas`) |
| **Express Router** (`app.get(...)`) | `मार्गदर्शकः` | HTTP/1.1 + JSON response dispatcher (`200`, `401`, `404`) |
| **`node app.js`** | `pravaha_cli.py run / serve` | Compiles `.prv` apps to RV64I ELF64 & bridges live HTTP (`tools/pravaha_cli.py`) |

---

## Performance Comparison: Pravaha vs. Node.js (`v26.9.0`)

Measured head-to-head on **Apple M5 Max (macOS arm64)** running the exact same 6-request async Event Loop + Microtask + Timer + Auth Middleware + Fibonacci API workload via `tools/benchmark.py`:

| Metric | प्रवाह (`Pravaha` v0.1 — Measured) | Node.js `v26.9.0` (Measured on Same Host) |
|---|---|---|
| **Runtime / Binary Footprint** | **`11.4 KB`** (`11,688 B` ELF64 binary) | **`73 MB`** Homebrew runtime install (`V8` + `libuv` + ICU) |
| **Cold Boot + Full 6-Req Workload** | **`4.18 ms`** median (cold `Yantra` VM) | **`76.78 ms`** median (**`18.4×`** faster cold start) |
| **Warm 6-Req Event-Loop Dispatch** | **`0.14 ms`** (`140 µs` median) | Sub-millisecond after V8 JIT warmup |
| **Memory Footprint** | **`~4.6 KB`** static (`Queues + Timers + Stack`) | **`38.8 MB`** peak RSS (`~8,400×` smaller) |
| **From-Source Full Runtime Build** | **`134.2 ms`** median (`968` lines `.sas`) | `~15–45 minutes` (C++ V8 + libuv source build) |
| **Dependency Tree (`node_modules`)** | **`0` packages** (zero supply-chain surface) | Typically `100–1,500+` transitive npm packages |
| **Memory & Safety Model** | Explicit Pāṇinian Kāraka roles (`म्`/`न`/`त्`/`य्`), zero GC pauses | V8 Garbage Collector + C++ native addon boundary |

### Reproducing the Benchmark
```bash
/Users/Prabhat.KS/.local/share/uv/tools/sansos-sanskrit/bin/python tools/benchmark.py
```

### Architectural Scope & Fairness Note
To keep engineering comparisons transparent and apples-to-apples:
- **Guest vs. Host Measurement:** Pravaha's `4.18 ms` cold boot and `~4.6 KB` static RAM measure the **RV64I ELF64 guest inside an already-running Python + `wasmtime` process**, whereas Node.js's `76.78 ms` and `38.8 MB` RSS measure a **full cold OS process spawn**.
- **Current v0.1 Scope:** Pravaha v0.1 runs an **in-memory simulated UART event loop** (with real localhost HTTP bridged via Python in `pravaha_cli.py serve`). It does **not yet** implement native kernel `kqueue`/`epoll`/`io_uring` sockets, TLS, HTTP/2, WebSockets, or multi-core worker pools. Closing each of those gaps step by step is the core focus of Milestones v0.2–v0.6 in the Enterprise Roadmap below.

---

## Project Structure

```text
pravaha/
├── src/
│   ├── io.sas                 # Pure RV64I UART response writer & decimal formatter
│   ├── event_loop.sas         # Non-blocking Event Loop, Microtask Queue, Macrotask Queue & Timers
│   ├── router.sas             # Auth Middleware, Telemetry & Express-style HTTP/1.1 JSON Router
│   ├── main_demo.sas          # End-to-end 6-request + microtasks + timers runtime demo
│   └── data_layout.sas        # Generated aligned runtime memory (Queues, Timers, HTTP buffers, Stack)
├── build/
│   ├── pravaha_full.sas       # Linked single-file pure Sassembly runtime
│   └── pravaha.elf            # Compiled 11.4 KB native 64-bit RISC-V ELF64 binary
├── tools/
│   ├── link_and_run.py        # Modular Sassembly linker + Sadhana compiler + MCP verifier
│   ├── pravaha_cli.py         # CLI runner (`run app.prv`) & live HTTP server (`serve --port 8080`)
│   └── benchmark.py           # Reproducible head-to-head Pravaha vs Node.js benchmark
├── examples/
│   └── api_server.prv         # Sample declarative Sanskrit/JS-style backend workload
└── tests/
    └── test_pravaha.py        # Automated Event Loop, Microtask, Auth 401, Route & MCP test suite
```

---

## Quickstart

### 1. Build ELF64 & Run Full Event-Loop Demo
```bash
/Users/Prabhat.KS/.local/share/uv/tools/sansos-sanskrit/bin/python tools/link_and_run.py
```

### 2. Run a `.prv` Backend Script
```bash
/Users/Prabhat.KS/.local/share/uv/tools/sansos-sanskrit/bin/python tools/pravaha_cli.py run examples/api_server.prv
```

### 3. Start a Live Local HTTP Server Backed by Pravaha RV64I
```bash
/Users/Prabhat.KS/.local/share/uv/tools/sansos-sanskrit/bin/python tools/pravaha_cli.py serve --port 8080
```
Then test in another terminal:
```bash
curl http://127.0.0.1:8080/
curl http://127.0.0.1:8080/api/fib
curl http://127.0.0.1:8080/api/admin                        # -> 401 Unauthorized
curl -H "X-Auth-Token: 108" http://127.0.0.1:8080/api/admin # -> 200 OK Granted!
```

### 4. Run Automated Integration Tests
```bash
/Users/Prabhat.KS/.local/share/uv/tools/sansos-sanskrit/bin/python tests/test_pravaha.py
```

---

## Future Roadmap: Stepwise Enterprise Readiness → Agentic & AI-Native Backend Scale

Pravaha **v0.1** proves Node.js's core event-loop model (Microtasks before Macrotasks, Timers, Auth Middleware, HTTP/1.1 JSON routing) in an `11.4 KB` pure-Sassembly ELF64 binary — but today it executes inside a simulated UART VM with localhost HTTP bridged through Python (`pravaha_cli.py serve`).

To become a truly scalable, production-grade Node.js replacement — and then advance backend runtimes for the **Agentic & AI-Native** era — development follows a strict milestone-gated engineering ladder:

### Milestone v0.2 — Native OS Syscalls & Standalone Host Runtime (Eliminate Python Bridge)
- **Standalone Native Execution:** Run compiled Pravaha binaries directly on native host OS / `yantra-host` with zero Python or Wasmtime wrapper in the request hot path.
- **POSIX / OS Syscall Layer (`प्रणाली-आह्वानम्`):** Direct non-blocking `socket`, `bind`, `listen`, `accept`, `read`, `write`, `close`, environment variables, CLI args, and hardware monotonic clock timers (`clock_gettime`) replacing simulated ticks.
- **Native `.prv` → Sassembly Compiler:** Move script compilation out of Python into a self-hosted Sassembly toolchain.

### Milestone v0.3 — Kernel Async I/O Reactor (`io_uring` / `kqueue` / `epoll`) & Zero-Copy HTTP/1.1
- **True C100K Event Reactor:** Replace the in-memory macrotask queue with real kernel readiness/completion queues (`io_uring` on Linux, `kqueue` on macOS, `IOCP` on Windows) for tens of thousands of concurrent connections.
- **Zero-Copy Streaming HTTP/1.1 Parser:** Full RFC 9112 parser in Sassembly supporting persistent keep-alive connections, chunked transfer encoding, streaming request/response bodies, query strings, headers, and automatic backpressure.
- **Async File & Stream I/O (`धारा-प्रवाहः`):** Non-blocking disk reads/writes, static asset serving (`sendfile`), and composable backpressure streams.

### Milestone v0.4 — Production Protocols (TLS 1.3, HTTP/2, WebSockets, SSE) & Verified Stdlib
- **Modern Transport Stack:** Native TLS 1.3 termination, HTTP/2 multiplexing, full-duplex WebSockets, and Server-Sent Events (SSE) for real-time token streaming.
- **Zero-`node_modules` Signed Standard Library:** Memory-safe, zero-dependency Sassembly modules for JSON parsing/serialization, UTF-8, cryptographic hashing/JWT/HMAC, URL routing, and structured logging — eliminating npm supply-chain & prototype-pollution exploits.

### Milestone v0.5 — Multi-Core Worker Scaling & Zero-Copy KoshaDB IPC (`बहुकेन्द्र-प्रवाहः`)
- **Multi-Core `SO_REUSEPORT` Worker Pool:** True shared-nothing multi-core scaling across all CPU cores (matching Go / Bun / Node Cluster) with graceful `SIGTERM` connection draining and zero-downtime restarts.
- **Zero-Copy Shared-Memory Bridge to [KoshaDB](https://github.com/paramtatv/kosha):** Direct IPC between Pravaha HTTP handlers and KoshaDB MVCC pages — eliminating TCP loopback and JSON serialization overhead between app server and database.
- **Production Resilience Primitives:** Native timeouts, circuit breakers, token-bucket rate limiting, and per-route memory budgets.

### Milestone v0.6 — Enterprise Security, Fuzzing & Load-Test Certification (`उद्यम-सुरक्षा`)
- **Compile-Time Kāraka Capability Sandboxing:** Enforce read-only (`त्`), write-target (`य्`), filesystem, and outbound network allowlists at compile time to block SSRF and path traversal before deployment.
- **Observability & Hardening:** OpenTelemetry distributed tracing, Prometheus `/metrics`, continuous fuzzing of the HTTP/JSON/TLS parsers, and reproducible `wrk`/`oha` 100K+ RPS head-to-head load benchmarks against Node.js, Fastify, Bun, and Go.

### Milestone v1.0 (Enterprise GA) — Production Certification
- Production-hardened single-binary Linux/macOS/container releases, drop-in systemd/Kubernetes health & shutdown integration, and long-term ABI stability.

---

### Post-v1.0 (v1.5+): Reimagining Backend Runtimes for the Agentic & AI-Native Era
Built *on top of* the multi-core, TLS-secured, kernel-async v1.0 enterprise core:
- **Dual HTTP + Native MCP Route Compilation (`संपर्क-सेतु`):** Every route automatically exposes both a REST/SSE endpoint *and* a typed **Model Context Protocol (MCP)** tool with machine-verifiable schemas and spend/rate budgets.
- **Sub-Millisecond Micro-Isolates for Untrusted AI Code (`सूक्ष्म-कोष्ठकम्`):** Spin up thousands of isolated, memory-safe RV64/WASM sandboxes per host to execute AI-generated agent tools safely without Docker cold-start lag.
- **Durable Multi-Agent Workflow Primitives:** Native event-loop state machines for retries, human-in-the-loop pause/resume, and fan-out/fan-in agent swarms.
- **Deterministic Tick-Log Replay (`प्रवाह-पुनरावृत्तिः`):** Record lightweight event logs and deterministically replay production incidents or agent edge cases locally on `Yantra`.

### Join the Sanskrit Systems Stack
Pravaha pairs directly with **[KoshaDB](https://github.com/paramtatv/kosha)** (our Postgres-inspired Sanskrit database) and **[Sassembly](https://paramtatva.org)** — 100% open source and commercial-friendly. Build with us!
