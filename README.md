# प्रवाह (Pravaha) v0.5 — A Node.js Alternative, Live HTTP/1.1 Keep-Alive Runtime & Zero-Copy KoshaDB Bridge Built 100% in Sanskrit (Sassembly `v1.2.1`)

**प्रवाह (`Pravaha`)** is a **100% pure Sassembly** asynchronous backend runtime, **live HTTP/1.1 Keep-Alive TCP server**, **zero-dependency crypto & resilience stack**, and **zero-copy shared-storage bridge to [KoshaDB](https://github.com/paramtatv/kosha)** — **zero Python, zero V8, zero OpenSSL, zero `node_modules`**.

With **v0.5**, Pravaha ships **5 modular pure `.t1` components** compiled natively on **[Sassembly `v1.2.1`](https://github.com/paramtatv/sassembly)**:
1. **Zero-Copy Shared-Storage Bridge to KoshaDB (`src/kosha_bridge.t1`):**
   - Reads live **KoshaDB Castagnoli CRC-32C SSD pages** (`कोषसूची`, `कोषपृष्ठम्०`..`७`) directly from shared `--files` / `YANTRA_FILES` storage — verifying CRC-32C checksums and `pg_xact` MVCC visibility inside Pravaha with **zero TCP loopback and zero JSON serialization** between app server and database!
   - Exposes live REST endpoints: `GET /api/db/status` (`{"rows":3,"sum":75500,"crc":1}`) and `GET /api/db/row?id=102` (`{"id":102,"val1":26500,"val2":1}`).
2. **Production Resilience & Cryptographic Auth Middleware (`src/resilience.t1`):**
   - **Token-Bucket Rate Limiter (`वेगनियन्त्रकः`):** Enforces request budgets on `/api/limited` (`200 OK` → **`429 Too Many Requests`** when burst exhausted).
   - **Circuit Breaker (`परिपथविच्छेदकः`):** Trips `CLOSED → OPEN` after consecutive upstream faults (`/api/cb/fail`), immediately fast-failing `/api/cb/call` with **`503 Service Unavailable`** until `/api/cb/reset`.
   - **Constant-Time HMAC-SHA256 Signed Auth (`हस्ताक्षरपरीक्षा`):** Verifies `X-Sig: <64hex>` against `HMAC-SHA256("key", "pravaha-v05")` with zero early exit (`401` / `200`).
3. **Full v0.4 Core Preserved:** Multi-request **HTTP/1.1 Keep-Alive** on one TCP socket (`12+` sequential requests verified live via `curl`), `POST` + `Content-Length`, `Transfer-Encoding: chunked` (`/api/stream`), Prometheus `/metrics`, NIST-verified **FIPS 180-4 SHA-256 & RFC 2104 HMAC-SHA256** (`src/sha256.t1`), and **bit-exact deterministic offline session replay** (`3,507,514` identical instructions & SHA-256 verified!).

---

## Node.js / Express Architecture → Pravaha v0.5 Mapping

| Node.js / Express Concept | Pravaha v0.5 (Sanskrit `.t1`) | Module |
|---|---|---|
| **Direct DB Pool / Zero-Copy IPC** | `कोषसेतुः` (`कोषस्थितिपठनम्`, `कोषपङ्क्तिअन्वेषणम्`) | Direct CRC-32C + MVCC read of KoshaDB SSD pages (`src/kosha_bridge.t1`) |
| **Rate Limiter + Circuit Breaker + Signed Auth** | `रक्षकः` (`वेगपरीक्षा`, `परिपथदोषः`, `हस्ताक्षरपरीक्षा`) | `429` Token Bucket, `503` Circuit Breaker, Constant-Time HMAC Auth (`src/resilience.t1`) |
| **`node:crypto` (SHA-256 / HMAC-SHA256)** | `गूढलेखः` (`शा२५६`, `प्रमाणीकरणम्`) | Bit-exact FIPS 180-4 SHA-256 & RFC 2104 HMAC-SHA256 (`src/sha256.t1`) |
| **HTTP/1.1 Keep-Alive, `POST`, Chunked & `/metrics`** | `संवाहकः` + `प्रवाहजालम्` | Persistent multi-request TCP server + deterministic replay (`src/http11.t1`, `src/pravaha_tcp.t1`) |
| **libuv Event Loop + Microtasks + Timers + CLI** | `घटनाचक्रम्` + `SASARGV` | Native Apple Silicon arm64 runtime + SSD telemetry journal (`src/pravaha.t1`) |

---

## Performance Comparison: Pravaha v0.5 (5-Module Native arm64) vs. Node.js (`v26.9.0`)

Measured head-to-head as **full cold OS processes** via `make bench` on **Apple M5 Max (Darwin arm64)**:

| Metric | प्रवाह (`Pravaha` v0.5 Native arm64 — **Measured**) | Node.js `v26.9.0` (**Measured, Same Host**) |
|---|---|---|
| **Source / ELF64 / Native Binary** | **`2,485` lines (5 `.t1` modules) → `67.3 KB` ELF64 → `1.3 MB` Mach-O** (`58.3 KB` TCP+Bridge ELF64) | **`73 MB`** Homebrew install (`V8` + `libuv` + OpenSSL) |
| **Cold OS Process + Event Loop + SSD Write** | **`4.0 ms`** avg (`0.08 s` / 20 runs, direct `image.native`) | **`77.0 ms`** avg (`1.54 s` / 20 runs — **`19.3×`** faster) |
| **Cold OS Process + FIPS 180-4 SHA-256(`"abc"`)** | **`4.0 ms`** avg (`0.08 s` / 20 runs, zero OpenSSL) | Included in `77.0 ms` Node startup |
| **Full OS Process Peak RSS** | **`2.45 MB`** (`1.64 MB` peak footprint) | **`42.42 MB`** (`13.42 MB` peak footprint — **`17.3×`** less RAM) |
| **From-Source Full Runtime Build** | **`0.63 s`** (native Stage 1 `sassembly-build`) | `~15–45 minutes` (C++ V8 + libuv + OpenSSL build) |
| **Dependency Tree (`node_modules`)** | **`0` packages** (zero supply-chain surface) | Typically `100–1,500+` transitive npm packages |

### Reproducing the Full-Stack Verification & Benchmark Suite
```bash
make test   # Verifies 12-req Keep-Alive resilience (429/503/HMAC), deterministic replay, AND live KoshaDB -> Pravaha -> curl!
make bench  # Side-by-side Pravaha v0.5 native arm64 vs Node.js v26.9.0
```

### Architectural Scope & Fairness Note
- **Wrapper vs. Direct Binary Timing:** `sassembly-run` adds ~`80 ms` POSIX shell `shasum` cache-lookup overhead; `4.0 ms` measures direct cold execution of `image.native`.
- **Current v0.5 Networking Scope:** Pravaha v0.5 serves **12+ sequential HTTP/1.1 Keep-Alive requests over one persistent TCP connection** directly in pure Sassembly with zero Python and integrates zero-copy with KoshaDB's CRC-32C SSD pages. Per Sassembly `NETWORKING.md`, `--listen` currently serves loopback (`127.0.0.1` / `[::1]`) and one TCP client connection per run (not yet concurrent multi-client `kqueue`/`io_uring`, multi-core `SO_REUSEPORT` workers, TLS 1.3, or HTTP/2). Those are tracked in Milestones `v0.6`–`v1.0` below.

---

## Quickstart (Full-Stack Sanskrit Systems Demo: KoshaDB + Pravaha)

```bash
# 1. Build both Pravaha v0.5 binaries (native arm64 runtime + Keep-Alive TCP server with KoshaDB bridge)
make build

# 2. Populate shared ./data directory with KoshaDB (or pass DATA_DIR=../kosha_db/data)
make serve PORT=8080 DATA_DIR=../kosha_db/data

# 3. Hit live Zero-Copy KoshaDB + Resilience endpoints over ONE Keep-Alive TCP connection:
curl -si 'http://127.0.0.1:8080/api/db/status' 'http://127.0.0.1:8080/api/db/row?id=102' \
         'http://127.0.0.1:8080/api/limited' 'http://127.0.0.1:8080/metrics'

# 4. Deterministically replay the entire live full-stack session offline (zero network!):
make replay DATA_DIR=../kosha_db/data

# 5. Run full test suite & Node.js benchmark:
make test && make bench
```

---

## Future Roadmap: Stepwise Enterprise Readiness → Agentic & AI-Native Backend Scale

- [x] **v0.2 — Native `v1.2.1` Compilation & Persistent Telemetry I/O**
- [x] **v0.3 — Live Loopback TCP HTTP/1.1 Server, Shared RFC-9112 Parser & Deterministic Replay**
- [x] **v0.4 — HTTP/1.1 Keep-Alive, `POST` + `Content-Length`, Chunked Streaming, `/metrics` & FIPS SHA-256 / HMAC-SHA256**
- [x] **v0.5 — Zero-Copy KoshaDB CRC-32C/MVCC Bridge, Token-Bucket Rate Limiter (`429`), Circuit Breaker (`503`) & Constant-Time HMAC-SHA256 Auth**

### Milestone v0.6 — Enterprise Security, Concurrent Reactor & Load-Test Certification (`उद्यम-सुरक्षा`)
- Concurrent OS socket reactor (`kqueue`/`io_uring`) + multi-core `SO_REUSEPORT` workers as Sassembly adds multi-connection OS networking, TLS 1.3, HTTP/2, compile-time capability sandboxing, continuous parser fuzzing, and `wrk`/`oha` 100K+ RPS head-to-head benchmarks against Node.js, Fastify, Bun, and Go.

### Milestone v1.0 (Enterprise GA) — Production Certification
- Production-hardened single-binary Linux/macOS/container releases, systemd/Kubernetes health & shutdown integration, and long-term ABI stability.

### Post-v1.0 (v1.5+): Reimagining Backend Runtimes for the Agentic & AI-Native Era
- Dual HTTP + Native MCP Route Compilation (`संपर्क-सेतु`), Sub-Millisecond Micro-Isolates for Untrusted AI Code (`सूक्ष्म-कोष्ठकम्`), and Durable Multi-Agent Workflow State Machines built on Pravaha's deterministic replay.

### Join the Sanskrit Systems Stack
Pravaha pairs zero-copy with **[KoshaDB](https://github.com/paramtatv/kosha)** and **[Sassembly](https://github.com/paramtatv/sassembly)** — 100% open source and commercial-friendly.
