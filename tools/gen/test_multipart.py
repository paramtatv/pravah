import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multipart_src as M
random.seed(5)
def get(body, bnd, key, alt=b"\x00none"):
    r = M.find(body, 0, len(body), bnd, len(bnd), key, len(key), alt, len(alt))
    if r == 0: return None
    return (bytes(body[M.pstart:M.pend]), bytes(body[M.fstart:M.fend]) if M.fend else None, bytes(body[M.tstart:M.tend]) if M.tend else None)
def build(parts, bnd, nl=b"\r\n", pre=b"", close=True):
    out = pre
    for name, val, fn, ct in parts:
        out += b"--" + bnd + nl + random.choice([b"Content-Disposition", b"content-disposition", b"CONTENT-DISPOSITION"]) + b": form-data; name=\"" + name + b"\""
        if fn is not None: out += b"; filename=\"" + fn + b"\""
        out += nl
        if ct is not None: out += b"Content-Type: " + ct + nl
        out += nl + val + nl
    if close: out += b"--" + bnd + b"--" + nl
    return out
def rnd_val(bnd):
    pool = [b"a", "नमस्ते".encode(), b"\r\n", b"\n", b"--", b"-", b"\x00", b"\xff", b"--" + bnd[:-1], b"name=\"x\"", b" ", b"=;"]
    while True:
        v = b"".join(random.choice(pool) for _ in range(random.randint(0, 8)))
        if b"--" + bnd not in b"\n" + v + b"\r\n--": return v   # a real client picks a boundary its content does not hold
n = 0
for it in range(4000):
    bnd = bytes(random.choice(b"abcXYZ019-_") for _ in range(random.randint(1, 40)))
    names = []
    parts = []
    for i in range(random.randint(0, 5)):
        name = (("f%d" % i) if random.random() < .6 else ("क्षेत्रम्%d" % i)).encode()
        fn = None if random.random() < .6 else random.choice([b"a.txt", "चित्रम्.png".encode(), b"", b"x; name=y.bin"])
        ct = None if fn is None and random.random() < .8 else random.choice([b"text/plain", b"image/png", b"application/octet-stream"])
        parts.append((name, rnd_val(bnd), fn, ct))
    nl = b"\r\n" if random.random() < .85 else b"\n"
    body = build(parts, bnd, nl, pre=random.choice([b"", b"preamble" + nl, nl]))
    for name, val, fn, ct in parts:
        g = get(body, bnd, name); n += 1
        assert g == (val, fn, ct), (body, name, g, (val, fn, ct))
        assert get(body, bnd, b"zz", name)[0] == val
    assert get(body, bnd, b"nope") is None
    assert get(body, bnd + b"x", b"f0") is None
    # a cut body: never an exception; whatever is returned must be a prefix-consistent part
    cut = body[:random.randint(0, len(body))]
    for name, val, fn, ct in parts:
        g = get(cut, bnd, name)
        assert g is None or g == (val, fn, ct), (cut, name, g)
# a filename parameter is not the name parameter; first of two same-named parts wins
b_ = b'--B\r\nContent-Disposition: form-data; filename="name.txt"; name="a"\r\n\r\n1\r\n--B\r\nContent-Disposition: form-data; name="a"\r\n\r\n2\r\n--B--\r\n'
assert get(b_, b"B", b"a") == (b"1", b"name.txt", None)
assert get(b_, b"B", b"name.txt") is None
assert get(b'--B\r\nContent-Disposition: form-data; filename="a"\r\n\r\nv\r\n--B--', b"B", b"a") is None
assert get(b'--B\r\nX-Name: name="a"\r\n\r\nv\r\n--B--', b"B", b"a") is None
assert get(b'--B\r\nContent-Disposition: form-data; name="a"\r\n\r\nv\r\n--B--', b"B", b"a") == (b"v", None, None)
assert get(b'--B\r\nContent-Disposition: form-data; name="a"\r\n\r\nv', b"B", b"a") is None
assert get(b'x--B\r\nContent-Disposition: form-data; name="a"\r\n\r\nv\r\n--B--', b"B", b"a") is None
assert get(b"", b"B", b"a") is None and get(b"--B", b"", b"a") is None
for it in range(30000):
    doc = bytes(random.choice(b'-B\r\n name="a";:cf') for _ in range(random.randint(0, 60)))
    get(doc, b"B", b"a")
def fn(disp):
    b = b'--B\r\nContent-Disposition: form-data; name="a"' + disp + b'\r\n\r\nv\r\n--B--\r\n'
    r = get(b, b"B", b"a")
    return None if r is None else (r[1], M.fenc)
E = b"%E0%A4%9A%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%B0%E0%A4%AE%E0%A5%8D.png"
assert fn(b"; filename*=UTF-8''" + E) == (E, 1)
assert fn(b"; filename=\"fallback.png\"; filename*=utf-8'hi'" + E) == (E, 1)
assert fn(b"; filename*=UTF-8''" + E + b" ; filename=\"fallback.png\"") == (E, 1)
assert fn(b"; FileName*=\"UTF-8''" + E + b"\"") == (E, 1)
assert fn(b"; filename=\"plain.png\"") == (b"plain.png", 0)
assert fn(b"; filename=\"plain.png\"; filename*=ISO-8859-1''%E9.png") == (b"%E9.png", 2)   # ISO-8859-1 is read too
assert fn(b"; filename*=iso-8859-1'fr'%E9t%E9.txt") == (b"%E9t%E9.txt", 2)
assert fn(b"; filename=\"plain.png\"; filename*=KOI8-R''%E9.png") == (b"plain.png", 0)   # any other character set: not read
assert fn(b"; filename*=ISO-8859-15''%E9.png") == (None, 0)
assert fn(b"; filename*=UTF-8'no-second-quote") == (None, 0)
assert fn(b"; filename*=UTF-8''") == (b"", 1)           # empty, as filename="" is: the framework takes that as no file
assert fn(b"; xfilename*=UTF-8''a.txt") == (None, 0)
assert fn(b"; filename*=") == (None, 0) and fn(b"; filename*") == (None, 0)
print("multipart reader ok:", n, "lookups")
