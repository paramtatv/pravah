> This is the full technical reference that used to be the README. Start at the [README](../README.md) for the overview.

# प्रवाह (Pravaha) v0.6 — a server runtime and application framework written in Sanskrit (Sassembly `v1.2.2`)

**प्रवाह (`Pravaha`)** is a small HTTP/1.1 keep-alive server and CLI written entirely in **[Sassembly](https://github.com/paramtatv/sassembly)** `.t1`, a programming language whose keywords and identifiers are Sanskrit. It exists to show what the language stack can do: a hand-written RFC 9112 request parser, SHA-256 and HMAC-SHA256, a file bridge to **[KoshaDB](https://github.com/paramtatv/kosha)**, and a recorded session that replays exactly.

The goal is a real counterpart to Node.js: a runtime you write server applications against, in Sanskrit. It is not there yet. Today you can write your own application with the framework below, and it serves one client at a time, because that is what the Sassembly runtime's socket device allows. [What Pravaha is not yet](#what-pravaha-is-not-yet) lists the limits and [the roadmap](#roadmap) lists what removes them.

---

## Write your own application

An application is one `.t1` module. It names its routes, then pulls requests one at a time and answers each. This is the whole of a working server:

```
मण्डलम् नमस्तेसेवा ॥
आयातः प्रवाहसेवा ।

सार्वजनिक वृत्तिः मुख्यम् ददाति न६४ आदि
    चरः अ ॱॱ न६४ भवति ० ।
    अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य १ ऽ उक्तम् नमस्ते इति समाप्तम् ।
    अ भवति प्रवाहसेवाॱपठनमार्गः आरभ्य २ ऽ उक्तम् गणना वर्गः इति समाप्तम् ।

    यावत् प्रवाहसेवाॱप्रतीक्षा समम् १ आदि
        यदि प्रवाहसेवाॱप्राप्तमार्गः समम् १ आदि
            अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
            अ भवति प्रवाहसेवाॱपाठयुग्मम् आरभ्य उक्तम् सन्देशः इति ऽ उक्तम् नमस्ते विश्व इति समाप्तम् ।
            अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
        इति
        यदि प्रवाहसेवाॱप्राप्तमार्गः समम् २ आदि
            चरः न ॱॱ न६४ भवति प्रवाहसेवाॱप्रश्नाङ्कः आरभ्य उक्तम् सङ्ख्या इति ऽ ० समाप्तम् ।
            अ भवति प्रवाहसेवाॱवस्तुआरम्भः ।
            अ भवति प्रवाहसेवाॱअङ्कयुग्मम् आरभ्य उक्तम् वर्गः इति ऽ आरभ्य न गुणनम् न समाप्तम् समाप्तम् ।
            अ भवति प्रवाहसेवाॱवस्तुअन्तः ।
        इति
        अ भवति प्रवाहसेवाॱप्रेषणम् ।
    इति
    प्रत्यागमनम् ० ।
इति
```

```bash
make app APP=examples/namaste.t1 PORT=8080     # build the app with the framework and serve it
```

```
$ curl 'http://127.0.0.1:8080/नमस्ते'
{"सन्देशः":"नमस्ते विश्व"}
$ curl 'http://127.0.0.1:8080/namaste'
{"sandeshah":"नमस्ते विश्व"}
$ curl 'http://127.0.0.1:8080/gananaa/vargah?sankhyaa=12'
{"vargah":144}
```

### Two scripts, one name

Sassembly source is Devanagari, so route names, query names and JSON keys are written in Devanagari. Each name also has one fixed ASCII spelling, the Pravaha Latin form, produced by `src/lipi.t1`:

- A route is matched in both spellings for every request, so a Latin path can carry a Devanagari parameter value (`/janah/राम`) and the other way round. JSON keys follow the spelling of the route that matched.
- A route answers at both spellings: `उक्तम् गणना वर्गः इति` is `/गणना/वर्गः` and `/gananaa/vargah`. A space in the name separates path segments.
- A query parameter is matched in either spelling: `?सङ्ख्या=12` or `?sankhyaa=12`.
- JSON keys written with `कुञ्जी` follow the script of the request path. Text values are sent as written.

The Latin form is lossy by design (ट and त both give `t`, श and ष both give `sh`, long vowels double: आ is `aa`). Two different Devanagari names can share a Latin form; the first one registered wins. The Devanagari form is the exact one.

### The API (`प्रवाहसेवा`, `src/seva.t1`)

| Purpose | Call |
|---|---|
| Register a route | `पठनमार्गः` (GET), `लेखनमार्गः` (POST), `स्थापनमार्गः` (PUT), `लोपमार्गः` (DELETE), `परिवर्तनमार्गः` (PATCH), `विकल्पमार्गः` (OPTIONS, in place of the framework's own `204`): number, name. `मूलमार्गः`: number, for `GET /` |
| A path parameter | a digit `१`..`९` as a segment of the route name: `उक्तम् जनः १ इति` answers `/जनः/<anything>` and `/janah/<anything>`. Read it with `मार्गाङ्गाङ्कः` (number), `मार्गाङ्गमानम्` (JSON text), `मार्गाङ्गदैर्घ्यम्`, `मार्गाङ्गवर्णः` |
| The rest of the path | `०` as the last segment: `उक्तम् पत्राणि ० इति` answers `/पत्राणि/a/b/c`. It is parameter number `०` |
| Next request | `प्रतीक्षा` returns `१` when a request is ready, `०` when the connection has ended. For a route whose body is taken in pieces (below) it also returns `२` and `३`; with notices on, `४` and `५`; on a WebSocket, `६` |
| Which route | `प्राप्तमार्गः` (the number you registered, `०` if none), `विधिः`, `प्राप्तलिपिः` |
| A Latin name of your own | `लातिननाम` name, Latin form: `स्वास्थ्यम्` answers as `health` in place of its transliteration. Declare before the routes that use the name |
| Query | `प्रश्नाङ्कः` name, default → number. `प्रश्नपाठः` name, buffer → decoded text length |
| Form fields | `रूपाङ्कः` name, default → number. `रूपपाठः` name, buffer → text length. They read a body sent as `application/x-www-form-urlencoded` or as `multipart/form-data`; with any other Content-Type there are no fields |
| Uploaded files | `रूपपत्रम्` name → `१` when a multipart form carries a file under that field. The file's octets are then in the body from `रूपपत्रारम्भः`, `रूपपत्रदैर्घ्यम्` of them: read them with `देहवर्णः`. `रूपपत्रनाम` buffer and `रूपपत्रप्रकारः` buffer give the name and Content-Type the client sent; a name sent as `filename*=UTF-8''...` is preferred and decoded. The name is the client's word: check it before using it as a path |
| JSON request body | `देहवस्त्वन्वेषणम्` name → the kind of that member (`०` absent, `१` text, `२` number, `३` object, `४` list, `५` true, `६` false, `७` null). `देहवस्त्वङ्कः` name, default → whole number. `देहवस्तुदशमाङ्कः` name, digits, default → the number times ten to that power (`12.5` with `२` is `१२५०`). `देहवस्तुपाठः` name, buffer → decoded text length. A member is found under its Devanagari name or its Latin form |
| A body that is not JSON | With `वस्तुदेहपरीक्षा` `१` (the default), a request whose Content-Type is `application/json` or ends in `+json` and whose body is not exactly one JSON value is answered `400` before it reaches the application, and the next request on the connection is still read. Checked: the grammar of RFC 8259, text in well-formed UTF-8, nesting up to 64 levels. Set it to `०` to see such bodies yourself; `देहवस्तुपरीक्षा` → `१` when the body is JSON, and `देहवस्तुप्रकारः` → `१` when the Content-Type says JSON |
| Nested JSON | `देहवस्तुप्रवेशः` name steps into a member that is an object or a list; the readers then look there. `देहवस्तुनिर्गमः` steps back out, `देहवस्तुमूलम्` returns to the whole body. In a list: `देहसूचीदैर्घ्यम्`, `देहसूच्यङ्गम्` index → kind, `देहसूच्यङ्कः`, `देहसूचीदशमाङ्कः`, `देहसूचीपाठः`, and `देहसूचीप्रवेशः` index to step into an element. Up to 32 levels |
| Numbers below zero | a reader returns one as its two's complement, so adding it subtracts; `अङ्कऋणम्` is `१` after reading one. Comparisons in Sassembly are unsigned, so test `अङ्कऋणम्` rather than comparing with zero. `दशममानम्` / `दशमयुग्मम्` value, digits write such a number back with its sign and that many fraction digits |
| Cookies | read: `स्मृतिचिह्नाङ्कः` name, default → number; `स्मृतिचिह्नपाठः` name, buffer → length. Set: `स्मृतिचिह्नस्थापनम्` name, text, length, age, flags; `स्मृतिचिह्नाङ्कस्थापनम्` name, number, age, flags; `स्मृतिचिह्नलोपः` name. Age is `Max-Age` in seconds (`०`: until the browser closes). Flags add up: `१` HttpOnly, `२` Secure, `४` SameSite=Strict (otherwise Lax). The value is percent-encoded and the path is `/` |
| Signed cookies | `मुद्राकुञ्जीस्थापनम्` key, length once, then `स्मृतिचिह्नमुद्रितस्थापनम्` / `स्मृतिचिह्नमुद्रिताङ्कस्थापनम्` to set and `स्मृतिचिह्नमुद्रितपाठः` / `स्मृतिचिह्नमुद्रिताङ्कः` to read. The cookie is `<value>.<HMAC-SHA256 of "name=value" in hex>`. After a read, `मुद्राशुद्धा` is `१` only when the cookie was there and its signature is good; otherwise nothing is returned. A signed value is at most 512 octets |
| Request headers | `शीर्षान्वेषणम्`, `शीर्षाङ्कः` (the header name is ASCII, packed eight octets per word) |
| The raw request | `निवेदनवर्णः` position; the target is `लक्ष्यआरम्भः` to `लक्ष्यअन्तः` |
| Body | `देहदैर्घ्यम्`, `देहवर्णः` index, `देहाङ्कः` |
| A long body (an upload) | `स्रुतदेहमार्गः` route number: that route's body is taken in pieces and is not held to 65,536 octets. `प्रतीक्षा` returns `२` each time a piece has arrived (nothing to answer yet) and `१` with the last piece; the piece is the body for now (`देहदैर्घ्यम्`, `देहवर्णः`), `स्रुतप्राप्तम्` counts the octets so far and `देहपूर्णदैर्घ्यम्` is the declared Content-Length. `देहत्यागः` at a piece refuses the rest: write the answer, `प्रेषणम्`, and the connection closes. `प्रतीक्षा` returns `३` if the request ended before its last piece. `स्रुतदेहसीमा` is the longest such body (1 GiB unless you change it; `413` beyond) |
| A multipart form of any length | on a route named with `स्रुतदेहमार्गः`, call `रूपस्रुतघटना` at each piece until it returns `०`: `१` a part begins (`रूपस्रुतनामसमम्` name, `रूपस्रुतनाम` buffer, `रूपस्रुतपत्रम्`, `रूपस्रुतपत्रनाम` buffer, `रूपस्रुतप्रकारः` buffer), `२` some of its content (`रूपस्रुतदैर्घ्यम्` octets, read with `रूपस्रुतवर्णः` index), `३` the part ends, `४` the form ends, `५` it cannot be read. Nothing of the form is kept, so a file in it may be of any length |
| Connection notices | set `सम्पर्कसूचना` to `१`: `प्रतीक्षा` then also returns `४` when a connection opens (its first octets have arrived) and `५` when it has closed, with `सम्पर्कः` set and nothing to answer. The connection's words can still be read at `५` |
| WebSocket: accept | `वार्तास्वीकारः` → `१` when the request is an RFC 6455 opening handshake (`GET`, HTTP/1.1, `Upgrade: websocket`, `Connection: Upgrade`, `Sec-WebSocket-Version: 13`, a 16-octet `Sec-WebSocket-Key`): the framework answers `101` with `Sec-WebSocket-Accept` and the request needs no `प्रेषणम्`. `०` otherwise, with nothing sent. `वार्तानिषेधः` sets `426` with `Upgrade: websocket` and `Sec-WebSocket-Version: 13` |
| WebSocket: subprotocol | before `वार्तास्वीकारः`, `वार्ताउपविधिः` name (ASCII packed as for `शीर्षान्वेषणम्`, three words) for each name the route speaks, best first → `१` when the client listed it (exact match). The first one listed is named in the `101` |
| WebSocket: compression | `वार्तासंपीडनइष्टम्` `१` agrees to permessage-deflate (RFC 7692) when offered, answering `server_no_context_takeover; client_no_context_takeover`. Compressed messages are inflated before the application sees them; `वार्ताप्रेषणम्` compresses a message of at least `वार्तासंपीडनसीमा` octets (`१२८`) when that makes it shorter. Bad DEFLATE closes with `1007`, more than `देहसीमा` inflated with `1009` |
| WebSocket: messages | `प्रतीक्षा` returns `६` when a whole message has arrived (fragments joined, inflated if compressed). Read it with the body readers; `वार्ताप्रकारः` is `१` text, `२` binary. Write the answer, then `वार्ताप्रेषणम्` type (`१` text, `२` binary) sends it as one message; it returns `०` when the connection is not an open WebSocket, a message sent in fragments is unfinished, or the answer is longer than `उत्तरसीमा`. `वार्ताखण्डप्रेषणम्` type, last sends what was written as one fragment of a message (the call with last `१` ends it). `वार्तागणः` counts the messages handed over; `वार्तासक्रिया` is `१` while the connection is an open WebSocket |
| WebSocket: broadcast | `वार्ताप्रसारणम्` type, self sends what was written to every open WebSocket in the connection table (self `०` leaves out the one being served) → how many it went to. `वार्तासमूहप्रसारणम्` type, self, word, value sends only to those whose connection word holds the value. The table holds many connections offline (`बहुनिवेशः`); the socket device still serves one client per run |
| WebSocket: closing | `वार्तासमापनम्` code closes from the server's side (`१०००` normal). A client's close is echoed. `वार्तासमापनसङ्केतः` holds the client's code (`1005` if none), the code the server failed the connection with, or `1006` when it ended with no close frame; read it at `५`. Pings get pongs. A frame that breaks RFC 6455 closes with `1002`, text that is not UTF-8 with `1007`, a message over `देहसीमा` with `1009` |
| Words kept per connection | `सम्पर्कशब्दः` index → word, `सम्पर्कशब्दलेखः` index, value: 64 words for the connection the request came on, `०` when it opens. Only as many as the application has used are carried from place to place. An upload keeps its running state there, because another connection may be served between two pieces |
| Redirects | `पुनर्निर्देशनम्` route name, status (`०` gives `302`): `Location` is that route's path in the script the request came in, the Latin form or the Devanagari percent-encoded. For another target, `पुनर्निर्देशारम्भः` status opens the header and you write it with `उत्तरशीर्षमार्गः` route name, `उत्तरशीर्षशब्दः` packed ASCII, `उत्तरशीर्षवर्णः`, `उत्तरशीर्षखण्डः` or `उत्तरशीर्षाङ्कः` |
| Pages of other origins (CORS) | `परमूलविधा`: `०` say nothing (the default), `१` any origin, `२` only the listed ones. List an origin with `परमूलशब्दः` packed ASCII, a word at a time, then `परमूलान्तः`; or `परमूलपत्रम्` file name for a file with one origin to a line. `परमूलप्रमाणम्` `१` lets those pages send the visitor's cookies; `परमूलायुः` is how long a browser may keep a preflight's answer. `परमूलप्रकाशशब्दः` packed ASCII, then `परमूलप्रकाशान्तः`, names a response header those pages may read (`Access-Control-Expose-Headers`) |
| CORS for one route | In the route's answer: `परमूलवर्जनम्` sends no CORS headers, so no page of another origin may read it. A route registered with `विकल्पमार्गः` answers the preflight for its path itself; in it `परमूलविधयः` mask sets the methods named in `Allow` and `Access-Control-Allow-Methods` (`२` GET and HEAD, `४` POST, `८` PUT, `१६` DELETE, `६४` PATCH; OPTIONS always), `अनुमतशीर्षम्` writes `Allow`, and `परमूलशीर्षानुमतिशब्दः` / `परमूलशीर्षानुमत्यन्तः` name the request headers allowed in place of echoing those asked for. Without such a route the framework answers the preflight with every method of the path (600 s). The framework then adds `Access-Control-Allow-Origin` (and `Vary: Origin` when the answer depends on the origin) to every response, and answers a preflight for a path that exists with the path's methods and the headers that were asked for. `परमूलनिर्णयः` tells the application whether the request's origin is allowed (`०` none named, `१` yes, `२` no) |
| Sessions | `सत्रारम्भः` uses this visitor's session, starting one when they have none (`सत्रनवम्` is then `१`); `सत्रग्रहणम्` only looks. `सत्राङ्कः` name, default and `सत्राङ्कस्थापनम्` name, number; `सत्रपाठः` name, buffer and `सत्रपाठस्थापनम्` name, text, length; `सत्रलोपः` name; `सत्रसमाप्तिः` ends it; `सत्रगणना`. A writer starts the session when there is none. The data stays on the server; the visitor holds a signed cookie (`satrachihnam`) naming the session, so give a key first (`मुद्राकुञ्जीस्थापनम्`). `सत्रकोषःॱसीमा` sessions (64) of `सत्रकोषःॱक्षमता` octets (1,024) each; `सत्रयुगपत्रम्` file name takes the start number from a counter in that file, so each run has its own; without a writable file root, set `सत्रयुगम्` yourself (see the limits) |
| Sessions kept in a file | `सत्रसञ्चयपत्रम्` file name, once before the first request, in place of `सत्रयुगपत्रम्`. It reads back the sessions an earlier run wrote, with that run's start number, so the cookies it gave still open them. From then on the framework writes the file whenever a session was started, changed or ended, before it waits for the next request. The file has a header (`PRVSATR1`) and a CRC-32; a file that is altered or cut short is refused. It returns `०` when there is no whole file: call `सत्रयुगपत्रम्` then, to start afresh. `सत्रसञ्चयदोषाः` counts failed writes. Keep the file outside any directory you serve from, because it holds every session's data |
| Route groups | `मार्गसमूहः` number, path: routes registered until `मार्गसमूहान्तः` have the group's path in front of their own (Express: a `Router` mounted with `app.use("/admin", router)`). The number is `१`..`६३`; groups nest eight deep, and the group's path may hold path parameters. `मूलमार्गः` inside a group answers the group's own path. After a match, `प्राप्तसमूहः` is the route's innermost group (`०` none) and `समूहान्तर्गतम्` number → `१` when the route is inside that group at any depth. Checks for a whole group go in the application's loop, before the routes' own answers |
| Virtual hosts | `आतिथेयशब्दः` packed ASCII, a word at a time, then `आतिथेयान्तः` → the host's number: routes registered after it answer only requests whose `Host` names that host. `आतिथेयचयनम्` number goes back to a listed host, `०` to routes for any host. `*.example.com` stands for every name below `example.com`, not for `example.com` itself. Case, a port and a final dot are ignored, and so are the brackets of an IPv6 address. Routes are tried in the order they were registered, so register a host's routes before routes for any host with the same path. `प्राप्तआतिथेयः` is the first listed host the request names (`०` none). Up to 63 hosts |
| Bearer tokens (JWT) | `पत्रकुञ्जीस्थापनम्` key, length gives the HS256 key, at least 32 octets. `धारकपत्रम्` → `१` when `Authorization: Bearer` holds a good token. `पत्रस्थितिः` is then `०` no token was sent, `१` good, `२` refused; `प्रमाणपत्रम्ॱदोषः` says why: `१` not a token, `२` an algorithm other than HS256 (`none` included) or a `crit` member, `३` the signature does not match, `४` expired, `५` not valid yet, `६` it has `exp` or `nbf` and the time is not known, `७` the key is too short. Read the claims with `पत्रदावान्वेषणम्` name → kind (as `देहवस्त्वन्वेषणम्`), `पत्राङ्कः` name, default and `पत्रपाठः` name, buffer. The runtime gives a program no clock: set `प्रमाणपत्रम्ॱकालः` to the time in seconds since 1970 to check `exp` and `nbf`, or set `प्रमाणपत्रम्ॱकालहीनस्वीकृतिः` to `१` to accept tokens that carry them without checking. To issue a token, call `पत्रलेखारम्भः`, write the claims as a JSON object with the JSON writers, then `पत्रलेखान्तः` → its length: the token takes the object's place as a JSON string. Keys are written in Latin form |
| Basic auth | `मूलप्रमाणम्` → `१` when `Authorization: Basic` is there and well formed. The user name and password are then in `मूलउपयोक्ता` and `मूलकूटम्`. `मूलसमम्` user, password buffer, start, length → `१` when both match; the password is compared in a time that does not depend on where it differs |
| Asking for credentials | `प्रमाणप्रश्नः` kind answers `401` with `WWW-Authenticate`: `१` Bearer (RFC 6750, with `error="invalid_token"` when a token was sent and refused), `२` Basic (RFC 7617, `charset="UTF-8"`). The realm is `प्रमाणक्षेत्रम्१`..`३`, packed ASCII (`pravaha` unless changed). The body is `{"error":401}` unless the application writes one |
| Limits that need no clock | The runtime gives a program no clock, so these count instead of timing. `शीर्षखण्डसीमा` (`०`: off): a request whose headers are still not complete after that many reads from the connection is answered `408` and the connection closed (a slow client, as in a "slowloris" attack); `मन्दनिरस्तगणः` counts them. `सम्पर्कनिवेदनसीमा` (`०`: no limit): the last request a connection may make is answered with `Connection: close`. `शीर्षसीमा` lowers the header limit below 8,192 octets. The built-in server sets 16 pieces and 1,000 requests |
| HTTP/2 | Nothing to call: on a socket, a connection that starts with the HTTP/2 preface (h2c with prior knowledge) or asks for `Upgrade: h2c` (then gets `101`) speaks HTTP/2 (RFC 9113), and the application's routes answer it as they answer HTTP/1.1. Module `द्वयम्` reads the frames and HPACK (RFC 7541, Huffman codes and the dynamic table included). It gives each request to the framework as HTTP/1.1 text, with the body chunked, and turns the response into HEADERS and DATA frames. It serves one stream at a time and says so (`MAX_CONCURRENT_STREAMS` 1); it keeps to flow control both ways and answers PING. A request that breaks RFC 9113 8.2 or 8.3 (an uppercase field name, a connection header, a value with CR or LF, a missing pseudo-header, a length that does not match the body) is reset with `PROTOCOL_ERROR`, and the connection goes on. A header list too long for the application is answered `431`. `Connection: close` from the application becomes `GOAWAY`. `द्वितीयविधा` is `१` while the connection speaks HTTP/2; `द्वितीयगणः` counts such connections. There is no TLS, so browsers, which speak HTTP/2 only over TLS, use HTTP/1.1 unless a proxy in front speaks HTTP/2 to them. Not yet with many connections offline (`बहुनिवेशः`) |
| Behind a proxy | `अग्रेषणविश्वासः` (`०` unless set): how many proxies in front of the server are trusted. With *n*, each request's `ग्राहकपता`[0 .. `ग्राहकपतादै`) is the client's address, the *n*th element from the right of the last `X-Forwarded-For` line (the first when the list is shorter), without quotes, IPv6 brackets or a port; an address holding anything but letters, digits, `.`, `:`, `_` and `-`, or over 64 octets, is refused (left empty). `सुरक्षितम्` is `१` when the last `X-Forwarded-Proto` says `https`. `Forwarded` (RFC 7239, `for=` and `proto=`) is read for what those two do not say. `अग्रेषितम्` is `१` when one of the headers was there. With `०` nothing is read and all are empty (Express: `app.set("trust proxy", n)`, `req.ip`, `req.secure`). The server listens on the loopback only, so any program on the machine can send these headers. [Deploying](deploy.md) puts Caddy in front |
| JSON | `वस्तुआरम्भः` / `वस्तुअन्तः` `{}`, `सूचीआरम्भः` / `सूचीअन्तः` `[]`, `कुञ्जी`, `पाठमानम्`, `अङ्कमानम्`, `सत्यमानम्`, `पाठयुग्मम्`, `अङ्कयुग्मम्`; `नाममानम्` (a name as a value, in the script of the request) and `शब्दमानम्` (a short ASCII value). Commas and string escaping are handled for you |
| Raw output | `वर्णलेखः`, `पाठलेखः`, `अङ्कलेखः`, `शब्दलेखः` (packed ASCII); set `पाठप्रकारः` for the Content-Type: `०` JSON, `१` text, `२` HTML, `३` CSS, `४` JavaScript, `५` SVG, `६` PNG, `७` JPEG, `८` GIF, `९` icon, `१०` octet-stream, `११` WebAssembly |
| Text in an HTML page | `निरापदपाठलेखः` text, `निरापदखण्डलेखः` buffer, start, end: `&` `<` `>` `"` `'` are written as `&amp;` `&lt;` `&gt;` `&quot;` `&#39;`. Use them for request text in HTML; they do not make text safe inside `<script>`, `<style>` or a URL |
| Status | assign `स्थितिः` (default `200`) |
| Response headers | `उत्तरशीर्षारम्भः` name, then `उत्तरशीर्षवर्णः` / `उत्तरशीर्षाङ्कः` / `उत्तरशीर्षखण्डः` for the value, then `उत्तरशीर्षान्तः`. Octets outside 32..126 are dropped from a value |
| Streamed response | `स्रावणम्` sends what is written so far and keeps the response open: chunked for HTTP/1.1, plain and then closed for HTTP/1.0 |
| A file as the response | `पत्रोत्तरम्` parameter, directory: serves a file from the granted file root (`YANTRA_FILES`), with `index.html` for a directory, the Content-Type from the extension and an `ETag`. `पत्रसीमा` is the longest file served (16 MiB unless you change it) |
| Caching of files | `पत्रसञ्चयकालः` seconds (`०` unless changed): every file `पत्रोत्तरम्` serves, and its `304`, says `Cache-Control: public, max-age=<that>` |
| Downloads | `पत्रावतरणम्` serves a file as `पत्रोत्तरम्` does, with `Content-Disposition: attachment` and the file's own name. `अवतरणशीर्षम्` name, start, end writes that header for any name: `filename="..."` with `_` for what is not printable ASCII, and `filename*=UTF-8''...` with the exact name when anything was replaced |
| Validators | `उत्तरचिह्नम्` gives the body written so far an `ETag` (`W/"<CRC-32>-<length>"`) and answers `304` with no body when the request's `If-None-Match` names it. `पत्रोत्तरम्` calls it for you |
| Part of a body (`Range`) | `खण्डोत्तरम्`, called after `उत्तरचिह्नम्`: one range of octets (`bytes=0-99`, `bytes=100-`, `bytes=-100`) is answered `206` with `Content-Range`, one wholly past the end `416`; several ranges, another unit or an `If-Range` get the whole body. Only a `200` to a `GET` is cut, never compressed, and every `200` says `Accept-Ranges: bytes`. `पत्रोत्तरम्` calls it for you |
| Send | `प्रेषणम्` |
| Content negotiation | `प्रकारवरणम्` mask → of the `पाठप्रकारः` types whose bits are set (`१` JSON, `२` text, `४` HTML, ...), the one the client's `Accept` prefers; JSON-first on a tie; `१२` when it accepts none of them (answer `406`). `प्रकारस्वीकार्यता` type → its weight in thousandths. No `Accept` header accepts everything. Send `Vary: Accept` when the answer depends on it (Node.js: `req.accepts`) |
| Protective headers | `सुरक्षाशीर्षाणि` `१`: every response the framework sends for a route carries `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: no-referrer`, `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Resource-Policy: same-origin` (what `helmet` adds in Node.js, with no `Strict-Transport-Security`, as this server speaks plain HTTP). Off unless set. `सुरक्षानीतिशब्दः` packed ASCII, a word at a time, gives a `Content-Security-Policy`, sent whenever one is given |
| Access log | `प्रवेशपत्रकम्` `१`: one line on standard output per response when serving a socket: method, target as sent, status, octets sent with the headers (`GET /namaste 200 334`). Off unless set; offline, standard output is the wire and nothing is logged |
| Before every route | Sassembly has no function values yet, so there is no `use(fn)`: code that must run before every route goes at the top of the application's loop, after `प्रतीक्षा`. To answer there and skip the route, set `स्थितिः` and clear the route number your loop dispatches on, as the example does for its session routes when it has no start number |
| Compression | automatic: a text response of 256 octets or more is sent as gzip when the client accepts it and it is smaller. Set `सङ्कोचइष्टः` to `०` to turn it off; `सङ्कोचसीमा` is the longest body it is tried on (1 MiB); `सङ्कोचःॱशृङ्खलासीमा` (32) trades output size for instructions |
| Offline input | `निवेशः` buffer, length, echo: feed a connection's octets from memory, with no socket. For tests, fuzzing and command-line tools |
| Many connections | `प्रतीक्षा` yields each request as it becomes complete, on whichever connection, and `सम्पर्कः` is that connection's number; the application's loop does not change. The framework keeps each open connection's unread octets and reading progress in a table of `सम्पर्कसीमा` places (8 unless you set it first, at most 64, 73,728 octets each); a connection beyond that is answered `503` and counted in `अस्वीकृतगणः`. Today this is reached only offline, through `बहुनिवेशः` buffer, length, echo, whose buffer holds records of connection number, length and octets in arrival order: the socket device still serves one client |

What the framework does for you: keep-alive and pipelined requests, `HEAD`, `Connection: close` and HTTP/1.0, `404` for an unknown path, `405` for a known path with another method (with an `Allow` header), `204` with `Allow` for `OPTIONS` on a known path and for `OPTIONS *` (every method some route has), `403` for a path with `..`, a backslash or control octets, `431` for a header block over 8,192 octets, `413` for a body over `देहसीमा` octets (65,536 unless changed; unless its route takes the body in pieces), `501` for a transfer coding other than chunked. A chunked request body is decoded as it arrives and read like any other body. `Expect: 100-continue` is answered. Each received octet is examined once.

Limits to know: a request body is at most `देहसीमा` octets (65,536 unless changed; `413` beyond it). The request buffer starts at 73,728 octets and grows as a longer body arrives; with many connections each place in the connection table is `देहसीमा` + 8,192 octets, so set it before the first request. A response the application writes may be up to `उत्तरसीमा` octets (16 MiB unless changed; `500` beyond it): the buffer starts at 65,536 and grows as it is written, and keeps that size for later responses. A streamed response has no such limit. A route named with `स्रुतदेहमार्गः` takes a longer body, a piece at a time; the form and JSON readers read one piece, not the whole body, so a long multipart form is read with `रूपस्रुतघटना` instead. That reader wants CR LF before each boundary, as the standard says; a part's header lines may be 2,048 octets. A file can be longer: the response buffer grows to fit it, up to `पत्रसीमा`. The runtime still reads a file whole, with no offset, so a file costs its length in memory and there are no `Range` requests. gzip is DEFLATE with hash chains, lazy matching and a Huffman code built per block: the 27,092-octet test file becomes 1,186 octets, a 342,455-octet one 23,788 (`gzip -6`: 23,730), and 56,298 octets of this repository's Markdown and source 17,300 (`gzip -6`: 17,177). It costs instructions: about 51 million to compress that 56 KB under the emulator. A form, JSON body or cookie is read in place from the request, so each lookup scans it again; that is cheap at bodies of tens of kilobytes, and grows with the body. The JSON reader builds nothing in memory: it finds a member or a list element where it lies, so stepping through a list of n elements one by one costs n scans of that list. It reads text (all escapes, `\u` and surrogate pairs included) and numbers with a sign, a fraction and an exponent, up to 9,223,372,036,854,775,800 either way. Sassembly has no fractions, so a number is read as a whole number or scaled by a power of ten that you choose. The reader finds values; whether the whole body is JSON is the check described above, made once per request before the route sees it (a route whose body is taken in pieces is not checked). A multipart field or file is read between its boundaries as sent; a field name is matched between its quotes, and a `filename*=` is read in UTF-8 or ISO-8859-1 (the two RFC 8187 asks for; the second is turned into UTF-8), not in another character set. A signed cookie does not expire on the server: the runtime gives a program no clock, so an old cookie the client kept stays valid until you change the key. Sessions are in memory; they outlive the program only when `सत्रसञ्चयपत्रम्` keeps them in a file. A session does not expire by time either: when every place is taken, a new session takes the place of the one unused the longest. The runtime gives a program no random source, so a session cookie holds a start number, a serial number and a place, and is unguessable only because it is signed. Two runs of a program therefore make the same cookies: unless each run is given its own start number or its own key, a cookie kept from an earlier run can name another visitor's session in a later one. `सत्रयुगपत्रम्` gives each run its own number from a counter in a file; it needs a file root the program can write to, and a run replayed from a record reads the counter as it is at the replay. A request from an origin that is not allowed is still answered: CORS tells the browser to withhold the response from the page, it does not stop the request, so refuse with `परमूलनिर्णयः` what must not be done at all. Status lines carry the standard phrase for 36 codes; any other code is sent as `OK` or `Error`. Validators are `ETag` only. There is no `Last-Modified` or `If-Modified-Since`, because the runtime gives a program neither a file's time nor a clock.

---

## What is in the repository

The framework is ten modules (`src/lipi.t1`, `src/sankocha.t1`, `src/vistara.t1`, `src/vastupathana.t1`, `src/pramanapatra.t1`, `src/dvaya.t1`, `src/bahukhanda.t1`, `src/satrakosha.t1`, `src/svikriti.t1`, `src/seva.t1`, 17,008 lines), and it uses `src/sha256.t1` for signed cookies and tokens. Two applications are written on it: the example (`examples/namaste.t1`) and the built-in server (`src/sevaka.t1`, 899 lines), which uses the hashing, KoshaDB, resilience and counter modules as libraries. The earlier hand-written HTTP engine (`src/http11.t1`) and path checker (`src/sandbox.t1`) are gone; the framework does their work.

| Module (मण्डलम्) | File | What it does |
|---|---|---|
| `लिपिः` | `src/lipi.t1` | Devanagari to Latin transliteration |
| `सङ्कोचः` | `src/sankocha.t1` | gzip: DEFLATE with hash chains, lazy matching and per-block Huffman codes; CRC-32 |
| `विस्तारः` | `src/vistara.t1` | Inflate: DEFLATE back to its octets, for WebSocket messages compressed with permessage-deflate |
| `वस्तुपठनम्` | `src/vastupathana.t1` | Reads JSON text: finds a member or a list element, decodes a string, reads a number |
| `प्रमाणपत्रम्` | `src/pramanapatra.t1` | JSON Web Tokens signed with HMAC-SHA256 (HS256 only): checks a token strictly and issues one |
| `द्वयम्` | `src/dvaya.t1` | HTTP/2 (RFC 9113) and HPACK (RFC 7541) for one connection: frames in, requests out as HTTP/1.1 text; responses back in as HTTP/1.1, out as frames |
| `बहुखण्डः` | `src/bahukhanda.t1` | Reads a `multipart/form-data` body: finds a part by its field name, or reads the parts one after another as the body arrives in pieces |
| `सत्रकोषः` | `src/satrakosha.t1` | The session store: a fixed number of sessions, each holding named numbers and texts |
| `स्वीकृतिः` | `src/svikriti.t1` | Reads an `Accept` header (the weight it gives a media type) and a `Range` header (the octets it asks for), as RFC 9110 has them |
| `प्रवाहसेवा` | `src/seva.t1` | The application framework: routes, route groups, virtual hosts, request parsing, forms, uploads, cookies, sessions (kept in a file), Bearer and Basic auth, JSON, responses, static files, `ETag`, WebSockets, HTTP/2 |
| `गूढलेखः` | `src/sha256.t1` | SHA-256 (the FIPS 180-4 algorithm) and HMAC-SHA256 (RFC 2104) |
| `एकसारः` | `src/sha1.t1` | SHA-1 (FIPS 180-4) and base64 (RFC 4648), for the WebSocket handshake |
| `कोषसेतुः` | `src/kosha_bridge.t1` | Reads KoshaDB page files from a shared directory, checks CRC-32C and row visibility, takes a pending commit journal and replays the write-ahead log as KoshaDB's start does |
| `रक्षकः` | `src/resilience.t1` | Token bucket, circuit breaker, signed-request check |
| `निरीक्षणम्` | `src/otel.t1` | Counters for `/metrics` |
| `सेवकः` | `src/sevaka.t1` | The built-in server: an application on the framework that uses the four modules above |
| `प्रवाहः` | `src/pravaha.t1` | CLI and an event-loop demo (microtasks, timers, queued requests) |
| `प्रवाहजालम्` | `src/pravaha_tcp.t1` | Entry point of the built-in server: the request loop and one log line per request |

The built-in server's routes. Each is written once, in Devanagari, in `src/sevaka.t1`, with a declared Latin form:

| Route | Latin form | Behaviour |
|---|---|---|
| `GET /` | `/` | Name and version |
| `GET /स्वास्थ्यम्` | `/health` | Liveness |
| `GET /सेवा/फिबोनाची?सङ्ख्या=N` | `/api/fib?n=N` | Fibonacci, `N` capped at 90 |
| `GET /सेवा/रहस्यम्` | `/api/secret` | `200` only with header `X-Auth: 108`. It shows a header check; it is not authentication |
| `POST /सेवा/सारणम्` | `/api/hash` | SHA-256 of the request body |
| `POST /सेवा/प्रमाणम्` | `/api/hmac` | HMAC-SHA256 of the request body under the fixed key `key` |
| `POST /सेवा/आरोहणम्` | `/api/upload` | A body of any length, taken in pieces: its length, the number of pieces and its Adler-32 |
| `POST /सेवा/प्रपत्रम्` | `/api/form` | A multipart form of any length, read as it arrives: its parts and the octets in its files |
| `GET /सेवा/धारा` | `/api/stream` | A streamed response in two pieces |
| `GET /सेवा/वार्ता` | `/api/ws` | A WebSocket, with compression and the subprotocols `pravaha.v1` and `chat`: a JSON text `{"n":N}` is answered `{"n":N,"fib":F}`, `bye` closes with `1000`, `stream` is answered in three fragments, `all:T` sends `T` to every WebSocket, `join:D` and `room:T` make a room, anything else is sent back. A request that is not a handshake gets `426` |
| `GET /मापनानि` | `/metrics` | Counters in Prometheus text format (metric names are ASCII in both scripts) |
| `GET /सेवा/कोषः/स्थितिः` | `/api/db/status` | KoshaDB summary, behind the circuit breaker |
| `GET /सेवा/कोषः/पङ्क्तिः?क्रमाङ्कः=N` | `/api/db/row?id=N` | One KoshaDB row, behind the circuit breaker |
| `GET /सेवा/परिपथः/स्थितिः` | `/api/cb/status` | Circuit breaker state (read-only) |
| `GET /सेवा/सीमितम्` | `/api/limited` | Behind the token bucket |
| `GET`, `POST /सेवा/हस्ताक्षरितम्` | `/api/signed` | Signed-request check |
| `GET /पत्राणि/<पथः>` | `/files/<path>` | Static files from the directory `public/` of the file root |
| `POST /सेवा/चिह्नम्` | `/api/token` | Basic auth as user `प्रबन्धकः` with the password in the file `प्रवेशकूटम्` of the file root: a token (`{"token":"..."}`) with the claims `sub` and `role`. Its key is HMAC-SHA256 of the key file `प्रवाहकुञ्जी` and `pravaha-jwt`. `503` without the password file |
| `GET /सेवा/प्रबन्धः` | `/api/admin` | A route group behind a Bearer token: `401` with `WWW-Authenticate` without a good one |
| `GET /सेवा/प्रबन्धः/अहम्` | `/api/admin/me` | The token's `sub` and `role` |
| `GET /` with `Host: status.pravaha.test` | | A virtual host: `{"host":"status"}` |
| `GET /` with `Host: <name>.pravaha.test` | | A wildcard host: `{"host":"subdomain"}` |
| `GET /सेवा/ग्राहकः` | `/api/client` | The client as a trusted proxy names it: `{"ip":"203.0.113.7","secure":true,"proxied":true}`. The number of trusted proxies is the digit in the file `अग्रेषणविश्वासः` of the file root (none without it) |

```
$ curl 'http://127.0.0.1:8080/api/fib?n=10'
{"n":10,"fib":55}
$ curl 'http://127.0.0.1:8080/सेवा/फिबोनाची?सङ्ख्या=10'
{"सङ्ख्या":10,"फिबोनाची":55}
```

The Latin forms are the paths and JSON keys of earlier versions, so existing clients keep working. Three things changed for them: a route now answers only its own method (`GET /api/hash` is `405`), and the bodies of the framework's own refusals are `{"error":403}` (was `{"sandbox":403}`) and `{"error":404}` (was `{"error":"not_found"}`).

---

## How the three `रक्षकः` mechanisms work

**Token bucket (`वेगनियन्त्रकः`, `/api/limited`).** The bucket holds 4 tokens. Each request to `/api/limited` takes one; an empty bucket answers `429`. One token returns for every 8 requests the server handles on any route. The refill runs on a request counter because a program under `yantra-run --listen` has no wall clock: each wait delivers socket octets and nothing else. So this limits `/api/limited` to a share of traffic. It is not a requests-per-second limiter.

**Circuit breaker (`परिपथरक्षकः`, `/api/db/*`).** The breaker wraps the KoshaDB bridge. A fault is a KoshaDB manifest (`कोषसूची`), or a page it marks that the call reads, that is missing, too short or fails its CRC-32C, or a damaged write-ahead log record (see the [KoshaDB bridge guide](koshadb-bridge.md#recovery-files)); the route answers `502`. A row that does not exist is not a fault. After 2 consecutive faults the breaker opens and the next 3 calls answer `503` without touching the disk. The call after that is a trial: if the read succeeds the breaker closes, otherwise it opens again. The wait is counted in calls, for the same no-clock reason as above.

**Signed requests (`हस्ताक्षरपरीक्षा`, `/api/signed`).** The client sends two headers:

```
X-Seq: <decimal sequence number>
X-Sig: <64 lowercase hex> = HMAC-SHA256(key, "<METHOD> <request-target>" LF <X-Seq> LF <body>)
```

- The key is the content of the file `प्रवाहकुञ्जी` in the data directory, 16 to 128 octets, trailing newline ignored. There is no built-in key: without the file the route answers `503`.
- The signature covers the method, the full request target including the query, the sequence number and the body. Changing any of them gives `401`.
- `X-Seq` must be greater than the last accepted value, so a captured request cannot be replayed within a server run. The counter is in memory and starts at 0 on each run.
- The 64-octet comparison has no early exit.

Other headers are not signed, and there is one key for all clients.

---

## What Pravaha is not yet

- **Not yet a Node.js counterpart.** One TCP client per run, loopback only. `yantra-run --listen` accepts a single connection; the server handles that client's requests one after another and exits when the connection closes. There are no concurrent clients, no TLS and no HTTP/2.
- **Not natively compiled end to end.** `sassembly-build` produces an RV64 ELF. For the CLI, `sassembly-run` translates that ELF to host machine code, caches it and runs it. The TCP server runs natively by default, with no emulator, with the released `v1.2.2` package's `sassembly-run`; it also runs under the `yantra-run` emulator (`NATIVE=0`, see [Building and testing](#building-and-testing)). One native fault was seen and is not explained: after a response that ends the connection (`413`, `431`, `501`), the client sometimes never saw the close, though the response had arrived whole and the server process was gone. It appeared in about half the suite runs one afternoon and in none of 14 suite runs and 300 single runs afterwards, on the same host and binaries. The emulator has never shown it. The suite waits 10 s for such a close and, if it does not come, prints the processes and loopback sockets it finds.
- **Not FIPS validated.** `गूढलेखः` implements the FIPS 180-4 SHA-256 algorithm and passes its published test vectors. It has not been through FIPS 140 validation and has had no side-channel review.
- **Static files are confined to `public/` by the framework, and to the file root by the runtime.** The runtime refuses any name that leaves the granted root (`..`, an absolute path, a symlink out). Inside the root, `/files/...` reads only under `public/`: the framework refuses `..` and control octets before routing, never serves a name that starts with a dot, and checks the final file name again where it opens it (no control octet, backslash, empty segment or dot-segment). The tests send 27 traversal attempts and none returns the key. The key file `प्रवाहकुञ्जी` and the KoshaDB files still sit in the same root, beside `public/`, because the runtime grants one root and the built-in server needs all three. So what separates them is those two checks. An application that serves files and holds no secrets should grant a root that contains only what it serves.
- **Not a file-system sandbox.** The framework refuses request paths that contain `..` (also percent-encoded), a backslash or a control octet with `403`. It checks the path only, not headers or the query.
- **Not load tested.** See the measurements below.
- **Bounded by an instruction budget.** The server halts after `YANTRA_STEPS` instructions (`make serve` and `make app` set `STEPS=1000000000`).
- **No job manager.** Pravaha has none.

---

## Measurements

From `make bench` on one Apple M5 Max (Darwin arm64), run three times; a range is the lowest and highest of those runs, and both columns come from the same runs. Timings move with the load on the host (Node.js's own start-up has varied from about 90 ms to about 160 ms between sessions), so compare the two columns with each other, not with older numbers. This is not a benchmark study.

| What was measured | Pravaha v0.6 | Node.js `v26.9.0`, same host |
|---|---|---|
| Cold process start of a trivial program (event-loop demo + one 64-byte file write), 20 runs | `0.08 s` total in each run, about `4 ms` each | `1.67`–`2.24 s` total, about `85`–`110 ms` each |
| Peak resident memory of that process | `2.6 MB` | `44.5`–`44.6 MB` |
| Cold process start + 100-case fuzz of the framework, 20 runs | `0.10`–`0.12 s` total | not measured |
| 50 sequential `GET /health` from one `curl` on one keep-alive socket, under the emulator | `0.44`–`0.47 s` (`0.25`–`0.26 s` built with `v1.2.1`; see below) | not measured |
| Compile the 13 source files to an ELF | `3.35`–`3.39 s` | not applicable |
| Sizes | `276.6 KB` ELF, `260.1 KB` server ELF, `6.0 MB` translated host image | — |

How to read this:

- The Node.js column compares **process start-up of a trivial script**. A V8 start-up costs tens of milliseconds; a 6.0 MB static image does not. This says nothing about which is faster at serving HTTP. No Node.js server was measured.
- The 50-request figure is one sequential client talking to an emulated server. It is a smoke test that keep-alive works, not a throughput number. Most of its rise with Sassembly `v1.2.2` is the emulator starting up, not serving: the `v1.2.2` compiler reserves a 1 GiB record region in every ELF (`v1.2.1`: 512 MiB), and `yantra-run` maps all of it, so a run starts about 0.4 s later and peaks at about 1.09 GB instead of 557 MB. The same 50-request session replays in the same 11,462,768 instructions either way. A native run is not affected.
- The Pravaha start-up figure runs the cached translated image directly. Going through the `sassembly-run` wrapper is slower, because the wrapper hashes the ELF to find the cached image on every run.

---

## Building and testing

Nothing under `build/` is committed. Every ELF is built from `src/`.

You need:

- **Sassembly `v1.2.2`** native package (`sassembly-build`, `sassembly-run`) from the [Sassembly releases](https://github.com/paramtatv/sassembly/releases).
- **`yantra-run`** with the `--listen` socket device, for the TCP server under the emulator, which is what `make serve` and `make test` use unless told otherwise. The native package does not include it; build it from the Sassembly `v1.1.0` source (`crates/yantra`). It is not needed for the native route below.
- **`bash`, `curl`, `xxd`, `gunzip` and `python3`** for the tests (`python3` runs the WebSocket client `tests/ws_client.py` and writes KoshaDB recovery files with `tests/kosha_files.py`). The tests do not use `openssl`: signatures are computed by Pravaha's own `hmac` command, which the suite first checks against the RFC 4231 test vector.
- Optional: a built **KoshaDB** at `../kosha_db` (or `KOSHA_ELF=path`) for the integration test. Without it that test prints `SKIPPED` and the summary line says so. `PRAVAHA_REQUIRE_KOSHA=1` turns the skip into a failure.

```bash
make build                         # CLI, built-in demo server and the example application
make app APP=examples/namaste.t1   # build and serve an application of your own
make test                          # full suite (native; NATIVE=0 for the emulator)
make gen-check                     # the generated modules match tools/gen, and the Python models pass (needs python3)
make bench                         # the measurements above

make cli ARGS="hash abc"           # SHA-256
make cli ARGS="hmac mykey hello"   # HMAC-SHA256
make cli ARGS="sha1 abc"           # SHA-1, in hex and base64
make cli ARGS="fib 20"             # {"n":20,"fib":6765}
make cli ARGS="fuzz"               # 100 generated connections through the framework, offline
# many connections, offline: each argument is one arrival, "<connection>:<octets>"
YANTRA_STEPS=200000000 sassembly-run build/pravaha_t1.elf bahu '1:GET /hea' $'2:GET /health HTTP/1.1\r\n\r\n' $'1:lth HTTP/1.1\r\n\r\n'

mkdir -p data && printf 'a-secret-of-16+-octets' > data/प्रवाहकुञ्जी
make serve PORT=8080               # one client, then the server exits (native)
make serve PORT=8080 NATIVE=0      # the same, under the yantra-run emulator
curl -si -H "traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01" http://127.0.0.1:8080/health
make replay                        # re-run the recorded session offline
```

**The native route (the default).** `make serve`, `make replay`, `make app` and `make test` run natively, with no emulator, through `sassembly-run --record-events LOG --listen 127.0.0.1:PORT` and `sassembly-run --events LOG`. The `sassembly-run` of the `v1.2.2` package takes these flags; the `v1.2.1` one refuses them, and `make test` then stops with a message saying so. Point `SASSEMBLY_RUN=<path>` (or, for `tests/run_tests.sh` alone, `PRAVAHA_NATIVE_RUN=<path>`) at a `v1.2.2` `sassembly-run` if the one on `PATH` is older. `NATIVE=0` (for `tests/run_tests.sh`, `PRAVAHA_ENGINE=emu`) uses the `yantra-run` emulator instead. The full suite passes on both engines. Natively the replay check compares the SHA-256 of the octets sent; the step-count check applies to the emulator only, so the emulator remains the tool for counting instructions. The native route is not faster yet: after the per-request work was cut in half, 5,000 sequential keep-alive requests took 3.68–3.94 s natively and 2.44–2.46 s emulated; the time goes to the runtime's socket output and native code, not to Pravaha's own instructions.

What `make test` checks:

1. SHA-256 and HMAC-SHA256 against published vectors; the fuzzer run (100 generated requests, of which the 25 traversal paths must get `403` and none may crash the parser).
2. One 22-request keep-alive session: the bucket drains and refills, the breaker opens and half-opens on real bridge faults, signed requests are accepted, and replayed or altered ones are refused.
3. The signed route without a key file answers `503`.
4. Replaying the recorded session gives the same instruction count and the same SHA-256 of the octets sent.
5. With KoshaDB present: rows are read through the bridge, and the breaker closes again once the database files appear. Its recovery files are checked against KoshaDB's own `recover`: a write-ahead log left by `crash-sim` or written by `tests/kosha_files.py`, and a pending commit journal.
6. Path validation (`403`), `X-Trace-Id` echo, `/metrics` counters. Then the built-in server in both scripts: hashing routes, the streamed response (chunked, HTTP/1.0, `HEAD`), `405`, exact replay.
7. The framework: the example application over 13 requests in both scripts, exact replay, content negotiation by `Accept` (JSON, text, HTML, `406`), pipelining (also after a body refused as not JSON), HTTP/1.0 close, and the `413`, `501` and `431` refusals. Then path parameters, chunked request bodies (extension, trailer, pipelining, `400` and `413` refusals) and `Expect: 100-continue`.
8. Static files over 26 requests: index files, content types, the `404`, `403` and dotfile refusals, files of 342 KB and 150 KB, an empty file, gzip responses checked with `gunzip`, and `ETag` / `If-None-Match` (`304`, a list, `*`, `HEAD`). `Range` over 8 more requests: a first range, a suffix, an open end, `416` past the end, several ranges, `If-Range` and `HEAD` (the whole file), and a `206` that is never compressed. Every file says `Cache-Control: public, max-age=0`. Then 27 traversal and dotfile attempts, none of which may return the signing key. Then the example application's own limits: a file of exactly `पत्रसीमा` octets is served and longer ones are `500`, also after a long written response has grown the buffer past `पत्रसीमा`; a written response of 168,923 octets is sent whole and one over `उत्तरसीमा` is `500`; a 300,041-octet JSON body is read whole under the example's `देहसीमा` of 1 MiB; downloads of an ASCII, a Devanagari and a quoted file name, with `filename*=` decoded as strict UTF-8 and checked against the name on disk; `Cache-Control: public, max-age=3600` from the example's `पत्रसञ्चयकालः`.
9. Request bodies and cookies over 18 requests: form fields in both scripts, a repeated field, a body that is not a form; JSON members with escapes, `\u` keys, nesting, and mistyped bodies; a body that is not JSON refused `400`, also under `application/problem+json`, and not checked under another type; cookies read, set with attributes and removed; exact replay.
10. Nested JSON, multipart forms and signed cookies over 20 requests: members inside objects and lists, fractions, exponents and numbers below zero; an upload in both scripts, a quoted boundary, a file with no name, a body cut short; a JSON body cut short refused `400`; signed cookies checked against Pravaha's own HMAC-SHA256, and six forgeries refused (altered value, another cookie's signature, upper-case digits, a short signature, no signature, no cookie); exact replay.
11. Many connections, offline: `bahu` feeds the built-in server octets in pieces on five connections at once (a split request line, a split body, a split chunked body, pipelined requests), and each request is answered on its own connection. With eight places open a ninth connection gets `503`, and is admitted once one closes; a `501` and an HTTP/1.0 request end only their own connection. This tests the framework's bookkeeping, not concurrency over sockets.
12. Sessions and uploads over 18 requests, with a file root for the session start number: a session found by its signed cookie alone; four cookies that must not open one (a signature moved to another session's number, a well-signed number for a session that is not kept, another start number, an ended session); uploads of 200,000 octets taken in pieces, by Content-Length and chunked; an upload the application refuses part-way (`413`, connection closed); a file name sent as `filename*=`, one in ISO-8859-1, and one with a broken encoding; exact replay.
13. Uploads on many connections, offline: two uploads interleaved piece by piece on two connections while a third is served, a pipelined request after each, and two uploads that end early, each reported to the application once. Then 480,000 octets over the socket to the built-in server, by Content-Length and chunked, with the Adler-32 checked against the value zlib gives; exact replay.
14. A multipart form read as it arrives, over 10 requests: four parts with a 480,000-octet file, by Content-Length and chunked, with the counts and the sum of the file's octets exact; `PATCH`; `OPTIONS` answered `204` with `Allow`; `405` with `Allow`; no `Allow` on a `404`; exact replay. Then two runs of the example with a file root: the session start number rises, and the first run's cookie opens nothing in the second.
15. Offline: four connections announced as they open and as they close (by the client, by HTTP/1.0, at the end of input), with each connection's own request count adding up to the total; a body that is not JSON refused on one connection, with the request pipelined after it still answered; two multipart forms read piece by piece on two connections at once, cut inside a header line, inside a boundary, and inside content that begins like the boundary.
16. Redirects, other origins and `OPTIONS *` over 14 requests: `301` to a route in the script that was asked; origins listed in a file named back in `Access-Control-Allow-Origin` whatever their letter case, an unlisted one never; a preflight answered by the route's own `OPTIONS` answer with its methods and only the request headers it names, and none of that for a path that does not exist; `Access-Control-Expose-Headers` and the header it names on a `POST`; no CORS headers at all from a route closed to other origins; the protective headers and a `Content-Security-Policy` on every response a route or the routing answers, and one access-log line per response; `OPTIONS *` with every method; `GET *` refused; exact replay. Then the example with no file root: its session routes answer `503` and it says nothing about origins.
17. WebSockets: SHA-1 against four FIPS 180-4 vectors and the RFC 6455 sample key. Over the socket, with a Python client: the handshake and its `Sec-WebSocket-Accept`; text, binary and JSON messages; a fragmented message with a ping between its fragments; ping and pong; a 65,536-octet message each way; the close handshake; a `GET` without a handshake refused `426`; a close from the server; each protocol error (eight that close with `1002`, then `1007` and `1009`); one access-log line with `101`; exact replay. Then the extensions to the protocol:
    - A subprotocol chosen from the client's list by the server's order.
    - permessage-deflate agreed, and compressed messages inflated, whole and cut in three fragments.
    - A 3,000-octet answer sent compressed and a message sent in three fragments, with exact replay.
    - An offer the server cannot keep declined, so a compressed frame is then a `1002`.
    - RSV1 on a continuation or a ping closing with `1002`, data that is not DEFLATE with `1007`, and a message that inflates past `देहसीमा` with `1009`.

    Offline, three connections through `bahu`: a WebSocket in each script beside an ordinary request, with the handshake and frames split across records. Then three WebSockets with notices on: each gets its own subprotocol, a message goes to all three and one to the others in a room, a message goes out in fragments, and the close codes are `1000`, `1006` and `1006`.

The fuzzer is a fixed-seed generator of 100 inputs. It is a regression check, not coverage-guided fuzzing.

There is no CI yet. Run `PRAVAHA_REQUIRE_KOSHA=1 make test` before a release so the KoshaDB test cannot be skipped.

### Legacy T0 interpreter

`src/*.sas` is the original v0.1 assembly-level prototype, kept for reference. `make build-t0` assembles it with `sadhana`; `make app-t0 FILE=examples/api_server.prv` runs a `.prv` script through it. It shares no code with the `.t1` server.

---

## Roadmap

Done:

- **v0.2** — `.t1` compilation, persistent telemetry file
- **v0.3** — loopback TCP server, shared parser, recorded replay
- **v0.4** — keep-alive, `POST` + `Content-Length`, chunked responses, `/metrics`, SHA-256 / HMAC-SHA256
- **v0.5** — KoshaDB bridge, first versions of the limiter, breaker and auth check
- **v0.6** — path validation, trace-id echo, parser fuzzer; limiter, breaker and signed requests reworked as described above
- **Unreleased** — the application framework (`प्रवाहसेवा`) with Devanagari and Latin names; the built-in server rewritten as an application on it; native serving

Next in this repository:

- Connect the connection table to a socket device that serves many clients, once the runtime has one. The framework side is written and tested offline; what is missing is where the octets come from and where a response is written
- A file longer than `पत्रसीमा` sent in parts, and `Range` on it, once the runtime can read a file from an offset. (`Range` on a file up to `पत्रसीमा` works now: the file is read whole and the part is cut from it.)

Needed from the Sassembly runtime before this is a server runtime (none of it can be done from this repository; [RUNTIME_NEEDS.md](RUNTIME_NEEDS.md) says what each is for and its smallest useful form):

- More than one client: a socket device with connection ids, natively (today it is one loopback client, emulator only, and threads cannot be combined with sockets)
- Listening on a non-loopback address, and outbound TCP
- A clock device for socket programs, so limits and breaker cool-downs can use real time
- TLS 1.3, HTTP/2
- File append, delete and list; environment variables
- Per-client keys and persistent sequence numbers for signed requests
- Throughput measured with a real load generator against other servers

These depend on OS networking support in Sassembly.

---

Pravaha is part of the Sanskrit systems stack with **[KoshaDB](https://github.com/paramtatv/kosha)** and **[Sassembly](https://github.com/paramtatv/sassembly)**. MIT licensed; see `LICENSE`.
