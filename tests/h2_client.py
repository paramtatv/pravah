#!/usr/bin/env python3
"""An HTTP/2 client for the test suite (RFC 9113), written plainly so each frame is visible.

    h2_client.py PORT SCENARIO

Scenarios (each is one connection; the server serves one connection per run):
    main      RFC 7541 C.4: three requests whose fields are Huffman-coded and taken from the
              dynamic table; a PING; a request with an uppercase field name (reset, the
              connection goes on); two requests sent together (answered one after the other);
              then a window of 1,000 octets for /files/huge.bin, opened as the body arrives;
              then GOAWAY from the client
    hpack     a header block that cannot be decoded: the server answers GOAWAY
              COMPRESSION_ERROR and closes
    preface   the preface, then a PING where SETTINGS must come: GOAWAY PROTOCOL_ERROR

It prints one line for each frame of note: "settings ack", "pong <data>", "rst <stream>
<code>", "goaway <code>", and for each stream once it ends: "<stream> <status> <length>
<sha256 of the body, 16 hex digits>".
"""
import hashlib
import socket
import struct
import sys

PREFACE = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"


def frame(ty, fl, sid, payload=b""):
    return struct.pack(">I", len(payload))[1:] + bytes([ty, fl]) + struct.pack(">I", sid) + payload


def lit(name, value):
    """A field without indexing, new name, no Huffman coding (RFC 7541 6.2.2)."""
    assert len(name) < 127 and len(value) < 127
    return bytes([0, len(name)]) + name + bytes([len(value)]) + value


def length(n):
    """A string length: an integer with a 7-bit prefix, Huffman bit clear (RFC 7541 5.1)."""
    if n < 127:
        return bytes([n])
    r, n = [127], n - 127
    while n >= 128:
        r.append(n % 128 + 128)
        n //= 128
    return bytes(r + [n])


def get(path, authority=b"127.0.0.1"):
    return bytes([0x82, 0x86, 0x04]) + length(len(path)) + path + bytes([0x01]) + length(len(authority)) + authority


class Conn:
    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=20)
        self.buf = b""
        self.streams = {}
        self.closed = False
        self.window = None     # when set, the window is opened by this much as DATA arrives

    def send(self, b):
        self.s.sendall(b)

    def frame(self):
        while len(self.buf) < 9 or len(self.buf) < 9 + int.from_bytes(self.buf[:3], "big"):
            d = self.s.recv(65536)
            if not d:
                self.closed = True
                return None
            self.buf += d
        n = int.from_bytes(self.buf[:3], "big")
        f = (self.buf[3], self.buf[4], int.from_bytes(self.buf[5:9], "big") & 0x7fffffff, self.buf[9:9 + n])
        self.buf = self.buf[9 + n:]
        return f

    def decode(self, block):
        """The server sends :status indexed or as a literal, and literal fields: enough here."""
        st, i = None, 0
        statuses = {8: "200", 9: "204", 10: "206", 11: "304", 12: "400", 13: "404", 14: "500"}
        while i < len(block):
            b = block[i]
            if b & 0x80:
                st = statuses[b & 0x7f]
                i += 1
            elif b == 0x08:
                st = block[i + 2:i + 5].decode()
                i += 5
            else:
                n = block[i + 1]
                i += 2 + n
                v = block[i]
                i += 1 + v
        return st

    def run(self, until):
        """Read frames until `until` streams have ended, or the connection closes."""
        while len([s for s in self.streams.values() if s.get("end")]) < until:
            f = self.frame()
            if f is None:
                print("closed")
                return
            ty, fl, sid, p = f
            if ty == 4 and not fl & 1:
                self.send(frame(4, 1, 0))
            elif ty == 4:
                print("settings ack")
            elif ty == 6 and fl & 1:
                print("pong", p.decode())
            elif ty == 3:
                print("rst", sid, int.from_bytes(p, "big"))
            elif ty == 7:
                print("goaway", int.from_bytes(p[4:8], "big"))
            elif ty == 1:
                s = self.streams.setdefault(sid, {"body": b""})
                s["status"] = self.decode(p)
                if fl & 1:
                    self.end(sid)
            elif ty == 0:
                s = self.streams.setdefault(sid, {"body": b""})
                s["body"] += p
                if self.window and p:
                    self.send(frame(8, 0, 0, struct.pack(">I", len(p))) + frame(8, 0, sid, struct.pack(">I", len(p))))
                if fl & 1:
                    self.end(sid)

    def end(self, sid):
        s = self.streams[sid]
        s["end"] = True
        print(sid, s["status"], len(s["body"]), hashlib.sha256(s["body"]).hexdigest()[:16])

    def drain(self):
        while not self.closed:
            f = self.frame()
            if f is None:
                break
            if f[0] == 7:
                print("goaway", int.from_bytes(f[3][4:8], "big"))
        print("closed")


def main():
    port, scenario = int(sys.argv[1]), sys.argv[2]
    c = Conn(port)
    if scenario == "main":
        c.send(PREFACE + frame(4, 0, 0))
        # RFC 7541 C.4.1 .. C.4.3
        c.send(frame(1, 5, 1, bytes.fromhex("828684418cf1e3c2e5f23a6ba0ab90f4ff")))
        c.run(1)
        c.send(frame(1, 5, 3, bytes.fromhex("828684be5886a8eb10649cbf")))
        c.run(2)
        c.send(frame(1, 5, 5, bytes.fromhex("828785bf408825a849e95ba97d7f8925a849e95bb8e8b4bf")))
        c.run(3)
        c.send(frame(6, 0, 0, b"pravaha!"))
        c.send(frame(1, 5, 7, get(b"/health") + lit(b"X-Upper", b"1")))
        c.send(frame(1, 5, 9, get(b"/api/fib?n=10")) + frame(1, 5, 11, get(b"/%E0%A4%B8%E0%A5%87%E0%A4%B5%E0%A4%BE/%E0%A4%AB%E0%A4%BF%E0%A4%AC%E0%A5%8B%E0%A4%A8%E0%A4%BE%E0%A4%9A%E0%A5%80?%E0%A4%B8%E0%A4%99%E0%A5%8D%E0%A4%96%E0%A5%8D%E0%A4%AF%E0%A4%BE=10")))
        c.run(5)
        # a window of 1,000 octets for the stream, opened again as each DATA frame arrives
        c.window = True
        c.send(frame(4, 0, 0, struct.pack(">HI", 4, 1000)))
        c.send(frame(1, 5, 13, get(b"/files/huge.bin")))
        c.run(6)
        c.send(frame(7, 0, 0, struct.pack(">II", 0, 0)))
        c.drain()
    elif scenario == "hpack":
        c.send(PREFACE + frame(4, 0, 0) + frame(1, 5, 1, bytes.fromhex("8286bf")))
        c.drain()
    elif scenario == "preface":
        c.send(PREFACE + frame(6, 0, 0, b"12345678"))
        c.drain()


if __name__ == "__main__":
    main()
