from rt import B, W

ready = 0
# the result of the last सङ्कोचनम्: सङ्कुचितम्[० .. संफस्था)
out = B()
out_cap = 0
out_pos = 0
out_lim = 0
overflow = 0
bitbuf = 0
bitcnt = 0
# How hard to look for a repeat: the number of earlier places tried at each octet.
# Larger is smaller output and more instructions. ३२ is close to zlib's default level.
chain_limit = 32
lazy_limit = 16
nice_len = 128
# hash chains over the input: शिरांसि[h] is the last place with hash h (plus one), पूर्वस्थानानि the one before
head = W()
prev = W()
hshift = 0
hmask = 0
mdist = 0
crctab = W()
# RFC 1951 §3.2.5: base value and extra bits of length codes 257..285 and distance codes 0..29
lbase = W()
lextra = W()
dbase = W()
dextra = W()
lencode = W()
distcode = W()
# one block's literals and matches (distance * ५१२ + length, or the literal), and their counts
toks = W()
ntok = 0
extrabits = 0
lfreq = W()
dfreq = W()
blfreq = W()
llen = W()
lcode = W()
dlen = W()
dcode = W()
bllen = W()
blcode = W()
fllen = W()
flcode = W()
fdlen = W()
fdcode = W()
order = W()
# scratch for building a Huffman code
sorted_ = W()
nfreq = W()
parent = W()
depth = W()
numl = W()
nextc = W()
qleaf = 0
qint = 0
qnext = 0
qm = 0
rle_sym = W()
rle_ext = W()
nrle = 0
hlit_g = 0
hdist_g = 0


# Canonical Huffman codes from code lengths (RFC 1951 §3.2.2), stored bit-reversed
# so that बिन्दुलेखः can write them lowest bit first
def gen_codes(lens: W, codes: W, n):
    b = 0
    while b < 17:
        numl[b] = 0
        b += 1
    i = 0
    while i < n:
        numl[lens[i]] += 1
        i += 1
    numl[0] = 0
    code = 0
    b = 1
    while b < 16:
        code = (code + numl[b - 1]) * 2
        nextc[b] = code
        b += 1
    i = 0
    while i < n:
        ml = lens[i]
        if ml > 0:
            c = nextc[ml]
            nextc[ml] = c + 1
            r = 0
            j = 0
            while j < ml:
                r = (r * 2) + (c & 1)
                c = c >> 1
                j += 1
            codes[i] = r
        i += 1
    return 0


# Size the buffers and fill the tables, once
def setup():
    global ready
    if ready == 1:
        return 0
    k = 0
    while k < 32768:
        head[k] = 0
        prev[k] = 0
        if k < 16384:
            toks[k] = 0
        if k < 576:
            nfreq[k] = 0
            parent[k] = 0
            depth[k] = 0
        if k < 512:
            distcode[k] = 0
        if k < 320:
            rle_sym[k] = 0
            rle_ext[k] = 0
        if k < 288:
            lfreq[k] = 0
            llen[k] = 0
            lcode[k] = 0
            fllen[k] = 0
            flcode[k] = 0
            sorted_[k] = 0
        if k < 259:
            lencode[k] = 0
        if k < 256:
            crctab[k] = 0
        if k < 32:
            dfreq[k] = 0
            dlen[k] = 0
            dcode[k] = 0
            fdlen[k] = 0
            fdcode[k] = 0
            lbase[k] = 0
            lextra[k] = 0
            dbase[k] = 0
            dextra[k] = 0
            numl[k] = 0
            nextc[k] = 0
        if k < 19:
            blfreq[k] = 0
            bllen[k] = 0
            blcode[k] = 0
            order[k] = 0
        k += 1
    # CRC-32 (IEEE 802.3, reflected polynomial EDB88320) table
    n = 0
    while n < 256:
        c = n
        b = 0
        while b < 8:
            low = c & 1
            c = c >> 1
            if low == 1:
                c = (c + 3988292384) - (2 * (c & 3988292384))
            b += 1
        crctab[n] = c
        n += 1
    # length codes: ३..१० one each, then four codes for each count of extra bits, and २५८ alone
    c = 0
    while c < 29:
        if c < 8:
            lbase[c] = 3 + c
            lextra[c] = 0
        else:
            lextra[c] = (c - 4) // 4
            lbase[c] = lbase[c - 1] + (1 << lextra[c - 1])
        c += 1
    lbase[28] = 258
    lextra[28] = 0
    c = 0
    while c < 30:
        if c < 4:
            dbase[c] = 1 + c
            dextra[c] = 0
        else:
            dextra[c] = (c - 2) // 2
            dbase[c] = dbase[c - 1] + (1 << dextra[c - 1])
        c += 1
    # length -> its code; distance -> its code (distances past २५६ are looked up by (d-1) >> 7)
    c = 0
    while c < 29:
        x = lbase[c]
        e = lbase[c] + (1 << lextra[c])
        while x < e:
            if x < 259:
                lencode[x] = c
            x += 1
        c += 1
    lencode[258] = 28
    c = 0
    while c < 30:
        x = dbase[c]
        e = dbase[c] + (1 << dextra[c])
        while x < e:
            if x < 257:
                distcode[x] = c
                x += 1
            else:
                distcode[256 + ((x - 1) >> 7)] = c
                x += 128
        c += 1
    # the order in which code-length code lengths are sent (RFC 1951 §3.2.7)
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
    # the fixed code (RFC 1951 §3.2.6)
    k = 0
    while k < 288:
        fllen[k] = 8
        if k > 143:
            fllen[k] = 9
        if k > 255:
            fllen[k] = 7
        if k > 279:
            fllen[k] = 8
        k += 1
    k = 0
    while k < 30:
        fdlen[k] = 5
        k += 1
    gen_codes(fllen, flcode, 288)
    gen_codes(fdlen, fdcode, 30)
    ready = 1
    return 0


def put(v):
    global out_pos, overflow
    if out_pos < out_lim:
        out[out_pos] = v
        out_pos += 1
    else:
        overflow = 1
    return 0


# Write the low गणः bits of मानम्, lowest bit first
def bits(val, cnt):
    global bitbuf, bitcnt
    bitbuf = bitbuf + (val << bitcnt)
    bitcnt = bitcnt + cnt
    while bitcnt > 7:
        put(bitbuf & 255)
        bitbuf = bitbuf >> 8
        bitcnt = bitcnt - 8
    return 0


# The lighter of the next leaf and the next inner node (both queues are in order of weight)
def pick():
    global qleaf, qint
    leaf = 0
    if qleaf < qm:
        leaf = 1
        if qint < qnext:
            if nfreq[qint] < nfreq[qleaf]:
                leaf = 0
    if leaf == 1:
        qleaf += 1
        return qleaf - 1
    qint += 1
    return qint - 1


# Code lengths of at most मानसीमा bits for the symbols ०..दै-१ with the weights भाराः:
# a Huffman tree, then the lengths that are too long are shortened
def build_tree(freq: W, lens: W, n, maxbits):
    global qleaf, qint, qnext, qm
    # the symbols in use, lightest first
    m = 0
    i = 0
    while i < n:
        lens[i] = 0
        f = freq[i]
        if f > 0:
            j = m
            run = 1
            while run == 1:
                run = 0
                if j > 0:
                    if freq[sorted_[j - 1]] > f:
                        sorted_[j] = sorted_[j - 1]
                        j -= 1
                        run = 1
            sorted_[j] = i
            m += 1
        i += 1
    # a code needs two symbols
    if m == 0:
        lens[0] = 1
        lens[1] = 1
        return 0
    if m == 1:
        lens[sorted_[0]] = 1
        if sorted_[0] == 0:
            lens[1] = 1
        else:
            lens[0] = 1
        return 0
    i = 0
    while i < m:
        nfreq[i] = freq[sorted_[i]]
        i += 1
    qm = m
    qleaf = 0
    qint = m
    qnext = m
    root = (2 * m) - 2
    while qnext < (root + 1):
        a = pick()
        b = pick()
        nfreq[qnext] = nfreq[a] + nfreq[b]
        parent[a] = qnext
        parent[b] = qnext
        qnext += 1
    depth[root] = 0
    i = root
    while i > 0:
        i -= 1
        depth[i] = depth[parent[i]] + 1
    b = 0
    while b < 17:
        numl[b] = 0
        b += 1
    i = 0
    while i < m:
        d = depth[i]
        if d > maxbits:
            d = maxbits
        numl[d] += 1
        i += 1
    # make the lengths a full code again after the cut at मानसीमा
    total = 0
    b = maxbits
    while b > 0:
        total += numl[b] << (maxbits - b)
        b -= 1
    while total != (1 << maxbits):
        numl[maxbits] -= 1
        b = maxbits - 1
        run = 1
        while run == 1:
            run = 0
            if b > 0:
                if numl[b] > 0:
                    numl[b] -= 1
                    numl[b + 1] += 2
                else:
                    b -= 1
                    run = 1
        total -= 1
    # the heaviest symbols get the shortest codes
    j = m
    b = 1
    while b < (maxbits + 1):
        c = numl[b]
        while c > 0:
            j -= 1
            lens[sorted_[j]] = b
            c -= 1
        b += 1
    return 0


def dist_code(d):
    if d < 257:
        return distcode[d]
    return distcode[256 + ((d - 1) >> 7)]


def tok_lit(v):
    global ntok
    toks[ntok] = v
    ntok += 1
    lfreq[v] += 1
    return 0


# A match: ल octets (३..२५८) that repeat what was दू octets (१..३२७६८) back
def tok_match(l, d):
    global ntok, extrabits
    toks[ntok] = (d * 512) + l
    ntok += 1
    c = lencode[l]
    lfreq[257 + c] += 1
    extrabits += lextra[c]
    c = dist_code(d)
    dfreq[c] += 1
    extrabits += dextra[c]
    return 0


# code length number इ of the two codes laid end to end, as a dynamic block sends them
def cl(i):
    if i < hlit_g:
        return llen[i]
    return dlen[i - hlit_g]


def rle_emit(s, e):
    global nrle
    rle_sym[nrle] = s
    rle_ext[nrle] = e
    nrle += 1
    blfreq[s] += 1
    return 0


# Write the block gathered so far, in whichever of the fixed and the dynamic code is shorter
def flush_block(final):
    global ntok, extrabits, nrle, hlit_g, hdist_g
    lfreq[256] = 1
    build_tree(lfreq, llen, 286, 15)
    build_tree(dfreq, dlen, 30, 15)
    hlit = 286
    while llen[hlit - 1] == 0:
        hlit -= 1
    hdist = 30
    run = 1
    while run == 1:
        run = 0
        if hdist > 1:
            if dlen[hdist - 1] == 0:
                hdist -= 1
                run = 1
    hlit_g = hlit
    hdist_g = hdist
    # the code lengths, run-length coded with the symbols १६ १७ १८ (RFC 1951 §3.2.7)
    k = 0
    while k < 19:
        blfreq[k] = 0
        k += 1
    nrle = 0
    total = hlit + hdist
    i = 0
    while i < total:
        v = cl(i)
        cnt = 1
        run = 1
        while run == 1:
            run = 0
            if (i + cnt) < total:
                if cl(i + cnt) == v:
                    cnt += 1
                    run = 1
        i += cnt
        if v == 0:
            while cnt > 10:
                x = cnt
                if x > 138:
                    x = 138
                rle_emit(18, x - 11)
                cnt -= x
            if cnt > 2:
                rle_emit(17, cnt - 3)
                cnt = 0
            while cnt > 0:
                rle_emit(0, 0)
                cnt -= 1
        else:
            rle_emit(v, 0)
            cnt -= 1
            while cnt > 2:
                x = cnt
                if x > 6:
                    x = 6
                rle_emit(16, x - 3)
                cnt -= x
            while cnt > 0:
                rle_emit(v, 0)
                cnt -= 1
    build_tree(blfreq, bllen, 19, 7)
    hclen = 19
    run = 1
    while run == 1:
        run = 0
        if hclen > 4:
            if bllen[order[hclen - 1]] == 0:
                hclen -= 1
                run = 1
    # the cost in bits of each choice
    dyn = (14 + (3 * hclen)) + extrabits
    dyn += ((2 * blfreq[16]) + (3 * blfreq[17])) + (7 * blfreq[18])
    fix = extrabits
    k = 0
    while k < 286:
        dyn += lfreq[k] * llen[k]
        fix += lfreq[k] * fllen[k]
        if k < 30:
            dyn += dfreq[k] * dlen[k]
            fix += dfreq[k] * 5
        if k < 19:
            dyn += blfreq[k] * bllen[k]
        k += 1
    bits(final, 1)
    if dyn < fix:
        gen_codes(llen, lcode, 286)
        gen_codes(dlen, dcode, 30)
        gen_codes(bllen, blcode, 19)
        bits(2, 2)
        bits(hlit - 257, 5)
        bits(hdist - 1, 5)
        bits(hclen - 4, 4)
        k = 0
        while k < hclen:
            bits(bllen[order[k]], 3)
            k += 1
        k = 0
        while k < nrle:
            s = rle_sym[k]
            bits(blcode[s], bllen[s])
            if s == 16:
                bits(rle_ext[k], 2)
            if s == 17:
                bits(rle_ext[k], 3)
            if s == 18:
                bits(rle_ext[k], 7)
            k += 1
    else:
        bits(1, 2)
        k = 0
        while k < 288:
            llen[k] = fllen[k]
            lcode[k] = flcode[k]
            if k < 30:
                dlen[k] = fdlen[k]
                dcode[k] = fdcode[k]
            k += 1
    k = 0
    while k < ntok:
        t = toks[k]
        d = t >> 9
        l = t & 511
        if d == 0:
            bits(lcode[l], llen[l])
        else:
            c = lencode[l]
            bits(lcode[257 + c], llen[257 + c])
            if lextra[c] > 0:
                bits(l - lbase[c], lextra[c])
            c = dist_code(d)
            bits(dcode[c], dlen[c])
            if dextra[c] > 0:
                bits(d - dbase[c], dextra[c])
        k += 1
    bits(lcode[256], llen[256])
    ntok = 0
    extrabits = 0
    k = 0
    while k < 288:
        lfreq[k] = 0
        if k < 32:
            dfreq[k] = 0
        k += 1
    return 0


def hash3(src: B, pos):
    x = (src[pos] + (src[pos + 1] << 8)) + (src[pos + 2] << 16)
    return ((x * 2654435761) >> hshift) & hmask


# The longest repeat of मूलम्[स्था ..) among the earlier places with hash ह; its distance is left in युग्मदूरी.
# ० when there is none worth a match.
def longest(src: B, pos, n, h):
    global mdist
    limit = n - pos
    if limit > 258:
        limit = 258
    best = 2
    mdist = 0
    cand = head[h]
    chain = chain_limit
    run = 1
    while run == 1:
        run = 0
        if cand > 0:
            if chain > 0:
                p = cand - 1
                d = pos - p
                if d < 32769:
                    # a longer match must agree at the octet that would make it longer
                    if src[p + best] == src[pos + best]:
                        k = 0
                        go = 1
                        while go == 1:
                            go = 0
                            if k < limit:
                                if src[p + k] == src[pos + k]:
                                    k += 1
                                    go = 1
                        if k > best:
                            best = k
                            mdist = d
                    cand = prev[p & 32767]
                    chain -= 1
                    run = 1
                    if best > (nice_len - 1):
                        run = 0
                    if best == limit:
                        run = 0
    if best < 3:
        return 0
    if best == 3:
        if mdist > 4096:
            return 0
    return best


# CRC-32 of मूलम्[० .. दै)
def crc32(src: B, n):
    setup()
    crc = 4294967295
    i = 0
    while i < n:
        x = crc & 255
        y = src[i]
        x = (x + y) - (2 * (x & y))
        x = crctab[x]
        y = crc >> 8
        crc = (x + y) - (2 * (x & y))
        i += 1
    return 4294967295 - crc


# Octet क of the last result
def result_byte(k):
    if k < out_pos:
        return out[k]
    return 0


# gzip मूलम्[० .. दै). Returns the length of the result, or ० when it would
# reach सीमा octets: pass the input length to keep only a real saving.
def compress(src: B, n, limit):
    global out_cap, out_pos, out_lim, overflow, bitbuf, bitcnt, hshift, hmask, ntok, extrabits
    setup()
    while out_cap < limit:
        out[out_cap] = 0
        out_cap += 1
    out_pos = 0
    out_lim = limit
    overflow = 0
    bitbuf = 0
    bitcnt = 0
    # a hash table no larger than the input needs
    hb = 15
    if n < 16384:
        hb = 12
    if n < 2048:
        hb = 9
    hshift = 32 - hb
    hmask = (1 << hb) - 1
    k = 0
    while k < (hmask + 1):
        head[k] = 0
        k += 1
    k = 0
    while k < 288:
        lfreq[k] = 0
        if k < 32:
            dfreq[k] = 0
        k += 1
    ntok = 0
    extrabits = 0
    # gzip header: magic 1f 8b, method 8 (deflate), no flags, no time, no extra flags, OS unknown
    put(31)
    put(139)
    put(8)
    put(0)
    put(0)
    put(0)
    put(0)
    put(0)
    put(0)
    put(255)
    # At each octet: find the longest repeat, but hold it back one step, and
    # use the repeat found at the next octet instead when that one is longer.
    i = 0
    have = 0
    plen = 0
    pdist = 0
    while i < n:
        if overflow == 1:
            return 0
        cur = 0
        cdist = 0
        if (i + 2) < n:
            h = hash3(src, i)
            if plen < lazy_limit:
                cur = longest(src, i, n, h)
                cdist = mdist
            prev[i & 32767] = head[h]
            head[h] = i + 1
        done = 0
        if have == 1:
            if plen > 2:
                if cur < (plen + 1):
                    tok_match(plen, pdist)
                    j = i + 1
                    e = (i + plen) - 1
                    while j < e:
                        if (j + 2) < n:
                            h = hash3(src, j)
                            prev[j & 32767] = head[h]
                            head[h] = j + 1
                        j += 1
                    i = e
                    have = 0
                    plen = 0
                    done = 1
            if done == 0:
                tok_lit(src[i - 1])
        if done == 0:
            have = 1
            plen = cur
            pdist = cdist
            i += 1
        if ntok > 16383:
            flush_block(0)
    if have == 1:
        tok_lit(src[n - 1])
    flush_block(1)
    if bitcnt > 0:
        put(bitbuf & 255)
    # trailer: CRC-32 and input length, each four octets, lowest first
    crc = crc32(src, n)
    put(crc & 255)
    put((crc >> 8) & 255)
    put((crc >> 16) & 255)
    put((crc >> 24) & 255)
    put(n & 255)
    put((n >> 8) & 255)
    put((n >> 16) & 255)
    put((n >> 24) & 255)
    if overflow == 1:
        return 0
    return out_pos
