# Coming from Node.js and Express

This guide is for developers who know Express on Node.js. It shows how an Express application is laid out in Pravaha, and which Pravaha call does the work of each Express call. Every call named here is described in [Build an API](build-an-api.md) and listed in the [full reference](reference.md#the-api-प्रवाहसेवा-srcsevat1).

## Contents

1. [The main difference: a loop, not callbacks](#1-the-main-difference-a-loop-not-callbacks)
2. [The same application in both](#2-the-same-application-in-both)
3. [Express calls and their Pravaha calls](#3-express-calls-and-their-pravaha-calls)
4. [Middleware](#4-middleware)
5. [Things to watch for](#5-things-to-watch-for)
6. [What Express has and Pravaha does not](#6-what-express-has-and-pravaha-does-not)

## 1. The main difference: a loop, not callbacks

An Express application registers a callback for each route, and Node.js calls it when a request arrives. Sassembly has no function values, so a Pravaha application cannot pass a callback. It works the other way round:

- Each route is registered with a **number** that you choose.
- The application calls `प्रतीक्षा` in a loop. `प्रतीक्षा` returns `१` when a request is ready to answer and `०` when the connection has ended.
- `प्राप्तमार्गः` is the number of the route that matched (`०` for none). The application tests it and writes its answer.
- `प्रेषणम्` sends the answer, like the end of `res.json` or `res.send`.

The framework still does what Express does for you: it parses the request, matches the route, answers `404` and `405` itself, handles keep-alive and pipelining, and adds the headers.

## 2. The same application in both

Express:

```js
const express = require('express');
const app = express();

app.get('/namaste', (req, res) => {
  res.json({ sandeshah: 'नमस्ते विश्व' });
});

app.get('/gananaa/vargah', (req, res) => {
  const n = Number(req.query.sankhyaa ?? 0);
  res.json({ vargah: n * n });
});

app.listen(8080);
```

Pravaha:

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

Two differences show here:

- **Names are written in Devanagari.** The route `नमस्ते` answers both `/नमस्ते` and `/namaste`, and the JSON key `सन्देशः` is written as `sandeshah` when the request came in Latin script. `लातिननाम` gives a name a Latin form of your own in place of its transliteration. [Two scripts, one name](build-an-api.md#3-two-scripts-one-name) explains the rule.
- **The application is built, not interpreted.** `make app APP=<file> PORT=8080` compiles it with the framework and serves it.

## 3. Express calls and their Pravaha calls

### Routes

| Express | Pravaha |
|---|---|
| `app.get(path, fn)` | `पठनमार्गः` number, name |
| `app.post`, `app.put`, `app.delete`, `app.patch` | `लेखनमार्गः`, `स्थापनमार्गः`, `लोपमार्गः`, `परिवर्तनमार्गः` |
| `app.options(path, fn)` | `विकल्पमार्गः` (without it, the framework answers `OPTIONS` with `204` and `Allow`) |
| `app.get('/', fn)` | `मूलमार्गः` number |
| `/users/:id` | a digit segment: `उक्तम् जनः १ इति`; read it with `मार्गाङ्गाङ्कः`, `मार्गाङ्गमानम्` |
| `/files/*` | `०` as the last segment: `उक्तम् पत्राणि ० इति` |
| `res.redirect(301, url)` | `पुनर्निर्देशनम्` route name, `३०१` |
| `express.Router()` mounted with `app.use('/admin', router)` | `मार्गसमूहः` number, path, the group's routes, `मार्गसमूहान्तः`; `प्राप्तसमूहः` and `समूहान्तर्गतम्` tell the loop which group matched, for checks on the whole group |
| `vhost('api.example.com', app)` | `आतिथेयशब्दः` ..., `आतिथेयान्तः`, then the host's routes; `आतिथेयचयनम्` `०` goes back to routes for any host. `*.example.com` matches the names below it |
| `app.set('trust proxy', 1)` | `प्रवाहसेवाॱअग्रेषणविश्वासः भवति १ ।` once, before the first request |
| `req.ip` | `ग्राहकपता`[0 .. `ग्राहकपतादै`): the address the trusted proxy names (empty when none is trusted) |
| `req.secure`, `req.protocol` | `सुरक्षितम्`: `१` when the client used `https` |

### The request

| Express | Pravaha |
|---|---|
| `req.method` | `विधिः` (`१` GET, `२` POST, `३` PUT, `४` DELETE, `५` HEAD, `६` PATCH, `७` OPTIONS) |
| `req.query.x` | `प्रश्नाङ्कः` name, default (a number); `प्रश्नपाठः` name, buffer (text) |
| `req.get('X-Name')` | `शीर्षान्वेषणम्` with the name packed as ASCII words; `शीर्षाङ्कः` for a number |
| `req.body` (`express.json()`) | `देहवस्त्वङ्कः`, `देहवस्तुपाठः`, `देहवस्त्वन्वेषणम्`; `देहवस्तुप्रवेशः` to step into an object or a list. A body that is not JSON is refused `400` for you |
| `req.body` (`express.urlencoded()`) | `रूपाङ्कः`, `रूपपाठः` |
| `multer` | `रूपपत्रम्`, `रूपपत्रारम्भः`, `रूपपत्रदैर्घ्यम्`; for a form of any length, `रूपस्रुतघटना` on a route named with `स्रुतदेहमार्गः` |
| `req.cookies` (`cookie-parser`) | `स्मृतिचिह्नाङ्कः`, `स्मृतिचिह्नपाठः` |
| `req.signedCookies` | `स्मृतिचिह्नमुद्रिताङ्कः`, `स्मृतिचिह्नमुद्रितपाठः`, after `मुद्राकुञ्जीस्थापनम्` |
| `req.session` (`express-session`) | `सत्रारम्भः`, then `सत्राङ्कः`, `सत्रपाठः`, `सत्राङ्कस्थापनम्`, `सत्रपाठस्थापनम्`; `सत्रसमाप्तिः` ends it. A file store (`session-file-store`): `सत्रसञ्चयपत्रम्` file name at the start |
| `req.accepts([...])` | `प्रकारवरणम्` mask |
| a stream of the body (`req.on('data')`) | `स्रुतदेहमार्गः` route number: `प्रतीक्षा` returns `२` for each piece |

### The response

| Express | Pravaha |
|---|---|
| `res.status(n)` | assign `स्थितिः` |
| `res.json({...})` | `वस्तुआरम्भः`, `कुञ्जी`, `पाठमानम्` / `अङ्कमानम्` / `सत्यमानम्`, or `पाठयुग्मम्` / `अङ्कयुग्मम्`, then `वस्तुअन्तः` |
| `res.type('html')` | assign `पाठप्रकारः` (`२` HTML; `१` text; `०` JSON, the default) |
| `res.send(text)` | `पाठलेखः`, `वर्णलेखः`, `अङ्कलेखः` |
| HTML escaping by a template engine | `निरापदपाठलेखः`, `निरापदखण्डलेखः` |
| `res.set(name, value)` | `उत्तरशीर्षारम्भः` name, a value call, `उत्तरशीर्षान्तः` |
| `res.cookie(...)`, `res.clearCookie(...)` | `स्मृतिचिह्नस्थापनम्`, `स्मृतिचिह्नलोपः`; `स्मृतिचिह्नमुद्रितस्थापनम्` for a signed one |
| `res.sendFile`, `express.static` | `पत्रोत्तरम्` parameter, directory |
| `res.download` | `पत्रावतरणम्` |
| `res.write(...)` then `res.end()` | `स्रावणम्` sends what is written so far; `प्रेषणम्` ends the response |
| `res.end()` | `प्रेषणम्` |
| ETag and `304` | `उत्तरचिह्नम्` (`पत्रोत्तरम्` does it for files) |
| `Range` and `206` | `खण्डोत्तरम्` (`पत्रोत्तरम्` does it for files) |

### Packages that are built in

| Package | Pravaha |
|---|---|
| `compression` | automatic gzip of text of 256 octets or more; `सङ्कोचइष्टः` `०` turns it off |
| `cors` | `परमूलविधा`, `परमूलशब्दः`, `परमूलप्रमाणम्`; `परमूलवर्जनम्` for one route |
| `helmet` | `सुरक्षाशीर्षाणि` `१`; `सुरक्षानीतिशब्दः` for a `Content-Security-Policy` |
| `morgan` | `प्रवेशपत्रकम्` `१`: one access-log line per response |
| `express-rate-limit` | the token bucket of the built-in server ([Security](security.md#1-the-three-रक्षकः-mechanisms)) |
| `crypto.createHash('sha256')`, `createHmac` | `गूढलेखः` (`src/sha256.t1`) |
| `ws` (`new WebSocketServer`, `ws.send`, `ws.close`) | `वार्तास्वीकारः` in a `GET` route; `प्रतीक्षा` returns `६` for each message; `वार्ताप्रेषणम्`, `वार्ताखण्डप्रेषणम्`, `वार्तासमापनम्`. `वार्तासंपीडनइष्टम्` `१` for `perMessageDeflate`; `वार्ताउपविधिः` for `handleProtocols` |
| `jsonwebtoken` (`jwt.verify`, `jwt.sign`, HS256), `express-jwt` | `पत्रकुञ्जीस्थापनम्` key, then `धारकपत्रम्` checks `Authorization: Bearer` (`पत्रस्थितिः` says why one was refused); `पत्राङ्कः`, `पत्रपाठः` read the claims; `पत्रलेखारम्भः` / `पत्रलेखान्तः` issue a token. Only HS256: `alg: none` and every other algorithm are refused |
| `express-basic-auth` | `मूलप्रमाणम्`, then `मूलसमम्` (the password is compared in constant time); `प्रमाणप्रश्नः` `२` answers `401` with `WWW-Authenticate: Basic` |
| `http2.createServer` | nothing: a socket connection that starts with the HTTP/2 preface or asks for `Upgrade: h2c` speaks HTTP/2, with the same routes |
| broadcasting with `wss.clients.forEach` | `वार्ताप्रसारणम्`; `वार्तासमूहप्रसारणम्` for a room kept in a connection word. Offline it reaches many connections; the built-in server has one client per run until the runtime gives it more |

## 4. Middleware

There is no `app.use(fn)`, because there are no function values. Code that Express would put in middleware goes at the top of the application's loop, after `प्रतीक्षा` and before the route tests:

```
यावत् प्रवाहसेवाॱप्रतीक्षा समम् १ आदि
    चरः मार्गः ॱॱ न६४ भवति प्रवाहसेवाॱप्राप्तमार्गः ।
    ॰ "middleware": runs before every route. To answer here and skip the route,
    ॰ set the status and clear the route number.
    यदि <a check> आदि
        प्रवाहसेवाॱस्थितिः भवति ४०१ ।
        मार्गः भवति ० ।
    इति
    यदि मार्गः समम् १ आदि
        ...
    इति
    अ भवति प्रवाहसेवाॱप्रेषणम् ।
इति
```

Code after a route's answer and before `प्रेषणम्` works like middleware that runs after the route.

An Express error handler (`app.use((err, req, res, next) => ...)`) has no counterpart, because there are no exceptions. A call that can fail returns a value or sets a flag (for example `मुद्राशुद्धा` after a signed-cookie read), and the application tests it.

## 5. Things to watch for

- **Comparisons are unsigned.** A number below zero is stored as its two's complement, so `न्यूनम् ०` is never true. After a reader returns a number, test `अङ्कऋणम्` to see whether it was below zero.
- **There are no fractions.** `देहवस्तुदशमाङ्कः` name, digits, default reads `12.5` with `२` as `१२५०`. `दशममानम्` writes such a number back.
- **Header names are packed.** A header name is passed as ASCII packed eight octets per word, first octet lowest, because the framework compares names without regard to case and without building strings.
- **One request at a time.** The application's loop handles one request, then the next. Nothing runs between two `प्रतीक्षा` calls, so there is no `setTimeout` or `setInterval`, and no shared state to lock.
- **Set the connection limits before the first request.** `सम्पर्कसीमा` (places in the connection table) and `देहसीमा` (the longest body) size the connection table when the first request arrives.

## 6. What Express has and Pravaha does not

Most of these depend on the Sassembly runtime, not on the framework. [What Pravaha needs from the runtime](RUNTIME_NEEDS.md) says what each one needs.

- **Many clients at once.** The runtime's socket device serves one loopback client per run. The framework's connection table is written and tested offline; it is waiting for a socket device with connection ids.
- **Timers and dates.** There is no clock, so there is no `setTimeout`, no `Date` header, no `Last-Modified`, and sessions and signed cookies do not expire by time.
- **Random numbers.** There is no random source, so session cookies are unguessable only because they are signed.
- **Outbound connections.** There is no outbound TCP, so an application cannot call another service. KoshaDB is read from its files through the [KoshaDB bridge](koshadb-bridge.md).
- **TLS.** Pravaha has no TLS of its own, so HTTP/2 is spoken in the clear (h2c), which browsers do not use. [Deploying](deploy.md) puts Caddy in front for TLS, HTTP/2 and HTTP/3 to browsers.
- **Server timeouts** (`server.headersTimeout`, `keepAliveTimeout`). With no clock, the framework counts instead: `शीर्षखण्डसीमा` closes a connection whose headers arrive in too many pieces, and `सम्पर्कनिवेदनसीमा` limits the requests on one connection.
- **Templates.** There is no template engine. Write HTML with `शब्दलेखः` and `पाठलेखः`, and request text with `निरापदपाठलेखः`.
- **Packages.** There is no package manager. An application is one module that imports the framework.

---

[Guides](README.md) · [README](../README.md) · [Full reference](reference.md)
