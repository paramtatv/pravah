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
    global tick, serial, cur, evicted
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
    global cur
    init()
    if cur < limit:
        table[cur * 3] = 0
        table[(cur * 3) + 2] = 0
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
    return 1


# Keep मानम्[० .. मानदै) under the name कुञ्जी in the session in use, in place of what was
# under that name. Returns १, or ० (and changes nothing) when there is no session in
# use, the name is empty or longer than २५५ octets, or the session has no room for it.
def put(key: B, kn, kind, val: B, vn):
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
