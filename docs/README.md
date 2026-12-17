# Pravaha guides

Start with the [README](../README.md) for the overview and a complete first application. These pages go deeper.

| Guide | What it covers |
|---|---|
| [Build an API](build-an-api.md) | The `प्रवाहसेवा` framework (`src/seva.t1`): routes by method, path and query; two scripts, one name; JSON bodies and nested JSON; forms and multipart; cookies, signed cookies and sessions; long bodies and uploads; responses |
| [Coming from Node.js and Express](coming-from-express.md) | The loop that takes the place of callbacks, an application written in both, a table from each Express call and package to its Pravaha call, middleware, and what Express has that Pravaha does not |
| [Security](security.md) | The three `रक्षकः` mechanisms (token bucket, circuit breaker, signed requests), path checks and static files, request limits, protective headers, CORS, signed cookies and sessions, hashing |
| [Deploying behind Caddy](deploy.md) | A public address with TLS today: Caddy in front, `deploy/pravaha-supervise.sh` to start Pravaha again after each connection, a systemd unit, the client's address and scheme from `X-Forwarded-For` and `Forwarded`, logs and replay, what to expect |
| [Operations](operations.md) | Building and testing, measurements, the access log, metrics and replay, the native route, the legacy T0 interpreter, what Pravaha is not yet, runtime needs and roadmap |
| [KoshaDB bridge](koshadb-bridge.md) | `src/kosha_bridge.t1`: reading KoshaDB page files directly, CRC-32C and row visibility checks, the circuit breaker, the routes and the integration test |
| [What Pravaha needs from the runtime](RUNTIME_NEEDS.md) | The runtime features Pravaha is waiting for (many clients, a clock, a random source, file reads from an offset, function values): what each is for, what the framework has ready, and its smallest useful form |
| [Full reference](reference.md) | The complete technical reference that used to be the README: every API call, every module, every route of the built-in server, every test |
| [Changelog](../CHANGELOG.md) | What changed in each version |

---

[README](../README.md) · [Full reference](reference.md)
