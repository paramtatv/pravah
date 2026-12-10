import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t1gen import translate
PUBLIC = {"find", "text", "number", "scaled", "item", "count", "check"}
NAMES = dict(vstart="मानारम्भः", vend="मानान्तः", vtype="मानप्रकारः", keybuf="कुञ्जीपात्रम्", keycap="कुञ्जीक्षमता",
 ws="रिक्तलङ्घनम्", skip_string="पाठलङ्घनम्", skip_value="मानलङ्घनम्", find="अन्वेषणम्", hexval="षोडशमानम्", hex4="चतुःषोडशम्",
 text="पाठः", number="अङ्कः०", tmp_="अ", src="मूलम्", pos="स्था", e="अन्त्यः", p="प", run="चल", c="व", sp="रिक्तम्",
 nest="नीडम्", depth="गहनता", stop="विरामः", start="आ", key="कुञ्जी", kn="कुदै", ks="कुआ", q="पश्चात्", ke="कुअन्त",
 vs="मआ", ve="मअन्त", same="समानम्", j="ज", esc="पलायनम्", a="उच्चम्", out="फलम्", cap="सीमा", n="दै", last="अन्तिमम्",
 u="वर्णाङ्कः", lo="अधरम्", ok="युक्तम्", absent="अभावे", v="मानम्")
NAMES["number"] = "सङ्ख्या"
NAMES.update(neg="ऋणम्", numok="सङ्ख्यास्थितिः", kind="प्रकारनिर्णयः", walk="क्रमणम्", item="अङ्गम्", count="गणना",
 magnitude="परिमाणम्", scaled="दशमसङ्ख्या", index="क्र", obj="वस्तुरूपम्", close="समापकः", digits="दशमाः", up="ऊर्ध्वम्",
 down="अधः", lost="लुप्तम्", ni="पूर्णाङ्काः", nf="भिन्नाङ्काः", mark="घातचिह्नम्", eneg="घातऋणम्", ex="घातः", ne="घाताङ्काः")
NAMES.update(utf8_next="अष्टकक्रमः", check_string="पाठपरीक्षा", is_hex="षोडशवर्णः", digits_end="दशाङ्कान्तः",
 check_number="सङ्ख्यापरीक्षा", check_word="शब्दपरीक्षा", member_head="सदस्यशिरः", check="परीक्षा", objs="वस्तुचिह्नानि",
 bit="आरम्भरूपम्", after="अनन्तरम्", top="शिखरम्", lit="नियतम्", w="शब्दः")
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "json_src.py"), encoding="utf8").read().replace("from rt import B, W\n", "")
head = """मण्डलम् वस्तुपठनम् ॥

॰ ============================================================================
॰ वस्तुपठनम् (vastupathana.t1) — reading a JSON text (RFC 8259)
॰
॰ Finds one member of an object by name, or one element of a list by its place,
॰ and reads the value as text or as a number. Nothing is built in memory: the
॰ value stays where it is in the source and is described by three globals.
॰
॰     प्रकारः भवति वस्तुपठनम्ॱअन्वेषणम् आरभ्य मूलम् ऽ आ ऽ अन्त्यः ऽ कुञ्जी ऽ कुदै समाप्तम् ।
॰     दै भवति वस्तुपठनम्ॱपाठः आरभ्य मूलम् ऽ वस्तुपठनम्ॱमानारम्भः ऽ वस्तुपठनम्ॱमानान्तः ऽ फलम् ऽ सीमा समाप्तम् ।
॰
॰ A nested object or list is found whole (मानप्रकारः ३ or ४): look inside it by
॰ calling अन्वेषणम्, अङ्गम् or गणना on मूलम्[मानारम्भः .. मानान्तः). There are no fractions
॰ in this language, so a number with one is read scaled: दशमसङ्ख्या with दशमाः २
॰ reads १२.५ as १२५०. The reader finds values; it does not validate the text
॰ around them. परीक्षा checks a whole text: १ when it is exactly one JSON value.
॰ ============================================================================

"""
out = head + translate(src, NAMES, PUBLIC)
open(sys.argv[1], "w", encoding="utf8").write(out)
print(len(out.splitlines()), "lines")
