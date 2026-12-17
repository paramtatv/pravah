<p align="center">
  <img src="assets/readme/hero.png" alt="प्रवाह (Pravaha): an HTTP/1.1 server and application framework written in Sanskrit Sassembly" width="100%">
</p>

<p align="center">
  <b>Pravaha v0.6</b> · MIT licence · written in <a href="https://github.com/paramtatv/sassembly">Sassembly v1.2.2</a> ·
  <a href="docs/README.md">Docs</a> · <a href="CHANGELOG.md">Changelog</a> ·
  <a href="https://github.com/paramtatv/sassembly">Sassembly</a> · <a href="https://github.com/paramtatv/kosha">KoshaDB</a> ·
  <a href="https://discord.gg/XvYvXR8HAh">Study group</a>
</p>

---

**प्रवाह (Pravaha)** is a small HTTP/1.1 keep-alive server and application framework written entirely in **[Sassembly](https://github.com/paramtatv/sassembly)** `.t1`, a programming language whose keywords and identifiers are Sanskrit. The goal is a real counterpart to Node.js: a runtime you write server applications against, in Sanskrit. Today one `.t1` module is a whole server, and every route answers both in Devanagari (`/नमस्ते`) and in its Latin form (`/namaste`). It serves one client at a time, because that is what the Sassembly runtime's socket device allows; [Operations](docs/operations.md#5-what-pravaha-is-not-yet) lists the limits plainly. To put an application on a public address with TLS today, [Deploying](docs/deploy.md) puts Caddy in front: Caddy takes every client and passes their requests to Pravaha one at a time, and a script starts Pravaha again after each connection.

<p align="center"><img src="assets/readme/features.png" alt="Why Pravaha: one module, one server; two scripts, one name; real HTTP; signed requests; the KoshaDB bridge; SHA-256 and HMAC-SHA256 written in .t1" width="100%"></p>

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

You need the Sassembly `v1.2.2` native package, which serves one loopback client natively (the default), or `yantra-run` with the `--listen` socket device to serve under the emulator (`NATIVE=0`); [Operations](docs/operations.md#1-building-and-testing) has the full list. The complete example, with forms, JSON bodies, cookies, sessions, uploads and static files, is [`examples/namaste.t1`](examples/namaste.t1).

## How a request flows

<p align="center"><img src="assets/readme/request-flow.png" alt="How a request flows: an HTTP/1.1 request on a keep-alive socket, the hand-written RFC 9112 parser, the route match in Devanagari or Latin, your handler, a JSON response with keys in the request's script" width="100%"></p>

A hand-written RFC 9112 parser reads the request octets in a single pass: each received octet is examined once, and a chunked body is decoded as it arrives. Before the application sees anything, the framework answers what it can on its own: `403` for a path with `..`, a backslash or control octets, `431` for a header block over 8,192 octets, `413` for a body over 65,536 octets, and `400` for a body labelled JSON that is not JSON. The router then matches the path against every route in both scripts, and `प्रतीक्षा` hands the application the route number; an unknown path gets `404`, a known path with another method gets `405` with an `Allow` header. The application writes its answer and calls `प्रेषणम्`; the framework adds keep-alive handling, gzip for text of 256 octets or more when the client accepts it, and the headers it has been asked to add.

## What is in the repository

The framework is ten modules, and it uses `src/sha256.t1` for signed cookies and tokens and `src/sha1.t1` for the WebSocket handshake. Two applications are written on it: the example (`examples/namaste.t1`) and the built-in server (`src/sevaka.t1`), which uses the hashing, KoshaDB, resilience and counter modules as libraries.

| Module (मण्डलम्) | File | What it does |
|---|---|---|
| `प्रवाहसेवा` | `src/seva.t1` | The application framework: routes, route groups, virtual hosts, request parsing, forms, uploads, cookies, sessions (kept in a file), Bearer and Basic auth, JSON, responses, static files, `ETag`, WebSockets, HTTP/2 |
| `लिपिः` | `src/lipi.t1` | Devanagari to Latin transliteration |
| `सङ्कोचः` | `src/sankocha.t1` | gzip: DEFLATE with hash chains, lazy matching and per-block Huffman codes; CRC-32 |
| `विस्तारः` | `src/vistara.t1` | Inflate: DEFLATE back to its octets, for compressed WebSocket messages |
| `वस्तुपठनम्` | `src/vastupathana.t1` | Reads JSON text: finds a member or a list element, decodes a string, reads a number |
| `प्रमाणपत्रम्` | `src/pramanapatra.t1` | JSON Web Tokens signed with HMAC-SHA256: checks a token strictly and issues one |
| `द्वयम्` | `src/dvaya.t1` | HTTP/2 and HPACK for one connection, below the framework |
| `बहुखण्डः` | `src/bahukhanda.t1` | Reads a `multipart/form-data` body |
| `सत्रकोषः` | `src/satrakosha.t1` | The session store, which can be written to a file and read back |
| `स्वीकृतिः` | `src/svikriti.t1` | Reads an `Accept` header (the weight it gives a media type) and a `Range` header (the octets it asks for) |
| `गूढलेखः` | `src/sha256.t1` | SHA-256 (the FIPS 180-4 algorithm) and HMAC-SHA256 (RFC 2104) |
| `एकसारः` | `src/sha1.t1` | SHA-1 and base64, for the WebSocket handshake |
| `कोषसेतुः` | `src/kosha_bridge.t1` | Reads KoshaDB page files from a shared directory, checks CRC-32C and row visibility |
| `रक्षकः` | `src/resilience.t1` | Token bucket, circuit breaker, signed-request check |
| `सेवकः` | `src/sevaka.t1` | The built-in server, written once in Devanagari with a declared Latin form for each route |

The built-in server answers its old Latin paths and its Devanagari ones alike:

```
$ curl 'http://127.0.0.1:8080/api/fib?n=10'
{"n":10,"fib":55}
$ curl 'http://127.0.0.1:8080/सेवा/फिबोनाची?सङ्ख्या=10'
{"सङ्ख्या":10,"फिबोनाची":55}
```

Every module and every route is listed in the [full reference](docs/reference.md#what-is-in-the-repository).

## Guides

| Guide | What it covers |
|---|---|
| [Build an API](docs/build-an-api.md) | The `प्रवाहसेवा` framework: routes by method, path and query; two scripts, one name; JSON bodies, forms, multipart, cookies, sessions, uploads, responses |
| [Coming from Node.js and Express](docs/coming-from-express.md) | How an Express application is laid out in Pravaha, and which Pravaha call does the work of each Express call and package |
| [Security](docs/security.md) | The three `रक्षकः` mechanisms (token bucket, circuit breaker, signed requests), path checks, protective headers, body limits, signed cookies, CORS |
| [Deploying behind Caddy](docs/deploy.md) | A public address with TLS: Caddy in front, the restart script, the client's address from `X-Forwarded-For`, logs and replay |
| [Operations](docs/operations.md) | Building and testing, measurements, the access log, the native route, the legacy T0 interpreter, what Pravaha is not yet, what it needs from the runtime |
| [KoshaDB bridge](docs/koshadb-bridge.md) | How Pravaha reads KoshaDB's page files directly, checks CRC-32C and row visibility, and guards the reads with a circuit breaker |
| [Full reference](docs/reference.md) | The complete technical reference: every API call, every module, every route of the built-in server, every test |
| [Changelog](CHANGELOG.md) | What changed in each version |

## The Sanskrit stack

Pravaha is part of an ecosystem written in Sassembly:

- **[Sassembly](https://github.com/paramtatv/sassembly)**: the language whose keywords and identifiers are Sanskrit, with its compiler (`sassembly-build`) and runtime (`sassembly-run`).
- **[KoshaDB](https://github.com/paramtatv/kosha)**: the database. Pravaha reads its page files directly through the [KoshaDB bridge](docs/koshadb-bridge.md).
- **Pravaha**: this repository.

Questions, ideas and builds are welcome in the [study group](https://discord.gg/XvYvXR8HAh).

## Licence

MIT License. See [LICENSE](LICENSE).
