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
