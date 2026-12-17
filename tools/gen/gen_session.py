import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t1gen import translate
PUBLIC = {"init", "release", "new", "open", "destroy", "count", "seek", "remove", "put", "putnum", "getnum", "gettext", "dump", "dumpmax", "undump"}
NAMES = dict(limit="सीमा", cap="क्षमता", ready="सिद्धम्", store="कोषः", table="पदानि", tick="कालः", serial="क्रमाङ्कः", cur="वर्तमानम्",
 evicted="निष्कासिताः", vstart="मानारम्भः", vlen="मानदैर्घ्यम्", vkind="मानप्रकारः", estart="प्रविष्ट्यारम्भः", eend="प्रविष्ट्यन्तः",
 numbuf="अङ्कपात्रम्", init="सज्जता", release="विरामः", new="नवम्", open="उद्घाटनम्", destroy="नाशः", count="गणना", seek="अन्वेषणम्",
 remove="लोपः", put="स्थापनम्", putnum="अङ्कस्थापनम्", getnum="अङ्कः०", gettext="पाठः", tmp_="अ", n="दै", q="क", p="प", s="श",
 key="कुञ्जी", kn="कुदै", base="मूलम्", e="अन्त्यः", k="प्र", v="मानम्", nx="अग्रिमम्", ok="युक्तम्", j="ज", d="भेदः", kind="प्रकारः",
 val="मानानि", vn="मानदै", used="प्रयुक्तम्", old="पुरातनम्", need="आवश्यकम्", absent="अभावे", out="फलम्", lim="फसीमा", changed="परिवर्तितम्", fbuf="पत्रपात्रम्", flen="पत्रदै", fepoch="सञ्चितयुगम्",
 wnum="बृहदङ्कलेखः", rnum="बृहदङ्कपठनम्", dump="सञ्चयलेखः", dumpmax="सञ्चयसीमा", undump="सञ्चयपठनम्")
NAMES["getnum"] = "अङ्कमानम्"
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "session_src.py"), encoding="utf8").read().replace("from rt import B, W\n", "")
head = """मण्डलम् सत्रकोषः ॥

॰ ============================================================================
॰ सत्रकोषः (satrakosha.t1) — what the server remembers about each visitor
॰
॰ A fixed number of sessions, each a small store of named numbers and texts.
॰ A session is known by its place and its serial number; प्रवाहसेवा gives those
॰ to the visitor in a signed cookie and takes them back with each request.
॰ When every place is taken, a new session takes the place of the one that
॰ has gone unused the longest. Everything is in memory: it is gone when the
॰ program ends, unless प्रवाहसेवा writes it to a file (सञ्चयलेखः) and reads it back
॰ at the next start (सञ्चयपठनम्).
॰
॰     प भवति सत्रकोषःॱनवम् ।                                        ॰ a new session, now in use
॰     अ भवति सत्रकोषःॱअङ्कस्थापनम् आरभ्य कुञ्जी ऽ कुदै ऽ ४२ समाप्तम् ।
॰     म भवति सत्रकोषःॱअङ्कमानम् आरभ्य कुञ्जी ऽ कुदै ऽ ० समाप्तम् ।
॰ ============================================================================

"""
out = head + translate(src, NAMES, PUBLIC)
open(sys.argv[1], "w", encoding="utf8").write(out)
print(len(out.splitlines()), "lines")
