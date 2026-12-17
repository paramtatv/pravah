#!/usr/bin/env python3
"""A client for suite section 20: what a proxy in front of Pravaha would send.

  proxy_client.py headers PORT      one keep-alive connection; /api/client with each set of
                                    forwarded headers below; prints one answer per line
  proxy_client.py connections PORT N
                                    N connections one after another, each with one request and
                                    X-Forwarded-For 198.51.100.<i>; waits for the listener before
                                    each (the supervisor restarts the server between them)
"""
import socket
import sys
import time

CASES = [
    "",
    "X-Forwarded-For: 203.0.113.7\r\nX-Forwarded-Proto: https\r\n",
    "X-Forwarded-For: 10.0.0.1, 198.51.100.2 \r\nX-Forwarded-Proto: http\r\n",
    "X-Forwarded-For: 1.1.1.1\r\nX-Forwarded-For: 9.9.9.9:4711\r\n",
    "x-forwarded-for: 2001:db8::1\r\nx-forwarded-proto: HTTPS\r\n",
    "X-Forwarded-For: [2001:db8::2]:443\r\n",
    'Forwarded: for=192.0.2.60;proto=http;by=203.0.113.43, For="[2001:db8:cafe::17]:4711";Proto=https\r\n',
    'Forwarded: for=192.0.2.60, for=192.0.2.61;proto=https\r\nX-Forwarded-For: 5.5.5.5\r\n',
    'Forwarded: for="_hidden";proto="https"\r\n',
    'Forwarded: for="a,b";proto=https, for=7.7.7.7\r\n',
    "X-Forwarded-For: <script>\r\n",
    "X-Forwarded-For: " + "1" * 65 + "\r\n",
]


def connect(port):
    for _ in range(3000):
        try:
            return socket.create_connection(("127.0.0.1", port), timeout=30)
        except OSError:
            time.sleep(0.01)
    raise SystemExit("no listener on %d" % port)


def answer(f):
    status = f.readline().split(b" ")[1].decode()
    length = 0
    while True:
        line = f.readline()
        if line in (b"\r\n", b""):
            break
        if line.lower().startswith(b"content-length:"):
            length = int(line.split(b":")[1])
    return status, f.read(length).decode()


def headers(port):
    s = connect(port)
    f = s.makefile("rb")
    for h in CASES:
        s.sendall(("GET /api/client HTTP/1.1\r\nHost: x\r\n" + h + "\r\n").encode())
        status, body = answer(f)
        print(status, body)
    f.close()
    s.close()


def connections(port, n):
    for i in range(1, n + 1):
        s = connect(port)
        f = s.makefile("rb")
        s.sendall(("GET /api/client HTTP/1.1\r\nHost: x\r\nConnection: close\r\n"
                   "X-Forwarded-For: 198.51.100.%d\r\n\r\n" % i).encode())
        status, body = answer(f)
        print(status, body)
        f.close()
        s.close()


if __name__ == "__main__":
    if sys.argv[1] == "headers":
        headers(int(sys.argv[2]))
    else:
        connections(int(sys.argv[2]), int(sys.argv[3]))
