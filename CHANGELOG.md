# Changelog — प्रवाह (Pravaha)

All notable changes to **Pravaha** are documented in this file.

---

> **Note on earlier entries.** The v0.3–v0.6.0 entries below are kept as written at the time. Several of their descriptions ("enterprise", "production", "FIPS crypto", "load certification", "`20.5×` faster than Node.js", "native arm64") overstated what the code did. The README now describes the project's actual scope, and the entry below records what was corrected.

## [Unreleased] — Claims corrected, limiter / breaker / signed auth made real

### Added: deploying behind Caddy, and the client's address from a trusted proxy
- **`docs/deploy.md` puts an application on a public address with TLS.** Caddy faces the clients, gets the certificate, and speaks HTTP/1.1, HTTP/2 and HTTP/3. It passes their requests to Pravaha on `127.0.0.1` one at a time, over one kept-alive connection. The guide states what this gives and what it does not: requests are served one at a time, WebSockets are refused, and everything runs on one machine.
- **`deploy/Caddyfile`.** It uses one connection to Pravaha (`max_conns_per_host 1`), keeps trying to connect while Pravaha restarts, and closes the idle connection before the runtime's 30-second limit. It removes a client's own `Forwarded` header and refuses WebSockets.
- **`deploy/pravaha-supervise.sh` starts the program again after each connection**, with a new event log each time. It keeps the newest `PRAVAHA_KEEP_LOGS` logs, writes the program's output to `requests.log` with the time, and waits longer after each run that ends with an error. It stops cleanly on `SIGTERM`. `deploy/pravaha.service` runs it under systemd.
- **The client's address and scheme from a trusted proxy.** `अग्रेषणविश्वासः` says how many proxies stand in front (`०` unless set: nothing is read). With *n*, each request's `ग्राहकपता` is the *n*th address from the right of `X-Forwarded-For`, and `सुरक्षितम्` is `१` when `X-Forwarded-Proto` says `https`. `Forwarded` (RFC 7239) is read for what those do not say. Quotes, IPv6 brackets and ports are taken off. An address holding other octets, or longer than 64 octets, is refused. `अग्रेषितम्` says whether a proxy header was there.
- **The built-in server** reads the number of trusted proxies from the file `अग्रेषणविश्वासः` of its file root. It answers `/api/client` with `{"ip":…,"secure":…,"proxied":…}` and adds `| ग्राहकः <address>` to its log line.
- **Measured here** (Apple M-series, native):
  - A new connection to Pravaha costs about 0.2 s: the runtime takes about 95 ms to listen and 38 ms to exit, and the script adds about 35 ms.
  - One kept-alive connection serves about 400 small requests a second.
  - The first run of a new program takes about 3 s to translate.
- **Cost.**
  - With no proxy trusted, the recorded 900-request session sends the same octets in 34,796,926 instructions, against 34,699,402 before (about 108 a request).
  - With one proxy trusted and both `X-Forwarded-*` headers sent, a request takes about 15,100 instructions more, most of it the two header lookups.
- **Checked against Caddy v2.11.9.**
  - `caddy validate` accepts `deploy/Caddyfile`, and `caddy fmt` leaves it unchanged.
  - Live check: Caddy sat in front of the supervisor, with the site address changed to `http://localhost:18450` and the upstream port changed. Otherwise the config was as shipped.
  - `/api/client` answered `"proxied":true` with Caddy's own client address. An `X-Forwarded-For` or `Forwarded` header sent by the client did not reach Pravaha.
  - A WebSocket upgrade got 501.
  - HTTP/2 clients were served.
  - 40 requests in sequence and 30 at once all got 200, over the one kept-alive connection to Pravaha.
- Suite section 20 (`tests/proxy_client.py`) covers twelve sets of forwarded headers with one, two and no proxies trusted, the log line, exact replay, and the supervisor across three connections.

### Added: HTTP/2 (RFC 9113) on the built-in server
- **A connection may speak HTTP/2.** On a socket, a connection that opens with the HTTP/2 preface (h2c with prior knowledge), or that asks for `Upgrade: h2c` and gets `101`, speaks HTTP/2. The application's routes answer it as they answer HTTP/1.1; nothing in an application changes.
- **New module `द्वयम्` (`src/dvaya.t1`).** It reads frames and HPACK (RFC 7541, with Huffman codes and the dynamic table). It gives each request to the framework as HTTP/1.1 text, with the body chunked, and turns the HTTP/1.1 response into HEADERS, CONTINUATION and DATA frames. It is written in the Python subset (`tools/gen/h2_src.py`) and translated.
- **One stream at a time.** The server says so in its settings (`MAX_CONCURRENT_STREAMS` 1). It keeps to flow control both ways and answers PING.
- **Errors follow RFC 9113.** A request that breaks sections 8.2 or 8.3 (an uppercase field name, a connection header, CR or LF in a value, a missing pseudo-header, a length that does not match the body) is reset with `PROTOCOL_ERROR`, and the connection goes on. A frame that breaks the protocol ends the connection with `GOAWAY` and the right code. A header list too long for the application is answered `431`. `Connection: close` from the application becomes `GOAWAY` with `NO_ERROR`.
- `द्वितीयविधा` is `१` while the connection speaks HTTP/2; `द्वितीयगणः` counts such connections.
- **Not included:** TLS (so browsers, which speak HTTP/2 only over TLS, use HTTP/1.1 unless a proxy speaks HTTP/2 to them), server push, priorities, and HTTP/2 with many connections offline (`बहुनिवेशः`).
- **Tests.** `tools/gen/test_h2.py` checks the module against the RFC 7541 C.4 examples and with hand-built faults (bad prefaces, frame sizes, stream ids, HPACK and CONTINUATION errors, malformed requests, window overflow). With the Python `h2` package installed, it also runs 60 requests with bodies up to 70,000 octets and answers up to 200,000. Suite section 19 drives the server with `tests/h2_client.py` and with `curl --http2-prior-knowledge` and `curl --http2` when curl has HTTP/2, then replays each run exactly.
- **Cost.** A recorded 900-request keep-alive HTTP/1.1 session sends the same octets in 34,699,402 instructions, against 33,962,243 before HTTP/2 (+2.2%).

### Added: sessions kept in a file, JWT and Basic auth, route groups, virtual hosts, limits that need no clock
- **Sessions kept in a file.** `सत्रसञ्चयपत्रम्` names a file. Sessions an earlier run wrote are read back from it, so the cookies that run gave still open them. The framework writes the file whenever a session was started, changed or ended. The file has a header (`PRVSATR1`) and a CRC-32; a file that is altered or cut short is refused. `सत्रसञ्चयदोषाः` counts failed writes.
- **New module `प्रमाणपत्रम्` (`src/pramanapatra.t1`): JSON Web Tokens with HS256.** `धारकपत्रम्` checks `Authorization: Bearer`. The check is strict: the algorithm must be exactly HS256 (`none` is refused), a `crit` member is refused, and `exp` and `nbf` are checked against `प्रमाणपत्रम्ॱकालः`, because the runtime gives a program no clock. Claims are read with `पत्राङ्कः` and `पत्रपाठः`. `पत्रलेखारम्भः` and `पत्रलेखान्तः` issue a token from claims written with the JSON writers.
- **Basic auth.** `मूलप्रमाणम्` reads `Authorization: Basic`. `मूलसमम्` compares the password in a time that does not depend on where it differs. `प्रमाणप्रश्नः` answers `401` with `WWW-Authenticate` for Bearer (RFC 6750) or Basic (RFC 7617).
- **Route groups.** Routes registered between `मार्गसमूहः` and `मार्गसमूहान्तः` have the group's path in front of their own, as an Express `Router` mounted with `app.use`. Groups nest eight deep. `समूहान्तर्गतम्` tells the application's loop that a route is inside a group, so one check can guard the whole group.
- **Virtual hosts.** Routes registered after `आतिथेयशब्दः` … `आतिथेयान्तः` answer only requests whose `Host` names that host. `*.example.com` stands for every name below `example.com`. Case, a port, a final dot and IPv6 brackets are ignored.
- **Limits that need no clock.** `शीर्षखण्डसीमा` answers `408` and closes a connection whose headers are not complete after that many reads (a "slowloris" client). `सम्पर्कनिवेदनसीमा` answers a connection's last allowed request with `Connection: close`. The built-in server sets 16 reads and 1,000 requests.
- **The built-in server** has `/api/token` (Basic auth, then a token), the `/api/admin` group behind a Bearer token, and the hosts `status.pravaha.test` and `*.pravaha.test`.
- **Cost.** The recorded 900-request session takes 33,962,243 instructions, against 29,129,228 on the previous version (+16.6%). Most of it is the built-in server's two virtual hosts, about 4,700 instructions a request: without them the session takes 30,437,505 instructions (+4.5%).
- Suite section 12 checks sessions across a restart and a refused altered file. Section 18 checks the limits offline, and auth, groups and hosts over the socket, with exact replay.

### Added: WebSocket compression, subprotocols, fragments, broadcast and close code 1006
- **Compression (permessage-deflate, RFC 7692).** With `वार्तासंपीडनइष्टम्` set to `१`, the handshake agrees to permessage-deflate when the client offers a form the server can keep. Each message is compressed on its own (`server_no_context_takeover; client_no_context_takeover`). A compressed message is inflated before the application sees it, whether it came whole or in fragments. `वार्ताप्रेषणम्` compresses a message of at least `वार्तासंपीडनसीमा` octets (`१२८`) when that makes it shorter. Data that is not DEFLATE closes with `1007`. A message that inflates past `देहसीमा` closes with `1009`. RSV1 anywhere else still closes with `1002`.
- **New module `विस्तारः` (`src/vistara.t1`): inflate.** It handles stored, fixed and dynamic blocks. Like the gzip module, it is written in the Python subset (`tools/gen/inflate_src.py`) and translated. `tools/gen/test_inflate.py` checks it against `zlib` at every level, with a final block and with RFC 7692's 4 octets removed, and against the gzip module's own output. `make gen-check` runs it.
- **Subprotocols.** Before `वार्तास्वीकारः`, a route calls `वार्ताउपविधिः` with each name it speaks, best first. The first name the client listed is named in the `101`.
- **A message in fragments.** `वार्ताखण्डप्रेषणम्` sends what was written as one fragment; the call marked last ends the message. Until then, other messages wait their turn.
- **Broadcast.** `वार्ताप्रसारणम्` sends a message to every open WebSocket, with or without the connection being served. `वार्तासमूहप्रसारणम्` sends only to those whose connection word holds a value, which makes rooms. Offline, with many connections, it reaches all of them. The socket device still serves one client per run, so on the built-in server it reaches that one until Sassembly gives the device many connections.
- **Close code 1006.** A WebSocket that ends with no close frame now reports `1006` in `वार्तासमापनसङ्केतः`. The code is reset each time a connection is loaded, so with many connections it belongs to the connection that has just closed.
- **The built-in server's `/api/ws`** agrees to compression. It names `pravaha.v1` or `chat` when offered. It answers `stream` in three fragments, sends `all:T` to every WebSocket, and makes rooms with `join:D` and `room:T`. The offline `bahu` summary lists each WebSocket's close code when notices are on.
- **Plain HTTP costs the same.** The recorded 5,000-request session sends the same octets in 153,411,175 instructions, against 153,411,150 before. Compression is paid only where it is used: under the emulator, about 6 million instructions to compress a 3,000-octet answer and 0.4 million to inflate one.
- Test section 17 adds the following:
  - Over the socket: a subprotocol chosen; compression agreed; compressed messages whole and in fragments; a compressed answer; a declined offer; four compression faults; exact replay.
  - Offline: three WebSockets with a broadcast to all and to a room, a message in fragments, and close codes `1000`, `1006` and `1006`.
- `tests/bench.sh` lists `src/sha1.t1` and `src/vistara.t1` with the other modules.

### Added: WebSockets (RFC 6455)
- **A route can accept a WebSocket.** `वार्तास्वीकारः` checks the opening handshake and answers `101` with `Sec-WebSocket-Accept`. A request that is not a handshake can be refused with `वार्तानिषेधः` (`426 Upgrade Required`).
- **Messages reach the application whole.** `प्रतीक्षा` returns `६` when a message has arrived, with fragments joined. The message is read with the body readers, and `वार्ताप्रकारः` says text or binary. `वार्ताप्रेषणम्` sends what the application wrote as one message. `वार्तासमापनम्` closes from the server's side.
- **The framework handles the protocol.** It answers pings, echoes a close, and closes with `1002` on a frame that breaks RFC 6455, `1007` on text that is not UTF-8 and `1009` on a message over `देहसीमा`. Each connection keeps its own WebSocket state, so WebSockets and ordinary requests are served side by side.
- **New module `एकसारः` (`src/sha1.t1`):** SHA-1 and base64, for the handshake. The CLI has `sha1 <text>`.
- **The built-in server has `/api/ws` (`/सेवा/वार्ता`).** It answers `{"n":N}` with the Fibonacci number, closes on `bye`, and sends anything else back.
- **Not included in the first version:** extensions such as `permessage-deflate`, subprotocols, and sending to connections other than the one being served. The next entry adds them.
- **Plain HTTP costs almost the same.** The recorded 5,000-request session sends the same octets (SHA-256 unchanged) in 153.4M instructions, against 153.1M before.
- Test section 17 covers SHA-1, the handshake, messages, fragments, ping and close, each protocol error, three connections offline and exact replay.

### Added: a guide for Node.js and Express developers
- **`docs/coming-from-express.md`** shows one application written in Express and in Pravaha, maps each Express call and common package to its Pravaha call, explains where middleware goes, and lists what Express has that Pravaha does not yet.

### Added: text escaped for HTML
- **`निरापदपाठलेखः` and `निरापदखण्डलेखः`** write text into an HTML response with `&`, `<`, `>`, `"` and `'` as entities, so that text from a request cannot add markup. The example's `/नमस्ते` uses it when it answers HTML with `?नाम=`, and the content-negotiation test sends `<b>"a&b'</b> राम` and checks the escaped page.

### Changed: the KoshaDB bridge reads what KoshaDB's recovery would
- **The bridge replays KoshaDB's write-ahead log (`कोषअग्रलेखः`).** A KoshaDB process that stops before its checkpoint leaves its committed changes only in the log, and KoshaDB replays them at its next start. The bridge now does the same in memory: committed inserts, updates and deletes after the last checkpoint are applied. Uncommitted and aborted records are not applied, and a torn tail is dropped. It used to show the directory as of the last checkpoint.
- **The bridge reads a pending commit journal (`कोषदैनिकी`).** KoshaDB writes a commit's images into the journal first and then into the files. If a process stops in between, its next start writes the journal out again. The bridge now reads the manifest and pages from a whole journal instead of from their files. A journal that is not whole is ignored, as KoshaDB drops it.
- **New faults (`502`):**
  - a whole log record with a wrong CRC-32C;
  - a sealed journal (`KOSHAJS2`, written only under a master key);
  - a KoshaDB v0.9.7 journal left in the log;
  - a key that the log leaves with two rows, on the row route, or when a later record updates or deletes it.
  
  KoshaDB's `crash-sim` can insert a key that is already there. Both rows count in the summary.
- **The suite checks each case against KoshaDB's own `recover` and `find`:**
  - a directory left by KoshaDB's `crash-sim`;
  - a log with committed, uncommitted and aborted records (written by `tests/kosha_files.py`);
  - the same log with one bit flipped;
  - a pending journal, and the same journal cut short by one octet.
- **A clean directory costs the same:** a status scan of 3,003 rows takes 45.79M instructions against 45.75M before, and a lookup 8.971M against 8.967M (each including server start-up).

### Changed: the KoshaDB bridge reads KoshaDB v0.9
- **`कोषसेतुः` reads directories as KoshaDB v0.9.x writes them:** manifests of format 1 and 2 (`HSOK`, `ISOK`) with up to 16,384 transaction ids, the 64 pages `कोषपृष्ठम्०` .. `कोषपृष्ठम्६३` the manifest marks, and up to 512 rows a page. It used to read the v0.4/v0.5 layout only (8 pages of at most 32 rows, 128 transaction ids), and found none of a v0.9 directory's rows. A lookup starts at page key mod 64.
- **A marked page that is missing or damaged is now a fault** (`502`, counted by the breaker), as KoshaDB itself refuses such a directory. It used to be skipped, and its rows were silently left out.
- **The suite has KoshaDB write 3,003 rows over all 64 pages and update two**, and checks the bridge's count, sum and rows against KoshaDB's own formula; a page with one bit flipped gives `502`.

### Changed: native by default
- **`make serve`, `make replay`, `make app` and `make test` run natively** through `sassembly-run`, with no emulator. `NATIVE=0` (`PRAVAHA_ENGINE=emu` for `tests/run_tests.sh`) runs under `yantra-run` as before. A `sassembly-run` older than `v1.2.2` lacks the socket flags; the suite now says so and stops instead of failing later.

### Changed: fewer instructions per request
- **The recorded 5,000-request session now takes 153,145,742 instructions instead of 382,940,341 (−60%)**, and the octets it sends are the same. Under the emulator it replays in 1.34–1.35 s instead of 1.92–1.94 s, and 5,000 keep-alive requests take 2.44–2.46 s instead of 3.03–3.11 s. Native times did not change (replay 2.24–2.29 s, keep-alive 3.68–3.94 s), so native time is not spent on Pravaha's own instructions.
- **Request headers** are indexed once per request (start of each line and its `:`), and a lookup compares lengths first and stops at the first octet that differs.
- **The read loop** takes every octet already waiting, up to the header limit, before checking for a complete request. A close seen in that loop takes effect only after the octets read before it are handled.
- **The search for the end of the headers** moves 4 octets ahead when the octet 3 ahead is neither CR nor LF.
- **Declared names** are found through 64 hash chains, with the first declaration still winning.
- **Route parameters** are cleared only after a route has written them. **Constant words** go straight to the socket.
- **Absent headers** cost almost nothing: the header index records which name lengths occur, so a lookup for a length that does not occur returns at once, and a name is packed for comparison only when some header has its length.
- **Route choice** skips a route without parameters whose length differs from the path's, and clears the allowed-methods table only when something wrote to it.
- **Declared names** are hashed on their length and at most eight of their octets; every octet is still compared before a name matches.
- **Socket writes** count the octets sent in a local and add them once per word.

### Changed: Sassembly v1.2.2
- **Built and tested with Sassembly `v1.2.2`.** Its `sassembly-run` takes `--listen`, `--record-events` and `--events`, so the native route (`NATIVE=1`, `PRAVAHA_NATIVE_RUN`) needs no wrapper of one's own; the full suite passes natively with the released package alone, and under the emulator.
- **Under the emulator a run now starts about 0.4 s later**, because the `v1.2.2` compiler reserves a 1 GiB record region (`v1.2.1`: 512 MiB) and `yantra-run` maps it. Instruction counts are unchanged; native runs are not affected.
- **The KoshaDB test** gives KoshaDB's own run a step budget (newer KoshaDB needs more than the default to write its demo database) and stops with KoshaDB's output when that run fails.

### Added: downloads, caching of files
- **`पत्रावतरणम्`** serves a file as a download under its own name; **`अवतरणशीर्षम्`** writes `Content-Disposition: attachment` for any name, with an ASCII `filename=` and, when the name is not plain ASCII, `filename*=UTF-8''` (RFC 6266, RFC 8187). The example's `/अवतरणम्/<पथः>` uses it.
- **`पत्रसञ्चयकालः`:** every file response, and its `304`, says `Cache-Control: public, max-age=<seconds>` (`0` unless changed; the example says an hour).

### Added: `Range` requests
- **`खण्डोत्तरम्`** answers one range of octets with `206` and `Content-Range`, a range past the end with `416`, and the whole body for several ranges, another unit, a malformed range or an `If-Range`. `पत्रोत्तरम्` calls it, so every file up to `पत्रसीमा` can be fetched in parts (a download resumed, a video seeked). A `206` is never compressed. The range is read by `स्वीकृतिःॱखण्डयाचना`, checked against an independent reading of RFC 9110 on 100,000 headers.

### Added: content negotiation, ISO-8859-1 file names
- **`स्वीकृतिः` (`src/svikriti.t1`, generated from `tools/gen/accept_src.py`):** the weight an `Accept` header gives a media type, by the most specific range that names it; checked against an independent reading of RFC 9110 on 360,000 weights.
- **`प्रकारवरणम्`** picks, of the content types an application can send, the one the client prefers (`१२` for none: answer `406`); **`प्रकारस्वीकार्यता`** gives one type's weight. The example's `/नमस्ते` answers JSON, plain text or HTML, with `Vary: Accept`.
- **`filename*=ISO-8859-1''...`** is read, and turned into UTF-8, in whole forms and in forms read as they arrive. Other character sets are still not read.

### Added: longer request bodies, a Content-Security-Policy
- **`देहसीमा`** (default 65,536): the longest body a route takes whole. The request buffer grows as a longer body arrives; the connection table's places are sized from it. The example allows 1 MiB.
- **`सुरक्षानीतिशब्दः`:** a `Content-Security-Policy` of the application's choosing on every response; the example sends `default-src 'self'; frame-ancestors 'self'; object-src 'none'`.

### Fixed
- **Tests:** about 50 checks piped a response into `grep -q` under `set -o pipefail`; once a response was longer than the pipe buffer, `grep` stopping at its first match made the check fail at random. They read a here-string now.

### Added: protective headers and an access log
- **`सुरक्षाशीर्षाणि`** (off by default): `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy` on every response the framework sends for a route.
- **`प्रवेशपत्रकम्`** (off by default): one line per response on standard output when serving a socket: method, target, status, octets sent.
- A hook that runs before every route is not added: Sassembly v1.2.1 has no function values (`वृत्तिस्थानम्` is only proposed). The README shows the loop pattern instead.
- **Example:** turns both on.

### Added: written responses longer than 64 KiB
- **`उत्तरसीमा`** (default 16 MiB): the response buffer grows as the application writes, instead of stopping at 65,536 octets with a `500`. Beyond `उत्तरसीमा` the response is still `500`. `पत्रसीमा` is now checked against the file's length, not only against the buffer, so a buffer grown by a long written response does not let a longer file through.
- **Example:** `GET /गणना/क्रमः?सङ्ख्या=N` writes the numbers 1..N; it allows itself 512 KiB.

### Added: a JSON body that is not JSON is refused
- **`वस्तुपठनम्ॱपरीक्षा`** (generated from `tools/gen/json_src.py`, checked by `make gen-check` against Python's strict reader on 73,064 texts): `१` when a text is exactly one JSON value: RFC 8259 grammar, text in well-formed UTF-8 (no overlong forms or surrogates), objects and lists nested up to 64 levels.
- **`वस्तुदेहपरीक्षा`** (default `१`): a request whose Content-Type is `application/json` or ends in `+json`, with a body that is not JSON, is answered `400` by the framework and never reaches the application; a request pipelined after it is still read. `देहवस्तुपरीक्षा` and `देहवस्तुप्रकारः` let an application check for itself with the switch at `०`.

### Changed
- **A malformed JSON body now gets `400` by default.** Applications used to receive it and find members missing. Set `वस्तुदेहपरीक्षा` to `०` for the old behaviour.

### Added: CORS headers a page may read, CORS per route
- **`Access-Control-Expose-Headers`:** `परमूलप्रकाशशब्दः` / `परमूलप्रकाशान्तः` name the response headers pages of other origins may read; the list goes on every response such a page may read, not on preflights.
- **`विकल्पमार्गः`** registers an `OPTIONS` route. It answers in place of the framework's `204`, preflights included, and still sees every method of its path in `अनुमतम्` (the router keeps the `OPTIONS` match and its path parameters while it looks at the other routes). In it, `परमूलविधयः` sets the methods named, `अनुमतशीर्षम्` (now public) writes `Allow`, and `परमूलशीर्षानुमतिशब्दः` / `परमूलशीर्षानुमत्यन्तः` name the request headers allowed instead of echoing those asked for.
- **`परमूलवर्जनम्`:** one response with no CORS headers, so pages of other origins cannot read it.
- **Example:** `OPTIONS /गणना/योगः` is its own route (POST and PATCH, request header Content-Type only); the total's routes send `X-Total`, which pages of other origins may read; `/प्रवेशः` is closed to them.

### Fixed
- **`make bench`** compiled 9 of the 12 source files, so its compile step failed; it now uses the Makefile's list and stops with the compiler's output if the build fails. The README's measurements were taken again with it.

### Added: native serving (needs a `sassembly-run` that takes the socket flags)
- **`NATIVE=1`** for `make serve` / `replay` / `app`, and **`PRAVAHA_NATIVE_RUN=<sassembly-run>`** for `make test`: the server and the whole suite run as translated host code with no `yantra-run`. `SASSEMBLY_RUN` names the wrapper. The released `v1.2.1` wrapper refuses the flags; the change is proposed in the Sassembly tree.

### Changed: the built-in server is now an application on the framework
- **`सेवकः` (`src/sevaka.t1`)** replaces the hand-written engine `src/http11.t1` (1,269 lines) and the path checker `src/sandbox.t1`, which are removed. Every route is written once, in Devanagari, and declares a Latin form, so `/स्वास्थ्यम्` and `/health`, `/सेवा/फिबोनाची?सङ्ख्या=10` and `/api/fib?n=10` are the same route. The Latin paths and JSON keys are those of earlier versions.
- **For existing clients, three differences:** a route answers only its own method (`GET /api/hash` is now `405`); a refused path answers `{"error":403}` (was `{"sandbox":403}`); an unknown path answers `{"error":404}` (was `{"error":"not_found"}`). `/api/fib` caps `N` at 90 (was 45). `/metrics` adds `pravaha_rate_limited`, `pravaha_responses_4xx`, `pravaha_responses_5xx`.
- **CLI:** `fib <n>` prints `{"n":N,"fib":F}` (it used to print a whole HTTP response). `fuzz` drives the framework offline, one connection per case.
- **Tests:** a new section runs the built-in server in both scripts, the hashing routes, the streamed response (chunked, HTTP/1.0, `HEAD`), `405`, and replay. Raw-socket reads time out after 10 s with a warning, and a list of the processes and loopback sockets found, instead of hanging.

### Added to the framework for this
- **`लातिननाम`:** give a Devanagari name a Latin form of its own in place of its transliteration. It applies to path segments, query names, JSON keys and name values.
- **Response headers:** `उत्तरशीर्षारम्भः`, `उत्तरशीर्षवर्णः`, `उत्तरशीर्षाङ्कः`, `उत्तरशीर्षखण्डः`, `उत्तरशीर्षान्तः`. A value cannot carry CR or LF.
- **Streamed responses:** `स्रावणम्`. Chunked transfer coding for HTTP/1.1, plain octets and a closed connection for HTTP/1.0, headers only for `HEAD`.
- **`निवेदनवर्णः`, `लक्ष्यआरम्भः`, `लक्ष्यअन्तः`** (the raw request), **`शब्दलेखः`, `शब्दमानम्`, `नाममानम्`** (ASCII and name values), **`निवेशः`** (offline input from memory), **`प्रेषितगणः`** (octets sent).

### Added: static files, rest-of-path routes, gzip
- **`०` as the last segment of a route name** takes the rest of the path (parameter `०`).
- **`पत्रोत्तरम्`** serves a file from the granted file root: `index.html` for a directory, Content-Type from the extension, `404` for a missing file or a name that starts with a dot, `500` for a file over `पत्रसीमा` octets (16 MiB unless changed; the response buffer grows to fit a file, because the runtime reads a file whole). The built-in server serves `public/` at `/files/...` and `/पत्राणि/...`.
- **`पाठप्रकारः`** now selects among twelve content types.
- **`सङ्कोचः` (`src/sankocha.t1`):** gzip written in `.t1`: DEFLATE with hash chains over a 32,768-octet window, lazy matching, and a Huffman code built for each block (or the fixed code when that is shorter); CRC-32. No size limit on input or output. On the files measured the output is within 1% of `gzip -6`. The framework compresses a text response of 256 octets to `सङ्कोचसीमा` (1 MiB) when the client sends `Accept-Encoding: gzip` and the result is smaller, and sends `Vary: Accept-Encoding`. The tests check the output with `gunzip`.
- **`उत्तरचिह्नम्`:** an `ETag` (`W/"<CRC-32>-<length>"`) for the body written so far, and `304` with no body when `If-None-Match` names it (a list and `*` are understood; `GET` and `HEAD`). `पत्रोत्तरम्` calls it for every file. There is no `Last-Modified`: the runtime has no file times.
- **A second check on file names**, where `पत्रोत्तरम्` opens the file and independent of the path parser. The tests send 27 traversal and dotfile attempts.
- **`examples/namaste.t1`** serves `public/` at `/पत्राणि/...` with its own file limit.

### Added: redirects, pages of other origins (CORS), `OPTIONS *`, 64 words per connection, the generators
- **Redirects:** `पुनर्निर्देशनम्` route name, status answers with `Location` set to that route's path in the script the request came in. `पुनर्निर्देशारम्भः` opens the header for a target you write yourself, with the new `उत्तरशीर्षमार्गः` (a route's path) and `उत्तरशीर्षशब्दः` (packed ASCII).
- **CORS:** `परमूलविधा` (`०` off, `१` any origin, `२` listed origins), `परमूलशब्दः` / `परमूलान्तः` and `परमूलपत्रम्` to list origins, `परमूलप्रमाणम्` for cookies, `परमूलायुः` for `Access-Control-Max-Age`, `परमूलनिर्णयः` for the application's own check. Off unless set. A preflight for a path that exists is answered `204` with `Access-Control-Allow-Methods` (the path's methods) and `Access-Control-Allow-Headers` (what was asked for).
- **`OPTIONS *`** is answered `204` with `Allow` naming every method some route has. Any other request whose target does not begin with `/` is still `400`.
- **Status phrases** for 19 more codes (202, 206, 301, 302, 303, 307, 308, 406, 408, 409, 410, 411, 412, 414, 415, 416, 422, 428, 504).
- **`दीर्घशीर्षान्वेषणम्`:** a request header by a name of up to 32 octets (four words); `शीर्षान्वेषणम्` is unchanged.
- **64 words per connection** (were 8): `सम्पर्कशब्दः` / `सम्पर्कशब्दलेखः` take an index up to `६३`. A place in the connection table is now 88 words; only the words in use are copied when the framework moves from one connection to another.
- **`tools/gen/`:** the Python sources the five generated modules (`lipi`, `sankocha`, `vastupathana`, `bahukhanda`, `satrakosha`) are translated from, the translator, and the model tests. `make gen-check` regenerates each module, compares it with `src/` octet for octet, and runs the models. The `.t1` files remain the source of record.
- **Example:** `GET /अभिवादनम्` redirects to `/नमस्ते`; origins are read from the file `परमूलानि` of the file root when it is there.

### Changed
- **`examples/namaste.t1` keeps no sessions without a start number.** When `सत्रयुगपत्रम्` returns `०` (no file root that can be written to), its two session routes answer `503`. It used to carry on with start number `०`, so a cookie from an earlier run could open another visitor's session in a later one.

### Added: multipart forms of any length, connection notices, `PATCH` / `OPTIONS` / `Allow`, a session start number kept in a file
- **Multipart in pieces:** `रूपस्रुतघटना` reads a multipart form on a streamed route as it arrives: a part begins, some of its content, the part ends, the form ends. `रूपस्रुतनामसमम्`, `रूपस्रुतनाम`, `रूपस्रुतपत्रम्`, `रूपस्रुतपत्रनाम`, `रूपस्रुतप्रकारः`, `रूपस्रुतदैर्घ्यम्`, `रूपस्रुतवर्णः`. Only octets that may yet be the boundary are held back, so a file may be of any length. Each connection has a reader of its own. It wants CR LF before a boundary; the reader for whole bodies still accepts a bare LF.
- **Connection notices:** with `सम्पर्कसूचना` set, `प्रतीक्षा` returns `४` when a connection opens and `५` when it has closed. Off unless set, so existing loops are unchanged. Offline input for many connections now closes what is still open when the input ends (an upload cut off there is reported with `३`).
- **Methods:** `PATCH` (`विधिः` `६`, `परिवर्तनमार्गः`) and `OPTIONS` (`७`). `OPTIONS` on a known path is answered `204` with `Allow`; a `405` now carries `Allow`. A `204` no longer carries `Content-Length`.
- **`सत्रयुगपत्रम्`:** takes the session start number from a counter in a file of the file root and writes it back plus one, so a cookie from an earlier run opens nothing. Returns `०` and changes nothing without a writable file root.
- **Built-in server:** `POST /api/form` (`/सेवा/प्रपत्रम्`). `bahu n ...` turns notices on and prints the counts.
- **Example and tests:** `POST /सङ्ग्रहः` and `PATCH /गणना/योगः` in `examples/namaste.t1`, and two test sections on both engines. The piecewise reader was checked on 18,833 generated parts, with bodies cut at random places and up to four readers interleaved.

### Added: request bodies taken in pieces, sessions, `filename*=`
- **Long request bodies:** `स्रुतदेहमार्गः` names a route whose body is taken a piece at a time, so it is not held to 65,536 octets. `प्रतीक्षा` returns `२` for each piece but the last and `१` with the last; `३` if the request ends early. `देहत्यागः` refuses the rest of a body part-way. `स्रुतप्राप्तम्`, `देहपूर्णदैर्घ्यम्`, `स्रुतदेहसीमा` (1 GiB). Works by Content-Length and chunked, over the socket on both engines, and across interleaved connections offline. An application that names no such route sees no change: `प्रतीक्षा` still returns only `१` and `०`.
- **Eight words per connection:** `सम्पर्कशब्दः` and `सम्पर्कशब्दलेखः`, kept in the connection table (a place is now 32 words).
- **Sessions:** `सत्रारम्भः`, `सत्रग्रहणम्`, `सत्राङ्कः`, `सत्राङ्कस्थापनम्`, `सत्रपाठः`, `सत्रपाठस्थापनम्`, `सत्रलोपः`, `सत्रसमाप्तिः`, `सत्रगणना`. The data is kept on the server in a new module, `सत्रकोषः` (`src/satrakosha.t1`): 64 sessions of 1,024 octets unless changed, the least recently used one making room when all are taken. The visitor holds a signed cookie that names the session. **Know before use:** there is no clock and no random source, so sessions do not expire by time, and two runs of a program make the same cookies; set `सत्रयुगम्` (or the key) differently for each run.
- **`filename*=UTF-8''...`** in a multipart part is read, preferred to `filename=`, and decoded by `रूपपत्रनाम`.
- **Built-in server:** `POST /api/upload` (`/सेवा/आरोहणम्`) answers the length, the number of pieces and the Adler-32 of a body of any length. `bahu` also prints how many uploads ended early, when any did.
- **Example and tests:** three more routes in `examples/namaste.t1` (a session, ending it, an upload), and two test sections on both engines. The session store was checked against a model over 48,000 generated operations.

### Added: per-connection state (offline only until the runtime has a many-client socket device)
- **A connection table in the framework.** Each open connection has a place that keeps its unread octets and how far its request has been read (header end, body length, the chunked-body reader's state). `प्रतीक्षा` loads the connection the next octets are for, and yields a request when one is complete, with `सम्पर्कः` set. An application's loop is unchanged.
- **`बहुनिवेशः`:** offline input for many connections, as records of connection number, length and octets. `सम्पर्कसीमा` places (8 by default); a connection beyond that is answered `503` and counted in `अस्वीकृतगणः`.
- **`bahu`** command: `pravaha_t1.elf bahu '1:GET /hea' '2:GET / HTTP/1.1...' '1:lth HTTP/1.1...'` feeds the built-in server arrivals in order and prints each response under `#<connection>`.
- **Not changed:** the socket device still serves one client per run. Nothing here makes the server concurrent over sockets.

### Added: nested JSON and full numbers, multipart forms, signed cookies
- **Nested JSON:** `देहवस्तुप्रवेशः` and `देहसूचीप्रवेशः` step into an object or a list, `देहवस्तुनिर्गमः` steps out, `देहवस्तुमूलम्` returns to the whole body. In a list: `देहसूचीदैर्घ्यम्`, `देहसूच्यङ्गम्`, `देहसूच्यङ्कः`, `देहसूचीदशमाङ्कः`, `देहसूचीपाठः`.
- **Numbers:** a sign, a fraction and an exponent are read. `देहवस्त्वङ्कः` now returns `-7` as its two's complement and reads `1e3` and `2.50e1`; it still answers the default for a number with a fraction left. `देहवस्तुदशमाङ्कः` reads a number scaled by a power of ten. `दशममानम्` and `दशमयुग्मम्` write a signed number with fraction digits. **Change:** a negative member used to give the default.
- **Multipart forms:** `रूपाङ्कः` and `रूपपाठः` read `multipart/form-data` as well as urlencoded forms. `रूपपत्रम्` finds an uploaded file; `रूपपत्रनाम` and `रूपपत्रप्रकारः` give its name and type. The reader is a new module, `बहुखण्डः` (`src/bahukhanda.t1`).
- **Signed cookies:** `मुद्राकुञ्जीस्थापनम्`, `स्मृतिचिह्नमुद्रितस्थापनम्`, `स्मृतिचिह्नमुद्रिताङ्कस्थापनम्`, `स्मृतिचिह्नमुद्रितपाठः`, `स्मृतिचिह्नमुद्रिताङ्कः`. HMAC-SHA256 over `name=value`, so a signature cannot be moved to another cookie. The framework now links `src/sha256.t1`.
- **Example and tests:** four more routes in `examples/namaste.t1`, and a test section of 20 requests on both engines. The JSON number reader was checked against exact decimal arithmetic on 60,000 generated numbers, the multipart reader on 4,000 generated bodies, each also cut short at a random place.

### Added: form fields, JSON request bodies, cookies
- **Form fields:** `रूपाङ्कः` and `रूपपाठः` read a body sent as `application/x-www-form-urlencoded`, under the Devanagari name or its Latin form, like the query readers.
- **JSON request bodies:** `देहवस्त्वन्वेषणम्` (the kind of a top-level member), `देहवस्त्वङ्कः` (a number), `देहवस्तुपाठः` (text, with every escape, `\u` and surrogate pairs decoded to UTF-8). The reader is a new module, `वस्तुपठनम्` (`src/vastupathana.t1`). It reads top-level members only, and whole non-negative numbers of up to 18 digits. A body that is cut short or is not an object has no members.
- **Cookies:** `स्मृतिचिह्नाङ्कः` and `स्मृतिचिह्नपाठः` read the `Cookie` header; `स्मृतिचिह्नस्थापनम्`, `स्मृतिचिह्नाङ्कस्थापनम्` and `स्मृतिचिह्नलोपः` write `Set-Cookie` with `Path=/`, an optional `Max-Age`, `HttpOnly`, `Secure` and `SameSite` (Lax unless Strict is asked for). Values are percent-encoded on the way out and decoded on the way in.
- **Example and tests:** four new routes in `examples/namaste.t1`, and a test section of 16 requests on both engines.

### Fixed
- **`सत्यमानम्` always wrote `true`.** Its parameter was named `सत्यम्`, which the language reads as the constant true, so the test for false never held. No call in this repository had passed false before.
- **Control characters in JSON text were all written as `\u0000`.** The two hex digits were added outside the call that writes them. A tab is now `\u0009`.

### Added to the framework after the port
- **Path parameters:** a digit `१`..`९` as a segment of a route name matches any one non-empty segment. `मार्गाङ्गाङ्कः`, `मार्गाङ्गमानम्`, `मार्गाङ्गदैर्घ्यम्`, `मार्गाङ्गवर्णः` read it. Nine per route.
- **Both scripts are tried for every request**, so `/janah/राम` and `/जनः/sita` match. Before, a path with any non-ASCII octet was matched against Devanagari route names only.
- **Chunked request bodies** are decoded in place as they arrive (chunk extensions and trailers are read and ignored). `Transfer-Encoding` with `Content-Length` is `400`; a coding other than `chunked` is `501`; a body past 65,536 octets is `413`.
- **`Expect: 100-continue`** is answered with `100 Continue` for HTTP/1.1 clients.

### Added: application framework
- **`प्रवाहसेवा` (`src/seva.t1`):** write your own application as a `.t1` module. Register routes, pull requests with `प्रतीक्षा`, read query, headers and body, build JSON, send with `प्रेषणम्`. Single-pass request parsing, keep-alive, pipelining, `HEAD`, and `403` / `404` / `405` / `413` / `431` / `501` handled by the framework.
- **`लिपिः` (`src/lipi.t1`):** Devanagari to Latin transliteration. Every route, query name and JSON key is written once in Devanagari and also answers in its Latin form (`/नमस्ते` and `/namaste`).
- **`examples/namaste.t1`** and **`make app APP=... PORT=...`** to build and serve an application. The legacy T0 target `make app FILE=...` is now `make app-t0 FILE=...`.

### Changed
- **Rate limiter (`src/resilience.t1`, `/api/limited`):** the bucket now refills. Capacity 4, one token back per 8 requests served on any route. Before, it was a counter that started at 4 and never refilled, so the fifth request failed for the rest of the run. The refill uses a request counter because a socket program under `yantra-run` has no wall clock.
- **Circuit breaker:** now wraps the KoshaDB bridge reads (`/api/db/status`, `/api/db/row`). A missing or corrupt catalog answers `502` and counts as a fault; 2 consecutive faults open the breaker; 3 calls fast-fail with `503`; the next call is a half-open trial. Before, it was a flag set and cleared by two URLs and it guarded nothing.
- **Signed requests (`/api/signed`):** `X-Sig` is now HMAC-SHA256 over the method, request target, `X-Seq` and body, with the key read from the file `प्रवाहकुञ्जी`. `X-Seq` must increase, so replays are refused. Before, the server compared the header with the HMAC of the fixed string `pravaha-v05` under the hardcoded key `key`, which made it a static password.
- **`GET /`** reports `"ver":"0.6"` (it still said `0.4`).
- **README rewritten** to describe scope plainly: one loopback client per run, fixed routes, RV64 ELF translated or emulated rather than "native arm64", SHA-256 that implements FIPS 180-4 but is not FIPS validated, path validation rather than a sandbox, process-start timings rather than a server benchmark.
- **Version labels** in the Makefile, module headers and test/bench temp directories now say v0.6.
- **`make serve` / `make replay`** take `STEPS` (default `1000000000`) instead of a fixed 10M-instruction budget, which ended the server after a few dozen requests.

### Added
- **`hmac <key> <text>` CLI command**, checked in the tests against RFC 4231 test case 2. The tests use it to sign requests, so they no longer call `openssl`.
- **`GET /api/cb/status`:** read-only breaker state.
- **Tests:** exact status-code sequence for a 22-request session; replay and tampering cases for signed requests; missing key file; breaker recovery against a real KoshaDB.

### Removed
- **`/api/cb/fail`, `/api/cb/call`, `/api/cb/reset`:** the manual trip and reset URLs.
- **Committed build outputs (`build/*.elf`, `build/pravaha_full.sas`):** `build/` is now ignored and everything is built from `src/`.

### Fixed
- **KoshaDB integration test** no longer skips silently: it prints `SKIPPED`, the summary line reports it, and `PRAVAHA_REQUIRE_KOSHA=1` makes a missing KoshaDB a failure.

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
