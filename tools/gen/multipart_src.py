from rt import B, W

# what the last अन्वेषणम् found: the part's content is मूलम्[खण्डारम्भः .. खण्डान्तः),
# its file name मूलम्[पत्रनामारम्भः .. पत्रनामान्तः) (both ० when the part is not a file),
# its own Content-Type मूलम्[प्रकारारम्भः .. प्रकारान्तः) (both ० when it has none)
pstart = 0
pend = 0
fstart = 0
fend = 0
tstart = 0
tend = 0
# १ when the file name came as filename*=UTF-8''... (it is then percent-encoded), २ when it
# came as filename*=ISO-8859-1''... (percent-encoded, one octet to a character)
fenc = 0
# a quoted parameter found by गुणान्वेषणम्
qs = 0
qe = 0


def lower(c):
    if c > 64:
        if c < 91:
            return c + 32
    return c


# Does मूलम्[स्था .. अन्त्यः) start with the lower-case ASCII octets packed in शब्दः (first
# octet lowest), in any case? Returns the place after them, ० if not.
def starts(src: B, pos, e, w):
    q = pos
    x = w
    while x > 0:
        if q < e:
            if lower(src[q]) != (x & 255):
                return 0
        else:
            return 0
        q += 1
        x = x >> 8
    return q


# The place after the line feed that ends the line at स्था, or अन्त्यः + १ when there is none
def eol(src: B, pos, e):
    p = pos
    while p < e:
        if src[p] == 10:
            return p + 1
        p += 1
    return e + 1


# The first "--" सीमा at or after स्था that starts a line (the body starts at आ), or
# अन्त्यः + १ when there is none
def delim(src: B, start, pos, e, bnd: B, bn):
    q = pos
    while ((q + bn) + 1) < e:
        ok = 0
        if src[q] == 45:
            if src[q + 1] == 45:
                ok = 1
        if ok == 1:
            if q > start:
                if src[q - 1] != 10:
                    ok = 0
        if ok == 1:
            j = 0
            while j < bn:
                if src[(q + 2) + j] != bnd[j]:
                    ok = 0
                    j = bn
                j += 1
        if ok == 1:
            return q
        q += 1
    return e + 1


# Find the parameter named by शब्दः (packed, lower case) in the header line मूलम्[स्था .. अन्त्यः):
# ; name="value". Sets गुणारम्भः and गुणान्तः to the value and returns १, or returns ०.
def param(src: B, pos, e, w):
    global qs, qe
    q = pos
    while q < e:
        r = starts(src, q, e, w)
        ok = 0
        if r > 0:
            if q > pos:
                c = src[q - 1]
                if c == 59:
                    ok = 1
                if c == 32:
                    ok = 1
                if c == 9:
                    ok = 1
        if ok == 1:
            ok = 0
            if (r + 1) < e:
                if src[r] == 61:
                    if src[r + 1] == 34:
                        ok = 1
        if ok == 1:
            qs = r + 2
            x = qs
            while x < e:
                if src[x] == 34:
                    qe = x
                    return 1
                x += 1
            return 0
        q += 1
    return 0


# Find filename*=<charset>'<language>'<percent-encoded name> (RFC 8187) in the header line
# मूलम्[स्था .. अन्त्यः). Sets गुणारम्भः and गुणान्तः to the encoded name and returns १ for
# UTF-8, २ for ISO-8859-1 (the two RFC 8187 asks for), ० otherwise.
def extname(src: B, pos, e):
    global qs, qe
    q = pos
    while q < e:
        r = starts(src, q, e, 7308604897068083558)
        ok = 0
        if r > 0:
            if q > pos:
                c = src[q - 1]
                if c == 59:
                    ok = 1
                if c == 32:
                    ok = 1
                if c == 9:
                    ok = 1
        if ok == 1:
            ok = 0
            if (r + 1) < e:
                if src[r] == 42:
                    if src[r + 1] == 61:
                        ok = 1
        if ok == 1:
            x = r + 2
            # the value runs to the next ";" or the end of the line; quotes around it are dropped
            y = x
            run = 1
            while run == 1:
                run = 0
                if y < e:
                    if src[y] != 59:
                        y += 1
                        run = 1
            run = 1
            while run == 1:
                run = 0
                if y > x:
                    c = src[y - 1]
                    if c == 32:
                        y -= 1
                        run = 1
                    if c == 9:
                        y -= 1
                        run = 1
            if (y - x) > 1:
                if src[x] == 34:
                    if src[y - 1] == 34:
                        x += 1
                        y -= 1
            cs = 1
            z = starts(src, x, y, 43122233341045)
            if z == 0:
                cs = 2
                z = starts(src, x, y, 4122262847859159913)
                if z > 0:
                    z = starts(src, z, y, 2568493)
            if z == 0:
                return 0
            x = z
            # the language, which may be empty, up to the second "'"
            while x < y:
                if src[x] == 39:
                    qs = x + 1
                    qe = y
                    return cs
                x += 1
            return 0
        q += 1
    return 0


def same(src: B, start, e, key: B, kn):
    if (e - start) != kn:
        return 0
    j = 0
    while j < kn:
        if src[start + j] != key[j]:
            return 0
        j += 1
    return 1


# Find the part named कुञ्जी[० .. कुदै), or by its other spelling अपरम्[० .. अपरदै), in the
# multipart/form-data body मूलम्[आ .. अन्त्यः) whose boundary is सीमा[० .. सीदै). Returns १
# and describes the first such part in the globals above, or returns ०. A body that is
# cut short has no parts after the cut.
def find(src: B, start, e, bnd: B, bn, key: B, kn, alt: B, an):
    global pstart, pend, fstart, fend, tstart, tend, fenc
    fenc = 0
    pstart = 0
    pend = 0
    fstart = 0
    fend = 0
    tstart = 0
    tend = 0
    if bn == 0:
        return 0
    q = delim(src, start, start, e, bnd, bn)
    while q < e:
        p = (q + 2) + bn
        # "--" after the boundary closes the body
        if (p + 1) < e:
            if src[p] == 45:
                if src[p + 1] == 45:
                    return 0
        p = eol(src, p, e)
        if p > e:
            return 0
        # the part's header lines, up to the empty one
        named = 0
        ns = 0
        ne = 0
        fs = 0
        fe = 0
        fx = 0
        ts = 0
        te = 0
        run = 1
        while run == 1:
            run = 0
            le = eol(src, p, e)
            if le > e:
                return 0
            ce = le - 1
            if ce > p:
                if src[ce - 1] == 13:
                    ce -= 1
            if ce > p:
                run = 1
                # "content-" then "disposition:" or "type:"
                h = starts(src, p, ce, 3275364211029340003)
                if h > 0:
                    d = starts(src, h, ce, 8388362703419435364)
                    if d > 0:
                        d = starts(src, d, ce, 980316009)
                    if d > 0:
                        if param(src, d, ce, 1701667182) == 1:
                            named = 1
                            ns = qs
                            ne = qe
                        if param(src, d, ce, 7308604897068083558) == 1:
                            if fx == 0:
                                fs = qs
                                fe = qe
                        # filename*= is preferred to filename= when both are sent
                        cs = extname(src, d, ce)
                        if cs > 0:
                            fs = qs
                            fe = qe
                            fx = cs
                    d = starts(src, h, ce, 250809973108)
                    if d > 0:
                        ts = d
                        skip = 1
                        while skip == 1:
                            skip = 0
                            if ts < ce:
                                if src[ts] == 32:
                                    ts += 1
                                    skip = 1
                        te = ce
            p = le
        # the content runs to the line break before the next boundary
        q = delim(src, start, p, e, bnd, bn)
        if q > e:
            return 0
        ce = q
        if ce > p:
            if src[ce - 1] == 10:
                ce -= 1
                if ce > p:
                    if src[ce - 1] == 13:
                        ce -= 1
        if named == 1:
            hit = same(src, ns, ne, key, kn)
            if hit == 0:
                hit = same(src, ns, ne, alt, an)
            if hit == 1:
                pstart = p
                pend = ce
                fstart = fs
                fend = fe
                fenc = fx
                tstart = ts
                tend = te
                return 1
    return 0


# ---- a multipart body that arrives in pieces ----
# Each reader has its own state, so several bodies can be read at once, a piece of one
# and then a piece of another. स्रुतसीमा readers (१ .. ६४; set before the first use).
scap = 8
sready = 0
# the reader in use, and where its header buffer and its delimiter lie
scur = 0
# twenty-four words a reader: the scalars below, kept while another reader is in use
stab = W()
# २०४८ octets a reader: the header lines of the part being read
shbuf = B()
# २५६ octets a reader: CR LF "--" and the boundary
sdel = B()
# state: ० before the first boundary, १ just after a boundary, २ in a part's header lines,
# ३ in a part's content, ४ after the closing boundary or an error
sst = 0
sm = 0
scarry = 0
sbs = 0
spos = 0
srun = 0
spend = 0
shl = 0
sll = 0
sdn = 0
# the content an event २ carries: स्रुतमूलम् ० मूलम्[स्रुतारम्भः .. + स्रुतदैर्घ्यम्) of the piece,
# १ the first स्रुतदैर्घ्यम् octets of the delimiter (they were content after all)
dsrc = 0
dstart = 0
dlen = 0
# the part's field name, file name and Content-Type, in its header buffer
sns = 0
sne = 0
sfs = 0
sfe = 0
sfx = 0
sts = 0
ste = 0
snamed = 0


def sinit():
    global scap, sready
    if sready == 1:
        return 0
    if scap == 0:
        scap = 1
    if scap > 64:
        scap = 64
    n = scap * 2048
    q = 0
    while q < n:
        shbuf[q] = 0
        q += 1
    n = scap * 256
    q = 0
    while q < n:
        sdel[q] = 0
        q += 1
    n = scap * 24
    q = 0
    while q < n:
        stab[q] = 0
        q += 1
    sready = 1
    return 0


# Use reader क (० .. स्रुतसीमा - १): the one in use is put away and that one taken up
def suse(c):
    global scur, sst, sm, scarry, sbs, spos, srun, spend, shl, sll, sdn, dsrc, dstart, dlen, sns, sne, sfs, sfe, sfx, sts, ste, snamed
    sinit()
    if c == scur:
        return 0
    if c > (scap - 1):
        return 0
    b = scur * 24
    stab[b] = sst
    stab[b + 1] = sm
    stab[b + 2] = scarry
    stab[b + 3] = sbs
    stab[b + 4] = spos
    stab[b + 5] = srun
    stab[b + 6] = spend
    stab[b + 7] = shl
    stab[b + 8] = sll
    stab[b + 9] = sdn
    stab[b + 10] = dsrc
    stab[b + 11] = dstart
    stab[b + 12] = dlen
    stab[b + 13] = sns
    stab[b + 14] = sne
    stab[b + 15] = sfs
    stab[b + 16] = sfe
    stab[b + 17] = sfx
    stab[b + 18] = sts
    stab[b + 19] = ste
    stab[b + 20] = snamed
    scur = c
    b = c * 24
    sst = stab[b]
    sm = stab[b + 1]
    scarry = stab[b + 2]
    sbs = stab[b + 3]
    spos = stab[b + 4]
    srun = stab[b + 5]
    spend = stab[b + 6]
    shl = stab[b + 7]
    sll = stab[b + 8]
    sdn = stab[b + 9]
    dsrc = stab[b + 10]
    dstart = stab[b + 11]
    dlen = stab[b + 12]
    sns = stab[b + 13]
    sne = stab[b + 14]
    sfs = stab[b + 15]
    sfe = stab[b + 16]
    sfx = stab[b + 17]
    sts = stab[b + 18]
    ste = stab[b + 19]
    snamed = stab[b + 20]
    return 1


# Start reading a body whose boundary is सीमा[० .. सीदै) with the reader in use. Returns १,
# or ० for a boundary that is empty, longer than २०० octets, or holds a line break.
def sbegin(bnd: B, bn):
    global sst, sm, scarry, sbs, spos, srun, spend, shl, sll, sdn, dlen, snamed
    sinit()
    sst = 4
    spend = 0
    dlen = 0
    snamed = 0
    if bn == 0:
        return 0
    if bn > 200:
        return 0
    d = scur * 256
    sdel[d] = 13
    sdel[d + 1] = 10
    sdel[d + 2] = 45
    sdel[d + 3] = 45
    j = 0
    while j < bn:
        c = bnd[j]
        if c == 13:
            return 0
        if c == 10:
            return 0
        sdel[(d + 4) + j] = c
        j += 1
    sdn = bn + 4
    # the first boundary needs no line break before it: take one as read
    sst = 0
    sm = 2
    scarry = 2
    sbs = 0
    spos = 0
    srun = 0
    shl = 0
    sll = 0
    return 1


# The next piece of the body starts at मूलम्[आ]
def spiece(start):
    global spos, srun
    spos = start
    srun = start
    return 0


# Read the part's header lines, now complete in the header buffer
def sheads():
    global sns, sne, sfs, sfe, sfx, sts, ste, snamed
    sns = 0
    sne = 0
    sfs = 0
    sfe = 0
    sfx = 0
    sts = 0
    ste = 0
    snamed = 0
    hb = scur * 2048
    e = hb + shl
    p = hb
    while p < e:
        le = eol(shbuf, p, e)
        if le > e:
            le = e
        ce = le
        if ce > p:
            if shbuf[ce - 1] == 10:
                ce -= 1
        if ce > p:
            if shbuf[ce - 1] == 13:
                ce -= 1
        if ce > p:
            h = starts(shbuf, p, ce, 3275364211029340003)
            if h > 0:
                d = starts(shbuf, h, ce, 8388362703419435364)
                if d > 0:
                    d = starts(shbuf, d, ce, 980316009)
                if d > 0:
                    if param(shbuf, d, ce, 1701667182) == 1:
                        snamed = 1
                        sns = qs
                        sne = qe
                    if param(shbuf, d, ce, 7308604897068083558) == 1:
                        if sfx == 0:
                            sfs = qs
                            sfe = qe
                    cs = extname(shbuf, d, ce)
                    if cs > 0:
                        sfs = qs
                        sfe = qe
                        sfx = cs
                d = starts(shbuf, h, ce, 250809973108)
                if d > 0:
                    sts = d
                    skip = 1
                    while skip == 1:
                        skip = 0
                        if sts < ce:
                            if shbuf[sts] == 32:
                                sts += 1
                                skip = 1
                    ste = ce
        if le == p:
            p = e
        else:
            p = le
    return 0


# What comes next in the piece मूलम्[.. अन्त्यः) given with स्रुतखण्डः:
#   ० nothing more in this piece    १ a part begins (its names can be read)
#   २ some of the part's content (see स्रुतमूलम्)    ३ the part ends
#   ४ the body's closing boundary    ५ the body cannot be read (a part's header lines
#   are longer than २०४८ octets)
# Call it until it returns ०, then again with the next piece.
def snext(src: B, e):
    global sst, sm, scarry, sbs, spos, srun, spend, shl, sll, dsrc, dstart, dlen
    dlen = 0
    if spend == 3:
        spend = 0
        return 3
    d = scur * 256
    hb = scur * 2048
    while spos < e:
        if sst == 4:
            spos = e
            return 0
        c = src[spos]
        if sst == 1:
            spos += 1
            if sbs == 0:
                if c == 45:
                    sbs = 1
                else:
                    sbs = 2
            else:
                if sbs == 1:
                    if c == 45:
                        sst = 4
                        return 4
                    sbs = 2
            if c == 10:
                sst = 2
                shl = 0
                sll = 0
        else:
            if sst == 2:
                spos += 1
                if shl > 2047:
                    sst = 4
                    return 5
                shbuf[hb + shl] = c
                shl += 1
                if c == 10:
                    if sll == 0:
                        sheads()
                        sst = 3
                        sm = 0
                        scarry = 0
                        srun = spos
                        return 1
                    sll = 0
                else:
                    if c != 13:
                        sll += 1
            else:
                # ० or ३: looking for the delimiter
                if c == sdel[d + sm]:
                    sm += 1
                    spos += 1
                    if sm == sdn:
                        dend = spos - (sdn - scarry)
                        sm = 0
                        scarry = 0
                        sbs = 0
                        if sst == 3:
                            sst = 1
                            if dend > srun:
                                spend = 3
                                dsrc = 0
                                dstart = srun
                                dlen = dend - srun
                                return 2
                            return 3
                        sst = 1
                else:
                    if sm == 0:
                        spos += 1
                    else:
                        # what looked like the delimiter was content: this octet is looked at again
                        k = scarry
                        sm = 0
                        scarry = 0
                        if k > 0:
                            if sst == 3:
                                dsrc = 1
                                dstart = 0
                                dlen = k
                                return 2
    # the piece is used up; the octets matched so far wait for the next piece
    if sst == 0:
        scarry = sm
        return 0
    if sst == 3:
        dend = e - (sm - scarry)
        scarry = sm
        if dend > srun:
            dsrc = 0
            dstart = srun
            dlen = dend - srun
            srun = e
            return 2
    return 0


# Octet क्र of the content the last event २ carried
def sdata(src: B, i):
    if i < dlen:
        if dsrc == 1:
            return sdel[(scur * 256) + i]
        return src[dstart + i]
    return 0


# Is the part's field name कुञ्जी[० .. कुदै), or अपरम्[० .. अपरदै)?
def snameis(key: B, kn, alt: B, an):
    if snamed == 0:
        return 0
    if same(shbuf, sns, sne, key, kn) == 1:
        return 1
    return same(shbuf, sns, sne, alt, an)


# Copy शीर्षपात्रम्[आ .. अन्त्यः) into फलम्[० .. फसीमा); with कूटम् १, decoding %HH (० when
# broken); with कूटम् २ also, and each octet from १२८ up (ISO-8859-1) becomes two of UTF-8
def scopy(start, e, out: B, lim, enc):
    j = 0
    p = start
    while p < e:
        if j == lim:
            return j
        c = shbuf[p]
        p += 1
        if enc > 0:
            if c == 37:
                if (p + 1) < e:
                    a = shex(shbuf[p])
                    b = shex(shbuf[p + 1])
                    if a == 16:
                        return 0
                    if b == 16:
                        return 0
                    c = (a * 16) + b
                    p += 2
                else:
                    return 0
        if enc == 2:
            if c > 127:
                if j + 1 == lim:
                    return j
                out[j] = 192 + (c >> 6)
                j += 1
                c = 128 + (c & 63)
        out[j] = c
        j += 1
    return j


def shex(c):
    if c > 47:
        if c < 58:
            return c - 48
    x = lower(c)
    if x > 96:
        if x < 103:
            return x - 87
    return 16


# The part's field name, as sent, into फलम्; returns its length
def sname(out: B, lim):
    return scopy(sns, sne, out, lim, 0)


# The part's file name into फलम् (decoded when it came as filename*=); ० when it is not a file
def sfname(out: B, lim):
    return scopy(sfs, sfe, out, lim, sfx)


# १ when the part is a file (it has a file name that is not empty)
def sisfile():
    if sfe > sfs:
        return 1
    return 0


# The part's own Content-Type into फलम्; returns its length (० when it has none)
def stype(out: B, lim):
    return scopy(sts, ste, out, lim, 0)
