# Changelog — प्रवाह (Pravaha)

All notable changes to **Pravaha** are documented in this file.

---

## [v0.6.0] — Security Sandbox (`403`), W3C Trace Context (`X-Trace-Id`), 100-Case Adversarial Parser Fuzzer & 50-Req Keep-Alive Load Certification

**Release Highlights:** Pravaha v0.6.0 completes the **Enterprise Security, Observability, Fuzzing & Load Certification (`उद्यम-सुरक्षा`)** milestone across 7 pure `.t1` modules (`src/sandbox.t1`, `src/otel.t1`, `src/resilience.t1`, `src/kosha_bridge.t1`, `src/sha256.t1`, `src/http11.t1`, `src/pravaha*.t1`) — **100% pure Sassembly `v1.2.1`, zero Python, zero V8, zero OpenSSL, zero `node_modules`**.

### Added
- **Security Sandbox Guard (`src/sandbox.t1`):** Blocks raw & encoded path traversal (`..`, `%2e%2e`), embedded NUL bytes (`%00`), backslashes, and control chars with **`403 Forbidden`** (`{"sandbox":403}`) before routing.
- **W3C Distributed Trace Context & Expanded Prometheus `/metrics` (`src/otel.t1`):** Parses incoming `traceparent: 00-<32hex>-<16hex>-01`, echoes **`X-Trace-Id: <32hex>`** on HTTP/1.1 responses, and exposes `pravaha_requests_total`, `pravaha_blocked`, and `pravaha_traces`.
- **100-Case Adversarial HTTP/1.1 Parser Fuzzer (`make cli ARGS="fuzz"`):** Mutates and tests 100 adversarial payloads on native Apple Silicon arm64 — verified **0 crashes, 0 OOB refusals, 25/25 traversals blocked in `3.5 ms`**.
- **50-Request Sustained Keep-Alive TCP Load Benchmark:** Verified 50 sequential live HTTP/1.1 requests over one persistent TCP socket in **`0.18 s` (`3.6 ms/req`, `~278 req/s`)** with full deterministic event recording.

### Measured Benchmarks (Apple M5 Max, Darwin `arm64`)
- **Source / Binary:** `2,805` lines (7 `.t1` modules) → `74.6 KB` ELF64 (`0.70 s` compile) → `1.5 MB` native Mach-O arm64 (`62.7 KB` Keep-Alive TCP ELF64).
- **Cold OS Process + Event Loop + SSD Write:** **`4.0 ms`** avg (`0.08 s` / 20 runs) vs. **`82.0 ms`** avg for local `Node.js v26.9.0` (**`20.5×`** faster).
- **Cold OS Process + 100-Case Adversarial Fuzzer:** **`3.5 ms`** avg (`2,000` payloads fuzzed in `70 ms`).
- **Peak RSS:** **`2.44 MB`** (`1.63 MB` footprint) vs. **`42.44 MB`** (`13.42 MB` footprint) for `Node.js v26.9.0` (**`17.4×`** less RAM).

---

## [v0.5.0] — Zero-Copy KoshaDB CRC-32C/MVCC Bridge, Token-Bucket Rate Limiter (`429`), Circuit Breaker (`503`) & Constant-Time HMAC-SHA256 Auth

**Release Highlights:** Pravaha v0.5.0 connects the Sanskrit Systems Stack end-to-end with a **zero-copy direct binary bridge to KoshaDB's CRC-32C SSD pages (`src/kosha_bridge.t1`)** alongside **production resilience middleware (`src/resilience.t1`)** — 100% pure **Sassembly `v1.2.1` (`.t1`)**, **zero Python, zero V8, zero OpenSSL, zero `node_modules`**.

### Added
- **Zero-Copy Shared-Storage Bridge to KoshaDB (`src/kosha_bridge.t1`):** Directly reads live KoshaDB Castagnoli CRC-32C SSD pages (`कोषसूची`, `कोषपृष्ठम्०`..`७`), verifies checksums and `pg_xact` MVCC visibility with zero TCP loopback, and serves `GET /api/db/status` (`{"rows":3,"sum":75500,"crc":1}`) and `GET /api/db/row?id=102` (`{"id":102,"val1":26500,"val2":1}`) over live HTTP/1.1 Keep-Alive!
- **Token-Bucket Rate Limiter (`src/resilience.t1`):** Enforces burst capacity on `/api/limited`, returning **`429 Too Many Requests`** (`{"rate":429}`) when exhausted.
- **Circuit Breaker (`src/resilience.t1`):** Trips `CLOSED → OPEN` after 2 upstream failures (`/api/cb/fail`), immediately fast-failing `/api/cb/call` with **`503 Service Unavailable`** (`{"cb":503}`) until `/api/cb/reset`.
- **Constant-Time HMAC-SHA256 Signed Auth (`src/resilience.t1`):** Verifies `X-Sig: <64hex>` header against `HMAC-SHA256("key", "pravaha-v05")` with zero early exit (`401` / `200`).
- **12-Request Live Keep-Alive Resilience + Deterministic Replay Verification:** Replays all 12 sequential Keep-Alive requests offline with zero network, identical `3,507,514` retired instructions, and identical response SHA-256.

### Measured Benchmarks (Apple M5 Max, Darwin `arm64`)
- **Source / Binary:** `2,485` lines (5 `.t1` modules) → `67.3 KB` Stage 1 ELF64 (`0.63 s` compile) → `1.3 MB` native Mach-O arm64 (`58.3 KB` Keep-Alive TCP + KoshaDB Bridge ELF64).
- **Cold OS Process + Event Loop + SSD Write:** **`4.0 ms`** avg (`0.08 s` / 20 runs) vs. **`77.0 ms`** avg for local `Node.js v26.9.0` (**`19.3×`** faster).
- **Peak RSS:** **`2.45 MB`** (`1.64 MB` footprint) vs. **`42.42 MB`** (`13.42 MB` footprint) for `Node.js v26.9.0` (**`17.3×`** less RAM).

---

## [v0.4.0] — HTTP/1.1 Keep-Alive Persistence, `POST` Bodies, Chunked Streaming, Prometheus `/metrics` & Zero-Dependency FIPS 180-4 SHA-256 / RFC 2104 HMAC-SHA256

**Release Highlights:** Pravaha v0.4.0 adds **multi-request HTTP/1.1 Keep-Alive persistent TCP connections**, `POST` + `Content-Length` body framing, `Transfer-Encoding: chunked` streaming, Prometheus `/metrics`, and a **NIST/RFC-verified zero-dependency crypto stdlib (`src/sha256.t1`)** — 100% pure **Sassembly `v1.2.1` (`.t1`)**, **zero Python, zero V8, zero OpenSSL, zero `node_modules`**.

### Added
- **Zero-Dependency Crypto Stdlib (`src/sha256.t1`):** Bit-exact **FIPS 180-4 SHA-256** (verified against NIST vector `SHA-256("abc") = ba7816bf...20015ad`) and **RFC 2104 HMAC-SHA256** (verified against RFC/OpenSSL vector `f7bc83f4...2d1a3cd8`).
- **HTTP/1.1 Keep-Alive Persistent Connections (`src/pravaha_tcp.t1`):** Serves multiple sequential HTTP/1.1 requests over ONE TCP socket (verified with 4-request `curl` session: `/health`, `/api/fib?n=12`, `/api/stream`, `/metrics`) with full pipelined buffer shifting and graceful `Connection: close`.
- **`POST` + `Content-Length` Body Framing:** Powers `POST /api/hash` (SHA-256 of body) and `POST /api/hmac` (HMAC-SHA256 of body) over live TCP.
- **Chunked Transfer Encoding (`GET /api/stream`) & Prometheus Metrics (`GET /metrics`):** Emits compliant `Transfer-Encoding: chunked` JSON frames and `text/plain` Prometheus `pravaha_requests_total` metrics.
- **Multi-Request Deterministic Replay:** Replays an entire 4-request Keep-Alive TCP session offline with zero network, identical retired instruction count, and identical response SHA-256.
- **Native arm64 Crypto CLI:** `make cli ARGS="hash abc"` executes FIPS 180-4 SHA-256 natively on Apple Silicon.

### Measured Benchmarks (Apple M5 Max, Darwin `arm64`)
- **Source / Binary:** `1,771` lines (3 `.t1` modules) → `50.4 KB` Stage 1 ELF64 (`0.50 s` compile) → `1.0 MB` native Mach-O arm64 (`41.4 KB` Keep-Alive TCP ELF64).
- **Cold OS Process + Event Loop + SSD Write:** **`4.0 ms`** avg (`0.08 s` / 20 runs) vs. **`81.5 ms`** avg for local `Node.js v26.9.0` (**`20.4×`** faster).
- **Cold OS Process + FIPS 180-4 SHA-256(`"abc"`):** **`3.5 ms`** avg (`0.07 s` / 20 runs, zero OpenSSL).
- **Peak RSS:** **`2.44 MB`** (`1.63 MB` footprint) vs. **`42.55 MB`** (`13.53 MB` footprint) for `Node.js v26.9.0` (**`17.5×`** less RAM).

---

## [v0.3.0] — Live Loopback TCP HTTP/1.1 Server, Shared RFC-9112 Parser, Deterministic Replay & Native CLI

**Release Highlights:** Pravaha v0.3 introduces a **real live loopback TCP HTTP/1.1 server** with **bit-exact deterministic offline replay** alongside its native Apple Silicon `Mach-O arm64` async event-loop runtime — 100% pure **Sassembly `v1.2.1` (`.t1`)**, **zero Python, zero V8, zero `node_modules`**.

### Added
- **Shared RFC-9112 Streaming HTTP/1.1 Engine (`src/http11.t1`):** Parses HTTP method, URL path, `?n=N` query strings, case-insensitive `X-Auth:` headers, and `\r\n\r\n` framing; emits compliant `HTTP/1.1` headers and JSON payloads (`200`, `401`, `404`).
- **Live Loopback TCP HTTP/1.1 Server (`src/pravaha_tcp.t1` → `build/pravaha_tcp.elf`, `16.0 KB` ELF64):**
  - Binds real loopback TCP (`127.0.0.1:PORT`) directly via Sassembly's socket window (`0x1000_0110`) and `अष्टकॱघटनाप्रतीक्षा` (**zero Python bridge**).
  - Verified against live `curl -i` requests: `GET /api/fib?n=12` (`200 OK {"n":12,"fib":144}`), `GET /api/secret` without/with `X-Auth: 108` (`401` / `200 OK {"auth":"ok","token":108}`), and `404`.
- **Deterministic Production Session Replay (`make serve` → `make replay`):**
  - Live sessions recorded with `yantra-run --record-events data/live.log --listen 127.0.0.1:8080` replay offline with `yantra-run --events data/live.log` (**zero network**), reproducing identical stdout, identical response SHA-256, and identical retired instruction count (`480,100` instructions verified).
- **Native CLI (`SASARGV`):** Added `make cli ARGS="fib 12"` (emits RFC-9112 HTTP/1.1 JSON response) and `make cli ARGS="stats"` (reads cumulative SSD telemetry journal `प्रवाहलेखः`).

### Measured Benchmarks (Apple M5 Max, Darwin `arm64`, Real SSD Telemetry Writes)
- **Source / Binary:** `1,109` lines (`src/http11.t1` + `src/pravaha.t1`) → `24.4 KB` Stage 1 ELF64 (`0.26 s` compile) → `520 KB` native Mach-O arm64 (`16.0 KB` ELF64 for live TCP server).
- **Cold OS Process + 6-Req Event Loop + SSD Write:** **`4.0 ms`** avg (`0.08 s` / 20 runs, direct `image.native`) vs. **`77.0 ms`** avg for local `Node.js v26.9.0` (**`19.3×`** faster).
- **Peak RSS:** **`2.44 MB`** (`1.63 MB` footprint) vs. **`39.14 MB`** (`11.80 MB` footprint) for `Node.js v26.9.0` (**`16.1×`** less RAM).

### Known Scope Limits (Tracked for v0.4+)
- Per Sassembly's current `NETWORKING.md` socket window limits, `--listen` serves loopback (`127.0.0.1` / `[::1]`) and one TCP client per run (not yet a multi-connection `kqueue`/`io_uring` reactor, TLS 1.3, HTTP/2, WebSockets, or multi-core worker pool).

---

## [v0.2.0] — Native Sassembly `v1.2.1` (`.t1`) & Persistent SSD Telemetry Journal
- Ported Event Loop (`घटनाचक्रम्`), Microtask Queue, Timer Wheel, Auth Middleware, and HTTP/JSON Router to high-level Sassembly `v1.2.1` (`src/pravaha.t1`) executing natively on Apple Silicon `arm64`.
- Added capability-granted cross-process telemetry persistence (`YANTRA_FILES` → `प्रवाहलेखः`).

## [v0.1.0] — Pure Sassembly T0 (`RV64I`) Event Loop & `.prv` Parser
- Initial 100% pure Sassembly (`src/*.sas`, `14.2 KB` ELF64) async backend runtime with Microtask-before-Macrotask scheduling, Timers, Auth Middleware, and native UTF-8 `.prv` parser (zero Python).
