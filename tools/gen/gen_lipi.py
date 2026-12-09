# Generates src/lipi.t1 (the table rows are derived here once; the .t1 file is the source of record)
import sys, os
D="०१२३४५६७८९"
def dv(n): return "".join(D[int(c)] for c in str(n))
V,C,M,VIR,SIGN,DIG,NUK=1,2,3,4,5,6,7
rows={}
def put(off,cls,s): rows[off]=(cls,s)
put(0x01,SIGN,"m");put(0x02,SIGN,"m");put(0x03,SIGN,"h")
for off,s in [(5,"a"),(6,"aa"),(7,"i"),(8,"ii"),(9,"u"),(0xA,"uu"),(0xB,"ri"),(0xF,"e"),(0x10,"ai"),(0x13,"o"),(0x14,"au"),(0x50,"om")]: put(off,V,s)
cons="k kh g gh n ch chh j jh n t th d dh n t th d dh n n p ph b bh m y r r l l l v sh sh s h".split()
for i,s in enumerate(cons): put(0x15+i,C,s)
for off,s in [(0x58,"q"),(0x59,"kh"),(0x5A,"g"),(0x5B,"z"),(0x5C,"r"),(0x5D,"rh"),(0x5E,"f"),(0x5F,"y")]: put(off,C,s)
for off,s in [(0x3E,"aa"),(0x3F,"i"),(0x40,"ii"),(0x41,"u"),(0x42,"uu"),(0x43,"ri"),(0x47,"e"),(0x48,"ai"),(0x4B,"o"),(0x4C,"au")]: put(off,M,s)
put(0x4D,VIR,"");put(0x3C,NUK,"")
for i in range(10): put(0x66+i,DIG,str(i))
lines=[]
for off in sorted(rows):
    cls,s=rows[off]
    val=sum(ord(ch)<<(8*i) for i,ch in enumerate(s))+(cls<<24)
    ch=chr(0x900+off)
    lines.append(f"    सारणी अङ्कः {dv(off)} अन्तः भवति {dv(val)} ।    ॰ U+{0x900+off:04X} -> \"{s}\" (वर्गः {cls})")
open(sys.argv[1],"w",encoding="utf8").write(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"lipi.tmpl"),encoding="utf8").read().replace("@@TABLE@@","\n".join(lines)))
