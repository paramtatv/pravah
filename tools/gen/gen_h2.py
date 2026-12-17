import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t1gen import translate
PUBLIC = {"init", "fail", "begin", "push", "step", "take", "credits", "feed", "pump", "pending", "outclear", "setdrain",
          "sethead", "busy", "finish", "upchar", "upapply", "alive", "gone", "outn", "outat", "preat"}
NAMES = dict(
 # tables
 tw="तालिकाशब्दाः", stb="स्थिरपाठः", sofs="स्थिरआरम्भः", snl="स्थिरनामदै", svl="स्थिरमानदै", hcnt="सङ्केतगणाः",
 hfirst="प्रथमसङ्केताः", hoff="सङ्केतस्थानानि", hsym="सङ्केतवर्णाः", tok="चिह्नवर्णाः", pre="प्रस्तावना", ready="सिद्धम्",
 # the connection
 mode="अवस्था", inb="आगतम्", inpos="आगतस्था", inlen="आगतदै", outb="निर्गतम्", outlen="निर्गतदै",
 lastsid="अन्तिमधारा", cur="वर्तमानधारा", reqopen="निवेदनमुक्तम्", respdone="उत्तरपूर्णम्", reset="धाराभङ्गः",
 draining="प्रतीक्षणम्", goaway="प्रस्थानम्", closeafter="उत्तरसमापनम्", inblock="खण्डमध्ये", hbsid="खण्डधारा",
 hbflags="खण्डध्वजाः", hblk="शीर्षखण्डः", hblen="शीर्षखण्डदै", hbover="खण्डातिरेकः", cwin="सम्पर्कगवाक्षः",
 swin="धारागवाक्षः", iwin="आरम्भगवाक्षः", rcwin="प्राप्तिसम्पर्कगवाक्षः", rswin="प्राप्तिधारागवाक्षः", credit="ऋणम्",
 # HPACK
 dbuf="गतिशीलपाठः", dstart="गतिआरम्भः", dnl="गतिनामदै", dvl="गतिमानदै", dhead="गतिशिरः", dcount="गतिगणः",
 dsize="गतिमानम्", dmax="गतिसीमा", dtail="गतिपुच्छम्", hp="खण्डस्था", herr="खण्डदोषः", nbuf="नामपात्रम्",
 nlen="नामदै", nreal="नामवास्तवम्", vbuf="मानपात्रम्", vlen="मानदै", vreal="मानवास्तवम्",
 # the request
 hx="निवेदनपाठः", hxlen="निवेदनपाठदै", hxpos="निवेदनपाठस्था", pseudo="छद्मचिह्नानि", bad="दूषितम्", big="अतिदीर्घम्",
 mbuf="विधिपात्रम्", mlen="विधिदै", pbuf="पथपात्रम्", plen="पथदै", abuf="अधिकारपात्रम्", alen="अधिकारदै",
 cbuf="स्मृतिपात्रम्", clen="स्मृतिदै", hascl="दैर्घ्यघोषितम्", clval="घोषितदैर्घ्यम्", bodytotal="देहयोगः",
 headreq="शिरोनिवेदनम्", bq="देहचक्रम्", bqhead="देहचक्रशिरः", bqcount="देहचक्रगणः", chrem="खण्डशेषः",
 bodyend="देहान्तः", stg="मञ्चः", stpos="मञ्चस्था", stlen="मञ्चदै",
 # the response
 rs="उत्तरावस्था", lb="पङ्क्तिः", lblen="पङ्क्तिदै", status="स्थितिः", rb="उत्तरखण्डः", rblen="उत्तरखण्डदै",
 rcl="उत्तरदैर्घ्यम्", rhascl="उत्तरदैर्घ्यघोषितम्", rchunked="उत्तरखण्डितम्", rrem="उत्तरशेषः", db="दत्तपात्रम्",
 dbpos="दत्तस्था", dblen="दत्तदै", rfin="उत्तरसमाप्तिः", endsent="अन्तप्रेषितम्", ups="उन्नयनपात्रम्",
 upn="उन्नयनदै", upacc="उन्नयनसञ्चयः", upbits="उन्नयनबिन्दवः",
 # functions
 tables="तालिकाः", init="सज्जता", wb="लेखः", w32="चतुर्लेखः", whead="चौकटशीर्षम्", fail="सम्पर्कदोषः",
 rst="धारादोषः", wupdate="गवाक्षलेखः", begin="आरम्भः", push="प्रवेशः", busy="व्यस्तम्", step="चरणम्",
 preface="प्रस्तावनापरीक्षा", frame="चौकटः", gather="सङ्ग्रहः", headers="शीर्षचौकटः", endblock="खण्डसमाप्तिः",
 newreq="नवनिवेदनम्", answer431="अतिदीर्घोत्तरम्", decode="विकोडनम्", readint="अङ्कपठनम्", fetch="तालिकापठनम्",
 literal="अक्षरशः", put="स्थापनम्", readstr="पाठपठनम्", evict="निष्कासनम्", insert="सन्निवेशः", hput="पाठलेखः",
 nameis="नामसमम्", valueis="मानसमम्", field="क्षेत्रम्", cput="स्मृतिलेखः", pseudof="छद्मक्षेत्रम्",
 reqline="निवेदनरेखा", finishhead="शीर्षसमाप्तिः", data="दत्तचौकटः", endbody="देहसमाप्तिः", malformed="विकृतम्",
 stage="मञ्चलेखः", take="ग्रहणम्", credits="ऋणप्रत्यर्पणम्", rststream="भङ्गचौकटः", settings="विन्यासचौकटः",
 applyset="विन्यासः", ping="प्रतिध्वनिचौकटः", goawayf="प्रस्थानचौकटः", winupdate="गवाक्षचौकटः",
 upchar="उन्नयनवर्णः", upapply="उन्नयनविन्यासः", rput="उत्तरलेखः", rint="उत्तराङ्कः", feed="उत्तराष्टकम्",
 lineoctet="पङ्क्त्यष्टकम्", body="देहाष्टकम्", line="पङ्क्तिविचारः", statusrep="स्थितिलेखः", lbis="पङ्क्तिसमम्",
 lbhas="पङ्क्तिधारणम्", hdrline="शीर्षपङ्क्तिः", sendhead="शीर्षप्रेषणम्", hdrend="शीर्षान्तः", rend="उत्तरान्तः",
 finish="समापनम्", avail="लभ्यम्", pump="दत्तप्रेषणम्", finished="धारासमाप्तिः", pending="शेषदत्तम्",
 outclear="निर्गतशोधनम्", alive="जीवति", gone="प्रस्थितम्", outn="निर्गतमानम्", outat="निर्गताष्टकम्", preat="प्रस्तावनाष्टकम्", setdrain="प्रतीक्षणस्थापनम्", sethead="शिरोनिवेदनस्थापनम्",
 # parameters and locals
 a="आ", b="ब", bit="बिन्दुः", both="उभयम्", c="च", cl="सदै", cnt="गण", code="सङ्केतः", d="भ", e="अन्त्यः",
 endstream="धारान्तः", es="धान्तः", f="प्र", first="आदिमम्", fl="ध्वज", going="चलति", hf="हफ", i="इ",
 inc="वृद्धिः", ix="सू", j="ज", k="क", kept="रक्षितम्", left="शिष्टम्", live="जीवितम्", m="म", mask="आवरणम्",
 n="दै", nb="बिदै", need="आवश्यकम्", nobody="देहहीनम्", o="ओ", ok="युक्तम्", p="प", pad="पूरणम्", q="ग",
 r="फ", run="धावः", s="स", sh="वि", sid="धा", sink="गन्तव्यम्", size="परिमाणम्", src="स्रोतः", sym="वर्णः",
 t="त", tr="अनुशीर्षम्", ty="प्रकारः", up="उन्नयनम्", v="व", w="श", w0="श१", w1="श२", w2="श३",
 which="कतरम्", tmp_="अ")
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "h2_src.py"), encoding="utf8").read().replace("from rt import B, W\n", "")
head = """मण्डलम् द्वयम् ॥

॰ ============================================================================
॰ द्वयम् (dvaya.t1) — HTTP/2 (RFC 9113) and HPACK (RFC 7541) for one connection
॰
॰ प्रवाहसेवा switches a connection to it when the client starts with the HTTP/2
॰ preface (h2c with prior knowledge) or asks for "Upgrade: h2c". The frames that
॰ arrive go in with प्रवेशः and चरणम्; each request comes out of ग्रहणम् as HTTP/1.1
॰ text (its body as chunks), so the application reads it as any other. What the
॰ application sends goes back in with उत्तराष्टकम् and leaves as HEADERS and DATA
॰ frames in निर्गतम्. One stream at a time; flow control both ways.
॰
॰ Generated from tools/gen/h2_src.py by tools/gen/gen_h2.py; change those.
॰ ============================================================================

"""
out = head + translate(src, NAMES, PUBLIC)
open(sys.argv[1], "w", encoding="utf8").write(out)
print(len(out.splitlines()), "lines")
