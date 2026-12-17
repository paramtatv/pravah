import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import session_src as S
from rt import B
random.seed(11)
S.limit = 5; S.cap = 96
model = {}      # (place, serial) -> dict name -> (kind, value)
order = []      # least recently used first
def size(d): return sum(len(k) + 4 + (8 if kd == 1 else len(v)) for k, (kd, v) in d.items())
def touch(k):
    if k in order: order.remove(k)
    order.append(k)
curk = None
names = [b"a", b"bb", "नाम".encode(), b"k" * 255, b"x" * 40]
n = 0
for it in range(60000):
    op = random.random()
    if op < .06:
        p = S.new(); k = (p, S.serial)
        gone = [kk for kk in model if kk[0] == p]
        if len(model) == 5:
            assert gone == [order[0]], (gone, order)
        for g in gone: del model[g]; order.remove(g)
        model[k] = {}; touch(k); curk = k
    elif op < .16:
        if random.random() < .7 and model: k = random.choice(list(model))
        else: k = (random.randint(0, 6), random.randint(0, S.serial + 1))
        r = S.open(*k)
        assert r == (1 if k in model else 0), k
        curk = k if r else None
        if r: touch(k)
    elif op < .18:
        S.destroy()
        if curk: del model[curk]; order.remove(curk)
        curk = None
    elif op < .2:
        S.release(); curk = None
    else:
        key = random.choice(names); kb = B(key)
        d = model.get(curk)
        if op < .45:
            v = random.getrandbits(random.choice([1, 8, 63, 64]))
            r = S.putnum(kb, len(kb), v)
            ok = d is not None and size({**d, key: (1, v)}) <= 96
            assert r == (1 if ok else 0)
            if ok: d[key] = (1, v)
        elif op < .65:
            v = bytes(random.getrandbits(8) for _ in range(random.choice([0, 1, 5, 30, 80])))
            r = S.put(kb, len(kb), 2, B(v), len(v))
            ok = d is not None and size({**d, key: (2, v)}) <= 96
            assert r == (1 if ok else 0)
            if ok: d[key] = (2, v)
        elif op < .75:
            r = S.remove(kb, len(kb))
            assert r == (1 if d is not None and key in d else 0)
            if r: del d[key]
        elif op < .88:
            g = S.getnum(kb, len(kb), 777)
            want = d[key][1] if d is not None and key in d and d[key][0] == 1 else 777
            assert g == want
        else:
            out = B([0] * 40)
            g = S.gettext(kb, len(kb), out, 40)
            if d is not None and key in d and d[key][0] == 2:
                assert S.vkind == 2 and bytes(out[:g]) == d[key][1][:40] and g == min(40, len(d[key][1]))
            else:
                assert g == 0 and S.vkind != 2
        n += 1
    assert S.count() == len(model)
    # every session's contents stay whole whatever was done to the others
    if it % 2000 == 0:
        for k, d in model.items():
            assert S.open(*k) == 1; touch(k)
            for key, (kd, v) in d.items():
                kb = B(key)
                if kd == 1: assert S.getnum(kb, len(kb), 1 << 63 | 5) == v
                else:
                    out = B([0] * 100); g = S.gettext(kb, len(kb), out, 100); assert bytes(out[:g]) == v
        S.release(); curk = None
assert S.put(B(b""), 0, 2, B(b"x"), 1) == 0
# written out and read back: every session, its contents, the counters and the start number
assert S.changed == 1
m = S.dump(12345)
assert S.changed == 0 and m == S.flen and m <= S.dumpmax()
saved = bytes(S.fbuf[:m])
assert saved[:8] == b"PRVSATR1"
before = (list(S.table), [bytes(S.store[q * 96:q * 96 + S.table[q * 3 + 2]]) for q in range(5)], S.tick, S.serial)
S.new(); S.putnum(B(b"a"), 1, 9)            # changes that the read must undo
assert S.changed == 1
for i, c in enumerate(saved): S.fbuf[i] = c
assert S.undump(m) == 1 and S.fepoch == 12345 and S.changed == 0
after = (list(S.table), [bytes(S.store[q * 96:q * 96 + S.table[q * 3 + 2]]) for q in range(5)], S.tick, S.serial)
assert before == after
for k, d in model.items():
    assert S.open(*k) == 1
    for key, (kd, v) in d.items():
        kb = B(key)
        if kd == 1: assert S.getnum(kb, len(kb), 1 << 63 | 5) == v
# damaged or foreign: refused, and the store is left as it was
bad = 0
for cut in [0, 8, 43, 44, m - 1]:
    for i, c in enumerate(saved): S.fbuf[i] = c
    assert S.undump(cut) == 0; bad += 1
for pos, val in [(0, 0), (11, 7), (15, 0), (43, 6), (47, 9), (67, 255)]:
    for i, c in enumerate(saved): S.fbuf[i] = c
    S.fbuf[pos] = val
    assert S.undump(m) == 0, pos; bad += 1
assert [v for i, v in enumerate(before[0]) if i % 3 != 1] == [v for i, v in enumerate(S.table) if i % 3 != 1]   # use times move with open
print("session store ok:", n, "operations,", S.evicted, "sessions dropped for room; written out and read back,", bad, "damaged copies refused")
