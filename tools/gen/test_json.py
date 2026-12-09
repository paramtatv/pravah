import sys, os, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json_src as J
from rt import B
def get(doc: bytes, key: str):
    k = key.encode()
    t = J.find(doc, 0, len(doc), k, len(k))
    if t == 0: return ("absent",)
    raw = doc[J.vstart:J.vend]
    if t == 1:
        out = B([0] * 4096); n = J.text(doc, J.vstart, J.vend, out, 4096)
        return ("text", bytes(out[:n]).decode("utf8", "replace"))
    if t == 2: return ("number", J.number(doc, J.vstart, J.vend, 999999), raw)
    return (t, raw)
random.seed(3)
def rnd_str():
    pool = ["a", "नमस्ते", "\"", "\\", "\n", "\t", "é", "😀", "/", " ", " ", "x{y}[z]", ","]
    return "".join(random.choice(pool) for _ in range(random.randint(0, 6)))
def rnd_val(d=0):
    r = random.random()
    if r < .3: return rnd_str()
    if r < .5: return random.randint(0, 10**12)
    if r < .6: return random.choice([True, False, None])
    if r < .7: return random.choice([-5, 1.5, 1e9])
    if d > 2: return 1
    if r < .85: return [rnd_val(d + 1) for _ in range(random.randint(0, 3))]
    return {rnd_str() or "k": rnd_val(d + 1) for _ in range(random.randint(0, 3))}
n = 0
for it in range(3000):
    obj = {("k%d" % i if random.random() < .7 else "कुञ्जी%d" % i): rnd_val() for i in range(random.randint(0, 6))}
    for ea in (True, False):
        for sep in ((",", ":"), (" ,\n ", " :\t")):
            doc = json.dumps(obj, ensure_ascii=ea, separators=sep).encode()
            if random.random() < .5: doc = b" \n" + doc + b"  "
            for k, v in obj.items():
                g = get(doc, k); n += 1
                if isinstance(v, str): assert g == ("text", v), (doc, k, g)
                elif v is True: assert g[0] == 5
                elif v is False: assert g[0] == 6
                elif v is None: assert g[0] == 7
                elif isinstance(v, int): assert g[:2] == ("number", v), (doc, k, g)
                elif isinstance(v, float): assert g[:2] == ("number", int(v) if v == int(v) else 999999), (doc, k, g)
                elif isinstance(v, list):
                    assert g[0] == 4 and json.loads(g[1]) == v
                    s0, e0 = J.vstart, J.vend
                    assert J.count(doc, s0, e0) == len(v), (doc, k)
                    for i, x in enumerate(v):
                        t = J.item(doc, s0, e0, i)
                        assert t != 0 and json.loads(doc[J.vstart:J.vend]) == x, (doc, k, i)
                    assert J.item(doc, s0, e0, len(v)) == 0
                else:
                    assert g[0] == 3 and json.loads(g[1]) == v
                    s0, e0 = J.vstart, J.vend
                    assert J.count(doc, s0, e0) == len(v), (doc, k)
                    for k2, x in v.items():
                        kb = k2.encode()
                        assert J.find(doc, s0, e0, kb, len(kb)) != 0 and json.loads(doc[J.vstart:J.vend]) == x, (doc, k, k2)
            assert get(doc, "nope") == ("absent",)
# malformed input: never an exception, never a read past the end
bad = [b"", b"{", b'{"a"', b'{"a":', b'{"a":"x', b'{"a":[1,2', b'[1,2]', b'{"a":1,}', b'{"a" 1}', b'{a:1}', b'{"a":"\\u12', b'{"a":"\\ud83d"}', b'{"a":"\\', b'{"a":{"b":"}"}}', b'nul']
for b_ in bad:
    for k in ("a", "b", ""):
        get(b_, k)
for it in range(20000):
    doc = bytes(random.choice(b'{}[]":,\\ua1 \n') for _ in range(random.randint(0, 30)))
    get(doc, "a"); get(doc, "")
assert get(b'{"a":"\\ud83d"}', "a") == ("text", "�")
assert get(b'{"a":{"b":"}"},"c":7}', "c")[:2] == ("number", 7)
# numbers, against exact decimal arithmetic
from fractions import Fraction
import re
LIM = 9223372036854775800
def ref(txt, digits):
    if not re.fullmatch(r"-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?", txt): return None
    m = re.fullmatch(r"(-?)([0-9]+)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]+))?", txt)
    sign, ip, fp, ex = m.group(1), m.group(2), m.group(3) or "", int(m.group(4) or 0)
    val = Fraction(int(ip + fp), 10 ** len(fp)) * Fraction(10) ** (min(max(ex, -100000), 100000) + digits)
    mag = val.numerator // val.denominator
    return (-mag if sign and mag else mag), (val.denominator == 1)
def u64(x): return x % (1 << 64)
def chk(txt, digits):
    d = txt.encode()
    r = ref(txt, digits)
    got_s = J.scaled(d, 0, len(d), digits, 777); st = J.numok
    got_n = J.number(d, 0, len(d), 777) if digits == 0 else None
    if r is None:
        assert got_s == 777 and st == 0, (txt, digits, got_s)
        return
    val, exact = r
    if abs(val) > LIM:
        # too large: absent, unless digits were dropped on the way (then it is absent too)
        assert got_s == 777, (txt, digits, got_s)
        return
    if st == 0:
        # the mantissa alone did not fit although the scaled value would: only with huge mantissas
        assert len(re.sub(r"[^0-9]", "", txt.split("e")[0].split("E")[0]).lstrip("0")) > 18, (txt, digits)
        return
    if st == 1:
        assert exact and u64(got_s) == u64(val), (txt, digits, got_s, val)
        if digits == 0: assert u64(got_n) == u64(val)
    else:
        if digits == 0: assert got_n == 777
        if len(re.sub(r"[^0-9]", "", txt.split("e")[0].split("E")[0]).lstrip("0")) <= 18:
            assert not exact and u64(got_s) == u64(val), (txt, digits, got_s, val)
    assert J.neg == (1 if val < 0 else 0), (txt, J.neg)
fixed = ["0", "-0", "7", "-7", "12.5", "-12.5", "1e3", "1E+3", "1.5e1", "25e-1", "0.001", "1e-3", "100e-2", "9223372036854775799",
         "9223372036854775800", "-9223372036854775799", "1e18", "1e19", "0.000000000000000000001", "1e400", "1e-400", "00012", "1.0",
         "", "-", ".5", "5.", "1e", "1e+", "+1", "1.2.3", "1e2e3", "0x10", "1 ", " 1", "--1", "1-", "e5", "123456789012345678901234567890e-20",
         "0.123456789012345678901234567890", "3.14159"]
for t in fixed:
    for dg in (0, 1, 2, 6, 18):
        chk(t, dg)
for it in range(60000):
    t = ("-" if random.random() < .3 else "") + str(random.randint(0, 10 ** random.randint(0, 22)))
    if random.random() < .5: t += "." + "".join(random.choice("0123456789") for _ in range(random.randint(0, 8)))
    if random.random() < .4: t += random.choice("eE") + random.choice(["", "+", "-"]) + str(random.randint(0, 25))
    if random.random() < .05: t = t[:random.randint(0, len(t))] + random.choice("-+.e x") + t[random.randint(0, len(t)):]
    chk(t, random.choice((0, 0, 1, 2, 3, 9)))
assert J.count(b"[]", 0, 2) == 0 and J.count(b"{}", 0, 2) == 0 and J.count(b"[1,", 0, 3) == 0 and J.count(b'"x"', 0, 3) == 0
assert J.item(b"[1,2]", 0, 5, 5) == 0 and J.item(b"[ ]", 0, 3, 0) == 0
for it in range(20000):
    doc = bytes(random.choice(b'{}[]":,\\ua1 \n') for _ in range(random.randint(0, 30)))
    J.count(doc, 0, len(doc)); J.item(doc, 0, len(doc), random.randint(0, 3)); J.scaled(doc, 0, len(doc), 2, 0)
print("json reader ok:", n, "lookups")
