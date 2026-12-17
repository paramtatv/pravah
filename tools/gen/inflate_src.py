from rt import B, W

ready = 0
# the result of the last विस्तारणम्: विस्तृतम्[० .. विफस्था)
out = B()
out_pos = 0
out_lim = 0
# after विस्तारणम्: ० the data was whole DEFLATE, १ it was not, २ the result would pass the limit
err = 0
inp_pos = 0
inp_end = 0
total_end = 0
tail = 0
bitbuf = 0
bitcnt = 0
# RFC 1951 §3.2.5: base value and extra bits of length codes 257..285 and distance codes 0..29
lbase = W()
lextra = W()
dbase = W()
dextra = W()
# a Huffman code as the number of codes of each length and the symbols in code order
lcount = W()
lsym = W()
dcount = W()
dsym = W()
lens = W()
offs = W()
order = W()


def setup():
    global ready
    if ready == 1:
        return 0
    i = 0
    while i < 352:
        lens[i] = 0
        lsym[i] = 0
        i += 1
    i = 0
    while i < 32:
        dsym[i] = 0
        lcount[i] = 0
        dcount[i] = 0
        offs[i] = 0
        i += 1
    # the order in which the code lengths of the code-length code are sent
    order[0] = 16
    order[1] = 17
    order[2] = 18
    order[3] = 0
    order[4] = 8
    order[5] = 7
    order[6] = 9
    order[7] = 6
    order[8] = 10
    order[9] = 5
    order[10] = 11
    order[11] = 4
    order[12] = 12
    order[13] = 3
    order[14] = 13
    order[15] = 2
    order[16] = 14
    order[17] = 1
    order[18] = 15
    base = 3
    i = 0
    while i < 28:
        e = 0
        if i > 7:
            e = i // 4 - 1
        lextra[i] = e
        lbase[i] = base
        base += 1 << e
        i += 1
    lextra[28] = 0
    lbase[28] = 258
    base = 1
    i = 0
    while i < 30:
        e = 0
        if i > 3:
            e = i // 2 - 1
        dextra[i] = e
        dbase[i] = base
        base += 1 << e
        i += 1
    ready = 1
    return 0


# Octet p of the input; past its end, the four octets 00 00 ff ff when तल्लम्बः is १
# (RFC 7692 §7.2.2), and after those a fault
def byte_at(src: B, p):
    global err
    if p < inp_end:
        return src[p]
    if tail == 1:
        q = p - inp_end
        if q < 2:
            return 0
        if q < 4:
            return 255
    err = 1
    return 0


# The next n bits, lowest first
def bits(src: B, n):
    global bitbuf, bitcnt, inp_pos
    while bitcnt < n:
        bitbuf += byte_at(src, inp_pos) << bitcnt
        inp_pos += 1
        bitcnt += 8
    v = bitbuf & ((1 << n) - 1)
    bitbuf = bitbuf >> n
    bitcnt -= n
    return v


def put(v):
    global err, out_pos
    if out_pos == out_lim:
        err = 2
        return 0
    out[out_pos] = v
    out_pos += 1
    return 0


# A canonical code from the lengths lens[base .. base+n) (RFC 1951 §3.2.2): how many
# codes have each length, and the symbols in the order of their codes. A code with
# more codes than its lengths allow is a fault; one with fewer is taken.
def construct(count: W, sym: W, base, n):
    global err
    l = 0
    while l < 16:
        count[l] = 0
        l += 1
    s = 0
    while s < n:
        count[lens[base + s]] += 1
        s += 1
    left = 1
    l = 1
    while l < 16:
        left = left * 2
        if count[l] > left:
            err = 1
            return 0
        left -= count[l]
        l += 1
    offs[1] = 0
    l = 1
    while l < 15:
        offs[l + 1] = offs[l] + count[l]
        l += 1
    s = 0
    while s < n:
        l = lens[base + s]
        if l != 0:
            sym[offs[l]] = s
            offs[l] += 1
        s += 1
    return 0


# One symbol, a bit at a time: codes of each length are consecutive numbers
def decode(src: B, count: W, sym: W):
    global err
    code = 0
    first = 0
    index = 0
    l = 1
    while l < 16:
        code += bits(src, 1)
        cnt = count[l]
        if code < first + cnt:
            return sym[index + code - first]
        index += cnt
        first = (first + cnt) * 2
        code = code * 2
        l += 1
    err = 1
    return 0


# A block's literals and repeats, to its end code
def codes(src: B):
    global err
    go = 1
    while go == 1:
        sym = decode(src, lcount, lsym)
        if err != 0:
            return 0
        if sym < 256:
            put(sym)
            if err != 0:
                return 0
        else:
            if sym == 256:
                return 0
            sym -= 257
            if sym > 28:
                err = 1
                return 0
            n = lbase[sym] + bits(src, lextra[sym])
            d = decode(src, dcount, dsym)
            if err != 0:
                return 0
            if d > 29:
                err = 1
                return 0
            d = dbase[d] + bits(src, dextra[d])
            if d > out_pos:
                err = 1
                return 0
            while n > 0:
                put(out[out_pos - d])
                if err != 0:
                    return 0
                n -= 1
    return 0


# A stored block: its length, the length's complement, then the octets
def stored(src: B):
    global bitbuf, bitcnt, inp_pos, err
    bitbuf = 0
    bitcnt = 0
    n = byte_at(src, inp_pos) + (byte_at(src, inp_pos + 1) << 8)
    c = byte_at(src, inp_pos + 2) + (byte_at(src, inp_pos + 3) << 8)
    inp_pos += 4
    if n + c != 65535:
        err = 1
        return 0
    i = 0
    while i < n:
        put(byte_at(src, inp_pos))
        if err != 0:
            return 0
        inp_pos += 1
        i += 1
    return 0


def fixed():
    i = 0
    while i < 288:
        v = 8
        if i > 143:
            v = 9
        if i > 255:
            v = 7
        if i > 279:
            v = 8
        lens[i] = v
        i += 1
    while i < 318:
        lens[i] = 5
        i += 1
    construct(lcount, lsym, 0, 288)
    construct(dcount, dsym, 288, 30)
    return 0


# A block in a code of its own: the code lengths, themselves coded (RFC 1951 §3.2.7)
def dynamic(src: B):
    global err
    nlen = bits(src, 5) + 257
    ndist = bits(src, 5) + 1
    ncode = bits(src, 4) + 4
    if nlen > 286:
        err = 1
        return 0
    if ndist > 30:
        err = 1
        return 0
    i = 0
    while i < 19:
        lens[i] = 0
        i += 1
    i = 0
    while i < ncode:
        lens[order[i]] = bits(src, 3)
        i += 1
    construct(lcount, lsym, 0, 19)
    if err != 0:
        return 0
    i = 0
    while i < nlen + ndist:
        sym = decode(src, lcount, lsym)
        if err != 0:
            return 0
        if sym < 16:
            lens[i] = sym
            i += 1
        else:
            v = 0
            if sym == 16:
                if i == 0:
                    err = 1
                    return 0
                v = lens[i - 1]
                r = 3 + bits(src, 2)
            else:
                if sym == 17:
                    r = 3 + bits(src, 3)
                else:
                    r = 11 + bits(src, 7)
            if i + r > nlen + ndist:
                err = 1
                return 0
            while r > 0:
                lens[i] = v
                i += 1
                r -= 1
    if lens[256] == 0:
        err = 1
        return 0
    construct(lcount, lsym, 0, nlen)
    if err != 0:
        return 0
    construct(dcount, dsym, nlen, ndist)
    return 0


# Inflate src[start .. end), followed by 00 00 ff ff when withtail is १. Ends at a final
# block, or where the input is used up between blocks. Returns the length of the result.
def inflate(src: B, start, end, limit, withtail):
    global err, inp_pos, inp_end, total_end, tail, bitbuf, bitcnt, out_pos, out_lim
    setup()
    err = 0
    inp_pos = start
    inp_end = end
    tail = withtail
    total_end = end + 4 * withtail
    bitbuf = 0
    bitcnt = 0
    out_pos = 0
    out_lim = limit
    last = 0
    while last == 0:
        if inp_pos == total_end:
            if bitcnt < 8:
                return out_pos
        last = bits(src, 1)
        t = bits(src, 2)
        if err != 0:
            return 0
        if t == 0:
            stored(src)
        else:
            if t == 1:
                fixed()
                codes(src)
            else:
                if t == 2:
                    dynamic(src)
                    if err == 0:
                        codes(src)
                else:
                    err = 1
        if err != 0:
            return 0
    return out_pos


# Octet k of the last result
def result_byte(k):
    if k < out_pos:
        return out[k]
    return 0
