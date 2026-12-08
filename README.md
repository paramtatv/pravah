# प्रवाह (Pravaha) — A Node.js Alternative & Async Backend Runtime Built 100% in Sanskrit (Sassembly)

**प्रवाह (`Pravaha`)** is a **100% pure Sassembly (`RV64I`)** asynchronous, event-driven backend runtime — **zero Python, zero V8, zero `node_modules`**. Every component, including the **URL path & auth-token parser, non-blocking Event Loop (`घटनाचक्रम्`), Microtask Queue (`सूक्ष्मकार्यपङ्क्तिः`), Timer Wheel (`कालसारणी`), Auth Middleware, and Express-style HTTP/1.1 JSON Router (`मार्गदर्शकः`)**, is written natively in Devanagari assembly using Pāṇinian Kāraka sigils (`म्`, `न`, `त्`, `य्`).

It compiles natively with `sadhana` into a **`14.2 KB` genuine 64-bit RISC-V ELF64 binary (`7f 45 4c 46`)** and executes directly on `yantra-run`.

---

## Node.js / Express Architecture → Pravaha Mapping

| Node.js / Express Concept | Pravaha (Sanskrit) | Pure Sassembly Module (`src/`) |
|---|---|---|
| **App & URL Path Parser** | `प्रवाहविश्लेषकः` / `मार्गविश्लेषणम्` | Native RV64I UTF-8 `.prv` & URL path parser (`src/parser.sas`) |
| **libuv Event Loop** | `घटनाचक्रम्` | Non-blocking tick scheduler (`src/event_loop.sas`) |
| **Microtask Queue** (`Promise.then` / `queueMicrotask`) | `सूक्ष्मकार्यपङ्क्तिः` | Priority queue drained completely before every macrotask |
| **Macrotask / I/O Queue** | `स्थूलकार्यपङ्क्तिः` | 32-byte task ring buffer for HTTP requests & callbacks |
| **Timers** (`setTimeout`) | `कालचक्रम्` (`कालसारणी`) | Tick-scheduled async callbacks (`कालयोजनम्` / `कालपरीक्षा`) |
| **Express Middleware** (Logger + Auth Guard) | `मध्यस्थशृङ्खला` | Request telemetry + Auth-Token `401` guard (`src/router.sas`) |
| **Express Router** (`app.get(...)`) | `मार्गदर्शकः` | HTTP/1.1 + JSON response dispatcher (`200`, `401`, `404`) |

---

## Performance Comparison: Pravaha vs. Node.js (`v26.9.0`)

Measured head-to-head as **full cold OS processes** (zero Python, zero Wasmtime) via `make bench` on **Apple M5 Max (macOS arm64)** running the identical 6-request Event Loop + Microtask + Timer + Auth Middleware + Fibonacci API workload (`examples/api_server.prv`):

| Metric | प्रवाह (`Pravaha` v0.1 — **Measured**) | Node.js `v26.9.0` (**Measured, Same Host**) |
|---|---|---|
| **Runtime / Binary Footprint** | **`14.2 KB`** (`14,552 B` ELF64, parser included) | **`73 MB`** Homebrew install (`V8` + `libuv` + ICU) |
| **Cold OS Process Spawn + 6-Req Run** | **`4.0 ms`** avg (`0.08 s` / 20 cold `yantra-run` runs) | **`79.5 ms`** avg (`1.59 s` / 20 cold `node` runs — **`19.9×`** faster) |
| **Full OS Process Peak RSS** | **`2.02 MB`** (`1.39 MB` peak footprint; `4.6 KB` guest RAM) | **`37.75 MB`** (`11.66 MB` peak footprint — **`18.7×`** less RAM) |
| **From-Source Full Runtime Build** | **`0.14 s`** (`1,191` lines `.sas` via native `sadhana`) | `~15–45 minutes` (C++ V8 + libuv source build) |
| **Dependency Tree (`node_modules`)** | **`0` packages** (zero supply-chain surface) | Typically `100–1,500+` transitive npm packages |
| **Language & Memory Model** | **100% Pure Sassembly** (Kāraka sigils, zero GC pauses) | V8 Garbage Collector + C++ native addon boundary |

### Reproducing the Native Benchmark
```bash
make bench
```

### Architectural Scope & Fairness Note
- **Apples-to-Apples Native Measurement:** Both Pravaha (`yantra-run build/pravaha.elf`) and Node.js (`node /tmp/pravaha_node.js`) are measured identically as **cold OS processes** using `/usr/bin/time -l` and 20-run batch timing on the same Apple M5 Max.
- **Current v0.1 Scope:** Pravaha v0.1 runs an **in-memory simulated UART event loop** executing parsed HTTP routes and emitting raw HTTP/1.1 JSON responses — it does **not yet** implement native OS `kqueue`/`epoll`/`io_uring` TCP sockets, TLS 1.3, HTTP/2, WebSockets, or multi-core worker pools. Closing each of those gaps step by step is the core focus of Milestones `v0.2`–`v1.0` below.

---

## Project Structure (Zero Python — 100% Sassembly Core)

```text
pravaha/
├── Makefile                   # Native sadhana + yantra-run build, run, app, test & bench
├── src/
│   ├── main.sas               # Native RV64I boot & .prv app entrypoint
│   ├── io.sas                 # Pure RV64I UART response writer & decimal formatter
│   ├── event_loop.sas         # Non-blocking Event Loop, Microtask Queue, Macrotask Queue & Timers
│   ├── router.sas             # Auth Middleware, Telemetry & Express-style HTTP/1.1 JSON Router
│   ├── parser.sas             # Native RV64I UTF-8 .prv directive & URL path parser
│   └── data_layout.sas        # Static aligned Event Queues, Timers, HTTP buffers & Stack
├── build/
│   ├── pravaha_full.sas       # Linked single-file pure Sassembly runtime
│   └── pravaha.elf            # Compiled 14.2 KB native 64-bit RISC-V ELF64 binary
├── examples/
│   └── api_server.prv         # Sample Sanskrit backend app parsed natively in RV64I
└── tests/
    ├── run_tests.sh           # Native verification suite (ELF64, Microtask order, Auth 401/200, 404, Timers)
    └── bench.sh               # Native cold OS process benchmark (Pravaha vs Node.js v26.9.0)
```

---

## Quickstart (Native `sadhana` + `yantra-run`)

```bash
make build                                # Assemble pure Sassembly -> build/pravaha.elf
make run                                  # Run built-in API server event loop natively
make app FILE=examples/api_server.prv     # Compile & run any custom .prv backend app
make test                                 # Run native verification suite
make bench                                # Run Pravaha vs Node.js cold OS benchmark
```

---

## Future Roadmap: Stepwise Enterprise Readiness → Agentic & AI-Native Backend Scale

Pravaha **v0.1** proves Node.js's core event-loop model (Microtasks before Macrotasks, Timers, Auth Middleware, HTTP/1.1 JSON routing) and a native URL/directive parser in a `14.2 KB` pure-Sassembly ELF64 binary — but today it executes inside a simulated UART VM without native OS sockets or multi-core workers.

To become a truly scalable, production-grade Node.js replacement — and then advance backend runtimes for the **Agentic & AI-Native** era — development follows a strict milestone-gated engineering ladder:

### Milestone v0.2 — Native OS Syscalls & Direct Socket Runtime (`प्रणाली-आह्वानम्`)
- **Direct OS Syscall Interface:** Expose non-blocking `socket`, `bind`, `listen`, `accept`, `read`, `write`, `close`, environment variables, CLI args, and hardware monotonic clock timers (`clock_gettime`) directly to compiled Sassembly binaries via `yantra-host` / native host targets.
- **Direct Binary Execution:** Bind real TCP ports directly from the compiled Sassembly ELF/native binary with zero external bridge process.

### Milestone v0.3 — Kernel Async I/O Reactor (`io_uring` / `kqueue` / `epoll`) & Zero-Copy HTTP/1.1
- **True C100K Event Reactor:** Replace the in-memory macrotask queue with real kernel readiness/completion queues (`io_uring` on Linux, `kqueue` on macOS, `IOCP` on Windows) for tens of thousands of concurrent connections.
- **Zero-Copy Streaming HTTP/1.1 Parser:** Expand `src/parser.sas` into a full RFC 9112 streaming parser supporting keep-alive connections, chunked transfer encoding, query strings, headers, request bodies, and automatic backpressure.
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
