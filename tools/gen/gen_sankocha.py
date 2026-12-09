import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t1gen import translate
from names import NAMES, PUBLIC
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "deflate_src.py"), encoding="utf8").read()
src = src.replace("from rt import B, W\n", "")
head = """मण्डलम् सङ्कोचः ॥

॰ ============================================================================
॰ सङ्कोचः (sankocha.t1) — gzip (RFC 1952) with DEFLATE (RFC 1951)
॰
॰ Repeats are found with hash chains over a ३२७६८-octet window and chosen
॰ lazily (a repeat is held back one octet in case the next one is longer).
॰ Each block of १६३८४ literals and repeats is written in a Huffman code built
॰ for it, or in the fixed code when that is shorter. With शृङ्खलासीमा ३२ the
॰ output is within a few percent of zlib's default level; lower it to spend
॰ fewer instructions. The input and the output have no fixed size limit.
॰
॰     दै भवति सङ्कोचःॱसङ्कोचनम् आरभ्य मूलम् ऽ मूलदै ऽ सीमा समाप्तम् ।
॰     ... octet क of the result is सङ्कोचःॱफलवर्णः क ...
॰
॰ सङ्कोचनम् returns the compressed length, or ० when the result would not be
॰ shorter than सीमा octets (pass the input length to keep only a real saving).
॰ चक्रगणना is the CRC-32 of a slice on its own.
॰ ============================================================================

"""
out = head + translate(src, NAMES, PUBLIC)
open(sys.argv[1], "w", encoding="utf8").write(out)
print(len(out.splitlines()), "lines")
