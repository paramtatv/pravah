#!/usr/bin/env python3
"""A WebSocket client for the test suite (RFC 6455), written plainly so each step is visible.

    ws_client.py PORT STEP...      talk to 127.0.0.1:PORT
    ws_client.py --frames STEP...  print the octets of the client frames only (for `bahu`)

Steps:
    hs[=PATH]          the opening handshake for PATH (default /api/ws); prints the status
                       line, the Sec-WebSocket-Accept it got, and the subprotocol and
                       extensions the server agreed to, when it named any
    proto=A,B          offer these subprotocols in the next handshake
    ext=OFFER          offer these extensions (Sec-WebSocket-Extensions) in the next handshake
    get[=PATH]         a plain GET with Upgrade headers but no key (an upgrade to refuse)
    text=STR           a masked text message
    bin=HEX            a masked binary message
    frag=A,B,...       a text message in fragments, a ping between the first two
    ping=STR           a ping
    close=CODE         a close with that code ("close" alone: no code)
    big=N              a text message of N octets
    raw=HEX            octets as given (for frames that break the protocol)
    ztext=STR          a text message compressed with permessage-deflate (RFC 7692)
    zbig=N             a compressed text message of N octets of varied text
    zfrag=A,B,...      a compressed text message whose DEFLATE data is cut in that many
                       fragments (RSV1 on the first only)
    eof                end the client's side of the TCP connection, with no close frame

After the steps the client reads until the server closes the connection and prints each
frame on a line: "text ...", "binary <hex>", "pong ...", "close <code>". The masking key is
fixed, so a run can be replayed exactly.
"""
import socket
import sys
import zlib

KEY = "dGhlIHNhbXBsZSBub25jZQ=="
MASK = bytes([0x37, 0xFA, 0x21, 0x3D])


def frame(opcode, payload, fin=True, rsv1=False):
    head = bytes([(0x80 if fin else 0) | (0x40 if rsv1 else 0) | opcode])
    n = len(payload)
    if n < 126:
        head += bytes([0x80 | n])
    elif n < 65536:
        head += bytes([0x80 | 126]) + n.to_bytes(2, "big")
    else:
        head += bytes([0x80 | 127]) + n.to_bytes(8, "big")
    return head + MASK + bytes(b ^ MASK[i % 4] for i, b in enumerate(payload))


def handshake(path, key=True, proto=None, ext=None):
    lines = [f"GET {path} HTTP/1.1", "Host: 127.0.0.1", "Upgrade: websocket",
             "Connection: keep-alive, Upgrade", "Sec-WebSocket-Version: 13"]
    if key:
        lines.append("Sec-WebSocket-Key: " + KEY)
    if proto:
        lines.append("Sec-WebSocket-Protocol: " + proto.replace(",", ", "))
    if ext:
        lines.append("Sec-WebSocket-Extensions: " + ext)
    return ("\r\n".join(lines) + "\r\n\r\n").encode()


def deflate(data):
    """A message's DEFLATE data with no context kept, less the final 00 00 ff ff (RFC 7692)."""
    c = zlib.compressobj(6, zlib.DEFLATED, -15)
    return (c.compress(data) + c.flush(zlib.Z_SYNC_FLUSH))[:-4]


def varied(n):
    words = b"agni vayu surya soma indra varuna mitra prthivi apas jyoti ".split()
    out, i = b"", 0
    while len(out) < n:
        out += words[(i * 7 + i // 3) % len(words)] + b" "
        i += 1
    return out[:n]


def steps_to_octets(steps):
    out = []
    offer = {}
    for step in steps:
        name, _, arg = step.partition("=")
        if name == "hs":
            out.append(handshake(arg or "/api/ws", proto=offer.get("proto"), ext=offer.get("ext")))
            offer = {}
        elif name in ("proto", "ext"):
            offer[name] = arg
        elif name == "get":
            out.append(handshake(arg or "/api/ws", key=False))
        elif name == "text":
            out.append(frame(1, arg.encode()))
        elif name == "bin":
            out.append(frame(2, bytes.fromhex(arg)))
        elif name == "frag":
            parts = arg.split(",")
            for i, part in enumerate(parts):
                out.append(frame(1 if i == 0 else 0, part.encode(), fin=(i == len(parts) - 1)))
                if i == 0:
                    out.append(frame(9, b"mid"))
        elif name == "ping":
            out.append(frame(9, arg.encode()))
        elif name == "close":
            out.append(frame(8, int(arg).to_bytes(2, "big") if arg else b""))
        elif name == "big":
            out.append(frame(1, b"a" * int(arg)))
        elif name == "raw":
            out.append(bytes.fromhex(arg))
        elif name == "ztext":
            out.append(frame(1, deflate(arg.encode()), rsv1=True))
        elif name == "zbig":
            out.append(frame(1, deflate(varied(int(arg))), rsv1=True))
        elif name == "zfrag":
            data = deflate(",".join(arg.split(",")).encode())
            k = len(arg.split(","))
            cut = [len(data) * i // k for i in range(k + 1)]
            for i in range(k):
                out.append(frame(1 if i == 0 else 0, data[cut[i]:cut[i + 1]], fin=(i == k - 1), rsv1=(i == 0)))
        elif name == "eof":
            out.append(None)
        else:
            sys.exit(f"unknown step {step}")
    return out


def show(data):
    """Print the HTTP head (status line and accept key) and then every frame in data."""
    lines = []
    if data.startswith(b"HTTP/1.1 "):
        head, _, rest = data.partition(b"\r\n\r\n")
        head_lines = head.decode("latin-1").split("\r\n")
        def header(name):
            return [h.split(": ", 1)[1] for h in head_lines if h.lower().startswith(name + ":")]
        accept = header("sec-websocket-accept")
        line = head_lines[0] + (" " + accept[0] if accept else "")
        for name in ("sec-websocket-protocol", "sec-websocket-extensions"):
            for value in header(name):
                line += f" | {value}"
        lines.append(line)
        if not head_lines[0].startswith("HTTP/1.1 101"):
            lines.append(rest.decode("utf-8", "replace"))
            return lines
        data = rest
    names = {1: "text", 2: "binary", 8: "close", 9: "ping", 10: "pong"}
    while len(data) >= 2:
        fin, rsv1, opcode, masked, n = data[0] >> 7, (data[0] >> 6) & 1, data[0] & 15, data[1] >> 7, data[1] & 127
        p = 2
        if n == 126:
            n, p = int.from_bytes(data[2:4], "big"), 4
        elif n == 127:
            n, p = int.from_bytes(data[2:10], "big"), 10
        payload, data = data[p:p + n], data[p + n:]
        kind = names.get(opcode, f"op{opcode}")
        if rsv1:
            payload = zlib.decompressobj(-15).decompress(payload + b"\0\0\xff\xff")
            kind += " (deflate)"
        if masked:
            kind += " MASKED"
        if not fin:
            kind += " NOT-FIN"
        if opcode == 8:
            code = int.from_bytes(payload[:2], "big") if len(payload) >= 2 else ""
            lines.append(f"{kind} {code}".rstrip())
        elif opcode == 2:
            lines.append(f"{kind} {payload.hex()}")
        elif opcode == 1 and len(payload) > 60:
            lines.append(f"{kind} {len(payload)} octets {payload[:3].decode()}...")
        else:
            lines.append(f"{kind} {payload.decode('utf-8', 'replace')}")
    if data:
        lines.append("partial " + data.hex())
    return lines


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--frames":
        sys.stdout.buffer.write(b"".join(c for c in steps_to_octets(sys.argv[2:]) if c is not None))
        return
    port, steps = int(sys.argv[1]), sys.argv[2:]
    s = socket.create_connection(("127.0.0.1", port), timeout=20)
    for chunk in steps_to_octets(steps):
        if chunk is None:
            s.shutdown(socket.SHUT_WR)
        else:
            s.sendall(chunk)
    got = b""
    while True:
        try:
            part = s.recv(65536)
        except (ConnectionResetError, socket.timeout):
            break
        if not part:
            break
        got += part
    s.close()
    print("\n".join(show(got)))


if __name__ == "__main__":
    main()
