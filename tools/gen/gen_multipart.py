import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t1gen import translate
PUBLIC = {"find", "sinit", "suse", "sbegin", "spiece", "snext", "sdata", "snameis", "sname", "sfname", "sisfile", "stype"}
NAMES = dict(pstart="खण्डारम्भः", pend="खण्डान्तः", fstart="पत्रनामारम्भः", fend="पत्रनामान्तः", tstart="प्रकारारम्भः", tend="प्रकारान्तः",
 qs="गुणारम्भः", qe="गुणान्तः", lower="लघुवर्णः", starts="शब्दारम्भः", eol="पङ्क्त्यन्तः", delim="सीमान्वेषणम्", param="गुणान्वेषणम्",
 same="समानता", find="अन्वेषणम्", tmp_="अ", src="मूलम्", pos="स्था", e="अन्त्यः", w="शब्दः", q="क", x="श", p="प", start="आ",
 bnd="सीमा", bn="सीदै", ok="युक्तम्", j="ज", r="पश्चात्", c="व", key="कुञ्जी", kn="कुदै", alt="अपरम्", an="अपरदै", named="नामितम्",
 ns="नामा", ne="नामान्त", fs="पनामा", fe="पनामान्त", ts="प्रका", te="प्रकान्त", run="चल", le="रेखान्तः", ce="सारान्तः", h="शीर्ष",
 d="द्वितीयम्", skip="रिक्तम्", hit="प्राप्तम्", fenc="पत्रनामकूटम्", extname="विस्तृतनाम", y="य", fx="पकूटम्")
NAMES.update(scap="स्रुतसीमा", sready="स्रुतसिद्धम्", scur="स्रुतवर्तमानम्", stab="स्रुतपदानि", shbuf="शीर्षपात्रम्", sdel="विभाजकः",
 sst="स्रुतावस्था", sm="मिलितम्", scarry="वाहितम्", sbs="सीमोत्तरम्", spos="स्रुतस्था", srun="धारारम्भः", spend="प्रतीक्षितम्", shl="शीर्षदै",
 sll="रेखादै", sdn="विभाजकदै", dsrc="स्रुतमूलम्", dstart="स्रुतारम्भः", dlen="स्रुतदैर्घ्यम्", sns="स्रुनामा", sne="स्रुनामान्त", sfs="स्रुपनामा",
 sfe="स्रुपनामान्त", sfx="स्रुपकूटम्", sts="स्रुप्रका", ste="स्रुप्रकान्त", snamed="स्रुनामितम्", sinit="स्रुतसज्जता", suse="स्रुतप्रयोगः",
 sbegin="स्रुतप्रारम्भः", spiece="स्रुतखण्डः", sheads="शीर्षविवेचनम्", snext="स्रुताग्रिमम्", sdata="स्रुतवर्णः", snameis="स्रुतनामसमम्",
 scopy="शीर्षप्रतिलिपिः", shex="षोडशाङ्कः", sname="स्रुतनाम", sfname="स्रुतपत्रनाम", sisfile="स्रुतपत्रमस्ति", stype="स्रुतप्रकारः",
 n="गणः", b="तलम्", hb="शीतलम्", dend="सारान्त्यः", k="पूर्वम्", i="क्र", out="फलम्", lim="फसीमा", enc="कूटम्", a="उच्चम्")
NAMES.update(cs="अक्षरविधिः", z="परः")
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "multipart_src.py"), encoding="utf8").read().replace("from rt import B, W\n", "")
head = """मण्डलम् बहुखण्डः ॥

॰ ============================================================================
॰ बहुखण्डः (bahukhanda.t1) — reading a multipart/form-data body (RFC 7578)
॰
॰ Finds one part by its field name. Nothing is copied: the part's content, its
॰ file name and its Content-Type stay where they are in the source and are
॰ described by six globals.
॰
॰     प्राप्तम् भवति बहुखण्डःॱअन्वेषणम् आरभ्य मूलम् ऽ आ ऽ अन्त्यः ऽ सीमा ऽ सीदै ऽ कुञ्जी ऽ कुदै ऽ अपरम् ऽ अपरदै समाप्तम् ।
॰
॰ सीमा is the boundary from the request's Content-Type, without the two dashes.
॰ A field name and a file name are read between their quotes as they are sent.
॰ A file name sent as filename*=UTF-8''... is found still percent-encoded, and
॰ पत्रनामकूटम् says so.
॰
॰ A body that arrives in pieces is read with स्रुतप्रारम्भः, स्रुतखण्डः and स्रुताग्रिमम्:
॰ they tell where each part begins and ends and hand its content over as it
॰ comes, holding back only what may yet turn out to be the boundary. There a
॰ part must end with CR LF before the boundary, as the standard says.
॰ ============================================================================

"""
out = head + translate(src, NAMES, PUBLIC)
open(sys.argv[1], "w", encoding="utf8").write(out)
print(len(out.splitlines()), "lines")
