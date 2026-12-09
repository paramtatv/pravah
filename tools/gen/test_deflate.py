# Checks the gzip model against Python's zlib and gzip: round trips, CRC-32, and
# sizes next to zlib at several chain limits (run with "sizes" to print them).
import sys, zlib, gzip, os, random, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import deflate_src as D
def gz(data, chain=None):
    if chain is not None: D.chain_limit = chain
    n = D.compress(data, len(data), len(data) + 100000)
    return bytes(D.out[:n])
def read(*parts):
    return open(os.path.join(ROOT, *parts), "rb").read()
random.seed(7)
prose = read("README.md") + read("CHANGELOG.md")
cases = [b"", b"a", b"ab", b"abc", b"aaaa", b"a"*1000, bytes(range(256))*3, os.urandom(5000),
         b"hello hello hello hello world "*200, bytes(random.choice(b"ab") for _ in range(20000)),
         bytes(random.choice(b"abcdefgh \n") for _ in range(70000)), b"\0"*300000,
         (prose * 8)[:400000]]
for c in cases:
    o = gz(c)
    assert gzip.decompress(o) == c, len(c)
    assert D.crc32(c, len(c)) == zlib.crc32(c)
# the limit: the result is 0 when the output would not be shorter
r = os.urandom(3000); assert D.compress(r, len(r), len(r)) == 0
print("round trips ok")
if "sizes" in sys.argv[1:]:
    texts = {}
    texts["prose"] = prose[:56000]
    texts["t1 source"] = read("src", "seva.t1")[:200000]
    texts["json"] = b"[" + b"".join(b'{"id":%d,"name":"user%d","active":true,"score":%d},' % (i, i*7, i*i % 997) for i in range(400)) + b"]"
    for name, t in texts.items():
        row = [f"{name}: {len(t)} | gzip-6 {len(gzip.compress(t, 6))} gzip-1 {len(gzip.compress(t,1))}"]
        for ch in (1, 4, 8, 16, 32, 128):
            t0 = time.time(); o = gz(t, ch); dt = time.time() - t0
            assert gzip.decompress(o) == t
            row.append(f"c{ch}={len(o)} ({dt:.1f}s)")
        print(" ".join(row))
