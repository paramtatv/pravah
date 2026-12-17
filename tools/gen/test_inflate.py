# Checks the inflate model against Python's zlib: raw DEFLATE at every level, with a final
# block or ended by a sync flush whose 00 00 ff ff was taken off (RFC 7692), the limit,
# and data that is not DEFLATE.
import sys, zlib, os, random
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import inflate_src as I
from rt import B


def inflate(data, tail=0, limit=1 << 30):
    src = B()
    for c in data:
        src[len(src)] = c
    n = I.inflate(src, 0, len(src), limit, tail)
    return I.err, bytes(I.out[:n])


def raw(data, level, sync=False):
    c = zlib.compressobj(level, zlib.DEFLATED, -15)
    if sync:
        o = c.compress(data) + c.flush(zlib.Z_SYNC_FLUSH)
        assert o.endswith(b"\0\0\xff\xff")
        return o[:-4]
    return c.compress(data) + c.flush()


random.seed(11)
prose = open(os.path.join(ROOT, "README.md"), "rb").read()
cases = [b"", b"a", b"ab", b"abc", b"aaaa", b"a" * 1000, bytes(range(256)) * 3, os.urandom(5000),
         b"hello hello hello hello world " * 200, bytes(random.choice(b"ab") for _ in range(20000)),
         bytes(random.choice(b"abcdefgh \n") for _ in range(70000)), b"\0" * 100000, prose[:60000],
         "नमस्ते संसार ".encode() * 300]
n = 0
for c in cases:
    for level in (0, 1, 6, 9):
        assert inflate(raw(c, level)) == (0, c), (len(c), level)
        assert inflate(raw(c, level, sync=True), tail=1) == (0, c), (len(c), level, "sync")
        n += 2
# our own compressor's output (sankocha), as the server sends it: gzip without its header and trailer
import deflate_src as D
for c in cases:
    k = D.compress(c, len(c), len(c) + 100000)
    assert inflate(bytes(D.out[10:k - 8])) == (0, c), len(c)
    n += 1
# the limit
c = b"x" * 5000
assert inflate(raw(c, 6), limit=5000) == (0, c)
assert inflate(raw(c, 6), limit=4999)[0] == 2
# not DEFLATE: block type 3, a stored block whose length is not complemented, a distance
# before the start, input that stops inside a block, an empty input with no tail
assert inflate(b"\x07")[0] == 1
assert inflate(b"\x01\x05\x00\x00\x00abcde")[0] == 1
def fixed_block(codes):  # codes: (value, nbits, msb_first)
    acc, n = 0, 0
    for v, k, msb in [(1, 1, 0), (1, 2, 0)] + codes:
        if msb:
            v = int(format(v, "0%db" % k)[::-1], 2)
        acc |= v << n
        n += k
    return acc.to_bytes((n + 7) // 8, "little")
assert inflate(fixed_block([(1, 7, 1), (0, 5, 1), (0, 7, 1)]))[0] == 1   # length 3 at distance 1, nothing before
assert inflate(fixed_block([(0x30 + 0x61, 8, 1), (1, 7, 1), (0, 5, 1), (0, 7, 1)])) == (0, b"aaaa")
assert inflate(raw(b"hello world " * 50, 6)[:-3])[0] == 1
assert inflate(b"") == (0, b"")
# random corruption never crashes the model and never passes the limit
for _ in range(300):
    d = bytearray(raw(prose[:3000], 6))
    for _ in range(3):
        d[random.randrange(len(d))] = random.randrange(256)
    e, o = inflate(bytes(d), limit=10000)
    assert e in (0, 1, 2) and len(o) <= 10000
print(f"inflate ok ({n} round trips)")
