# Deploying Pravaha behind Caddy

This guide puts a Pravaha application on a public address with TLS. [Caddy](https://caddyserver.com) faces the clients. Pravaha runs behind it on the loopback address, restarted after every connection by a small script.

The files are in [`deploy/`](../deploy):

| File | What it is |
|---|---|
| [`deploy/Caddyfile`](../deploy/Caddyfile) | Caddy's configuration: TLS, the public address, one connection to Pravaha |
| [`deploy/pravaha-supervise.sh`](../deploy/pravaha-supervise.sh) | Starts Pravaha again each time a run ends, keeps its logs |
| [`deploy/pravaha.service`](../deploy/pravaha.service) | A systemd unit that runs the script on Linux |

## 1. How the setup works

The Sassembly runtime gives a program one TCP connection per run, on `127.0.0.1` only. The program serves that connection's requests one after another and exits when the connection closes. The built-in server also closes a connection after 1,000 requests.

The setup works around this in three parts:

1. **Caddy** listens on ports 80 and 443. It gets and renews a certificate, and speaks HTTP/1.1, HTTP/2 and HTTP/3 to any number of clients.
2. Caddy keeps **one connection** to Pravaha and sends the clients' requests over it, one at a time. Other requests wait in Caddy until it is free. This is `max_conns_per_host 1` in the Caddyfile.
3. **`pravaha-supervise.sh`** starts Pravaha again as soon as a run ends. Caddy keeps trying to connect for up to 10 seconds, so a restart is not seen by clients.

Caddy tells Pravaha who the client is in the `X-Forwarded-For` and `X-Forwarded-Proto` headers. Pravaha reads them only when it is told to trust a proxy (section 5).

## 2. What to expect

- **Requests are served one at a time.** A slow request makes every other request wait. On an Apple M-series laptop, one kept-alive connection served about 400 small requests a second natively (the built-in server's `/api/client`, 999 requests). Large files, gzip and KoshaDB lookups take longer.
- **A new connection to Pravaha costs about 0.2 seconds.** The runtime takes about 95 ms to start listening and about 38 ms to exit; the script adds about 35 ms. Caddy reuses its one connection for up to 1,000 requests, so this happens rarely.
- **WebSockets are refused** with `501`. A WebSocket would hold the one connection for as long as it is open. The Caddyfile refuses them.
- **Idle connections end after 30 seconds.** The runtime ends a connection that carries nothing for 30 seconds. The Caddyfile closes its idle connection after 20.
- **Request bodies** are limited by the application (`देहसीमा`, 64 KiB unless changed). Larger bodies get `413`.
- **One machine.** This setup does not spread load across machines.

Serving many connections at once needs support in the Sassembly runtime. It is planned for a later Sassembly release; see [RUNTIME_NEEDS.md](RUNTIME_NEEDS.md).

## 3. Before you start

- A Linux (x86_64) or macOS (Apple silicon) machine. Ports 80 and 443 must be reachable from the internet.
- A domain name whose DNS `A` (and `AAAA`) records point at the machine.
- The Sassembly `v1.2.2` native package from the [Sassembly releases](https://github.com/paramtatv/sassembly/releases): `sassembly-native-v1.2.2-x86_64-linux.tar.gz` or `sassembly-native-v1.2.2-aarch64-macos.tar.gz`. Check it against `SHA256SUMS-v1.2.2`.
- Caddy 2.7 or later ([install instructions](https://caddyserver.com/docs/install)).

## 4. Build and start Pravaha

Build the built-in server, or your own application:

```bash
make build                              # build/pravaha_tcp.elf
make app-build APP=path/to/app.t1       # build/app.elf
```

Make a directory for the program's files (its file root) and one for logs:

```bash
mkdir -p data logs
printf '1\n' > data/अग्रेषणविश्वासः      # the built-in server: trust one proxy (section 5)
```

Start the supervisor:

```bash
PRAVAHA_RUN=/opt/sassembly/bin/sassembly-run PRAVAHA_FILES=data PRAVAHA_LOG_DIR=logs \
    deploy/pravaha-supervise.sh build/pravaha_tcp.elf 8080
```

It runs in the foreground until it receives `SIGTERM` or `SIGINT` (Ctrl-C). Check it from the same machine:

```bash
curl http://127.0.0.1:8080/health
```

The script's settings:

| Variable | Meaning | Default |
|---|---|---|
| `PRAVAHA_RUN` | The `sassembly-run` to use | `sassembly-run` on `PATH` |
| `PRAVAHA_FILES` | The program's file root | `./data` |
| `PRAVAHA_LOG_DIR` | Where logs go | `./logs` |
| `PRAVAHA_KEEP_LOGS` | How many event logs to keep (`0`: all) | `200` |
| `PRAVAHA_STEPS` | The instruction limit of one run | `100000000000` |
| `SASSEMBLY_NATIVE_CACHE` | Where `sassembly-run` keeps the translated program | `~/.cache/sassembly-native` |

If a run ends with an error, for example because the port is taken, the script waits before the next run: 0.2 s, then 0.5, 1, 2 and 5 s. A run that ends normally is followed at once by the next.

**On Linux with systemd**, edit the paths in [`deploy/pravaha.service`](../deploy/pravaha.service), then:

```bash
sudo cp deploy/pravaha.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now pravaha
```

The unit runs as the user `pravaha` and may write only to the data, log and cache directories.

## 5. The client's address and scheme

Behind Caddy, every connection Pravaha sees comes from `127.0.0.1`. Caddy names the real client in two headers:

```
X-Forwarded-For: 203.0.113.7
X-Forwarded-Proto: https
```

Pravaha reads them only when `अग्रेषणविश्वासः` says how many proxies stand in front of it. It is `०` unless set, and then the headers are ignored.

**In your application**, set it once, before the first request:

```
प्रवाहसेवाॱअग्रेषणविश्वासः भवति १ ।
```

**In the built-in server**, write the number into the file `अग्रेषणविश्वासः` of the file root, as in section 4.

For each request, Pravaha then sets:

| Name | Value | Express |
|---|---|---|
| `ग्राहकपता` [0 .. `ग्राहकपतादै`) | The client's address: IPv4, or IPv6 without brackets; no port. Empty when the header holds something else. | `req.ip` |
| `सुरक्षितम्` | `१` when the client used `https` | `req.secure` |
| `अग्रेषितम्` | `१` when one of the headers was there | |

The built-in server answers `GET /api/client` (`/सेवा/ग्राहकः`) with these values, and adds `| ग्राहकः <address>` to its log line.

**How the headers are read.** With `अग्रेषणविश्वासः` set to *n*:

- The address is the *n*th element from the right of the last `X-Forwarded-For` line. Each proxy adds the address it received the request from at the right end, so with *n* trusted proxies, the *n*th from the right was added by the outermost one. When the list is shorter, the first element is used.
- The scheme is read the same way from the last `X-Forwarded-Proto` line.
- `Forwarded` (RFC 7239: `for=` and `proto=`) is read only for what those two headers do not give.
- An address in quotes or brackets, or with a port, is taken out of them. An address that holds anything but letters, digits, `.`, `:`, `_` and `-`, or is longer than 64 octets, is refused.

**Set the number to the number of proxies you actually run.** If it is too high, a client can choose its own address by sending `X-Forwarded-For` itself. Caddy replaces any `X-Forwarded-For` a client sends, and the Caddyfile removes a client's `Forwarded` header.

**Every program on the machine is trusted.** Pravaha listens only on `127.0.0.1`, so only Caddy and other programs on the same machine can reach it. Any of them can send these headers. On a machine shared with people you do not trust, do not use the address to decide who may do what.

## 6. Start Caddy

Edit [`deploy/Caddyfile`](../deploy/Caddyfile): replace `example.com` with your domain, and `8080` with Pravaha's port if you changed it. Then:

```bash
caddy validate --config deploy/Caddyfile
sudo caddy run --config deploy/Caddyfile
```

On Linux with Caddy's package, copy the file to `/etc/caddy/Caddyfile` and run `sudo systemctl reload caddy` instead.

Check from another machine:

```bash
curl https://example.com/health
curl https://example.com/api/client     # your address, "secure":true, "proxied":true
```

To try the whole setup on one machine first, use `localhost` in place of the domain. Caddy then issues a certificate from its own local authority, which `caddy trust` adds to the system's trust store. Send requests to `localhost` itself, not `127.0.0.1`. A request whose host matches no site address gets an empty `200` from Caddy and never reaches Pravaha.

What each setting in the Caddyfile does:

| Setting | Why |
|---|---|
| `@websocket … respond … 501` | A WebSocket would hold the one connection to Pravaha |
| `header_up -Forwarded` | A client's own `Forwarded` header must not reach Pravaha |
| `lb_try_duration 10s`, `lb_try_interval 50ms` | Keep trying to connect while Pravaha restarts |
| `max_conns_per_host 1` | Pravaha takes one connection at a time; other requests wait for it |
| `keepalive 20s` | Close the idle connection before the runtime's 30-second limit |
| `compression off` | Do not ask Pravaha for gzip when the client did not |

## 7. Logs and replay

`PRAVAHA_LOG_DIR` holds:

- **`requests.log`**: one line per request, with the time it was written (when the request was answered), the request's number in its run, the route, the status and, with a trusted proxy, the client's address:
  ```
  2026-12-17T11:53:56Z प्रवाहजालम् 1 | मार्गः 35 | स्थितिः 200 | ग्राहकः 203.0.113.7
  ```
- **`runtime.log`**: the runtime's notes for each run, and a line from the script for each run that ended with an error.
- **`events/`**: one event log per run, the newest `PRAVAHA_KEEP_LOGS` of them. An event log records everything the run received. Replaying it runs the program again exactly, with no network:
  ```bash
  YANTRA_FILES=$PWD/data sassembly-run --events logs/events/<name>.log build/pravaha_tcp.elf
  ```
  Replay with the same file root contents, or file reads will differ.

**The event logs hold every octet clients sent**, including passwords, tokens and cookies. The script creates them readable by their owner only. Keep `PRAVAHA_KEEP_LOGS` as low as you need.

## 8. Updating the application

Build the new program over the old one (`make build`). The next run uses it. The run in progress finishes with the old program. `sassembly-run` translates a new program once, on its first run: about 3 seconds for the built-in server on an Apple M-series laptop. Caddy keeps trying for up to 10 seconds, so clients wait but are not refused.

To stop Pravaha, send `SIGTERM` to the script (`systemctl stop pravaha`). It stops the run in progress and exits.

## 9. When something goes wrong

| Symptom | Where to look |
|---|---|
| Caddy answers `502` | Pravaha is not listening. Read `runtime.log`: a taken port, a program that failed to build, or a step limit. |
| `runtime.log` says `STOPPED AT THE STEP LIMIT` | A run needed more instructions than `PRAVAHA_STEPS`. Raise it. |
| `"ip":""` with `"proxied":true` | The address in the header was refused (section 5), or `अग्रेषणविश्वासः` is higher than the number of addresses |
| `"proxied":false` behind Caddy | `अग्रेषणविश्वासः` is `०`: the file is missing, or your application does not set it |
| Requests are slow under load | They are served one at a time (section 2) |
