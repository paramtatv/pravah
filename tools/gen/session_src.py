from rt import B, W

# how many sessions are kept (१ .. १०२४) and how many octets each may hold (६४ .. ६५५३५):
# set these before the first use
limit = 64
cap = 1024
ready = 0
store = B()
# three words a place: the session's serial number (० when the place is free), when it
# was last used, how many octets it holds
table = W()
tick = 0
serial = 0
# the place of the session in use; सीमा when there is none
cur = 0
# sessions dropped to make room for a new one
evicted = 0
# what the last अन्वेषणम् found: कोषः[मानारम्भः .. मानारम्भः + मानदैर्घ्यम्), kind १ a number, २ text
vstart = 0
vlen = 0
vkind = 0
estart = 0
eend = 0
numbuf = B()
# १ when a session was started, ended or changed since the store was last written out
changed = 0
# the store written out as octets (dump), or octets to read back (undump): see below
fbuf = B()
flen = 0
# the start number undump found
fepoch = 0


# Size the store once. Safe to call again.
def init():
    global limit, cap, ready, cur
    if ready == 1:
        return 0
    if limit == 0:
        limit = 1
    if limit > 1024:
        limit = 1024
    if cap < 64:
        cap = 64
    if cap > 65535:
        cap = 65535
    n = limit * cap
    q = 0
    while q < n:
        store[q] = 0
        q += 1
    n = limit * 3
    q = 0
    while q < n:
        table[q] = 0
        q += 1
    q = 0
    while q < 8:
        numbuf[q] = 0
        q += 1
    cur = limit
    ready = 1
    return 0


# No session is in use (the start of each request)
def release():
    global cur
    init()
    cur = limit
    return 0


# Start a new, empty session and use it. Takes a free place, or the place of the session
# that has gone unused the longest. Returns the place; the serial number is in क्रमाङ्कः.
def new():
    global tick, serial, cur, evicted, changed
    init()
    p = limit
    q = 0
    while q < limit:
        if table[q * 3] == 0:
            p = q
            q = limit
        q += 1
    if p == limit:
        p = 0
        q = 1
        while q < limit:
            if table[(q * 3) + 1] < table[(p * 3) + 1]:
                p = q
            q += 1
        evicted += 1
    serial += 1
    tick += 1
    table[p * 3] = serial
    table[(p * 3) + 1] = tick
    table[(p * 3) + 2] = 0
    cur = p
    changed = 1
    return p


# Use the session in place प when its serial number is श. Returns १, or ० when that
# session is no longer kept (then no session is in use).
def open(p, s):
    global tick, cur
    init()
    cur = limit
    if s == 0:
        return 0
    if p < limit:
        if table[p * 3] == s:
            cur = p
            tick += 1
            table[(p * 3) + 1] = tick
            return 1
    return 0


# Forget the session in use and everything in it
def destroy():
    global cur, changed
    init()
    if cur < limit:
        table[cur * 3] = 0
        table[(cur * 3) + 2] = 0
        changed = 1
    cur = limit
    return 0


# How many sessions are kept
def count():
    init()
    n = 0
    q = 0
    while q < limit:
        if table[q * 3] != 0:
            n += 1
        q += 1
    return n


# Find the entry named कुञ्जी[० .. कुदै) in the session in use. An entry is: the name's
# length, the name, the kind, the value's length in two octets (high first), the value.
def seek(key: B, kn):
    global vstart, vlen, vkind, estart, eend
    init()
    vstart = 0
    vlen = 0
    vkind = 0
    if cur == limit:
        return 0
    base = cur * cap
    e = base + table[(cur * 3) + 2]
    p = base
    while p < e:
        n = store[p]
        k = store[(p + 1) + n]
        v = (store[(p + 2) + n] * 256) + store[(p + 3) + n]
        nx = ((p + 4) + n) + v
        ok = 0
        if n == kn:
            ok = 1
            j = 0
            while j < n:
                if store[(p + 1) + j] != key[j]:
                    ok = 0
                    j = n
                j += 1
        if ok == 1:
            estart = p
            eend = nx
            vstart = (p + 4) + n
            vlen = v
            vkind = k
            return 1
        p = nx
    return 0


# Take the entry named कुञ्जी out of the session in use. Returns १ if it was there.
def remove(key: B, kn):
    global changed
    if seek(key, kn) == 0:
        return 0
    base = cur * cap
    e = base + table[(cur * 3) + 2]
    d = eend - estart
    q = eend
    while q < e:
        store[q - d] = store[q]
        q += 1
    table[(cur * 3) + 2] = table[(cur * 3) + 2] - d
    changed = 1
    return 1


# Keep मानम्[० .. मानदै) under the name कुञ्जी in the session in use, in place of what was
# under that name. Returns १, or ० (and changes nothing) when there is no session in
# use, the name is empty or longer than २५५ octets, or the session has no room for it.
def put(key: B, kn, kind, val: B, vn):
    global changed
    init()
    if cur == limit:
        return 0
    if kn == 0:
        return 0
    if kn > 255:
        return 0
    if vn > 65535:
        return 0
    used = table[(cur * 3) + 2]
    old = 0
    if seek(key, kn) == 1:
        old = eend - estart
    need = (kn + 4) + vn
    if ((used - old) + need) > cap:
        return 0
    remove(key, kn)
    p = (cur * cap) + table[(cur * 3) + 2]
    store[p] = kn
    j = 0
    while j < kn:
        store[(p + 1) + j] = key[j]
        j += 1
    p = (p + 1) + kn
    store[p] = kind
    store[p + 1] = vn >> 8
    store[p + 2] = vn & 255
    j = 0
    while j < vn:
        store[(p + 3) + j] = val[j]
        j += 1
    table[(cur * 3) + 2] = table[(cur * 3) + 2] + need
    changed = 1
    return 1


# Keep a number under the name कुञ्जी
def putnum(key: B, kn, v):
    j = 0
    while j < 8:
        numbuf[j] = (v >> (j * 8)) & 255
        j += 1
    return put(key, kn, 1, numbuf, 8)


# The number kept under the name कुञ्जी; अभावे when there is none
def getnum(key: B, kn, absent):
    if seek(key, kn) == 0:
        return absent
    if vkind != 1:
        return absent
    v = 0
    j = 8
    while j > 0:
        j -= 1
        v = (v * 256) + store[vstart + j]
    return v


# The text kept under the name कुञ्जी into फलम्[० .. सीमा); returns its length there.
# मानप्रकारः is २ after this when there was such a text, even an empty one.
def gettext(key: B, kn, out: B, lim):
    global vkind
    if seek(key, kn) == 0:
        return 0
    if vkind != 2:
        vkind = 0
        return 0
    j = 0
    while j < vlen:
        if j == lim:
            return j
        out[j] = store[vstart + j]
        j += 1
    return j


# The store as octets, so that sessions can outlast the program. प्रवाहसेवा writes them to a
# file with a CRC-32 after them, and reads them back at the next start.
# "PRVSATR1", the number of places and their size (four octets each), the use counter, the
# last serial number and the start number (eight each), how many sessions follow (four),
# then for each its place (four), serial number and last use (eight each), its length
# (four) and its octets. Numbers are high octet first.

# v's low n octets, high first, at fbuf[p ..); returns the place after them
def wnum(p, v, n):
    j = 0
    while j < n:
        fbuf[p + j] = (v >> (((n - 1) - j) * 8)) & 255
        j += 1
    return p + n


# the n octets at fbuf[p ..) as a number, high first
def rnum(p, n):
    v = 0
    j = 0
    while j < n:
        v = (v << 8) + fbuf[p + j]
        j += 1
    return v


# Write every session into fbuf[० .. flen), with the start number e. changed is ० after.
def dump(e):
    global flen, changed
    init()
    q = 0
    while q < 8:
        fbuf[q] = (3553995695496516176 >> (q * 8)) & 255
        q += 1
    p = wnum(8, limit, 4)
    p = wnum(p, cap, 4)
    p = wnum(p, tick, 8)
    p = wnum(p, serial, 8)
    p = wnum(p, e, 8)
    p = wnum(p, count(), 4)
    q = 0
    while q < limit:
        s = table[q * 3]
        if s != 0:
            used = table[(q * 3) + 2]
            p = wnum(p, q, 4)
            p = wnum(p, s, 8)
            p = wnum(p, table[(q * 3) + 1], 8)
            p = wnum(p, used, 4)
            base = q * cap
            j = 0
            while j < used:
                fbuf[p] = store[base + j]
                p += 1
                j += 1
        q += 1
    flen = p
    changed = 0
    return p


# The longest dump this store can make
def dumpmax():
    init()
    return (limit * (cap + 24)) + 44


# Read the sessions in fbuf[० .. n), as dump wrote them, in place of every session kept
# now. Returns १ and sets fepoch; ० when they are not whole, or were written by a store
# with another number of places or another size (the store is then left as it was).
def undump(n):
    global tick, serial, cur, fepoch, changed
    init()
    if n < 44:
        return 0
    q = 0
    while q < 8:
        if fbuf[q] != ((3553995695496516176 >> (q * 8)) & 255):
            return 0
        q += 1
    if rnum(8, 4) != limit:
        return 0
    if rnum(12, 4) != cap:
        return 0
    k = rnum(40, 4)
    if k > limit:
        return 0
    # check every session before anything is changed
    p = 44
    j = 0
    while j < k:
        if (p + 24) > n:
            return 0
        if (rnum(p, 4) + 1) > limit:
            return 0
        if rnum(p + 4, 8) == 0:
            return 0
        used = rnum(p + 20, 4)
        if used > cap:
            return 0
        p = (p + 24) + used
        if p > n:
            return 0
        j += 1
    if p != n:
        return 0
    q = 0
    while q < (limit * 3):
        table[q] = 0
        q += 1
    tick = rnum(16, 8)
    serial = rnum(24, 8)
    fepoch = rnum(32, 8)
    p = 44
    j = 0
    while j < k:
        q = rnum(p, 4)
        used = rnum(p + 20, 4)
        table[q * 3] = rnum(p + 4, 8)
        table[(q * 3) + 1] = rnum(p + 12, 8)
        table[(q * 3) + 2] = used
        base = q * cap
        p += 24
        v = 0
        while v < used:
            store[base + v] = fbuf[p + v]
            v += 1
        p += used
        j += 1
    cur = limit
    changed = 0
    return 1
