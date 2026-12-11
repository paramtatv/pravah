"""Render the README and docs illustrations (assets/readme/*.png) with headless Chrome.
Figures are Pravaha v0.6 (README "Measurements", make bench on an Apple M5 Max).
Run: python3 tools/readme/render.py   (needs Google Chrome; fonts from Sassembly's thumbnails set or system fallbacks)."""
import html, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "readme")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
FONTS = os.environ.get("KOSHA_FONTS", "/Users/Prabhat.KS/SassemblyDemos/thumbnails/assets/fonts/")
e = html.escape

BASE = f"""@font-face{{font-family:Sp;font-weight:800;src:url(file://{FONTS}Spectral-ExtraBold.ttf)}}
@font-face{{font-family:Sp;font-weight:500;src:url(file://{FONTS}Spectral-Medium.ttf)}}
@font-face{{font-family:Ti;src:url(file://{FONTS}TiroDevanagariSanskrit-Regular.ttf)}}
*{{margin:0;box-sizing:border-box}}
body{{overflow:hidden;position:relative;background:radial-gradient(ellipse 80% 75% at 50% 40%,#211c16 0%,#0e0c0a 75%);color:#f4efe6;font-family:-apple-system,'Helvetica Neue',Ti,sans-serif}}
.k{{position:absolute;width:40px;height:40px;border:0 solid #5a5248}}
.k1{{left:24px;top:24px;border-left-width:3px;border-top-width:3px}}.k2{{right:24px;top:24px;border-right-width:3px;border-top-width:3px}}
.k3{{left:24px;bottom:24px;border-left-width:3px;border-bottom-width:3px}}.k4{{right:24px;bottom:24px;border-right-width:3px;border-bottom-width:3px}}
.mono{{font-family:Menlo,'JetBrains Mono',monospace}}
.kick{{font:600 24px Menlo,monospace;letter-spacing:6px;color:#ff6a3d}}
.h{{font:800 76px Sp,Ti,serif;line-height:1.05}}.h i{{color:#ff6a3d}}
.sub{{font:500 34px Sp,Ti,serif;color:#cfc6b8;line-height:1.35}}
.chip{{display:inline-block;border:2px solid #5a5248;border-radius:40px;padding:10px 24px;font:600 24px Menlo,monospace;color:#e8dfd0;margin:0 12px 12px 0;background:rgba(14,12,10,.6)}}
.chip b{{color:#ff6a3d;font-weight:600}}
.tile{{border:2px solid #3f3931;border-radius:22px;background:rgba(20,18,15,.85);padding:30px 32px}}
.tile .n{{font:600 22px Menlo,monospace;color:#ff6a3d;letter-spacing:3px}}
.tile .t{{font:800 40px Sp,Ti,serif;margin:10px 0 10px}}
.tile .d{{font:500 26px -apple-system,Ti,sans-serif;color:#cfc6b8;line-height:1.35}}
.tile code{{font:22px Menlo,monospace;color:#ffb08f}}
.box{{border:3px solid #5a5248;border-radius:16px;padding:18px 22px;text-align:center;background:rgba(20,18,15,.9);font:600 28px -apple-system,Ti,sans-serif}}
.box small{{display:block;font:400 21px Menlo,monospace;color:#a39a8b;margin-top:6px}}
.box.o{{border-color:#ff6a3d}}.box.g{{border-color:#5fb98a}}.box.b{{border-color:#6c9cf0}}.box.y{{border-color:#e0b43a}}
.ar{{font:700 44px sans-serif;color:#8c8475;text-align:center}}
.dev{{font-family:Ti}}
"""
CORNERS = '<div class="k k1"></div><div class="k k2"></div><div class="k k3"></div><div class="k k4"></div>'


def shot(name, w, h, body, css=""):
    p = os.path.join(OUT, f"_{name}.html")
    open(p, "w").write(f'<!doctype html><meta charset="utf-8"><style>{BASE}body{{width:{w}px;height:{h}px}}{css}</style>{CORNERS}{body}')
    png = os.path.join(OUT, f"{name}.png")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}",
                    "--virtual-time-budget=2000", f"--screenshot={png}", "file://" + p], capture_output=True, timeout=90)
    os.remove(p)
    print(png)



def hero():
    body = """<div style="position:absolute;left:90px;top:92px;width:960px">
<div class="kick">PRAVAHA v0.6 · <span class="dev" style="letter-spacing:2px">प्रवाह</span> · WRITTEN IN SASSEMBLY</div>
<div class="h" style="font-size:84px;margin-top:16px">A web server <i>written in Sanskrit</i></div>
<div class="sub" style="margin-top:16px">An HTTP/1.1 keep-alive server and application framework. One .t1 module is a whole server, and every route answers in Devanagari and in Latin.</div>
<div style="margin-top:30px"><span class="chip"><b>~5 ms</b> cold start</span><span class="chip"><b>2.6 MB</b> peak memory</span><span class="chip"><b>247.4 KB</b> server ELF</span><span class="chip">hand-written RFC 9112 parser</span></div>
</div>
<div style="position:absolute;right:80px;top:120px;width:420px"><div class="tile" style="padding:24px"><div class="n">CURL</div>
<div class="mono" style="font-size:22px;line-height:1.7;margin-top:12px;color:#e8dfd0">$ curl '…/<span class="dev">नमस्ते</span>'<br>{"<span class="dev">सन्देशः</span>":"<span class="dev">नमस्ते विश्व</span>"}<br><br>$ curl '…/namaste'<br>{"sandeshah":"<span class="dev">नमस्ते विश्व</span>"}<br><br>$ curl '…/gananaa/vargah?sankhyaa=12'<br>{"vargah":144}</div></div></div>
<div class="mono" style="position:absolute;left:90px;bottom:40px;font-size:20px;color:#8c8475;letter-spacing:2px">measured with make bench · Apple M5 Max · Pravaha v0.6 · see docs/operations.md</div>"""
    shot("hero", 1600, 740, body)


def features():
    T = [("01", "One module, one server", "Name your routes, take requests one at a time, answer each. That is a whole application."),
         ("02", "Two scripts, one name", "<span class='dev'>/गणना/वर्गः</span> and <code>/gananaa/vargah</code> are the same route. JSON keys follow the request's script."),
         ("03", "Real HTTP", "GET, POST, PUT, DELETE, PATCH. Path and query parameters, JSON bodies, forms, multipart, cookies, streamed uploads."),
         ("04", "Signed requests", "HMAC-SHA256 over method, target, sequence and body. A captured request cannot be replayed within a server run."),
         ("05", "KoshaDB bridge", "Reads KoshaDB pages directly and checks CRC-32C. A damaged catalog gets 502; after 2 faults the breaker opens."),
         ("06", "Crypto in Sanskrit", "SHA-256 and HMAC-SHA256 written in .t1. SHA-256 passes the published FIPS 180-4 test vectors.")]
    tiles = "".join(f'<div class="tile"><div class="n">{n}</div><div class="t">{t}</div><div class="d">{d}</div></div>' for n, t, d in T)
    body = f'<div style="position:absolute;left:70px;top:60px" class="kick">WHY PRAVAHA</div><div style="position:absolute;left:70px;right:70px;top:110px;display:grid;grid-template-columns:repeat(3,1fr);gap:26px">{tiles}</div>'
    shot("features", 1600, 800, body)


def request_flow():
    body = """<div style="position:absolute;left:70px;top:56px" class="kick">HOW A REQUEST FLOWS</div>
<div style="position:absolute;left:70px;right:70px;top:120px;display:flex;align-items:center;gap:16px">
<div class="box b" style="flex:1">HTTP/1.1 request<small>keep-alive socket</small></div><div class="ar">→</div>
<div class="box" style="flex:1.1">RFC 9112 parser<small>hand-written in .t1</small></div><div class="ar">→</div>
<div class="box o" style="flex:1.2">Route match<small>Devanagari or Latin</small><div class="dev" style="font-size:26px;margin-top:6px">/गणना/वर्गः = /gananaa/vargah</div></div><div class="ar">→</div>
<div class="box g" style="flex:1">Your handler<small>reads query, JSON, form</small></div><div class="ar">→</div>
<div class="box y" style="flex:1">JSON response<small>keys in the request's script</small></div></div>
<div class="mono" style="position:absolute;left:70px;bottom:56px;font-size:26px;color:#e8dfd0">$ curl '…/gananaa/vargah?sankhyaa=12'  →  {"vargah":144}</div>"""
    shot("request-flow", 1600, 520, body)

def banner(name, kick, title, sub, glyph):
    body = (f'<div style="position:absolute;left:90px;top:84px;width:1100px"><div class="kick">{e(kick)}</div><div class="h" style="margin-top:14px">{title}</div>'
            f'<div class="sub" style="margin-top:14px">{e(sub)}</div></div>'
            f'<div style="position:absolute;right:110px;top:70px;font:800 220px Sp,serif;color:#ff6a3d;text-shadow:0 0 40px rgba(255,106,61,.35)">{glyph}</div>')
    shot(name, 1600, 400, body)



if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    hero(); features(); request_flow()
    banner("banner-api", "GUIDE · BUILD AN API", "Routes, JSON and <i>forms</i>", "The प्रवाहसेवा API: everything a handler can read and send.", "⇄")
    banner("banner-security", "GUIDE · SECURITY", "Guards that <i>say no</i>", "Signed requests, the circuit breaker, path checks and protective headers.", "⚿")
    banner("banner-ops", "GUIDE · OPERATIONS", "Build, test, <i>measure</i>", "make targets, measurements, the access log and runtime needs.", "⌁")
    banner("banner-kosha", "GUIDE · KOSHADB BRIDGE", "Read the database <i>directly</i>", "Zero-copy page reads with CRC-32C checks and a circuit breaker.", "⇋")
