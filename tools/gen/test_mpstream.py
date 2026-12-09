import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multipart_src as M
from rt import B
random.seed(21)
M.scap = 4
def build(parts, bnd, pre=b"", epi=b""):
    out = pre
    for name, val, fn, ct, ext in parts:
        out += b"--" + bnd + random.choice([b"", b" ", b"  \t"]) + b"\r\n" + random.choice([b"Content-Disposition", b"content-disposition"]) + b": form-data; name=\"" + name + b"\""
        if fn is not None:
            if ext: out += b"; filename*=UTF-8''" + b"".join(b"%%%02X" % c for c in fn)
            else: out += b"; filename=\"" + fn + b"\""
        out += b"\r\n"
        if ct is not None: out += b"Content-Type: " + ct + b"\r\n"
        out += b"\r\n" + val + b"\r\n"
    return out + b"--" + bnd + b"--\r\n" + epi
def rnd_val(bnd):
    pool = [b"a", "नमस्ते".encode(), b"\r\n", b"\n", b"\r", b"--", b"-", b"\x00", b"\xff", b"\r\n--", b"\r\n--" + bnd[:-1], b"\r\n-", b"x" * 50]
    while True:
        v = b"".join(random.choice(pool) for _ in range(random.randint(0, 10)))
        if b"\r\n--" + bnd not in b"\r\n" + v + b"\r\n--": return v
class Reader:
    def __init__(self, ctx, body, bnd):
        self.ctx, self.body, self.pos, self.got, self.cur, self.done = ctx, body, 0, [], None, 0
        M.suse(ctx); assert M.sbegin(B(bnd), len(bnd)) == 1
    def step(self):
        if self.pos >= len(self.body): return False
        n = random.choice([1, 1, 2, 3, 7, 30, 200, 5000])
        piece = self.body[self.pos:self.pos + n]; self.pos += len(piece)
        # the piece sits somewhere in a buffer, as in the framework
        off = random.randint(0, 5); buf = B(b"?" * off + piece)
        M.suse(self.ctx); M.spiece(off)
        while True:
            ev = M.snext(buf, off + len(piece))
            if ev == 0: break
            if ev == 1:
                o = B([0] * 300)
                nm = bytes(o[:M.sname(o, 300)]); fn = bytes(o[:M.sfname(o, 300)]) if M.sisfile() else None
                ct = bytes(o[:M.stype(o, 300)]); self.cur = [nm, b"", fn, ct]
                assert M.snameis(B(nm), len(nm), B(b"zz"), 2) == 1 and M.snameis(B(b"zz"), 2, B(nm), len(nm)) == 1
                assert M.snameis(B(nm + b"x"), len(nm) + 1, B(b"zz"), 2) == 0
            elif ev == 2:
                assert M.dlen > 0
                self.cur[1] += bytes(M.sdata(buf, i) for i in range(M.dlen)); assert M.sdata(buf, M.dlen) == 0
            elif ev == 3: self.got.append(tuple(self.cur)); self.cur = None
            elif ev == 4: self.done += 1
            else: raise AssertionError(ev)
        return True
n = 0
for it in range(3000):
    readers = []
    wants = []
    for ctx in range(random.randint(1, 4)):
        bnd = bytes(random.choice(b"abcXYZ019-_") for _ in range(random.randint(1, 70)))
        parts = []
        for i in range(random.randint(0, 5)):
            name = (("f%d" % i) if random.random() < .6 else ("क्षेत्रम्%d" % i)).encode()
            fn = None if random.random() < .5 else random.choice([b"a.txt", "चित्रम्.png".encode(), b"x y.bin"])
            ext = fn is not None and random.random() < .4
            ct = None if random.random() < .5 else random.choice([b"text/plain", b"image/png"])
            parts.append((name, rnd_val(bnd), fn, ct, ext))
        body = build(parts, bnd, pre=random.choice([b"", b"preamble\r\n", b"\r\n", b"--not\r\n"]), epi=random.choice([b"", b"epilogue --" + bnd]))
        readers.append(Reader(ctx, body, bnd)); wants.append([(p[0], p[1], p[2], p[3] or b"") for p in parts])
    live = list(readers)
    while live:
        r = random.choice(live)
        if not r.step(): live.remove(r)
    for r, w in zip(readers, wants):
        assert r.got == w, (r.body, r.got, w); assert r.done == 1; n += len(w)
# no closing boundary: the last part's content is handed over but the part never ends
M.suse(0); M.sbegin(B(b"B"), 1); body = b'--B\r\nContent-Disposition: form-data; name="a"\r\n\r\nvalue\r\n--'
buf = B(body); M.spiece(0); evs = []
while True:
    ev = M.snext(buf, len(body))
    if ev == 0: break
    evs.append((ev, bytes(M.sdata(buf, i) for i in range(M.dlen))))
assert evs == [(1, b""), (2, b"value")], evs
# header lines too long
M.sbegin(B(b"B"), 1); body = b'--B\r\nX: ' + b"y" * 3000; buf = B(body); M.spiece(0)
assert M.snext(buf, len(body)) == 5 and M.snext(buf, len(body)) == 0
assert M.sbegin(B(b""), 0) == 0 and M.sbegin(B(b"a\nb"), 3) == 0 and M.sbegin(B(b"x" * 201), 201) == 0
# garbage never raises
for it in range(20000):
    M.suse(random.randint(0, 3)); M.sbegin(B(b"B"), 1)
    doc = bytes(random.choice(b'-B\r\n name="a";:cf%') for _ in range(random.randint(0, 80)))
    buf = B(doc); M.spiece(0); k = 0
    while M.snext(buf, len(doc)) != 0:
        k += 1; assert k < 400
print("multipart in pieces ok:", n, "parts")
