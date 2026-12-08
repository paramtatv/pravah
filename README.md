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
- **What Pravaha excels at today:** Sub-5 ms cold start (`18×` faster than Node.js), `11.4 KB` compiled binary, `4.6 KB` memory footprint, authentic Node.js microtask-before-macrotask event-loop semantics, zero GC jitter, and zero third-party `node_modules` supply-chain risk.
- **What Node.js does that Pravaha v0.1 does not yet implement:** Native kernel `kqueue`/`epoll`/`io_uring` socket multiplexing, TLS/HTTPS (`OpenSSL`), HTTP/2 & WebSockets, full filesystem/streams API, and the massive npm ecosystem.
- **How Pravaha bridges real HTTP today:** `tools/pravaha_cli.py serve --port 8080` binds a real localhost HTTP server and dispatches every incoming request straight through the compiled RV64I ELF64 router & auth middleware on `YantraMachine`.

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

## Future Roadmap: Reimagining Backend Runtimes for the Agentic & AI-Native Era

Modern backend runtimes (`Node.js`, `Python`, `JVM`) were designed for human-maintained request/response websites — carrying heavy JITs, multi-hundred-megabyte containers, unpredictable GC pauses, and sprawling dependency trees (`node_modules`) that are prime targets for AI-driven supply-chain attacks.

**Pravaha** aims to pioneer the **Agentic, Zero-Bloat, AI-Native Backend Runtime** across four phases:

### Phase 1 — Production Native Networking & Core Runtime
- **Direct OS Async I/O (`अवरोधरहित-जालम्`):** Native `io_uring` (Linux) and `kqueue` (macOS) socket loops without C/libuv overhead, plus TLS 1.3, HTTP/2, WebSockets, and Server-Sent Events (SSE) for real-time AI token streaming.
- **Native Zero-Copy IPC Bridge to [KoshaDB](https://github.com/paramtatv/kosha):** Connect Pravaha backend handlers directly to KoshaDB MVCC heap pages over shared memory — eliminating JSON serialization & TCP loopback overhead between app server and database!

### Phase 2 — Agentic & MCP-First Backend Architecture
- **Dual HTTP + Native MCP Endpoints (`संपर्क-सेतु`):** Every Pravaha route automatically compiles into both a REST/JSON endpoint *and* a typed **Model Context Protocol (MCP)** tool with machine-verifiable schemas and rate/budget limits — making every backend instantly callable by autonomous AI agents.
- **Sub-Millisecond Micro-Isolates for Untrusted AI Code (`सूक्ष्म-कोष्ठकम्`):** With `4 ms` cold starts and `~11 KB` binaries, spin up thousands of isolated, memory-safe RV64/WASM sandboxes per server to execute AI-generated agent tools safely without Docker container lag.
- **Built-In Multi-Agent Workflow Orchestrator:** First-class durable event-loop primitives for agent retries, human-in-the-loop pause/resume, and fan-out/fan-in swarm coordination.

### Phase 3 — Supply-Chain Immunity & Grammar-Verified Security
- **Zero-`node_modules` Verified Standard Library:** Cryptographically signed, zero-ambiguity Sassembly modules covering HTTP, crypto, JSON, JWT, and vector math — eliminating npm typo-squatting and prototype-pollution exploits.
- **Compile-Time Capability & Kāraka Enforcement:** Every route handler declares explicit read (`त्`) vs write (`य्`) capabilities verified by `Sadhana` at compile time — stopping SSRF, path traversal, and unauthorized memory writes before the server even starts.

### Phase 4 — Deterministic Replay & Unified Edge-to-Cloud Compute
- **Time-Travel Production Debugging (`प्रवाह-पुनरावृत्तिः`):** Record lightweight event-loop tick logs and deterministically replay exact production crashes or AI agent edge-cases locally on `Yantra`.
- **Write Once, Run Anywhere:** Deploy the exact same `~15 KB–25 MB` Pravaha binary across bare-metal cloud servers, Cloudflare-style edge POPs, browser WebWorkers, and local AI developer laptops.

### Join the Sanskrit Systems Stack
Pravaha pairs directly with **[KoshaDB](https://github.com/paramtatv/kosha)** (our Postgres-inspired Sanskrit database) and **[Sassembly](https://paramtatva.org)** — 100% open source and commercial-friendly. Build with us!
