import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t1gen import translate
PUBLIC = {"quality", "byterange"}
NAMES = dict(lower="लघुः", blank="रिक्तम्", match="मेलनम्", weight="भारः", quality="स्वीकार्यता",
 src="मूलम्", start="आ", e="अन्त्यः", m="प्रकारः", mlen="दै", s="श", t="त", run="चल", j="ज", p="प", c="व",
 v="मानम्", scale="स्थानम्", best="उत्तमम्", spec="विशेषः", r="र", a="क", b="ख", q="भा", k="प्र", z="परः",
 number="सङ्ख्या", byterange="खण्डयाचना", size="परिमाणम्", found="लब्धम्", x="य", y="ल", d="द",
 n="न", first="प्रथमः", last="अन्तिमः", tmp_="अ")
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "accept_src.py"), encoding="utf8").read().replace("from rt import B, W\n", "")
head = """मण्डलम् स्वीकृतिः ॥

॰ ============================================================================
॰ स्वीकृतिः (svikriti.t1) — what an Accept or a Range header asks for (RFC 9110)
॰
॰ The weight an Accept value gives one media type, in thousandths: the weight
॰ of the most specific range that names it ("text/html" before "text/*" before
॰ "*/*"), ० when no range does or its weight is ०.
॰
॰     भा भवति स्वीकृतिःॱस्वीकार्यता आरभ्य मूलम् ऽ आ ऽ अन्त्यः ऽ प्रकारः ऽ दै समाप्तम् ।
॰
॰ And the octets a Range header asks of a body of परिमाणम् octets (RFC 9110 §14.2):
॰ ० the whole body, १ none of it (416), or (first << 32) + last + 2.
॰
॰     र भवति स्वीकृतिःॱखण्डयाचना आरभ्य मूलम् ऽ आ ऽ अन्त्यः ऽ परिमाणम् समाप्तम् ।
॰ ============================================================================

"""
out = head + translate(src, NAMES, PUBLIC)
open(sys.argv[1], "w", encoding="utf8").write(out)
print(len(out.splitlines()), "lines")
