"""Model test for h2_src.py (HTTP/2 and HPACK).

Without extra packages: RFC 7541 Appendix C.4 (requests with Huffman coding, one block after
another so the dynamic table is used), and frames built by hand for the protocol's faults.
With the Python package h2 installed (pip install h2), also whole conversations against it as
the client: requests with bodies, many requests on one connection, responses far larger than
the window, the client's resets and pings.
"""
import os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
m = None

PREFACE = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"


def fresh(up=0):
    global m
    if m is None:
        m = importlib.import_module("h2_src")
    m.begin(up)
    return out()


def out():
    b = bytes(m.outb[:m.outlen])
    m.outclear()
    return b


def give(b):
    for v in b:
        assert m.push(v) == 0
    m.step()
    return out()


def take_all():
    r = bytearray()
    while True:
        v = m.take()
        if v == 256:
            break
        r.append(v)
    m.credits()
    return bytes(r)


def frame(ty, fl, sid, payload=b""):
    return struct.pack(">I", len(payload))[1:] + bytes([ty, fl]) + struct.pack(">I", sid) + payload


def frames(b):
    r = []
    while b:
        n = int.from_bytes(b[:3], "big")
        r.append((b[3], b[4], int.from_bytes(b[5:9], "big") & 0x7fffffff, b[9:9 + n]))
        b = b[9 + n:]
    return r


def goaway_code(b):
    for ty, fl, sid, p in frames(b):
        if ty == 7:
            return int.from_bytes(p[4:8], "big")
    return None


def feed(b):
    for v in b:
        assert m.feed(v) == 0, "window"


SETTINGS = frame(4, 0, 0)


def rfc7541_c4():
    # RFC 7541 C.4.1 - C.4.3: three requests, Huffman-coded, on one connection
    blocks = ["828684418cf1e3c2e5f23a6ba0ab90f4ff",
              "828684be5886a8eb10649cbf",
              "828785bf408825a849e95ba97d7f8925a849e95bb8e8b4bf"]
    want = [b"GET / HTTP/1.1\r\nhost: www.example.com\r\n\r\n",
            b"GET / HTTP/1.1\r\nhost: www.example.com\r\ncache-control: no-cache\r\n\r\n",
            b"GET /index.html HTTP/1.1\r\nhost: www.example.com\r\ncustom-key: custom-value\r\n\r\n"]
    fresh()
    give(PREFACE + SETTINGS)
    for i, (h, w) in enumerate(zip(blocks, want)):
        o = give(frame(1, 5, 2 * i + 1, bytes.fromhex(h)))
        assert o == b"", o
        got = take_all()
        assert got == w, (i, got)
        feed(b"HTTP/1.1 204 No Content\r\nConnection: keep-alive\r\n\r\n")
        f = frames(out())
        assert f == [(1, 5, 2 * i + 1, bytes([0x89]))], f
    # the scheme was https in the third, the authority came from the table (index 62..)
    assert m.dcount == 3, m.dcount
    print("RFC 7541 C.4 (Huffman, the dynamic table across three requests): ok")


def faults():
    def conn():
        fresh()
        return give(PREFACE + SETTINGS)
    # SETTINGS answered with an ACK
    o = conn()
    assert frames(o) == [(4, 1, 0, b"")], frames(o)
    # not the preface
    fresh(); assert goaway_code(give(b"GET / HTTP/1.1\r\n\r\n" + b"x" * 8)) == 1
    # the first frame is not SETTINGS
    fresh(); assert goaway_code(give(PREFACE + frame(6, 0, 0, b"12345678"))) == 1
    # PING answered with the same octets
    conn(); assert frames(give(frame(6, 0, 0, b"abcdefgh"))) == [(6, 1, 0, b"abcdefgh")]
    # a frame larger than 16,384 octets
    conn(); assert goaway_code(give(frame(0, 0, 1, b"x" * 16385))) == 6
    # HEADERS on stream ० or an even stream
    conn(); assert goaway_code(give(frame(1, 5, 0, bytes.fromhex("828684")))) == 1
    conn(); assert goaway_code(give(frame(1, 5, 2, bytes.fromhex("828684")))) == 1
    # a block that cannot be decoded: index ० / beyond the table / Huffman EOS / bad padding
    for blk in ["80", "8286bf", "828684418cf1e3c2e5f23a6ba0ab90ffffffff", "82868441" + "81fe"]:
        conn(); assert goaway_code(give(frame(1, 5, 1, bytes.fromhex(blk)))) == 9, blk
    # CONTINUATION of another stream, or another frame inside a block
    conn(); assert goaway_code(give(frame(1, 1, 1, bytes.fromhex("8286")) + frame(9, 4, 3, bytes.fromhex("84")))) == 1
    conn(); assert goaway_code(give(frame(1, 1, 1, bytes.fromhex("8286")) + frame(6, 0, 0, b"12345678"))) == 1
    # a block across CONTINUATION frames
    conn()
    give(frame(1, 1, 1, bytes.fromhex("8286")) + frame(9, 0, 1, bytes.fromhex("84")) + frame(9, 4, 1, bytes.fromhex("418cf1e3c2e5f23a6ba0ab90f4ff")))
    assert take_all() == b"GET / HTTP/1.1\r\nhost: www.example.com\r\n\r\n"
    # malformed requests: reset with PROTOCOL_ERROR, the connection goes on
    lit = lambda n, v: bytes([0, len(n)]) + n + bytes([len(v)]) + v
    for extra, why in [(lit(b"Upper", b"x"), "uppercase name"), (lit(b"connection", b"close"), "connection"),
                       (lit(b"te", b"gzip"), "te"), (lit(b"x", b"a\r\nb"), "CR LF"), (lit(b"x", b" a"), "space"),
                       (bytes.fromhex("82") + bytes.fromhex("82"), "two :method"),
                       (lit(b"content-length", b"5"), "length without a body")]:
        conn()
        o = give(frame(1, 5, 1, bytes.fromhex("828684") + extra))
        assert frames(o) == [(3, 0, 1, struct.pack(">I", 1))], (why, frames(o))
        assert take_all() == b"", why
    conn()
    o = give(frame(1, 5, 1, bytes.fromhex("8684") + lit(b"x", b"y")))   # no :method
    assert frames(o) == [(3, 0, 1, struct.pack(">I", 1))], frames(o)
    conn()
    o = give(frame(1, 5, 1, bytes.fromhex("8286") + lit(b"x", b"y") + bytes.fromhex("84")))   # pseudo after a field
    assert frames(o) == [(3, 0, 1, struct.pack(">I", 1))], frames(o)
    # a body with a length that does not match: reset, and the body ends in an invalid chunk
    conn()
    give(frame(1, 4, 1, bytes.fromhex("838684") + lit(b"content-length", b"3")) + frame(0, 1, 1, b"ab"))
    assert take_all() == b"POST / HTTP/1.1\r\ntransfer-encoding: chunked\r\n\r\n2\r\nab\r\nz\r\n\r\n"
    # cookies joined
    conn()
    give(frame(1, 5, 1, bytes.fromhex("828684") + lit(b"cookie", b"a=1") + lit(b"x", b"y") + lit(b"cookie", b"b=2")))
    assert take_all() == b"GET / HTTP/1.1\r\nx: y\r\ncookie: a=1; b=2\r\n\r\n"
    # WINDOW_UPDATE of ० on the connection; one that overflows it
    conn(); assert goaway_code(give(frame(8, 0, 0, struct.pack(">I", 0)))) == 1
    conn(); assert goaway_code(give(frame(8, 0, 0, struct.pack(">I", 0x7fffffff)))) == 3
    # PUSH_PROMISE from a client
    conn(); assert goaway_code(give(frame(5, 4, 1, b"\0\0\0\2"))) == 1
    # a header list too long for the application: 431 from here, the connection goes on
    conn()
    o = give(frame(1, 5, 1, bytes.fromhex("828684") + bytes([0, 1]) + b"x" + bytes([127, 0xa9, 0x45]) + b"v" * 9000))
    assert frames(o) == [(1, 5, 1, bytes.fromhex("0803343331"))], frames(o)[:2]
    print("Protocol faults (preface, frame sizes, streams, HPACK errors, malformed requests, windows): ok")


def with_h2():
    try:
        import h2.connection, h2.config, h2.events
    except ImportError:
        print("h2 not installed: the conversations with a client are skipped (pip install h2)")
        return
    rnd = random.Random(7)

    def client():
        c = h2.connection.H2Connection(h2.config.H2Configuration(client_side=True, header_encoding="utf-8"))
        c.initiate_connection()
        fresh()
        back = give(c.data_to_send())
        c.receive_data(back)
        give(c.data_to_send())
        return c

    def answer(c, resp, sid):
        """Feed the application's response, letting the client open the window when needed."""
        events = []
        i = 0
        while i < len(resp):
            if m.feed(resp[i]) == 0:
                i += 1
                continue
            m.pump()
            fresh_ev = c.receive_data(out())
            events += fresh_ev
            for e in fresh_ev:
                if isinstance(e, h2.events.DataReceived):
                    c.acknowledge_received_data(e.flow_controlled_length, e.stream_id)
            m.setdrain(1)
            give(c.data_to_send())
            m.setdrain(0)
        m.pump()
        events += c.receive_data(out())
        acked = set()
        while m.pending() > 0:
            for e in events:
                if isinstance(e, h2.events.DataReceived) and id(e) not in acked:
                    acked.add(id(e))
                    c.acknowledge_received_data(e.flow_controlled_length, e.stream_id)
            m.setdrain(1)
            give(c.data_to_send())
            m.setdrain(0)
            m.pump()
            new = c.receive_data(out())
            assert new or m.pending() == 0, "no progress"
            events += new
        return events

    def result(events, sid):
        hd, body, ended = None, b"", False
        for e in events:
            if isinstance(e, h2.events.ResponseReceived) and e.stream_id == sid:
                hd = e.headers
            if isinstance(e, h2.events.DataReceived) and e.stream_id == sid:
                body += e.data
            if isinstance(e, h2.events.StreamEnded) and e.stream_id == sid:
                ended = True
        return hd, body, ended

    c = client()
    sid = 1
    for n in range(60):
        # random fields: the client's encoder chooses indexing and Huffman coding
        fields = [(":method", "POST" if n % 3 == 0 else "GET"), (":scheme", "http"),
                  (":path", "/p/%d?q=%s" % (n, "x" * rnd.randrange(0, 40))), (":authority", "example.test:8080")]
        extra = [("x-k%d" % rnd.randrange(5), "".join(rnd.choice("abc,;= /\"xyz0123") for _ in range(rnd.randrange(1, 60))).strip() or "v") for _ in range(rnd.randrange(0, 6))]
        body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 70000))) if n % 3 == 0 else b""
        c.send_headers(sid, fields + extra, end_stream=not body)
        give(c.data_to_send())
        got = take_all()
        sent = 0
        while sent < len(body):
            k = min(len(body) - sent, c.local_flow_control_window(sid), c.max_outbound_frame_size)
            assert k > 0
            c.send_data(sid, body[sent:sent + k], end_stream=sent + k == len(body))
            sent += k
            give(c.data_to_send())
            got += take_all()
            c.receive_data(out())
        head, _, rest = got.partition(b"\r\n\r\n")
        lines = head.decode().split("\r\n")
        assert lines[0] == "%s %s HTTP/1.1" % (fields[0][1], fields[2][1]), lines[0]
        assert lines[1] == "host: example.test:8080", lines[1]
        assert lines[2:2 + len(extra)] == ["%s: %s" % kv for kv in extra], (lines, extra)
        if body:
            assert lines[-1] == "transfer-encoding: chunked"
            data = b""
            while True:
                size, _, rest = rest.partition(b"\r\n")
                size = int(size, 16)
                if size == 0:
                    assert rest == b"\r\n"
                    break
                data += rest[:size]
                assert rest[size:size + 2] == b"\r\n"
                rest = rest[size + 2:]
            assert data == body, n
        # the answer: by length, chunked, or nothing for a 304
        kind = n % 4
        payload = bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 200000)))
        if kind == 0:
            resp = b"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: %d\r\nConnection: keep-alive\r\n\r\n" % len(payload) + payload
        elif kind == 1:
            pieces = [payload[i:i + 7000] for i in range(0, len(payload), 7000)]
            resp = b"HTTP/1.1 201 Created\r\nTransfer-Encoding: chunked\r\nX-Note:  two words  \r\n\r\n" + b"".join(b"%x\r\n%s\r\n" % (len(p), p) for p in pieces) + b"0\r\n\r\n"
        elif kind == 2:
            payload = b""
            resp = b"HTTP/1.1 304 Not Modified\r\nETag: \"x\"\r\n\r\n"
        else:
            payload = payload[:100]
            resp = b"HTTP/1.1 404 Not Found\r\nContent-Length: %d\r\n\r\n" % len(payload) + payload
        events = answer(c, resp, sid)
        hd, got_body, ended = result(events, sid)
        assert hd is not None and ended, (n, events)
        hd = dict(hd)
        assert hd[":status"] == ["200", "201", "304", "404"][kind]
        assert "connection" not in hd and "transfer-encoding" not in hd
        if kind == 1:
            assert hd["x-note"] == "two words", hd
        assert got_body == payload, (n, len(got_body), len(payload))
        give(c.data_to_send())
        sid += 2
    print("Conversations with h2 as the client: 60 requests on one connection (bodies up to 70,000 octets, answers up to 200,000 by length and chunked, 304, 404), the window waited for: ok")

    # the client resets a stream whose response is long: the rest is not sent
    c = client()
    c.send_headers(1, [(":method", "GET"), (":scheme", "http"), (":path", "/big"), (":authority", "a")], end_stream=True)
    give(c.data_to_send()); take_all()
    for v in b"HTTP/1.1 200 OK\r\nContent-Length: 300000\r\n\r\n" + b"x" * 70000:
        if m.feed(v) == 1:
            break
    for e in c.receive_data(out()):
        if isinstance(e, h2.events.DataReceived):
            c.acknowledge_received_data(e.flow_controlled_length, e.stream_id)
    c.reset_stream(1)
    give(c.data_to_send())
    for v in b"x" * 230000:
        assert m.feed(v) == 0
    m.pump()
    assert all(f[0] != 0 for f in frames(out())), "DATA after a reset"
    assert m.busy() == 0
    # a HEAD request: the length is sent, no body
    c.send_headers(3, [(":method", "HEAD"), (":scheme", "http"), (":path", "/"), (":authority", "a")], end_stream=True)
    give(c.data_to_send())
    assert take_all().startswith(b"HEAD / HTTP/1.1\r\n")
    feed(b"HTTP/1.1 200 OK\r\nContent-Length: 12\r\n\r\n")
    hd, b, ended = result(c.receive_data(out()), 3)
    assert ended and dict(hd)["content-length"] == "12" and b == b""
    # Connection: close from the application ends the connection with GOAWAY (NO_ERROR)
    c.send_headers(5, [(":method", "GET"), (":scheme", "http"), (":path", "/"), (":authority", "a")], end_stream=True)
    give(c.data_to_send()); take_all()
    feed(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\nContent-Length: 2\r\n\r\nno")
    ev = c.receive_data(out())
    assert any(isinstance(e, h2.events.ConnectionTerminated) and e.error_code == 0 for e in ev), ev
    assert m.mode == 3
    # an upgrade: stream १ is answered after the client's preface and settings
    fresh(1)
    m.setdrain(0)
    c = h2.connection.H2Connection(h2.config.H2Configuration(client_side=True, header_encoding="utf-8"))
    up = c.initiate_upgrade_connection()
    for ch in up:
        m.upchar(ch)
    assert m.upapply() == 0
    feed(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello")
    srv = out()
    give(c.data_to_send())
    ev = c.receive_data(srv + out())
    hd, b, ended = result(ev, 1)
    assert ended and b == b"hello", ev
    print("Resets, HEAD, Connection: close (GOAWAY) and an upgrade from HTTP/1.1, with h2 as the client: ok")


if __name__ == "__main__":
    rfc7541_c4()
    faults()
    with_h2()
