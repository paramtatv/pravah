// Node.js yardstick: node:http, keep-alive, the same /health answer as rust/stdsrv.
const http = require('node:http');
const [host, port] = (process.argv[2] || '127.0.0.1:19200').split(':');
http.createServer((req, res) => {
    const ok = req.method === 'GET' && req.url === '/health';
    const body = ok ? '{"status":"ok"}' : '{"error":404}';
    res.writeHead(ok ? 200 : 404, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': Buffer.byteLength(body) });
    res.end(body);
}).listen(Number(port), host, () => console.error(`listening on ${host}:${port}`));
