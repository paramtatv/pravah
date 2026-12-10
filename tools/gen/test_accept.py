import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import accept_src as A
from rt import B
# an independent reading of RFC 9110 §12.5.1, written with Python strings
def ref(header, mime):
    best, spec = 0, 0
    mt, ms = mime.split("/")
    for part in header.split(","):
        bits = part.split(";")
        rng = bits[0].strip(" \t")
        if not rng or any(ch in rng for ch in " \t"):
            rng = rng.split()[0] if rng.split() else ""
        if not rng: continue
        q = 1000
        for prm in bits[1:]:
            prm = prm.lstrip(" \t")
            if len(prm) >= 2 and prm[0] in "qQ" and prm[1] == "=":
                val = prm[2:].split()[0] if prm[2:].split() else ""
                q = wt(val)
        if rng == "*/*": s = 1
        elif "/" not in rng: s = 0
        else:
            t, st = rng.split("/", 1)
            if t.lower() != mt: s = 0
            elif st == "*": s = 2
            elif st.lower() == ms: s = 3
            else: s = 0
        if s > spec: spec, best = s, q
    return best
def wt(v):
    import re
    if not re.fullmatch(r"(0(\.[0-9]{0,3})?|1(\.0{0,3})?)", v): return 0
    if v[0] == "1": return 1000
    f = (v[2:] + "000")[:3] if len(v) > 2 else "000"
    return int(f)
def q(header, mime):
    h = header.encode(); m = mime.encode()
    return A.quality(h, 0, len(h), m, len(m))
cases = [("text/html", "text/html", 1000), ("text/*;q=0.5, text/html", "text/html", 1000), ("text/*;q=0.5", "text/css", 500),
         ("*/*;q=0.1, application/json", "text/html", 100), ("application/json;q=0", "application/json", 0),
         ("TEXT/HTML ; Q=0.8", "text/html", 800), ("text/html;level=1;q=0.7", "text/html", 700), ("", "text/html", 0),
         ("image/*", "text/html", 0), ("*/*", "image/png", 1000), ("text/html;q=1.0", "text/html", 1000), ("text/html;q=1.5", "text/html", 0),
         ("text/html;q=0.1234", "text/html", 0), ("text/html;q=.5", "text/html", 0), ("application/xhtml+xml,text/html;q=0.9,*/*;q=0.8", "application/json", 800)]
for h, m, want in cases:
    assert q(h, m) == want, (h, m, q(h, m), want)
    assert ref(h, m) == want, ("ref", h, m, ref(h, m), want)
random.seed(5)
types = ["text/html", "text/plain", "application/json", "image/png", "image/svg+xml", "application/octet-stream"]
pool = ["text/html", "TEXT/Html", "text/*", "*/*", "application/json", "application/*", "image/*", "image/png", "foo/bar", "*", "text", "/", "x/"]
n = 0
for it in range(60000):
    parts = []
    for _ in range(random.randint(0, 5)):
        p = random.choice(pool)
        if random.random() < .5:
            p += random.choice([";q=", "; q=", ";Q=", " ;q=", ";level=1;q="]) + random.choice(["0", "1", "0.5", "0.25", "0.125", "1.0", "1.000", "0.", "1.5", "2", "0.1234", "", "x"])
        if random.random() < .2: p += ";charset=utf-8"
        parts.append(random.choice(["", " ", "  "]) + p + random.choice(["", " "]))
    h = random.choice([",", ", ", " ,"]).join(parts)
    for m in types:
        got, want = q(h, m), ref(h, m)
        assert got == want, (h, m, got, want)
        n += 1
for it in range(20000):
    h = "".join(random.choice("tex/*,;q=0.1 h") for _ in range(random.randint(0, 20)))
    for m in types: q(h, m)
print("accept ok:", n, "weights")

# Range (RFC 9110 §14.1.2, §14.2), read again with regular expressions
import re
def rref(header, size):
    if size == 0: return 0
    m = re.fullmatch(r"(?i:bytes)=(.*)", header, re.S)
    if not m: return 0
    specs = [s.strip(" \t") for s in m.group(1).split(",")]
    specs = [s for s in specs if s]
    if len(specs) != 1: return 0
    s = specs[0]
    m = re.fullmatch(r"([0-9]+)-([0-9]*)", s)
    if m:
        f = int(m.group(1)); l = int(m.group(2)) if m.group(2) else None
        if l is not None and l < f: return 0
        if f >= size: return 1
        l = size - 1 if l is None else min(l, size - 1)
        return (f, l)
    m = re.fullmatch(r"-([0-9]+)", s)
    if m:
        n = int(m.group(1))
        if n == 0: return 1
        return (max(size - n, 0), size - 1)
    return 0
def rng(header, size):
    b = header.encode(); v = A.byterange(b, 0, len(b), size)
    return v if v < 2 else (v >> 32, (v & 0xffffffff) - 2)
rc = [("bytes=0-9", 10, (0, 9)), ("bytes=5-", 10, (5, 9)), ("bytes=-3", 10, (7, 9)), ("bytes=-0", 10, 1),
      ("bytes=10-", 10, 1), ("bytes=0-0,1-1", 10, 0), ("bytes=9-5", 10, 0), ("items=0-1", 10, 0),
      ("bytes= 2-4 ,", 10, (2, 4)), ("bytes=-100", 10, (0, 9)), ("BYTES=3-99999999999999999999", 10, (3, 9)),
      ("bytes=0-", 0, 0), ("bytes=-", 10, 0), ("bytes=1-2-3", 10, 0), ("bytes =0-1", 10, 0)]
for h, n, want in rc:
    assert rng(h, n) == want, (h, n, rng(h, n), want)
    assert rref(h, n) == want, ("ref", h, n, rref(h, n), want)
k = 0
for it in range(100000):
    h = random.choice(["bytes=", "Bytes=", "bytes =", "byte=", "bytes=", "bytes="]) + "".join(
        random.choice("0123456789-, \t") for _ in range(random.randint(0, 12)))
    n = random.choice([0, 1, 2, 10, 100, 1000, 16777216])
    got, want = rng(h, n), rref(h, n)
    assert got == want, (h, n, got, want)
    k += 1
print("range ok:", k, "headers")
