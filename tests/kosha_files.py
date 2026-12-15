#!/usr/bin/env python3
"""Write KoshaDB recovery files into a test directory, in KoshaDB v0.9's own formats.

  kosha_files.py wal DIR            a write-ahead log (कोषअग्रलेखः) left by a process that stopped before its
                                    checkpoint: transaction T commits an update of key 102 to 777, a delete
                                    of key 101 and an insert of key 5000 (1000, 4); T+1 updates key 103 and
                                    never commits; T+2 inserts key 5001 and aborts. T is the manifest's
                                    transaction count. The log ends in a torn tail, as KoshaDB's crash-sim
                                    leaves it.
  kosha_files.py journal DIR NEWER  a whole commit journal (कोषदैनिकी) in DIR holding every file of NEWER
                                    that differs from DIR's: a commit that reached its journal but not its
                                    files. Prints the number of images.
"""
import os
import struct
import sys


def crc32c(octets):
    c = 0xFFFFFFFF
    for x in octets:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ (0x82F63B78 if c & 1 else 0)
    return c ^ 0xFFFFFFFF


def write_wal(d):
    manifest = open(os.path.join(d, "कोषसूची"), "rb").read()
    count, = struct.unpack_from("<Q", manifest, 8)
    seq, = struct.unpack_from("<Q", manifest, 24)  # the last checkpoint's WAL number
    t = count
    # (transaction, action, key, value 1, value 2); actions: 1 begin 2 insert 3 update 4 delete 5 commit 6 abort
    records = [(t, 1, 0, 0, 0), (t, 3, 102, 777, 0), (t, 4, 101, 0, 0), (t, 2, 5000, 1000, 4), (t, 5, 0, 0, 0),
               (t + 1, 1, 0, 0, 0), (t + 1, 3, 103, 5, 0),
               (t + 2, 1, 0, 0, 0), (t + 2, 2, 5001, 500, 2), (t + 2, 6, 0, 0, 0)]
    out = b""
    for r in records:
        seq += 1
        body = struct.pack("<6Q", seq, *r)
        out += body + struct.pack("<Q", crc32c(body))
    with open(os.path.join(d, "कोषअग्रलेखः"), "wb") as f:
        f.write(out + b"\xde\xad\xbe\xef" + b"\0" * 8)


def page_number(name):
    digits = name.encode()[len("कोषपृष्ठम्".encode()):]
    return int("".join(str(digits[i + 2] - 0xA6) for i in range(0, len(digits), 3)))


def write_journal(d, newer):
    records = b""
    n = 0
    for name in sorted(os.listdir(newer)):
        if name in ("कोषअग्रलेखः", "कोषदैनिकी"):
            continue
        image = open(os.path.join(newer, name), "rb").read()
        old = os.path.join(d, name)
        if os.path.exists(old) and open(old, "rb").read() == image:
            continue
        target = 0  # a named file; row pages 8..63 are named by their number instead
        if name.startswith("कोषपृष्ठम्") and page_number(name) >= 8:
            target = page_number(name)
        nb = name.encode()
        records += struct.pack("<3Q", target, len(nb), len(image)) + nb + image
        n += 1
    s1 = s2 = 0
    pos = 0
    while pos < len(records):
        target, nl, il = struct.unpack_from("<3Q", records, pos)
        s1 = (s1 + target + nl + il) % 2**64
        s2 = (s2 + s1) % 2**64
        for x in records[pos + 24: pos + 24 + nl + il]:
            s1 = (s1 + x) % 2**64
            s2 = (s2 + s1) % 2**64
        pos += 24 + nl + il
    head = struct.pack("<4Q", 3624916394326576971, 0, n, 32 + len(records) + 16)  # "KOSHAJN2"
    with open(os.path.join(d, "कोषदैनिकी"), "wb") as f:
        f.write(head + records + struct.pack("<2Q", s1, s2))
    return n


if __name__ == "__main__":
    if sys.argv[1:2] == ["wal"] and len(sys.argv) == 3:
        write_wal(sys.argv[2])
    elif sys.argv[1:2] == ["journal"] and len(sys.argv) == 4:
        print(write_journal(sys.argv[2], sys.argv[3]))
    else:
        sys.exit(__doc__)
