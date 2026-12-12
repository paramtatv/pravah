<img src="../assets/readme/banner-security.png" alt="Security in Pravaha: token bucket, circuit breaker, signed requests, path checks and protective headers" width="100%">

# Security

This guide covers what Pravaha does to protect a server and its data, and where each protection stops. The three `रक्षकः` mechanisms live in `src/resilience.t1` and guard routes of the built-in server (`src/sevaka.t1`); the other protections are part of the framework (`src/seva.t1`) and are available to any application.

## Contents

1. [The three `रक्षकः` mechanisms](#1-the-three-रक्षकः-mechanisms)
2. [Path checks and static files](#2-path-checks-and-static-files)
3. [Request limits](#3-request-limits)
4. [Protective headers](#4-protective-headers)
5. [Pages of other origins (CORS)](#5-pages-of-other-origins-cors)
6. [Signed cookies and sessions](#6-signed-cookies-and-sessions)
7. [Hashing](#7-hashing)
8. [What is tested](#8-what-is-tested)

## 1. The three `रक्षकः` mechanisms

The module header of `src/resilience.t1` sums them up:

```
॰ ============================================================================
॰ रक्षकः (resilience.t1) — Pravaha v0.6 रक्षण-विधयः
॰   1. वेगनियन्त्रकः — token bucket (क्षमता ४). A socket program has no wall clock
॰      under yantra-run, so the bucket refills on a LOGICAL clock: one token per
॰      ८ requests served (any route). It is not a per-second limiter.
॰   2. परिपथरक्षकः — circuit breaker around the KoshaDB bridge reads:
॰      CLOSED(०) -> OPEN(१) after २ consecutive faults -> fast-fails ३ calls ->
॰      HALF-OPEN(२) admits one trial -> CLOSED on success, OPEN again on fault.
॰   3. हस्ताक्षरपरीक्षा — HMAC-SHA256 over the request itself
॰      (method SP target LF sequence LF body), key read from the file प्रवाहकुञ्जी,
॰      sequence number strictly increasing (replays are refused).
```

**Token bucket (`वेगनियन्त्रकः`, `/api/limited`).** The bucket holds 4 tokens. Each request to `/api/limited` takes one; an empty bucket answers `429`. One token returns for every 8 requests the server handles on any route. The refill runs on a request counter because a program under `yantra-run --listen` has no wall clock: each wait delivers socket octets and nothing else. So this limits `/api/limited` to a share of traffic. It is not a requests-per-second limiter.

**Circuit breaker (`परिपथरक्षकः`, `/api/db/*`).** The breaker wraps the KoshaDB bridge. A fault is a catalog file (`कोषसूची`) that is missing, too short or fails its CRC-32C; the route answers `502`. A row that does not exist is not a fault. After 2 consecutive faults the breaker opens and the next 3 calls answer `503` without touching the disk. The call after that is a trial: if the read succeeds the breaker closes, otherwise it opens again. The wait is counted in calls, for the same no-clock reason as above. `GET /api/cb/status` (`/सेवा/परिपथः/स्थितिः`) shows the state (`0` closed, `1` open, `2` half-open) and the fault count, read-only. The [KoshaDB bridge guide](koshadb-bridge.md#4-the-circuit-breaker) shows the code that wraps the reads.

**Signed requests (`हस्ताक्षरपरीक्षा`, `/api/signed`).** The client sends two headers:

```
X-Seq: <decimal sequence number>
X-Sig: <64 lowercase hex> = HMAC-SHA256(key, "<METHOD> <request-target>" LF <X-Seq> LF <body>)
```

- The key is the content of the file `प्रवाहकुञ्जी` in the data directory, 16 to 128 octets, trailing newline ignored. There is no built-in key: without the file the route answers `503`.
- The signature covers the method, the full request target including the query, the sequence number and the body. Changing any of them gives `401`.
- `X-Seq` must be greater than the last accepted value, so a captured request cannot be replayed within a server run. The counter is in memory and starts at 0 on each run.
- The 64-octet comparison has no early exit.

Other headers are not signed, and there is one key for all clients. To try it:

```bash
mkdir -p data && printf 'a-secret-of-16+-octets' > data/प्रवाहकुञ्जी
make serve PORT=8080               # one client, then the server exits
```

`make cli ARGS="hmac mykey hello"` computes an HMAC-SHA256 with Pravaha's own code; the test suite signs its requests this way.

The built-in server's `GET /api/secret` (`/सेवा/रहस्यम्`) answers `200` only with header `X-Auth: 108`. It shows a header check; it is not authentication.

## 2. Path checks and static files

The framework refuses request paths that contain `..` (also percent-encoded), a backslash or a control octet with `403`, before routing. It checks the path only, not headers or the query. This is path validation, not a file-system sandbox.

Static files are confined to `public/` by the framework, and to the file root by the runtime. The runtime refuses any name that leaves the granted root (`..`, an absolute path, a symlink out). Inside the root, `/files/...` reads only under `public/`: the framework refuses `..` and control octets before routing, never serves a name that starts with a dot, and checks the final file name again where it opens it (no control octet, backslash, empty segment or dot-segment). The tests send 27 traversal attempts and none returns the key.

The key file `प्रवाहकुञ्जी` and the KoshaDB files still sit in the same root, beside `public/`, because the runtime grants one root and the built-in server needs all three. So what separates them is those two checks. An application that serves files and holds no secrets should grant a root that contains only what it serves.

## 3. Request limits

The framework answers these before the application sees the request:

| Request | Answer |
|---|---|
| A header block over 8,192 octets | `431` |
| A body over `देहसीमा` octets (65,536 unless changed; unless its route takes the body in pieces) | `413` |
| A body taken in pieces over `स्रुतदेहसीमा` (1 GiB unless you change it) | `413` |
| A transfer coding other than chunked | `501` |
| `Transfer-Encoding` together with `Content-Length` | `400` |
| A body labelled JSON (`application/json` or `+json`) that is not exactly one JSON value, while `वस्तुदेहपरीक्षा` is `१` (the default) | `400` |
| A connection beyond the `सम्पर्कसीमा` places of the connection table | `503` |

The JSON check follows the grammar of RFC 8259, requires text in well-formed UTF-8 and allows nesting up to 64 levels. The request pipelined after a refused JSON body is still read. An application can also refuse an upload part-way: `देहत्यागः` at a piece refuses the rest, and the connection closes after the answer.

On the way out, a response the application writes may be up to `उत्तरसीमा` octets (16 MiB unless changed; `500` beyond it), and a file up to `पत्रसीमा` octets (16 MiB unless changed). In a response header value, octets outside 32..126 are dropped, so a value cannot carry CR or LF.

## 4. Protective headers

Set `सुरक्षाशीर्षाणि` to `१` and every response the framework sends for a route carries:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: SAMEORIGIN`
- `Referrer-Policy: no-referrer`
- `Cross-Origin-Opener-Policy: same-origin`
- `Cross-Origin-Resource-Policy: same-origin`

This is what `helmet` adds in Node.js, with no `Strict-Transport-Security`, as this server speaks plain HTTP. The switch is off unless set; the example application turns it on.

A `Content-Security-Policy` is the application's own, because only it knows what its pages load. Give it with `सुरक्षानीतिशब्दः`, packed ASCII a word at a time, and it is sent on every response from then on. The example sends `default-src 'self'; frame-ancestors 'self'; object-src 'none'`:

```
॰ the usual protective headers on every response, and a line on standard output for each
प्रवाहसेवाॱसुरक्षाशीर्षाणि भवति १ ।
प्रवाहसेवाॱप्रवेशपत्रकम् भवति १ ।
॰ and a Content-Security-Policy: default-src 'self'; frame-ancestors 'self'; object-src 'none'
अ भवति प्रवाहसेवाॱसुरक्षानीतिशब्दः ३२७५३६२०८०४०६२६७२३६ ।    ॰ "default-"
अ भवति प्रवाहसेवाॱसुरक्षानीतिशब्दः ७८१०७७५७४०६२८३००४०३ ।    ॰ "src 'sel"
अ भवति प्रवाहसेवाॱसुरक्षानीतिशब्दः ७८८१७०६६०५८२८०५६९३४ ।    ॰ "f'; fram"
अ भवति प्रवाहसेवाॱसुरक्षानीतिशब्दः ८३९११६२००८४४९३९६०६९ ।    ॰ "e-ancest"
अ भवति प्रवाहसेवाॱसुरक्षानीतिशब्दः ७८१०७७५७४०६२९३४८९७५ ।    ॰ "ors 'sel"
अ भवति प्रवाहसेवाॱसुरक्षानीतिशब्दः ७३०७७६१५७४७८३६९०५९८ ।    ॰ "f'; obje"
अ भवति प्रवाहसेवाॱसुरक्षानीतिशब्दः २८१९३६२७०९९४३७१०८१९ ।    ॰ "ct-src '"
अ भवति प्रवाहसेवाॱसुरक्षानीतिशब्दः १६९२०५४६०८४६ ।    ॰ "none'"
```

## 5. Pages of other origins (CORS)

`परमूलविधा`: `०` say nothing (the default), `१` any origin, `२` only the listed ones. List an origin with `परमूलशब्दः` packed ASCII, a word at a time, then `परमूलान्तः`; or `परमूलपत्रम्` file name for a file with one origin to a line. `परमूलप्रमाणम्` `१` lets those pages send the visitor's cookies; `परमूलायुः` is how long a browser may keep a preflight's answer. `परमूलप्रकाशशब्दः` packed ASCII, then `परमूलप्रकाशान्तः`, names a response header those pages may read (`Access-Control-Expose-Headers`).

In a route's answer, `परमूलवर्जनम्` sends no CORS headers, so no page of another origin may read it. The example uses it for its sign-in route. `परमूलनिर्णयः` tells the application whether the request's origin is allowed (`०` none named, `१` yes, `२` no).

A request from an origin that is not allowed is still answered: CORS tells the browser to withhold the response from the page, it does not stop the request, so refuse with `परमूलनिर्णयः` what must not be done at all.

## 6. Signed cookies and sessions

A signed cookie is `<value>.<HMAC-SHA256 of "name=value" in hex>`, so a signature cannot be moved to another cookie. After a read, `मुद्राशुद्धा` is `१` only when the cookie was there and its signature is good; otherwise nothing is returned. A signed value is at most 512 octets.

Know these before use:

- A signed cookie does not expire on the server: the runtime gives a program no clock, so an old cookie the client kept stays valid until you change the key.
- Sessions are in memory and are gone when the program ends. A session does not expire by time either: when every place is taken, a new session takes the place of the one unused the longest.
- The runtime gives a program no random source, so a session cookie holds a start number, a serial number and a place, and is unguessable only because it is signed.
- Two runs of a program therefore make the same cookies: unless each run is given its own start number or its own key, a cookie kept from an earlier run can name another visitor's session in a later one. `सत्रयुगपत्रम्` gives each run its own number from a counter in a file; it needs a file root the program can write to, and a run replayed from a record reads the counter as it is at the replay.

The example keeps no sessions without a start number: when `सत्रयुगपत्रम्` returns `०`, its two session routes answer `503`.

```
॰ a session: the server keeps the count and the name; the visitor holds only a signed
॰ cookie that says which session is theirs
यदि सत्रयुगलब्धम् समम् ० आदि
    यदि मार्गः समम् १७ आदि
        प्रवाहसेवाॱस्थितिः भवति ५०३ ।
        मार्गः भवति ० ।
    इति
    यदि मार्गः समम् १८ आदि
        प्रवाहसेवाॱस्थितिः भवति ५०३ ।
        मार्गः भवति ० ।
    इति
इति
```

The example's signing key is written in its source so that it runs as it is. Its own comment says it plainly:

```
॰ The key signed cookies are made with. A real application reads its key from a file
॰ it does not publish; this one is here so the example runs as it is.
वृत्तिः कुञ्जीदानम् आदाय गुप्तम् ॱॱ अङ्कः अन्तः अ८ ददाति न६४ आदि
    प्रत्यागमनम् प्रवाहसेवाॱमुद्राकुञ्जीस्थापनम् आरभ्य गुप्तम् ऽ आरभ्य गुप्तम् ॱ दैर्घ्य समाप्तम् समाप्तम् ।
इति
```

## 7. Hashing

`गूढलेखः` (`src/sha256.t1`) implements SHA-256 (the FIPS 180-4 algorithm) and HMAC-SHA256 (RFC 2104). It passes the published test vectors, and the suite checks HMAC-SHA256 against the RFC 4231 test vector. It is not FIPS validated: it has not been through FIPS 140 validation and has had no side-channel review.

## 8. What is tested

From `make test`:

- The fuzzer run: 100 generated requests, of which the 25 traversal paths must get `403` and none may crash the parser. The fuzzer is a fixed-seed generator of 100 inputs. It is a regression check, not coverage-guided fuzzing.
- One 22-request keep-alive session: the bucket drains and refills, the breaker opens and half-opens on real bridge faults, signed requests are accepted, and replayed or altered ones are refused. The signed route without a key file answers `503`.
- 27 traversal and dotfile attempts, none of which may return the signing key.
- Signed cookies checked against Pravaha's own HMAC-SHA256, and six forgeries refused (altered value, another cookie's signature, upper-case digits, a short signature, no signature, no cookie).
- Four session cookies that must not open a session (a signature moved to another session's number, a well-signed number for a session that is not kept, another start number, an ended session).
- Origins listed in a file named back in `Access-Control-Allow-Origin` whatever their letter case, an unlisted one never; no CORS headers at all from a route closed to other origins; the protective headers on every response a route or the routing answers.

The full list is in [Operations](operations.md#1-building-and-testing).

---

[Guides](README.md) · [README](../README.md) · [Full reference](reference.md)
