import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t1gen import translate
PUBLIC = {"inflate", "result_byte"}
NAMES = dict(
 ready="विसिद्धम्", out="विस्तृतम्", out_pos="विफस्था", out_lim="विफसीमा", err="विदोषः", inp_pos="पठस्था",
 inp_end="मूलान्तः", total_end="कुलान्तः", tail="तल्लम्बः", bitbuf="बिन्दुकोषः", bitcnt="बिन्दुगणः",
 lbase="दैमूलम्", lextra="दैअधिकम्", dbase="दूमूलम्", dextra="दूअधिकम्", lcount="अक्षरगणना", lsym="अक्षरचिह्नानि",
 dcount="दूरीगणना", dsym="दूरीचिह्नानि", lens="मानानि", offs="स्थानानि", order="मानक्रमः",
 setup="विसज्जता", byte_at="मूलवर्णः", bits="बिन्दवः", put="निर्गमः", construct="कूटरचना", decode="चिह्नपठनम्",
 codes="खण्डपठनम्", stored="अक्षतखण्डः", fixed="स्थिरकूटम्", dynamic="चलकूटम्", inflate="विस्तारणम्",
 result_byte="फलवर्णः", tmp_="अ", src="मूलम्", p="प", q="क्ष", n="दै", v="व", count="गणना", sym="चिह्नम्",
 base="आधारः", l="ल", s="सू", left="शेषम्", code="कूटम्", first="प्रथमम्", index="क्रमः", cnt="गणः",
 go="गम", d="दू", c="च", i="इ", e="अधि", nlen="अक्षरसङ्ख्या", ndist="दूरीसङ्ख्या", ncode="मानसङ्ख्या",
 r="आवृत्तिः", start="आरम्भः", end="अन्त्यः", limit="सीमा", withtail="सलम्बः", last="अन्तिमः", t="प्रकारः",
 k="क",
)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "inflate_src.py"), encoding="utf8").read()
src = src.replace("from rt import B, W\n", "")
head = """मण्डलम् विस्तारः ॥

॰ ============================================================================
॰ विस्तारः (vistara.t1) — inflate: DEFLATE (RFC 1951) back to its octets
॰
॰ Stored, fixed and dynamic blocks. A symbol is read a bit at a time against the
॰ number of codes of each length, so no table is built beyond the code itself.
॰ Used for WebSocket messages compressed with permessage-deflate (RFC 7692).
॰
॰     दै भवति विस्तारःॱविस्तारणम् आरभ्य मूलम् ऽ आरम्भः ऽ अन्त्यः ऽ सीमा ऽ सलम्बः समाप्तम् ।
॰     ... octet क of the result is विस्तारःॱफलवर्णः क; विस्तारःॱविदोषः is ० when it was whole ...
॰
॰ With सलम्बः १ the input is read as if 00 00 ff ff followed it, as RFC 7692 asks.
॰ ============================================================================

"""
out = head + translate(src, NAMES, PUBLIC)
open(sys.argv[1], "w", encoding="utf8").write(out)
print(len(out.splitlines()), "lines")
