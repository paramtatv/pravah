# What Pravaha needs from the Sassembly runtime

This note lists the runtime features that Pravaha cannot provide itself. For each one it says what Pravaha would use it for, what the framework already has ready, and what the smallest useful form of the feature would be. The forms are proposals. The runtime's maintainers decide the actual interface; Pravaha will adapt to it.

All of these features must keep one property that Pravaha relies on: **a run can be recorded and replayed exactly.** Today `--record-events` writes every socket event to a log, and `--events` replays it with the same instruction count and the same octets sent. Any new source of input (a socket, the time, random octets, file contents) should go into that log in the same way, so that a replay stays exact.

## 1. A socket device that serves many clients

**Use.** Serve more than one client at a time. Today `--listen` accepts one loopback client, and the server exits when that client closes.

**Already in Pravaha.** The framework keeps a connection table (`सम्पर्कस्थितिः`, up to 64 places, `src/seva.t1`). Each place holds what has arrived on one connection and how far its request has been read. Requests may arrive in pieces on several connections at once. The CLI command `bahu` feeds this table offline, with each argument one arrival `<connection>:<octets>`. Tests 11, 13 and 15 check it: split requests, pipelining, uploads interleaved on two connections, a full table (`503`), and connections that close early.

**Smallest useful form.**

- Read the next event: a connection id and one of *opened*, *octets arrived* (with the octets) or *closed by the client*.
- Write octets to a connection id.
- Close a connection id.
- Wait without spinning when no event is ready.

The framework then needs only a new source for its arrival records. Its own bookkeeping is already written and tested.

## 2. Listening on a non-loopback address, and outbound TCP

**Use.** Listening on another address lets the server be reached from another machine. Outbound TCP lets an application call another service, such as a database over the network instead of the KoshaDB file bridge.

## 3. A clock

**Use.**

- The rate limiter and the circuit breaker count requests today, not seconds. With a clock, limits can be "N per second" and cool-downs can be "30 s".
- A `Date` response header, which HTTP servers are expected to send.
- Session lifetimes in seconds.
- `Last-Modified` and `If-Modified-Since`, if file times also become available.

**Smallest useful form.** Read the current time as seconds (or milliseconds) since 1970, recorded in the event log so that a replay sees the same times.

## 4. A random source

**Use.**

- Session numbers that cannot be guessed. Today `सत्रकोषः` takes a start number from the file root and counts up. The cookie that carries it is signed, so it cannot be forged, but it can be predicted.
- A nonce for `Content-Security-Policy` (`script-src 'nonce-…'`).
- Keys generated on first run.

**Smallest useful form.** Fill a buffer with octets from the operating system's secure random source, recorded in the event log.

## 5. Reading a file from an offset

**Use.** Serve a file larger than `पत्रसीमा` (16 MiB by default) in parts, without holding all of it in memory. Answer `Range` on such a file. Today a file is read whole. `Range` already works on any file up to `पत्रसीमा`, because the part is cut from the whole file.

**Smallest useful form.** Read up to N octets of a named file, starting at offset K, and return the number read and the file's total length.

## 6. File times, append, delete and list

**Use.**

- File times allow `Last-Modified`.
- Append allows an access log or an audit log kept in a file. Today the access log goes to standard output.
- Delete and list allow uploads to be managed and old sessions to be removed.

## 7. Function values

**Use.** Middleware that the application registers, like Node.js `app.use(fn)`: a list of functions the framework calls in order for each request. Today the framework has fixed steps (path check, CORS, signed requests, limits) turned on by switches, and an application writes its own steps inside its route handler.

**Smallest useful form.** Take the address of a function, store it in a variable or a table, and call it later with arguments. The Sassembly specification proposes `वृत्तिस्थानम्` for this.

## 8. Later

- TLS 1.3. HTTP/2 is done in Pravaha (`src/dvaya.t1`) and is spoken in the clear (h2c); browsers will use it only over TLS, and so through ALPN (`h2`) once there is TLS.
- Environment variables.
- A load generator run against the native socket device, to measure throughput against other servers.
