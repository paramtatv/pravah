from rt import B, W

# what the last अन्वेषणम् found: the value is मूलम्[मानारम्भः .. मानान्तः)
# मानप्रकारः: ० none  १ text  २ number  ३ object  ४ list  ५ true  ६ false  ७ null
vstart = 0
vend = 0
vtype = 0
# a member name written with escapes is decoded here before it is compared
keybuf = B()
keycap = 0
# what the last number read was: ऋणम् १ when it was below zero; सङ्ख्यास्थितिः ० not a
# number (or too large), १ read exactly, २ digits were dropped to fit
neg = 0
numok = 0


# the first place at or after स्था that is not white space
def ws(src: B, pos, e):
    p = pos
    run = 1
    while run == 1:
        run = 0
        if p < e:
            c = src[p]
            sp = 0
            if c == 32:
                sp = 1
            if c == 9:
                sp = 1
            if c == 10:
                sp = 1
            if c == 13:
                sp = 1
            if sp == 1:
                p += 1
                run = 1
    return p


# स्था is at a text's opening quote. Returns the place after its closing quote,
# or अन्त्यः + १ when the text does not end.
def skip_string(src: B, pos, e):
    p = pos + 1
    while p < e:
        c = src[p]
        if c == 34:
            return p + 1
        if c == 92:
            p += 1
        p += 1
    return e + 1


# The place after the value that starts at स्था, or अन्त्यः + १ when it does not end.
# Nesting is counted, not checked: this finds values, it does not validate them.
def skip_value(src: B, pos, e):
    p = pos
    if p < e:
        c = src[p]
    else:
        return e + 1
    if c == 34:
        return skip_string(src, p, e)
    nest = 0
    if c == 123:
        nest = 1
    if c == 91:
        nest = 1
    if nest == 1:
        depth = 0
        while p < e:
            c = src[p]
            if c == 34:
                p = skip_string(src, p, e)
            else:
                if c == 123:
                    depth += 1
                if c == 91:
                    depth += 1
                if c == 125:
                    depth -= 1
                if c == 93:
                    depth -= 1
                p += 1
                if depth == 0:
                    return p
        return e + 1
    # a number, true, false or null: up to the next comma, bracket or white space
    run = 1
    while run == 1:
        run = 0
        if p < e:
            c = src[p]
            stop = 0
            if c == 44:
                stop = 1
            if c == 125:
                stop = 1
            if c == 93:
                stop = 1
            if c < 33:
                stop = 1
            if stop == 0:
                p += 1
                run = 1
    if p == pos:
        return e + 1
    return p


def hexval(c):
    if c > 47:
        if c < 58:
            return c - 48
    if c > 64:
        if c < 71:
            return c - 55
    if c > 96:
        if c < 103:
            return c - 87
    return 0


def hex4(src: B, p):
    a = (hexval(src[p]) << 12) + (hexval(src[p + 1]) << 8)
    return (a + (hexval(src[p + 2]) << 4)) + hexval(src[p + 3])


# The text value at मूलम्[आ .. अन्त्यः) (its quotes included), with escapes undone, as UTF-8
# into फलम्[० .. सीमा). Returns its length; what does not fit is dropped.
def text(src: B, start, e, out: B, cap):
    n = 0
    p = start + 1
    last = e - 1
    while p < last:
        c = src[p]
        p += 1
        u = c
        if c == 92:
            if p < last:
                c = src[p]
                p += 1
                u = c
                if c == 98:
                    u = 8
                if c == 102:
                    u = 12
                if c == 110:
                    u = 10
                if c == 114:
                    u = 13
                if c == 116:
                    u = 9
                if c == 117:
                    u = 65533
                    if (p + 3) < last:
                        u = hex4(src, p)
                        p += 4
                        # a high surrogate takes the low one that follows it
                        if u > 55295:
                            if u < 56320:
                                lo = 0
                                if (p + 5) < last:
                                    if src[p] == 92:
                                        if src[p + 1] == 117:
                                            lo = hex4(src, p + 2)
                                ok = 0
                                if lo > 56319:
                                    if lo < 57344:
                                        ok = 1
                                if ok == 1:
                                    u = (65536 + ((u - 55296) << 10)) + (lo - 56320)
                                    p += 6
                                else:
                                    u = 65533
                        if u > 56319:
                            if u < 57344:
                                u = 65533
                    else:
                        p = last
                # one code point as UTF-8
                if u < 128:
                    if n < cap:
                        out[n] = u
                        n += 1
                else:
                    if u < 2048:
                        if (n + 1) < cap:
                            out[n] = 192 + (u >> 6)
                            out[n + 1] = 128 + (u & 63)
                            n += 2
                    else:
                        if u < 65536:
                            if (n + 2) < cap:
                                out[n] = 224 + (u >> 12)
                                out[n + 1] = 128 + ((u >> 6) & 63)
                                out[n + 2] = 128 + (u & 63)
                                n += 3
                        else:
                            if (n + 3) < cap:
                                out[n] = 240 + (u >> 18)
                                out[n + 1] = 128 + ((u >> 12) & 63)
                                out[n + 2] = 128 + ((u >> 6) & 63)
                                out[n + 3] = 128 + (u & 63)
                                n += 4
        else:
            if n < cap:
                out[n] = c
                n += 1
    return n


# The kind of the value whose first octet is व (see मानप्रकारः)
def kind(c):
    if c == 34:
        return 1
    if c == 123:
        return 3
    if c == 91:
        return 4
    if c == 116:
        return 5
    if c == 102:
        return 6
    if c == 110:
        return 7
    return 2


# Find the member named कुञ्जी[० .. कुदै) of the object at मूलम्[आ .. अन्त्यः), at its top level.
# A name written with escapes (\u0915 ...) is decoded before it is compared.
# Returns its मानप्रकारः, ० when absent or when the text is not an object.
def find(src: B, start, e, key: B, kn):
    global vstart, vend, vtype, keycap
    while keycap < 256:
        keybuf[keycap] = 0
        keycap += 1
    vtype = 0
    vstart = 0
    vend = 0
    p = ws(src, start, e)
    if p < e:
        c = src[p]
    else:
        return 0
    if c != 123:
        return 0
    p += 1
    while p < e:
        p = ws(src, p, e)
        if p < e:
            c = src[p]
        else:
            return 0
        if c != 34:
            return 0
        ks = p + 1
        q = skip_string(src, p, e)
        if q > e:
            return 0
        ke = q - 1
        p = ws(src, q, e)
        if p < e:
            c = src[p]
        else:
            return 0
        if c != 58:
            return 0
        p = ws(src, p + 1, e)
        vs = p
        ve = skip_value(src, p, e)
        if ve > e:
            return 0
        esc = 0
        j = ks
        while j < ke:
            if src[j] == 92:
                esc = 1
            j += 1
        same = 0
        if esc == 1:
            if text(src, ks - 1, ke + 1, keybuf, 256) == kn:
                same = 1
                j = 0
                while j < kn:
                    if keybuf[j] != key[j]:
                        same = 0
                    j += 1
        else:
            if (ke - ks) == kn:
                same = 1
                j = 0
                while j < kn:
                    if src[ks + j] != key[j]:
                        same = 0
                    j += 1
        if same == 1:
            vstart = vs
            vend = ve
            vtype = kind(src[vs])
            return vtype
        p = ws(src, ve, e)
        if p < e:
            c = src[p]
        else:
            return 0
        if c != 44:
            return 0
        p += 1
    return 0


# Step through the list or object at मूलम्[आ .. अन्त्यः). With क्र below the number of its
# elements, describes element क्र (for an object: the value of member क्र) in मानारम्भः,
# मानान्तः and मानप्रकारः and returns its kind. Otherwise returns ० and leaves in मानारम्भः
# the number of elements counted; a text that is cut short counts as empty.
def walk(src: B, start, e, index):
    global vstart, vend, vtype
    vtype = 0
    vstart = 0
    vend = 0
    p = ws(src, start, e)
    if p < e:
        c = src[p]
    else:
        return 0
    obj = 0
    close = 93
    if c == 123:
        obj = 1
        close = 125
    if obj == 0:
        if c != 91:
            return 0
    p = ws(src, p + 1, e)
    if p < e:
        c = src[p]
    else:
        return 0
    n = 0
    if c == close:
        return 0
    while p < e:
        if obj == 1:
            if src[p] != 34:
                return 0
            p = skip_string(src, p, e)
            p = ws(src, p, e)
            if p < e:
                c = src[p]
            else:
                return 0
            if c != 58:
                return 0
            p = ws(src, p + 1, e)
        ve = skip_value(src, p, e)
        if ve > e:
            return 0
        if n == index:
            vstart = p
            vend = ve
            vtype = kind(src[p])
            return vtype
        n += 1
        p = ws(src, ve, e)
        if p < e:
            c = src[p]
        else:
            return 0
        if c == close:
            vstart = n
            return 0
        if c != 44:
            return 0
        p = ws(src, p + 1, e)
    return 0


# Element क्र (from ०) of the list at मूलम्[आ .. अन्त्यः): its kind, ० when there is none
def item(src: B, start, e, index):
    return walk(src, start, e, index)


# How many elements the list at मूलम्[आ .. अन्त्यः) has (members, for an object)
def count(src: B, start, e):
    global vstart
    if walk(src, start, e, 4294967295) == 0:
        n = vstart
        vstart = 0
        return n
    return 0


# The JSON number at मूलम्[आ .. अन्त्यः) times ten to the power दशमाः, without its sign:
# -?digits[.digits][e[+-]digits]. Sets ऋणम् and सङ्ख्यास्थितिः. The result is at most
# ९२२३३७२०३६८५४७७५८००; digits below one after scaling are dropped (सङ्ख्यास्थितिः २).
def magnitude(src: B, start, e, digits):
    global neg, numok
    neg = 0
    numok = 0
    p = start
    if p < e:
        if src[p] == 45:
            neg = 1
            p += 1
    v = 0
    up = digits
    down = 0
    lost = 0
    ni = 0
    # the whole part
    run = 1
    while run == 1:
        run = 0
        if p < e:
            c = src[p]
            if c > 47:
                if c < 58:
                    if v < 922337203685477580:
                        v = (v * 10) + (c - 48)
                    else:
                        up += 1
                        if c != 48:
                            lost = 1
                    ni += 1
                    p += 1
                    run = 1
    if ni == 0:
        return 0
    # the fraction
    if p < e:
        if src[p] == 46:
            p += 1
            nf = 0
            run = 1
            while run == 1:
                run = 0
                if p < e:
                    c = src[p]
                    if c > 47:
                        if c < 58:
                            if v < 922337203685477580:
                                v = (v * 10) + (c - 48)
                                down += 1
                            else:
                                if c != 48:
                                    lost = 1
                            nf += 1
                            p += 1
                            run = 1
            if nf == 0:
                return 0
    # the exponent
    if p < e:
        c = src[p]
        mark = 0
        if c == 101:
            mark = 1
        if c == 69:
            mark = 1
        if mark == 1:
            p += 1
            eneg = 0
            if p < e:
                c = src[p]
                if c == 45:
                    eneg = 1
                    p += 1
                if c == 43:
                    p += 1
            ex = 0
            ne = 0
            run = 1
            while run == 1:
                run = 0
                if p < e:
                    c = src[p]
                    if c > 47:
                        if c < 58:
                            if ex < 100000:
                                ex = (ex * 10) + (c - 48)
                            ne += 1
                            p += 1
                            run = 1
            if ne == 0:
                return 0
            if eneg == 1:
                down += ex
            else:
                up += ex
    if p != e:
        return 0
    while up > down:
        if v > 922337203685477580:
            return 0
        if v == 0:
            up = down
        else:
            v = v * 10
            up -= 1
    while down > up:
        if v == 0:
            down = up
        else:
            if (v % 10) != 0:
                lost = 1
            v = v // 10
            down -= 1
    if v == 0:
        neg = 0
    numok = 1
    if lost == 1:
        numok = 2
    return v


# The number at मूलम्[आ .. अन्त्यः) when it is a whole number: १२, -७, १.५e१. A number below
# zero comes back as its two's complement, with ऋणम् set to १. अभावे when it is not a
# number, has a fraction left, or is beyond ९२२३३७२०३६८५४७७५८०० either way.
def number(src: B, start, e, absent):
    v = magnitude(src, start, e, 0)
    if numok != 1:
        return absent
    if neg == 1:
        return 0 - v
    return v


# The number at मूलम्[आ .. अन्त्यः) times ten to the power दशमाः, as a whole number: ३.१४१५९
# with दशमाः २ is ३१४. What is below one after that is dropped. Negative and अभावे as in सङ्ख्या.
def scaled(src: B, start, e, digits, absent):
    v = magnitude(src, start, e, digits)
    if numok == 0:
        return absent
    if neg == 1:
        return 0 - v
    return v


# ---- checking a whole JSON text (RFC 8259) --------------------------------------------

# The place after the UTF-8 sequence whose first octet, ० or more, is at प (well formed: no
# overlong form, no surrogate, nothing beyond U+10FFFF), or ० when it is not one.
def utf8_next(src: B, p, e):
    c = src[p]
    if c < 128:
        return p + 1
    n = 0
    lo = 128
    a = 191
    if c > 193:
        if c < 224:
            n = 1
    if c > 223:
        if c < 240:
            n = 2
            if c == 224:
                lo = 160
            if c == 237:
                a = 159
    if c > 239:
        if c < 245:
            n = 3
            if c == 240:
                lo = 144
            if c == 244:
                a = 143
    if n == 0:
        return 0
    if p + n < e:
        q = p + 1
    else:
        return 0
    c = src[q]
    if c < lo:
        return 0
    if c > a:
        return 0
    j = 1
    while j < n:
        c = src[p + j + 1]
        if c < 128:
            return 0
        if c > 191:
            return 0
        j += 1
    return p + n + 1


# स्था is at a text's opening quote. The place after its closing quote when the text is
# well formed (escapes, no control octets, UTF-8), else ०.
def check_string(src: B, pos, e):
    p = pos + 1
    while p < e:
        c = src[p]
        if c == 34:
            return p + 1
        if c < 32:
            return 0
        if c == 92:
            p += 1
            if p < e:
                c = src[p]
            else:
                return 0
            ok = 0
            if c == 34:
                ok = 1
            if c == 92:
                ok = 1
            if c == 47:
                ok = 1
            if c == 98:
                ok = 1
            if c == 102:
                ok = 1
            if c == 110:
                ok = 1
            if c == 114:
                ok = 1
            if c == 116:
                ok = 1
            if c == 117:
                if p + 4 < e:
                    j = 1
                    while j < 5:
                        if is_hex(src[p + j]) == 0:
                            return 0
                        j += 1
                    p += 4
                    ok = 1
            if ok == 0:
                return 0
            p += 1
        else:
            p = utf8_next(src, p, e)
            if p == 0:
                return 0
    return 0


def is_hex(c):
    if c > 47:
        if c < 58:
            return 1
    if c > 64:
        if c < 71:
            return 1
    if c > 96:
        if c < 103:
            return 1
    return 0


# The place after the digits from प (० when there are none)
def digits_end(src: B, p, e):
    q = p
    run = 1
    while run == 1:
        run = 0
        if q < e:
            c = src[q]
            if c > 47:
                if c < 58:
                    q += 1
                    run = 1
    if q == p:
        return 0
    return q


# The place after the number at स्था: -?(0|[1-9][0-9]*)(.[0-9]+)?([eE][+-]?[0-9]+)?, else ०
def check_number(src: B, pos, e):
    p = pos
    if src[p] == 45:
        p += 1
    if p < e:
        c = src[p]
    else:
        return 0
    if c == 48:
        p += 1
    else:
        p = digits_end(src, p, e)
        if p == 0:
            return 0
    if p < e:
        if src[p] == 46:
            p = digits_end(src, p + 1, e)
            if p == 0:
                return 0
    if p < e:
        c = src[p]
        mark = 0
        if c == 101:
            mark = 1
        if c == 69:
            mark = 1
        if mark == 1:
            p += 1
            if p < e:
                c = src[p]
                if c == 43:
                    p += 1
                if c == 45:
                    p += 1
            p = digits_end(src, p, e)
            if p == 0:
                return 0
    return p


# The place after the n octets packed in w (first octet lowest) at स्था, else ०
def check_word(src: B, pos, e, w, n):
    if pos + n > e:
        return 0
    j = 0
    while j < n:
        if src[pos + j] != ((w >> (j * 8)) & 255):
            return 0
        j += 1
    return pos + n


# After "{" or ",": white space, a member name, white space, ":". The place after the colon, else ०.
def member_head(src: B, pos, e):
    p = ws(src, pos, e)
    if p < e:
        c = src[p]
    else:
        return 0
    if c != 34:
        return 0
    p = check_string(src, p, e)
    if p == 0:
        return 0
    p = ws(src, p, e)
    if p < e:
        c = src[p]
    else:
        return 0
    if c != 58:
        return 0
    return p + 1


# १ when मूलम्[आ .. अन्त्यः) is exactly one JSON value, with white space around it allowed;
# ० when it is not. Objects and lists may be nested ६४ deep.
def check(src: B, start, e):
    p = start
    depth = 0
    objs = 0
    run = 1
    while run == 1:
        # a value begins at p
        p = ws(src, p, e)
        if p < e:
            c = src[p]
        else:
            return 0
        after = 1
        bit = 0
        if c == 123:
            bit = 1
        if c == 91:
            bit = 2
        if bit > 0:
            if depth == 64:
                return 0
            if bit == 1:
                objs = objs + (1 << depth)
            depth += 1
            p = ws(src, p + 1, e)
            if p < e:
                c = src[p]
            else:
                return 0
            close = 93
            if bit == 1:
                close = 125
            if c == close:
                depth -= 1
                if bit == 1:
                    objs = objs - (1 << depth)
                p += 1
            else:
                after = 0
                if bit == 1:
                    p = member_head(src, p, e)
                    if p == 0:
                        return 0
        else:
            if c == 34:
                p = check_string(src, p, e)
            else:
                lit = 0
                if c == 116:
                    p = check_word(src, p, e, 1702195828, 4)
                    lit = 1
                if c == 102:
                    p = check_word(src, p, e, 435728179558, 5)
                    lit = 1
                if c == 110:
                    p = check_word(src, p, e, 1819047278, 4)
                    lit = 1
                if lit == 0:
                    p = check_number(src, p, e)
            if p == 0:
                return 0
        # after a value: a comma, the end of what holds it, or the end of the text
        while after == 1:
            p = ws(src, p, e)
            if depth == 0:
                if p == e:
                    return 1
                return 0
            if p < e:
                c = src[p]
            else:
                return 0
            top = (objs >> (depth - 1)) & 1
            close = 93
            if top == 1:
                close = 125
            if c == 44:
                p += 1
                after = 0
                if top == 1:
                    p = member_head(src, p, e)
                    if p == 0:
                        return 0
            else:
                if c != close:
                    return 0
                depth -= 1
                if top == 1:
                    objs = objs - (1 << depth)
                p += 1
    return 0
