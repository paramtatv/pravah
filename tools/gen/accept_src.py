from rt import B, W


# the octet in lower case, when it is a capital ASCII letter
def lower(c):
    if c > 64:
        if c < 91:
            return c + 32
    return c


# १ for a space or a tab
def blank(c):
    if c == 32:
        return 1
    if c == 9:
        return 1
    return 0


# How well the media range मूलम्[आ .. अन्त्यः) names the type प्रकारः[० .. दै) ("text/html",
# lower case): ३ exactly, २ by its type ("text/*"), १ as "*/*", ० not at all.
def match(src: B, start, e, m: B, mlen):
    if e - start == 3:
        if src[start] == 42:
            if src[start + 1] == 47:
                if src[start + 2] == 42:
                    return 1
    # the range's type, up to its "/"
    s = start
    run = 1
    while run == 1:
        run = 0
        if s < e:
            if src[s] != 47:
                s += 1
                run = 1
    if s == e:
        return 0
    # the type's "/"
    t = 0
    run = 1
    while run == 1:
        run = 0
        if t < mlen:
            if m[t] != 47:
                t += 1
                run = 1
    if t == mlen:
        return 0
    if s - start != t:
        return 0
    j = 0
    while j < t:
        if lower(src[start + j]) != m[j]:
            return 0
        j += 1
    if e - s == 2:
        if src[s + 1] == 42:
            return 2
    if e - s != mlen - t:
        return 0
    j = 1
    while j < e - s:
        if lower(src[s + j]) != m[t + j]:
            return 0
        j += 1
    return 3


# A weight at मूलम्[आ .. अन्त्यः): "1", "1.0", "0.5", "0.125" in thousandths; a value that is
# not a weight counts as ० (the range then does not accept anything).
def weight(src: B, start, e):
    p = start
    if p < e:
        c = src[p]
    else:
        return 0
    v = 0
    if c == 49:
        v = 1000
    else:
        if c != 48:
            return 0
    p += 1
    if p == e:
        return v
    if src[p] != 46:
        return 0
    p += 1
    scale = 100
    while p < e:
        c = src[p]
        if c < 48:
            return 0
        if c > 57:
            return 0
        if v == 1000:
            if c != 48:
                return 0
        if scale == 0:
            return 0
        v = v + ((c - 48) * scale)
        scale = scale // 10
        p += 1
    return v


# The weight an Accept value मूलम्[आ .. अन्त्यः) gives the type प्रकारः[० .. दै), in
# thousandths (० .. १०००): the weight of the most specific range that names it, ० when
# none does. (With no Accept header at all, every type is acceptable: that is the caller's.)
def quality(src: B, start, e, m: B, mlen):
    best = 0
    spec = 0
    p = start
    while p < e:
        # one range: up to the next ","
        r = p
        run = 1
        while run == 1:
            run = 0
            if r < e:
                if src[r] != 44:
                    r += 1
                    run = 1
        a = p
        run = 1
        while run == 1:
            run = 0
            if a < r:
                if blank(src[a]) == 1:
                    a += 1
                    run = 1
        b = a
        run = 1
        while run == 1:
            run = 0
            if b < r:
                c = src[b]
                if c != 59:
                    if blank(c) == 0:
                        b += 1
                        run = 1
        # its parameters: ";q=..." gives the weight
        q = 1000
        k = b
        while k < r:
            if src[k] == 59:
                k += 1
                run = 1
                while run == 1:
                    run = 0
                    if k < r:
                        if blank(src[k]) == 1:
                            k += 1
                            run = 1
                if k + 1 < r:
                    if lower(src[k]) == 113:
                        if src[k + 1] == 61:
                            z = k + 2
                            run = 1
                            while run == 1:
                                run = 0
                                if z < r:
                                    c = src[z]
                                    if c != 59:
                                        if blank(c) == 0:
                                            z += 1
                                            run = 1
                            q = weight(src, k + 2, z)
            else:
                k += 1
        if b > a:
            s = match(src, a, b, m, mlen)
            if s > spec:
                spec = s
                best = q
        p = r + 1
    return best


# A decimal number at मूलम्[आ .. अन्त्यः), all digits, held at 2^40 at most (a file is far
# shorter); 2^41 when the text is empty or not all digits.
def number(src: B, start, e):
    if start == e:
        return 2199023255552
    v = 0
    p = start
    while p < e:
        c = src[p]
        if c < 48:
            return 2199023255552
        if c > 57:
            return 2199023255552
        if v < 1099511627776:
            v = (v * 10) + (c - 48)
        p += 1
    if v > 1099511627776:
        v = 1099511627776
    return v


# What a Range header मूलम्[आ .. अन्त्यः) asks of a body of दै octets (RFC 9110 §14.2):
#   ० serve the whole body (no range, another unit, several ranges, a range that is not
#     well formed, or an empty body)
#   १ nothing it asks for is there: 416
#   otherwise the octets first .. last, both counted, as (first << 32) + last + 2
def byterange(src: B, start, e, size):
    if size == 0:
        return 0
    if e - start < 6:
        return 0
    if lower(src[start]) != 98:
        return 0
    if lower(src[start + 1]) != 121:
        return 0
    if lower(src[start + 2]) != 116:
        return 0
    if lower(src[start + 3]) != 101:
        return 0
    if lower(src[start + 4]) != 115:
        return 0
    if src[start + 5] != 61:
        return 0
    # the one range: the list may hold empty elements, but not a second range
    a = 0
    b = 0
    found = 0
    p = start + 6
    while p < e:
        r = p
        run = 1
        while run == 1:
            run = 0
            if r < e:
                if src[r] != 44:
                    r += 1
                    run = 1
        x = p
        run = 1
        while run == 1:
            run = 0
            if x < r:
                if blank(src[x]) == 1:
                    x += 1
                    run = 1
        y = r
        run = 1
        while run == 1:
            run = 0
            if y > x:
                if blank(src[y - 1]) == 1:
                    y -= 1
                    run = 1
        if y > x:
            found += 1
            a = x
            b = y
        p = r + 1
    if found != 1:
        return 0
    d = a
    run = 1
    while run == 1:
        run = 0
        if d < b:
            if src[d] != 45:
                d += 1
                run = 1
    if d == b:
        return 0
    if d == a:
        # "-n": the last n octets
        n = number(src, d + 1, b)
        if n > 1099511627776:
            return 0
        if n == 0:
            return 1
        if n > size:
            n = size
        return ((size - n) << 32) + (size - 1) + 2
    first = number(src, a, d)
    if first > 1099511627776:
        return 0
    last = size - 1
    if d + 1 < b:
        last = number(src, d + 1, b)
        if last > 1099511627776:
            return 0
        if last < first:
            return 0
        if last > size - 1:
            last = size - 1
    if first > size - 1:
        return 1
    return (first << 32) + last + 2
