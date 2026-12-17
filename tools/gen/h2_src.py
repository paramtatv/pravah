from rt import B, W

# HTTP/2 (RFC 9113) for one connection, with HPACK (RFC 7541): the frames that arrive are read
# and each request is handed to the application as HTTP/1.1 text (its body as chunks); what the
# application sends back as HTTP/1.1 is turned into HEADERS and DATA frames. One stream is
# served at a time (we say MAX_CONCURRENT_STREAMS 1); flow control is kept both ways.

# ---- tables, filled in by init ----
tw = W()
stb = B()
sofs = W()
snl = W()
svl = W()
hcnt = W()
hfirst = W()
hoff = W()
hsym = B()
tok = B()
pre = B()
ready = 0

# ---- the connection ----
# ० the preface is awaited, १ the first frame must be SETTINGS, २ open, ३ ended (GOAWAY sent)
mode = 0
# octets from the client not yet read as frames: inb[inpos .. inlen)
inb = B()
inpos = 0
inlen = 0
# frames to send: outb[0 .. outlen)
outb = B()
outlen = 0
# the highest stream the client has opened, and the one being served
lastsid = 0
cur = 0
# १ while its request body is still arriving; ० until its response has been sent in full
reqopen = 0
respdone = 1
# १ when the stream was reset: its response is not sent
reset = 0
# set by the caller while it waits for the window to open: a new stream is then refused
draining = 0
# the client sent GOAWAY; the application said Connection: close
goaway = 0
closeafter = 0
# a header block gathered from HEADERS and CONTINUATION frames
inblock = 0
hbsid = 0
hbflags = 0
hblk = B()
hblen = 0
hbover = 0
# send windows of the connection and the stream, plus 2^32 so that a window SETTINGS makes
# smaller than zero is still a number; the client's INITIAL_WINDOW_SIZE
cwin = 0
swin = 0
iwin = 65535
# receive windows, and body octets the application has taken that the client is owed
rcwin = 65535
rswin = 65535
credit = 0
# ---- HPACK: the dynamic table, a ring of octets and a ring of up to 128 entries ----
dbuf = B()
dstart = W()
dnl = W()
dvl = W()
dhead = 0
dcount = 0
dsize = 0
dmax = 4096
dtail = 0
# position in the block, an error seen, the field being read (name, value)
hp = 0
herr = 0
nbuf = B()
nlen = 0
nreal = 0
vbuf = B()
vlen = 0
vreal = 0
# ---- the request as HTTP/1.1 ----
# header text hx[hxpos .. hxlen); which pseudo-header fields have come (bits: १ :method,
# २ :path, ४ :scheme, ८ :authority, १६ another field, ३२ the request line written)
hx = B()
hxlen = 0
hxpos = 0
pseudo = 0
bad = 0
big = 0
mbuf = B()
mlen = 0
pbuf = B()
plen = 0
abuf = B()
alen = 0
cbuf = B()
clen = 0
hascl = 0
clval = 0
bodytotal = 0
headreq = 0
# the body: a ring of 65,536 octets, the chunk being handed over, how the body ends
# (० still arriving or none, १ "0\r\n\r\n" to send, २ sent, ३ an invalid chunk to send)
bq = B()
bqhead = 0
bqcount = 0
chrem = 0
bodyend = 0
stg = B()
stpos = 0
stlen = 0
# ---- the response: where in the HTTP/1.1 text (० none expected, १ status line, २ header
# lines, ३ a body of known length, ४ a chunk size, ५ its extensions, ६ chunk data, ७ the
# end of a chunk, ८ trailers, ९ a body that ends with the connection) ----
rs = 0
lb = B()
lblen = 0
status = 0
rb = B()
rblen = 0
rcl = 0
rhascl = 0
rchunked = 0
rrem = 0
# body octets waiting to go out as DATA: db[dbpos .. dblen)
db = B()
dbpos = 0
dblen = 0
rfin = 0
endsent = 0
# the settings of an upgrade request
ups = B()
upn = 0
upacc = 0
upbits = 0

# ---- tables: RFC 7541 Appendix A (static table) and B (Huffman code, canonical: the
# number of codes of each length and the symbols in code order; EOS is the last), the
# octets of a token (RFC 9110 5.6.2: १ for one allowed in a field name, २ for an uppercase letter) and the client preface (RFC 9113 3.4).
# Written by a script from the RFC's tables; eight octets to a word, first octet lowest.
def tables():
    global ready
    tw[0] = 7598258015748579642
    tw[1] = 8027794314760976756
    tw[2] = 8387229978336773988
    tw[3] = 4203075952359796584
    tw[4] = 7021175794360934768
    tw[5] = 8675450682573023348
    tw[6] = 7166135669443815470
    tw[7] = 8103229621273453928
    tw[8] = 7522539034902754106
    tw[9] = 7022364413859492980
    tw[10] = 8303001846573921652
    tw[11] = 3760561160327553396
    tw[12] = 3635378466929799994
    tw[13] = 8463496752513300016
    tw[14] = 7022364412798317427
    tw[15] = 8303001846607476084
    tw[16] = 3760563359350808948
    tw[17] = 3851551249043583802
    tw[18] = 8390317583334715440
    tw[19] = 8387236816145113901
    tw[20] = 7290611397868872545
    tw[21] = 7451045507443417966
    tw[22] = 7378413653863721338
    tw[23] = 7305792290490179948
    tw[24] = 8459851789744567408
    tw[25] = 8098988783382652769
    tw[26] = 8315166010788425076
    tw[27] = 7161132908581970785
    tw[28] = 7957688113448576355
    tw[29] = 7812726301301633652
    tw[30] = 7595155236796069743
    tw[31] = 8028911401263653230
    tw[32] = 7598258015748579703
    tw[33] = 7017574069163024762
    tw[34] = 8389765627591878755
    tw[35] = 7310589519817633650
    tw[36] = 8030045032091055214
    tw[37] = 8026380385694017907
    tw[38] = 7954814294911448174
    tw[39] = 8026372684816609123
    tw[40] = 7020035897255359598
    tw[41] = 8026370455595476846
    tw[42] = 7308266273407071342
    tw[43] = 8389765628582717294
    tw[44] = 7017575154783120997
    tw[45] = 8389765628683053428
    tw[46] = 7453001576361520741
    tw[47] = 8389754706581218149
    tw[48] = 8029745947954738221
    tw[49] = 7306373932123515243
    tw[50] = 7162254444802302324
    tw[51] = 8315178084193559924
    tw[52] = 8391173025024668262
    tw[53] = 7521983764431201897
    tw[54] = 7379539894159107689
    tw[55] = 7164780000596747625
    tw[56] = 7308901764267665765
    tw[57] = 7379544240786861357
    tw[58] = 7379540959331185197
    tw[59] = 7379539894163371309
    tw[60] = 7164780000596747625
    tw[61] = 8029123688846683237
    tw[62] = 7596557058189977956
    tw[63] = 7598805550979902318
    tw[64] = 8027153380888374895
    tw[65] = 8246217792968292210
    tw[66] = 7526769937478154351
    tw[67] = 7310575174728052325
    tw[68] = 8458091574913364592
    tw[69] = 8386118574450632820
    tw[70] = 7306930285242642281
    tw[71] = 8246765409670686066
    tw[72] = 7310019990008260197
    tw[73] = 7310580662689952372
    tw[74] = 8318823021106525042
    tw[75] = 7596287720686449765
    tw[76] = 3275352133548143461
    tw[77] = 8245933083814097524
    tw[78] = 7598264591091707252
    tw[79] = 7382365579001493876
    tw[80] = 7237112452002706021
    tw[81] = 3274791425617129065
    tw[82] = 8241999035505141601
    tw[83] = 3276218608554440313
    tw[84] = 7598819853104084321
    tw[85] = 1702125923
    n = 684
    i = 0
    while i < n:
        stb[i] = tw[i // 8] >> (8 * (i % 8)) & 255
        i += 1
    sofs[0] = 0
    snl[0] = 0
    svl[0] = 0
    sofs[1] = 0
    sofs[2] = 10
    sofs[3] = 20
    sofs[4] = 31
    sofs[5] = 37
    sofs[6] = 53
    sofs[7] = 64
    sofs[8] = 76
    sofs[9] = 86
    sofs[10] = 96
    sofs[11] = 106
    sofs[12] = 116
    sofs[13] = 126
    sofs[14] = 136
    sofs[15] = 146
    sofs[16] = 160
    sofs[17] = 188
    sofs[18] = 203
    sofs[19] = 216
    sofs[20] = 222
    sofs[21] = 249
    sofs[22] = 252
    sofs[23] = 257
    sofs[24] = 270
    sofs[25] = 283
    sofs[26] = 302
    sofs[27] = 318
    sofs[28] = 334
    sofs[29] = 348
    sofs[30] = 364
    sofs[31] = 377
    sofs[32] = 389
    sofs[33] = 395
    sofs[34] = 399
    sofs[35] = 403
    sofs[36] = 409
    sofs[37] = 416
    sofs[38] = 420
    sofs[39] = 424
    sofs[40] = 432
    sofs[41] = 449
    sofs[42] = 462
    sofs[43] = 470
    sofs[44] = 489
    sofs[45] = 502
    sofs[46] = 506
    sofs[47] = 514
    sofs[48] = 526
    sofs[49] = 544
    sofs[50] = 563
    sofs[51] = 568
    sofs[52] = 575
    sofs[53] = 582
    sofs[54] = 593
    sofs[55] = 599
    sofs[56] = 609
    sofs[57] = 634
    sofs[58] = 651
    sofs[59] = 661
    sofs[60] = 665
    sofs[61] = 668
    snl[1] = 10
    snl[2] = 7
    snl[3] = 7
    snl[4] = 5
    snl[5] = 5
    snl[6] = 7
    snl[7] = 7
    snl[8] = 7
    snl[9] = 7
    snl[10] = 7
    snl[11] = 7
    snl[12] = 7
    snl[13] = 7
    snl[14] = 7
    snl[15] = 14
    snl[16] = 15
    snl[17] = 15
    snl[18] = 13
    snl[19] = 6
    snl[20] = 27
    snl[21] = 3
    snl[22] = 5
    snl[23] = 13
    snl[24] = 13
    snl[25] = 19
    snl[26] = 16
    snl[27] = 16
    snl[28] = 14
    snl[29] = 16
    snl[30] = 13
    snl[31] = 12
    snl[32] = 6
    snl[33] = 4
    snl[34] = 4
    snl[35] = 6
    snl[36] = 7
    snl[37] = 4
    snl[38] = 4
    snl[39] = 8
    snl[40] = 17
    snl[41] = 13
    snl[42] = 8
    snl[43] = 19
    snl[44] = 13
    snl[45] = 4
    snl[46] = 8
    snl[47] = 12
    snl[48] = 18
    snl[49] = 19
    snl[50] = 5
    snl[51] = 7
    snl[52] = 7
    snl[53] = 11
    snl[54] = 6
    snl[55] = 10
    snl[56] = 25
    snl[57] = 17
    snl[58] = 10
    snl[59] = 4
    snl[60] = 3
    snl[61] = 16
    svl[1] = 0
    svl[2] = 3
    svl[3] = 4
    svl[4] = 1
    svl[5] = 11
    svl[6] = 4
    svl[7] = 5
    svl[8] = 3
    svl[9] = 3
    svl[10] = 3
    svl[11] = 3
    svl[12] = 3
    svl[13] = 3
    svl[14] = 3
    svl[15] = 0
    svl[16] = 13
    svl[17] = 0
    svl[18] = 0
    svl[19] = 0
    svl[20] = 0
    svl[21] = 0
    svl[22] = 0
    svl[23] = 0
    svl[24] = 0
    svl[25] = 0
    svl[26] = 0
    svl[27] = 0
    svl[28] = 0
    svl[29] = 0
    svl[30] = 0
    svl[31] = 0
    svl[32] = 0
    svl[33] = 0
    svl[34] = 0
    svl[35] = 0
    svl[36] = 0
    svl[37] = 0
    svl[38] = 0
    svl[39] = 0
    svl[40] = 0
    svl[41] = 0
    svl[42] = 0
    svl[43] = 0
    svl[44] = 0
    svl[45] = 0
    svl[46] = 0
    svl[47] = 0
    svl[48] = 0
    svl[49] = 0
    svl[50] = 0
    svl[51] = 0
    svl[52] = 0
    svl[53] = 0
    svl[54] = 0
    svl[55] = 0
    svl[56] = 0
    svl[57] = 0
    svl[58] = 0
    svl[59] = 0
    svl[60] = 0
    svl[61] = 0
    hcnt[0] = 0
    hcnt[1] = 0
    hcnt[2] = 0
    hcnt[3] = 0
    hcnt[4] = 0
    hcnt[5] = 10
    hcnt[6] = 26
    hcnt[7] = 32
    hcnt[8] = 6
    hcnt[9] = 0
    hcnt[10] = 5
    hcnt[11] = 3
    hcnt[12] = 2
    hcnt[13] = 6
    hcnt[14] = 2
    hcnt[15] = 3
    hcnt[16] = 0
    hcnt[17] = 0
    hcnt[18] = 0
    hcnt[19] = 3
    hcnt[20] = 8
    hcnt[21] = 13
    hcnt[22] = 26
    hcnt[23] = 29
    hcnt[24] = 12
    hcnt[25] = 4
    hcnt[26] = 15
    hcnt[27] = 19
    hcnt[28] = 29
    hcnt[29] = 0
    hcnt[30] = 4
    tw[0] = 8028059288271466800
    tw[1] = 3688217391271015539
    tw[2] = 4700976499651917108
    tw[3] = 7884791840927670879
    tw[4] = 4918848036864684142
    tw[5] = 5497569448741520965
    tw[6] = 6076290831446134349
    tw[7] = 8534720873353401941
    tw[8] = 4263829291964921975
    tw[9] = 2828024343360002648
    tw[10] = 6575295039422037035
    tw[11] = 6664025886542429789
    tw[12] = 14031143324786675907
    tw[13] = 12803923576585052896
    tw[14] = 9360421642311356851
    tw[15] = 11573295096581752196
    tw[16] = 13381798326763627683
    tw[17] = 16781756659805305786
    tw[18] = 10199680683216404969
    tw[19] = 11356838662178706319
    tw[20] = 13165340775399466398
    tw[21] = 10234975406910323895
    tw[22] = 16273703015038620048
    tw[23] = 13961418238589398508
    tw[24] = 15842209740601608648
    tw[25] = 15261797537421652206
    tw[26] = 17723056377428825812
    tw[27] = 18374120213919102966
    tw[28] = 794893056666239746
    tw[29] = 1446519769809227276
    tw[30] = 2097581325351917333
    tw[31] = 1588938311794106142
    i = 0
    while i < 256:
        hsym[i] = tw[i // 8] >> (8 * (i % 8)) & 255
        i += 1
    tw[0] = 0
    tw[1] = 0
    tw[2] = 0
    tw[3] = 0
    tw[4] = 72340172838011136
    tw[5] = 282574505181184
    tw[6] = 72340172838076673
    tw[7] = 257
    tw[8] = 144680345676153344
    tw[9] = 144680345676153346
    tw[10] = 144680345676153346
    tw[11] = 72339069014770178
    tw[12] = 72340172838076673
    tw[13] = 72340172838076673
    tw[14] = 72340172838076673
    tw[15] = 281479271743745
    tw[16] = 0
    tw[17] = 0
    tw[18] = 0
    tw[19] = 0
    tw[20] = 0
    tw[21] = 0
    tw[22] = 0
    tw[23] = 0
    tw[24] = 0
    tw[25] = 0
    tw[26] = 0
    tw[27] = 0
    tw[28] = 0
    tw[29] = 0
    tw[30] = 0
    tw[31] = 0
    i = 0
    while i < 256:
        tok[i] = tw[i // 8] >> (8 * (i % 8)) & 255
        i += 1
    tw[0] = 6073139462811505232
    tw[1] = 724288090045108308
    tw[2] = 724246167324658189
    i = 0
    while i < 24:
        pre[i] = tw[i // 8] >> (8 * (i % 8)) & 255
        i += 1
    return 0

# Size the tables once and make the canonical Huffman code's first codes. Safe to call again.
def init():
    global ready
    if ready == 1:
        return 0
    tables()
    code = 0
    run = 0
    hfirst[0] = 0
    hoff[0] = 0
    i = 1
    while i < 31:
        hfirst[i] = code
        hoff[i] = run
        code = (code + hcnt[i]) * 2
        run += hcnt[i]
        i += 1
    i = 0
    while i < 65536:
        bq[i] = 0
        i += 1
    i = 0
    while i < 4096:
        dbuf[i] = 0
        i += 1
    i = 0
    while i < 128:
        dstart[i] = 0
        dnl[i] = 0
        dvl[i] = 0
        i += 1
    ready = 1
    return 0


# ---- frames we write ----
def wb(v):
    global outlen
    outb[outlen] = v
    outlen += 1
    return 0


def w32(v):
    wb(v >> 24 & 255)
    wb(v >> 16 & 255)
    wb(v >> 8 & 255)
    wb(v & 255)
    return 0


def whead(n, ty, fl, sid):
    wb(n >> 16 & 255)
    wb(n >> 8 & 255)
    wb(n & 255)
    wb(ty)
    wb(fl)
    w32(sid)
    return 0


# A connection error: GOAWAY with its code, and nothing more is read or sent after it
def fail(code):
    global mode
    if mode == 3:
        return 0
    whead(8, 7, 0, 0)
    w32(lastsid)
    w32(code)
    mode = 3
    return 0


def rst(sid, code):
    whead(4, 3, 0, sid)
    w32(code)
    return 0


def wupdate(sid, inc):
    whead(4, 8, 0, sid)
    w32(inc)
    return 0


# Start HTTP/2 on a connection: up is १ when it comes after "Upgrade: h2c" (the request already
# read is stream १, its response still to come). Our SETTINGS: one stream at a time
# (MAX_CONCURRENT_STREAMS), header lists of up to 16,384 octets (MAX_HEADER_LIST_SIZE).
def begin(up):
    global mode, inpos, inlen, outlen, lastsid, cur, reqopen, respdone, reset, draining, goaway
    global closeafter, inblock, cwin, swin, iwin, rcwin, rswin, credit, dhead, dcount, dsize, dmax, dtail
    global hxlen, hxpos, bqhead, bqcount, chrem, bodyend, stpos, stlen, rs, dbpos, dblen, rfin, endsent
    global headreq, upn, upacc, upbits
    init()
    mode = 0
    inpos = 0
    inlen = 0
    outlen = 0
    lastsid = 0
    cur = 0
    reqopen = 0
    respdone = 1
    reset = 0
    draining = 0
    goaway = 0
    closeafter = 0
    inblock = 0
    cwin = 4294967296 + 65535
    iwin = 65535
    swin = 4294967296 + 65535
    rcwin = 65535
    rswin = 65535
    credit = 0
    dhead = 0
    dcount = 0
    dsize = 0
    dmax = 4096
    dtail = 0
    hxlen = 0
    hxpos = 0
    bqhead = 0
    bqcount = 0
    chrem = 0
    bodyend = 0
    stpos = 0
    stlen = 0
    rs = 0
    dbpos = 0
    dblen = 0
    rfin = 0
    endsent = 0
    headreq = 0
    upn = 0
    upacc = 0
    upbits = 0
    whead(12, 4, 0, 0)
    wb(0)
    wb(3)
    w32(1)
    wb(0)
    wb(6)
    w32(16384)
    if up == 1:
        cur = 1
        lastsid = 1
        respdone = 0
        rs = 1
    return 0


# ---- octets from the client ----
# Take one octet. Returns १ when there is no room (the caller then ends the connection).
def push(v):
    global inpos, inlen
    if inlen == 65600:
        if inpos > 0:
            i = 0
            while inpos < inlen:
                inb[i] = inb[inpos]
                i += 1
                inpos += 1
            inlen = i
            inpos = 0
    if inlen == 65600:
        fail(11)
        return 1
    inb[inlen] = v
    inlen += 1
    return 0


# १ while a stream is being served: its request still arriving, its response not all sent, or
# octets of it not yet handed to the application
def busy():
    if cur == 0:
        return 0
    if reqopen == 1:
        return 1
    if respdone == 0:
        return 1
    if hxpos < hxlen:
        return 1
    if stpos < stlen:
        return 1
    if chrem > 0:
        return 1
    if bqcount > 0:
        return 1
    if bodyend == 1:
        return 1
    if bodyend == 3:
        return 1
    return 0


# Read every whole frame that has arrived, up to a new stream that must wait for this one
def step():
    global inpos
    going = 1
    while going == 1:
        going = 0
        if mode == 0:
            going = preface()
        if mode == 1:
            going = 2
        if mode == 2:
            going = 2
        if going == 2:
            going = 0
            left = inlen - inpos
            if left > 8:
                n = (inb[inpos] << 16) + (inb[inpos + 1] << 8) + inb[inpos + 2]
                if n > 16384:
                    fail(6)
                else:
                    if left > n + 8:
                        r = frame(n)
                        if r == 0:
                            inpos = inpos + 9 + n
                            going = 1
    return 0


# The client preface (RFC 9113 3.4). Returns १ once it has been read.
def preface():
    global mode, inpos
    i = 0
    ok = 1
    while i < 24:
        if inpos + i < inlen:
            if inb[inpos + i] != pre[i]:
                ok = 0
        i += 1
    if ok == 0:
        fail(1)
        return 0
    if inlen - inpos < 24:
        return 0
    inpos += 24
    mode = 1
    return 1


# One frame of n octets at inb[inpos]. Returns १ to leave it unread for now.
def frame(n):
    global mode
    ty = inb[inpos + 3]
    fl = inb[inpos + 4]
    sid = ((inb[inpos + 5] & 127) << 24) + (inb[inpos + 6] << 16) + (inb[inpos + 7] << 8) + inb[inpos + 8]
    p = inpos + 9
    # a header block goes on in CONTINUATION frames of the same stream, and nothing else
    if inblock == 1:
        if ty != 9:
            return fail(1)
        if sid != hbsid:
            return fail(1)
        gather(p, n)
        if (fl & 4) == 4:
            return endblock()
        return 0
    if mode == 1:
        if ty != 4:
            return fail(1)
        if (fl & 1) == 1:
            return fail(1)
        mode = 2
    if ty == 0:
        return data(n, fl, sid, p)
    if ty == 1:
        return headers(n, fl, sid, p)
    if ty == 2:
        if n != 5:
            return fail(6)
        if sid == 0:
            return fail(1)
        return 0
    if ty == 3:
        return rststream(n, sid, p)
    if ty == 4:
        return settings(n, fl, sid, p)
    if ty == 5:
        return fail(1)
    if ty == 6:
        return ping(n, fl, sid, p)
    if ty == 7:
        return goawayf(n, sid)
    if ty == 8:
        return winupdate(n, sid, p)
    if ty == 9:
        return fail(1)
    return 0


def gather(p, n):
    global hblen, hbover
    if hblen + n > 32768:
        hbover = 1
        return 0
    e = p + n
    while p < e:
        hblk[hblen] = inb[p]
        hblen += 1
        p += 1
    return 0


def headers(n, fl, sid, p):
    global inblock, hbsid, hbflags, hblen, hbover
    if sid == 0:
        return fail(1)
    if (sid & 1) == 0:
        return fail(1)
    q = p
    e = p + n
    if (fl & 8) == 8:
        if n == 0:
            return fail(1)
        pad = inb[q]
        q += 1
        if pad + 1 > n:
            return fail(1)
        e = e - pad
    if (fl & 32) == 32:
        q += 5
        if q > e:
            return fail(1)
    # a new stream while this one is answered: it waits, unless the caller waits for the window
    if sid > lastsid:
        if busy() == 1:
            if reqopen == 0:
                if draining == 0:
                    return 1
    hbsid = sid
    hbflags = fl
    hblen = 0
    hbover = 0
    inblock = 1
    gather(q, e - q)
    if (fl & 4) == 4:
        return endblock()
    return 0


def endblock():
    global inblock, lastsid
    inblock = 0
    sid = hbsid
    fl = hbflags
    if hbover == 1:
        return fail(11)
    tr = 0
    if sid == cur:
        if reqopen == 1:
            tr = 1
    # trailers of the request being read: kept out of the request, they end its body
    if tr == 1:
        if decode(0) == 1:
            return fail(9)
        if (fl & 1) == 0:
            malformed()
            return 0
        endbody()
        return 0
    if sid > lastsid:
        lastsid = sid
        if busy() == 1:
            if decode(0) == 1:
                return fail(9)
            rst(sid, 7)
            return 0
        return newreq(sid, fl)
    # a stream that has ended: its headers still change the table
    if decode(0) == 1:
        return fail(9)
    return 0


def newreq(sid, fl):
    global pseudo, bad, big, mlen, plen, alen, clen, hascl, clval, hxlen, hxpos, headreq, bodytotal
    global cur, reset, respdone, rs, rfin, endsent, dbpos, dblen, rblen, lblen, swin, rswin
    global bqhead, bqcount, chrem, stpos, stlen, reqopen, bodyend
    pseudo = 0
    bad = 0
    big = 0
    mlen = 0
    plen = 0
    alen = 0
    clen = 0
    hascl = 0
    clval = 0
    hxlen = 0
    hxpos = 0
    headreq = 0
    bodytotal = 0
    if decode(1) == 1:
        return fail(9)
    if bad == 0:
        finishhead(fl & 1)
    if bad == 1:
        hxlen = 0
        rst(sid, 1)
        return 0
    if big == 1:
        hxlen = 0
        answer431(sid, fl)
        return 0
    cur = sid
    reset = 0
    respdone = 0
    rs = 1
    rfin = 0
    endsent = 0
    dbpos = 0
    dblen = 0
    rblen = 0
    lblen = 0
    swin = 4294967296 + iwin
    rswin = 65535
    bqhead = 0
    bqcount = 0
    chrem = 0
    stpos = 0
    stlen = 0
    bodyend = 0
    reqopen = 1
    if (fl & 1) == 1:
        reqopen = 0
    return 0


# Header lists too long for the application are answered here: 431, and the body is not wanted
def answer431(sid, fl):
    whead(5, 1, 5, sid)
    wb(8)
    wb(3)
    wb(52)
    wb(51)
    wb(49)
    if (fl & 1) == 0:
        rst(sid, 0)
    return 0


# ---- HPACK (RFC 7541) ----
# Decode the block hblk[0 .. hblen). sink १: each field goes into the request; ०: only the
# table changes. Returns १ for a block that cannot be decoded (COMPRESSION_ERROR).
def decode(sink):
    global hp, herr, dmax
    hp = 0
    herr = 0
    first = 1
    while hp < hblen:
        b = hblk[hp]
        if b > 127:
            k = readint(7)
            if k == 0:
                herr = 1
            if herr == 0:
                fetch(k, 1)
            if herr == 0:
                if sink == 1:
                    field()
            first = 0
        else:
            if b > 63:
                k = readint(6)
                if herr == 0:
                    literal(k)
                if herr == 0:
                    insert()
                if herr == 0:
                    if sink == 1:
                        field()
                first = 0
            else:
                if b > 31:
                    # a table size update comes before the first field
                    if first == 0:
                        herr = 1
                    k = readint(5)
                    if k > 4096:
                        herr = 1
                    if herr == 0:
                        dmax = k
                        evict(0)
                else:
                    k = readint(4)
                    if herr == 0:
                        literal(k)
                    if herr == 0:
                        if sink == 1:
                            field()
                    first = 0
        if herr == 1:
            hp = hblen
    return herr


# An integer with an nb-bit prefix (RFC 7541 5.1), at most 2^nb + 2^28
def readint(nb):
    global hp, herr
    mask = (1 << nb) - 1
    v = hblk[hp] & mask
    hp += 1
    if v < mask:
        return v
    m = 0
    going = 1
    while going == 1:
        if hp < hblen:
            b = hblk[hp]
            hp += 1
            v = v + ((b & 127) << m)
            m += 7
            if b < 128:
                going = 0
            else:
                if m > 27:
                    herr = 1
                    going = 0
        else:
            herr = 1
            going = 0
    return v


# Entry k of the static or dynamic table into nbuf (and vbuf when both is १)
def fetch(k, both):
    global nlen, nreal, vlen, vreal, herr
    if k < 62:
        s = sofs[k]
        n = snl[k]
        v = svl[k]
        i = 0
        while i < n:
            nbuf[i] = stb[s + i]
            i += 1
        nlen = n
        nreal = n
        if both == 1:
            i = 0
            while i < v:
                vbuf[i] = stb[s + n + i]
                i += 1
            vlen = v
            vreal = v
        return 0
    j = k - 61
    if j > dcount:
        herr = 1
        return 0
    e = (dhead + 128 - j) % 128
    s = dstart[e]
    n = dnl[e]
    v = dvl[e]
    i = 0
    while i < n:
        nbuf[i] = dbuf[(s + i) % 4096]
        i += 1
    nlen = n
    nreal = n
    if both == 1:
        i = 0
        while i < v:
            vbuf[i] = dbuf[(s + n + i) % 4096]
            i += 1
        vlen = v
        vreal = v
    return 0


def literal(k):
    if k == 0:
        readstr(0)
    else:
        fetch(k, 0)
    if herr == 0:
        readstr(1)
    return 0


def put(which, i, v):
    if i < 8192:
        if which == 0:
            nbuf[i] = v
        else:
            vbuf[i] = v
    return 0


# A string literal (RFC 7541 5.2) into nbuf (which ०) or vbuf (१): at most 8,192 octets are
# kept, and nreal / vreal say how long it was. Huffman codes are read bit by bit against the
# canonical code; the padding must be at most seven bits, all ones (5.2), and EOS is refused.
def readstr(which):
    global hp, herr, nlen, nreal, vlen, vreal
    if hp < hblen:
        hf = hblk[hp] & 128
    else:
        herr = 1
        return 0
    n = readint(7)
    if herr == 1:
        return 0
    if n > hblen - hp:
        herr = 1
        return 0
    e = hp + n
    cnt = 0
    if hf == 0:
        while hp < e:
            put(which, cnt, hblk[hp])
            cnt += 1
            hp += 1
    else:
        code = 0
        cl = 0
        while hp < e:
            b = hblk[hp]
            hp += 1
            i = 0
            while i < 8:
                code = code * 2 + (b >> (7 - i) & 1)
                cl += 1
                if cl > 30:
                    herr = 1
                    code = 0
                    cl = 0
                else:
                    f = hfirst[cl]
                    if code < f:
                        f = f
                    else:
                        d = code - f
                        if d < hcnt[cl]:
                            sym = hoff[cl] + d
                            if sym == 256:
                                herr = 1
                            else:
                                put(which, cnt, hsym[sym])
                                cnt += 1
                            code = 0
                            cl = 0
                i += 1
        if cl > 7:
            herr = 1
        if code != (1 << cl) - 1:
            herr = 1
    kept = cnt
    if kept > 8192:
        kept = 8192
    if which == 0:
        nlen = kept
        nreal = cnt
    else:
        vlen = kept
        vreal = cnt
    return 0


# Drop the oldest entries until one of size need fits
def evict(need):
    global dcount, dsize
    going = 1
    while going == 1:
        going = 0
        if dcount > 0:
            if dsize + need > dmax:
                o = (dhead + 128 - dcount) % 128
                dsize = dsize - (dnl[o] + dvl[o] + 32)
                dcount -= 1
                going = 1
    return 0


# Add the field in nbuf / vbuf to the dynamic table (RFC 7541 4.4)
def insert():
    global dhead, dcount, dsize, dtail
    size = nreal + vreal + 32
    evict(size)
    if size > dmax:
        return 0
    dstart[dhead] = dtail
    dnl[dhead] = nlen
    dvl[dhead] = vlen
    i = 0
    while i < nlen:
        dbuf[(dtail + i) % 4096] = nbuf[i]
        i += 1
    dtail = (dtail + nlen) % 4096
    i = 0
    while i < vlen:
        dbuf[(dtail + i) % 4096] = vbuf[i]
        i += 1
    dtail = (dtail + vlen) % 4096
    dhead = (dhead + 1) % 128
    dcount += 1
    dsize += size
    return 0


# ---- the request, as HTTP/1.1 ----
def hput(v):
    global hxlen, big
    if hxlen < 16384:
        hx[hxlen] = v
        hxlen += 1
    else:
        big = 1
    return 0


# Is nbuf[0 .. nlen) the n octets packed in w0, w1, w2?
def nameis(n, w0, w1, w2):
    if nlen != n:
        return 0
    i = 0
    while i < n:
        w = w0
        if i > 7:
            w = w1
        if i > 15:
            w = w2
        if nbuf[i] != (w >> (8 * (i % 8)) & 255):
            return 0
        i += 1
    return 1


# Is vbuf[0 .. vlen) the n octets packed in w0, w1?
def valueis(n, w0, w1):
    if vlen != n:
        return 0
    i = 0
    while i < n:
        w = w0
        if i > 7:
            w = w1
        if vbuf[i] != (w >> (8 * (i % 8)) & 255):
            return 0
        i += 1
    return 1


# One field of the request (RFC 9113 8.2, 8.3): checked, then written as HTTP/1.1
def field():
    global bad, big, pseudo, mlen, plen, alen, clen, hascl, clval
    if nreal > nlen:
        big = 1
        return 0
    if vreal > vlen:
        big = 1
        return 0
    if nlen == 0:
        bad = 1
        return 0
    # no NUL, CR or LF in a value, and no space or tab at either end
    i = 0
    while i < vlen:
        c = vbuf[i]
        if c == 0:
            bad = 1
        if c == 10:
            bad = 1
        if c == 13:
            bad = 1
        i += 1
    if vlen > 0:
        c = vbuf[0]
        if c == 32:
            bad = 1
        if c == 9:
            bad = 1
        c = vbuf[vlen - 1]
        if c == 32:
            bad = 1
        if c == 9:
            bad = 1
    if bad == 1:
        return 0
    if nbuf[0] == 58:
        return pseudof()
    i = 0
    while i < nlen:
        if tok[nbuf[i]] != 1:
            bad = 1
        i += 1
    if bad == 1:
        return 0
    if (pseudo & 16) == 0:
        pseudo += 16
        reqline()
    if bad == 1:
        return 0
    # fields that belong to one HTTP/1.1 connection have no place here (8.2.2)
    if nameis(10, 7598807758576447331, 28271, 0) == 1:
        bad = 1
    if nameis(10, 7596553519254300011, 25974, 0) == 1:
        bad = 1
    if nameis(16, 8026308960639218288, 7957695015191670382, 0) == 1:
        bad = 1
    if nameis(17, 8243107338930713204, 7956000646299018541, 103) == 1:
        bad = 1
    if nameis(7, 28539342341763189, 0, 0) == 1:
        bad = 1
    if bad == 1:
        return 0
    # te: only "trailers"; not passed on
    if nameis(2, 25972, 0, 0) == 1:
        if valueis(8, 8318822978005594740, 0) == 0:
            bad = 1
        return 0
    # content-length: kept to check the body against; the body is passed on chunked
    if nameis(14, 3275364211029340003, 114849160783212, 0) == 1:
        if vlen == 0:
            bad = 1
            return 0
        if vlen > 18:
            bad = 1
            return 0
        v = 0
        i = 0
        while i < vlen:
            c = vbuf[i]
            if c < 48:
                bad = 1
            if c > 57:
                bad = 1
            v = v * 10 + (c & 15)
            i += 1
        if hascl == 1:
            if v != clval:
                bad = 1
        hascl = 1
        clval = v
        return 0
    # host: :authority comes first when both are sent
    if nameis(4, 1953722216, 0, 0) == 1:
        if (pseudo & 8) == 8:
            return 0
    if nameis(6, 127970252453989, 0, 0) == 1:
        return 0
    # cookie: the pieces are joined with "; " into one field (8.2.3)
    if nameis(6, 111503448436579, 0, 0) == 1:
        if clen > 0:
            cput(59)
            cput(32)
        i = 0
        while i < vlen:
            cput(vbuf[i])
            i += 1
        return 0
    i = 0
    while i < nlen:
        hput(nbuf[i])
        i += 1
    hput(58)
    hput(32)
    i = 0
    while i < vlen:
        hput(vbuf[i])
        i += 1
    hput(13)
    hput(10)
    return 0


def cput(v):
    global clen, big
    if clen < 8192:
        cbuf[clen] = v
        clen += 1
    else:
        big = 1
    return 0


# :method, :path, :scheme, :authority: each once, before any other field
def pseudof():
    global bad, pseudo, mlen, plen, alen
    if (pseudo & 16) == 16:
        bad = 1
        return 0
    bit = 0
    if nameis(7, 28269992091151674, 0, 0) == 1:
        bit = 1
    if nameis(5, 448629141562, 0, 0) == 1:
        bit = 2
    if nameis(7, 28549254958248762, 0, 0) == 1:
        bit = 4
    if nameis(10, 7598258015748579642, 31092, 0) == 1:
        bit = 8
    if bit == 0:
        bad = 1
        return 0
    if (pseudo & bit) == bit:
        bad = 1
        return 0
    pseudo += bit
    if vlen == 0:
        bad = 1
        return 0
    i = 0
    while i < vlen:
        c = vbuf[i]
        if bit == 1:
            if tok[c] == 0:
                bad = 1
            mbuf[i] = c
        if bit == 2:
            if c < 33:
                bad = 1
            if c == 127:
                bad = 1
            pbuf[i] = c
        if bit == 4:
            if tok[c] == 0:
                bad = 1
        if bit == 8:
            if c < 33:
                bad = 1
            if c == 127:
                bad = 1
            if c == 47:
                bad = 1
            abuf[i] = c
        i += 1
    if bit == 1:
        mlen = vlen
    if bit == 2:
        plen = vlen
        # a path starts with "/", or is "*" (OPTIONS)
        if pbuf[0] != 47:
            if plen != 1:
                bad = 1
            if pbuf[0] != 42:
                bad = 1
    if bit == 8:
        alen = vlen
    return 0


# The request line and Host, written once the pseudo-header fields are all in
def reqline():
    global bad, pseudo, headreq
    if (pseudo & 7) != 7:
        bad = 1
        return 0
    if (pseudo & 32) == 32:
        return 0
    pseudo += 32
    i = 0
    while i < mlen:
        hput(mbuf[i])
        i += 1
    hput(32)
    i = 0
    while i < plen:
        hput(pbuf[i])
        i += 1
    hput(32)
    # "HTTP/1.1\r\n"
    i = 0
    while i < 8:
        hput(3543824036068086856 >> (8 * i) & 255)
        i += 1
    hput(13)
    hput(10)
    if alen > 0:
        hput(104)
        hput(111)
        hput(115)
        hput(116)
        hput(58)
        hput(32)
        i = 0
        while i < alen:
            hput(abuf[i])
            i += 1
        hput(13)
        hput(10)
    headreq = 0
    if mlen == 4:
        if mbuf[0] == 72:
            if mbuf[1] == 69:
                if mbuf[2] == 65:
                    if mbuf[3] == 68:
                        headreq = 1
    return 0


# The end of the header text: the cookies, how the body comes, the empty line
def finishhead(endstream):
    global bad
    if (pseudo & 32) == 0:
        reqline()
    if bad == 1:
        return 0
    if endstream == 1:
        if hascl == 1:
            if clval != 0:
                bad = 1
                return 0
    if clen > 0:
        hput(99)
        hput(111)
        hput(111)
        hput(107)
        hput(105)
        hput(101)
        hput(58)
        hput(32)
        i = 0
        while i < clen:
            hput(cbuf[i])
            i += 1
        hput(13)
        hput(10)
    if endstream == 0:
        # "transfer-encoding: chunked\r\n"
        hput(116)
        hput(114)
        hput(97)
        hput(110)
        hput(115)
        hput(102)
        hput(101)
        hput(114)
        hput(45)
        hput(101)
        hput(110)
        hput(99)
        hput(111)
        hput(100)
        hput(105)
        hput(110)
        hput(103)
        hput(58)
        hput(32)
        hput(99)
        hput(104)
        hput(117)
        hput(110)
        hput(107)
        hput(101)
        hput(100)
        hput(13)
        hput(10)
    hput(13)
    hput(10)
    return 0


# ---- the request body ----
def data(n, fl, sid, p):
    global rcwin, rswin, bqcount, bodytotal
    if sid == 0:
        return fail(1)
    if sid > lastsid:
        return fail(1)
    q = p
    e = p + n
    if (fl & 8) == 8:
        if n == 0:
            return fail(1)
        pad = inb[q]
        q += 1
        if pad + 1 > n:
            return fail(1)
        e = e - pad
    if n > rcwin:
        return fail(3)
    rcwin = rcwin - n
    live = 0
    if sid == cur:
        if reqopen == 1:
            live = 1
    # a stream that has ended or was refused: its octets are dropped and the window given back
    if live == 0:
        if n > 0:
            wupdate(0, n)
            rcwin += n
        return 0
    if n > rswin:
        return fail(3)
    rswin = rswin - n
    m = e - q
    # padding is given back at once
    if n > m:
        wupdate(0, n - m)
        rcwin = rcwin + (n - m)
        if (fl & 1) == 0:
            wupdate(sid, n - m)
            rswin = rswin + (n - m)
    if bqcount + m > 65536:
        return fail(3)
    t = (bqhead + bqcount) % 65536
    while q < e:
        bq[t] = inb[q]
        t = (t + 1) % 65536
        q += 1
    bqcount += m
    bodytotal += m
    if hascl == 1:
        if bodytotal > clval:
            malformed()
            return 0
    if (fl & 1) == 1:
        if hascl == 1:
            if bodytotal != clval:
                malformed()
                return 0
        endbody()
    return 0


def endbody():
    global reqopen, bodyend
    reqopen = 0
    bodyend = 1
    return 0


# A request that breaks the rules part-way: the stream is reset, and its body ends in a chunk
# the application refuses, so that nothing is done with half of it
def malformed():
    global reqopen, bodyend, reset
    rst(cur, 1)
    reqopen = 0
    bodyend = 3
    reset = 1
    return 0


def stage(v):
    global stlen
    stg[stlen] = v
    stlen += 1
    return 0


# The next octet of the request for the application, or 256 when there is none yet:
# the header text, then the body as chunks of what has arrived, then "0\r\n\r\n"
def take():
    global stpos, stlen, hxpos, chrem, bqhead, bqcount, credit, bodyend
    if stpos < stlen:
        v = stg[stpos]
        stpos += 1
        return v
    if hxpos < hxlen:
        v = hx[hxpos]
        hxpos += 1
        return v
    if chrem > 0:
        v = bq[bqhead]
        bqhead = (bqhead + 1) % 65536
        bqcount -= 1
        chrem -= 1
        credit += 1
        if chrem == 0:
            stpos = 0
            stlen = 0
            stage(13)
            stage(10)
        return v
    stpos = 0
    stlen = 0
    if bqcount > 0:
        chrem = bqcount
        sh = 20
        while sh > 0:
            sh = sh - 4
            d = chrem >> sh & 15
            if chrem >> sh > 0:
                if d < 10:
                    stage(48 + d)
                else:
                    stage(87 + d)
        stage(13)
        stage(10)
    else:
        if bodyend == 1:
            bodyend = 2
            stage(48)
            stage(13)
            stage(10)
            stage(13)
            stage(10)
        if bodyend == 3:
            bodyend = 2
            stage(122)
            stage(13)
            stage(10)
            stage(13)
            stage(10)
    if stlen > 0:
        stpos = 1
        return stg[0]
    return 256


# Give the client back the window for the body octets the application has taken
def credits():
    global credit, rcwin, rswin
    if credit == 0:
        return 0
    if credit < 4096:
        if bqcount > 0:
            return 0
    wupdate(0, credit)
    rcwin += credit
    if reqopen == 1:
        wupdate(cur, credit)
        rswin += credit
    credit = 0
    return 0


# ---- control frames ----
def rststream(n, sid, p):
    global reset, reqopen, bodyend
    if n != 4:
        return fail(6)
    if sid == 0:
        return fail(1)
    if sid > lastsid:
        return fail(1)
    if sid == cur:
        reset = 1
        if reqopen == 1:
            reqopen = 0
            bodyend = 3
    return 0


def settings(n, fl, sid, p):
    if sid != 0:
        return fail(1)
    if (fl & 1) == 1:
        if n != 0:
            return fail(6)
        return 0
    if n % 6 != 0:
        return fail(6)
    r = applyset(inb, p, n)
    if r > 0:
        return fail(r)
    whead(0, 4, 1, 0)
    return 0


# Settings at src[p .. p+n): returns ० or the code of the error
def applyset(src: B, p, n):
    global swin, iwin
    i = 0
    while i < n:
        k = (src[p + i] << 8) + src[p + i + 1]
        v = (src[p + i + 2] << 24) + (src[p + i + 3] << 16) + (src[p + i + 4] << 8) + src[p + i + 5]
        if k == 2:
            if v > 1:
                return 1
        if k == 4:
            if v > 2147483647:
                return 3
            swin = swin + v
            swin = swin - iwin
            iwin = v
        if k == 5:
            if v < 16384:
                return 1
            if v > 16777215:
                return 1
        i += 6
    return 0


def ping(n, fl, sid, p):
    if n != 8:
        return fail(6)
    if sid != 0:
        return fail(1)
    if (fl & 1) == 0:
        whead(8, 6, 1, 0)
        i = 0
        while i < 8:
            wb(inb[p + i])
            i += 1
    return 0


def goawayf(n, sid):
    global goaway
    if sid != 0:
        return fail(1)
    if n < 8:
        return fail(6)
    goaway = 1
    return 0


def winupdate(n, sid, p):
    global cwin, swin, reset
    if n != 4:
        return fail(6)
    inc = ((inb[p] & 127) << 24) + (inb[p + 1] << 16) + (inb[p + 2] << 8) + inb[p + 3]
    if sid == 0:
        if inc == 0:
            return fail(1)
        cwin += inc
        if cwin > 4294967296 + 2147483647:
            return fail(3)
        return 0
    if sid > lastsid:
        return fail(1)
    if sid == cur:
        if inc == 0:
            rst(sid, 1)
            reset = 1
            return 0
        swin += inc
        if swin > 4294967296 + 2147483647:
            rst(sid, 3)
            reset = 1
    return 0


# The HTTP2-Settings field of an upgrade (RFC 7540 3.2.1): base64url, one character at a time
def upchar(c):
    global upn, upacc, upbits
    v = 64
    if c > 64:
        if c < 91:
            v = c - 65
    if c > 96:
        if c < 123:
            v = c - 71
    if c > 47:
        if c < 58:
            v = c + 4
    if c == 45:
        v = 62
    if c == 95:
        v = 63
    if v == 64:
        return 0
    upacc = (upacc * 64 + v) & 65535
    upbits += 6
    if upbits > 7:
        upbits = upbits - 8
        if upn < 600:
            ups[upn] = upacc >> upbits & 255
            upn += 1
    return 0


def upapply():
    n = upn - upn % 6
    return applyset(ups, 0, n)


# ---- the response, from HTTP/1.1 into frames ----
def rput(v):
    global rblen
    if rblen < 16384:
        rb[rblen] = v
        rblen += 1
    return 0


# An integer with a 7-bit prefix and the top bit clear: a string length (RFC 7541 5.1)
def rint(v):
    if v < 127:
        rput(v)
        return 0
    rput(127)
    v = v - 127
    while v > 127:
        rput((v & 127) + 128)
        v = v >> 7
    rput(v)
    return 0


# One octet the application sends. Returns १ when it was not taken: the caller lets the
# window open (reads the client's frames) and offers it again.
def feed(v):
    global lblen, rrem, rs
    if mode == 3:
        return 0
    if rs == 0:
        return 0
    if rs < 3:
        return lineoctet(v)
    if rs == 8:
        return lineoctet(v)
    if rs == 3:
        if body(v) == 1:
            return 1
        rrem -= 1
        if rrem == 0:
            rend()
        return 0
    if rs == 4:
        if v == 10:
            if rrem == 0:
                rs = 8
            else:
                rs = 6
            return 0
        if v == 59:
            rs = 5
            return 0
        d = 16
        if v > 47:
            if v < 58:
                d = v - 48
        if v > 96:
            if v < 103:
                d = v - 87
        if v > 64:
            if v < 71:
                d = v - 55
        if d < 16:
            rrem = rrem * 16 + d
        return 0
    if rs == 5:
        if v == 10:
            if rrem == 0:
                rs = 8
            else:
                rs = 6
        return 0
    if rs == 6:
        if body(v) == 1:
            return 1
        rrem -= 1
        if rrem == 0:
            rs = 7
        return 0
    if rs == 7:
        if v == 10:
            rs = 4
            rrem = 0
        return 0
    if rs == 9:
        return body(v)
    return 0


def lineoctet(v):
    global lblen
    if v == 10:
        line()
        lblen = 0
        return 0
    if lblen < 8192:
        lb[lblen] = v
        lblen += 1
    return 0


def body(v):
    global dbpos, dblen
    if reset == 1:
        return 0
    if dblen == 16384:
        pump()
    if dblen == 16384:
        if dbpos > 0:
            i = 0
            while dbpos < dblen:
                db[i] = db[dbpos]
                i += 1
                dbpos += 1
            dblen = i
            dbpos = 0
    if dblen == 16384:
        return 1
    db[dblen] = v
    dblen += 1
    return 0


def line():
    global lblen, rs, status, rblen, rchunked, rhascl, rcl
    if lblen > 0:
        if lb[lblen - 1] == 13:
            lblen -= 1
    if rs == 1:
        status = 0
        if lblen > 11:
            status = (lb[9] & 15) * 100 + (lb[10] & 15) * 10 + (lb[11] & 15)
        rblen = 0
        rchunked = 0
        rhascl = 0
        rcl = 0
        statusrep()
        rs = 2
        return 0
    if rs == 2:
        if lblen == 0:
            return hdrend()
        return hdrline()
    if rs == 8:
        if lblen == 0:
            rend()
    return 0


# :status, from the static table when it is there (RFC 7541 Appendix A, 8 .. 14)
def statusrep():
    ix = 0
    if status == 200:
        ix = 8
    if status == 204:
        ix = 9
    if status == 206:
        ix = 10
    if status == 304:
        ix = 11
    if status == 400:
        ix = 12
    if status == 404:
        ix = 13
    if status == 500:
        ix = 14
    if ix > 0:
        rput(128 + ix)
        return 0
    rput(8)
    rput(3)
    rput(48 + status // 100)
    rput(48 + status // 10 % 10)
    rput(48 + status % 10)
    return 0


# Is lb[a .. a+n), read in lowercase, the n octets packed in w0, w1, w2?
def lbis(a, n, w0, w1, w2):
    i = 0
    while i < n:
        w = w0
        if i > 7:
            w = w1
        if i > 15:
            w = w2
        c = lb[a + i]
        if c > 64:
            if c < 91:
                c += 32
        if c != (w >> (8 * (i % 8)) & 255):
            return 0
        i += 1
    return 1


# Does lb[a .. e) hold the n octets packed in w0, in any case?
def lbhas(a, e, n, w0):
    while a + n < e + 1:
        if lbis(a, n, w0, 0, 0) == 1:
            return 1
        a += 1
    return 0


def hdrline():
    global closeafter, rchunked, rhascl, rcl
    c = 0
    while c < lblen:
        if lb[c] == 58:
            c = c + 100000
        else:
            c += 1
    if c < 100000:
        return 0
    c = c - 100000
    a = c + 1
    while a < lblen:
        if lb[a] == 32:
            a += 1
        else:
            if lb[a] == 9:
                a += 1
            else:
                a = a + 100000
    if a > 99999:
        a = a - 100000
    e = lblen
    going = 1
    while going == 1:
        going = 0
        if e > a:
            if lb[e - 1] == 32:
                e -= 1
                going = 1
    if c == 10:
        if lbis(0, 10, 7598807758576447331, 28271, 0) == 1:
            if lbhas(a, e, 5, 435728378979) == 1:
                closeafter = 1
            return 0
        if lbis(0, 10, 7596553519254300011, 25974, 0) == 1:
            return 0
    if c == 16:
        if lbis(0, 16, 8026308960639218288, 7957695015191670382, 0) == 1:
            return 0
    if c == 7:
        if lbis(0, 7, 28539342341763189, 0, 0) == 1:
            return 0
    if c == 17:
        if lbis(0, 17, 8243107338930713204, 7956000646299018541, 103) == 1:
            if lbhas(a, e, 7, 28259009760159843) == 1:
                rchunked = 1
            return 0
    if c == 14:
        if lbis(0, 14, 3275364211029340003, 114849160783212, 0) == 1:
            rhascl = 1
            rcl = 0
            i = a
            while i < e:
                rcl = rcl * 10 + (lb[i] & 15)
                i += 1
    # a literal field without indexing, with a new name (RFC 7541 6.2.2), in lowercase
    rput(0)
    rint(c)
    i = 0
    while i < c:
        v = lb[i]
        if v > 64:
            if v < 91:
                v += 32
        rput(v)
        i += 1
    rint(e - a)
    i = a
    while i < e:
        rput(lb[i])
        i += 1
    return 0


# The response's header block, in a HEADERS frame and as many CONTINUATION frames as it needs
def sendhead(es):
    if reset == 1:
        return 0
    a = 0
    ty = 1
    going = 1
    while going == 1:
        n = rblen - a
        fl = 0
        if ty == 1:
            fl = es
        if n > 16384:
            n = 16384
        else:
            fl += 4
            going = 0
        whead(n, ty, fl, cur)
        i = 0
        while i < n:
            wb(rb[a + i])
            i += 1
        a += n
        ty = 9
    return 0


def hdrend():
    global rs, rrem, rfin, endsent, rblen
    # 1xx: an interim response; the final one follows
    if status < 200:
        sendhead(0)
        rblen = 0
        rs = 1
        return 0
    nobody = 0
    if headreq == 1:
        nobody = 1
    if status == 204:
        nobody = 1
    if status == 304:
        nobody = 1
    if rhascl == 1:
        if rcl == 0:
            nobody = 1
    if nobody == 1:
        sendhead(1)
        endsent = 1
        rfin = 1
        rs = 0
        pump()
        return 0
    sendhead(0)
    if rchunked == 1:
        rs = 4
        rrem = 0
        return 0
    if rhascl == 1:
        rs = 3
        rrem = rcl
        return 0
    rs = 9
    return 0


def rend():
    global rfin, rs
    rfin = 1
    rs = 0
    pump()
    return 0


# The connection closes after this response (the application said Connection: close), or
# the body ends with the connection: called by the caller when it ends
def finish():
    global rfin, rs
    if rs == 9:
        rfin = 1
        rs = 0
        pump()
    return 0


def avail(w):
    if w > 4294967296:
        return w - 4294967296
    return 0


# Send as much of the body as the windows allow. The last DATA frame carries END_STREAM.
def pump():
    global dbpos, dblen, cwin, swin, endsent
    if reset == 1:
        dbpos = 0
        dblen = 0
    going = 1
    while going == 1:
        going = 0
        left = dblen - dbpos
        if left > 0:
            n = left
            if n > 16384:
                n = 16384
            a = avail(cwin)
            if n > a:
                n = a
            a = avail(swin)
            if n > a:
                n = a
            if n > 0:
                es = 0
                if rfin == 1:
                    if n == left:
                        es = 1
                whead(n, 0, es, cur)
                i = 0
                while i < n:
                    wb(db[dbpos + i])
                    i += 1
                cwin = cwin - n
                swin = swin - n
                dbpos += n
                if es == 1:
                    endsent = 1
                going = 1
    if dbpos == dblen:
        dbpos = 0
        dblen = 0
    if rfin == 1:
        if dblen == 0:
            if endsent == 0:
                if reset == 0:
                    whead(0, 0, 1, cur)
                endsent = 1
            finished()
    return 0


def finished():
    global respdone, rfin
    if respdone == 1:
        return 0
    respdone = 1
    rfin = 0
    if closeafter == 1:
        fail(0)
    return 0


# How many octets of the response are waiting for the window
def pending():
    return dblen - dbpos


def outclear():
    global outlen
    outlen = 0
    return 0


def setdrain(v):
    global draining
    draining = v
    return 0


def sethead(v):
    global headreq
    headreq = v
    return 0


# For the caller: १ while the connection is open, the client's GOAWAY, the frames to send,
# and the preface (to recognise a client that starts with it)
def alive():
    if mode == 3:
        return 0
    return 1


def gone():
    return goaway


def outn():
    return outlen


def outat(i):
    return outb[i]


def preat(i):
    init()
    return pre[i]
