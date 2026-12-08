#!/usr/bin/env python3
"""
प्रवाह (Pravaha) CLI Runner & Live HTTP Server Bridge.

Usage:
  python tools/pravaha_cli.py run examples/api_server.prv   # Compile & run a .prv backend script
  python tools/pravaha_cli.py serve --port 8080             # Live HTTP server dispatching into Pravaha RV64I ELF64!
"""
import argparse
import http.server
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from link_and_run import link_pravaha, to_deva

ROUTE_MAP = {
    "/": 1,
    "/health": 2,
    "/api/fib": 3,
    "/api/admin": 4,
}

def emit_load_imm(reg: str, val: int) -> list[str]:
    if val <= 2047:
        return [f"योगः {reg}म् शून्यःन {to_deva(val)}न ।"]
    hi, lo = val // 4096, val % 4096
    ins = [f"उपरिभारः {reg}म् {to_deva(hi)}न ।"]
    if lo > 2047:
        half = lo // 2
        ins.append(f"योगः {reg}म् {reg}न {to_deva(half)}न ।")
        ins.append(f"योगः {reg}म् {reg}न {to_deva(lo - half)}न ।")
    elif lo > 0:
        ins.append(f"योगः {reg}म् {reg}न {to_deva(lo)}न ।")
    return ins

def compile_prv_script(text: str, include_banner: bool = True, include_summary: bool = True) -> str:
    """Compile a declarative .prv backend script (Sanskrit or JS-like verbs) into pure RV64I Sassembly."""
    code = [
        "॰ Auto-compiled from Pravaha backend script (.prv)",
        "उपरिभारः क्षणिक०म् ०षोड्१००००न ।",
        "स्थानसापेक्षयोगः स्तूपसूचकःम् स्तूपतलम्ॱउपरिन ।",
        "योगः स्तूपसूचकःम् स्तूपसूचकःन स्तूपतलम्ॱअधःन ।",
        "लङ्घनम् पुनःस्थानम्म् प्रवाहआरम्भःय् ।",
    ]
    if include_banner:
        code += [
            "स्थानसापेक्षयोगः अर्थ०म् प्रवाहशीर्षकम्ॱउपरिन ।",
            "योगः अर्थ०म् अर्थ०न प्रवाहशीर्षकम्ॱअधःन ।",
            "लङ्घनम् पुनःस्थानम्म् मुद्रणपाठःय् ।",
        ]

    req_counter = 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("//") or line.startswith("#") or line.startswith("॰"):
            continue
        toks = line.rstrip(";।").split()
        cmd = toks[0].upper()

        if cmd in ("MICROTASK", "PROMISE", "सूक्ष्मकार्यम्"):
            mid, val = int(toks[1]), int(toks[2])
            code += emit_load_imm("अर्थ०", mid)
            code += emit_load_imm("अर्थ१", val)
            code.append("लङ्घनम् पुनःस्थानम्म् सूक्ष्मकार्ययोजनम्य् ।")
        elif cmd in ("SETTIMEOUT", "TIMER", "कालनियोजनम्"):
            tid, tick = int(toks[1]), int(toks[2])
            code += emit_load_imm("अर्थ०", tid)
            code += emit_load_imm("अर्थ१", tick)
            code.append("लङ्घनम् पुनःस्थानम्म् कालयोजनम्य् ।")
        elif cmd in ("GET", "REQ", "निवेदनम्"):
            path = toks[1]
            token = int(toks[2]) if len(toks) > 2 else 0
            rid = ROUTE_MAP.get(path, 9)
            req_counter += 1
            code += emit_load_imm("अर्थ०", rid)
            code += emit_load_imm("अर्थ१", token)
            code += emit_load_imm("अर्थ२", req_counter)
            code.append("लङ्घनम् पुनःस्थानम्म् निवेदनयोजनम्य् ।")
        elif cmd in ("RUN", "LOOP", "घटनाचक्रम्"):
            code.append("लङ्घनम् पुनःस्थानम्म् घटनाचक्रम्य् ।")
        else:
            raise ValueError(f"Unknown Pravaha directive: {line}")

    if "लङ्घनम् पुनःस्थानम्म् घटनाचक्रम्य् ।" not in code:
        code.append("लङ्घनम् पुनःस्थानम्म् घटनाचक्रम्य् ।")
    if include_summary:
        code.append("लङ्घनम् पुनःस्थानम्म् प्रवाहसारांशःय् ।")

    code += [
        "उपरिभारः क्षणिक४म् ०षोड्१००न ।",
        "उपरिभारः क्षणिक५म् ०षोड्५न ।",
        "योगः क्षणिक५म् क्षणिक५न ०षोड्५५५न ।",
        "निधानम्ॱअ३२ क्षणिक४य् ०न क्षणिक५न ।",
        "समाप्तिचक्रम्ॱॱ",
        "लङ्घनम् शून्यःम् समाप्तिचक्रम्य् ।",
    ]
    return "\n".join(code)

def execute_prv(text: str, include_banner: bool = True, include_summary: bool = True) -> tuple[str, bytes]:
    from sanskrit.sadhana import SadhanaAssembler
    from sanskrit.yantra import YantraMachine

    main_sas = compile_prv_script(text, include_banner=include_banner, include_summary=include_summary)
    full_sas = link_pravaha(main_sas=main_sas)
    asm = SadhanaAssembler()
    res = asm.assemble(full_sas)
    if not res["success"]:
        raise RuntimeError(f"Assembly failed:\n{res['errors']}")
    vm = YantraMachine()
    run = vm.execute(res["elf"], budget=100000, host_mode=False)
    if run["code"] != 0:
        raise RuntimeError(f"Runtime halt ({run['code']}): {run['halt_reason']}\n{run['output']}")
    return run["output"], res["elf"]

def dispatch_single_http_request(path: str, auth_token: int) -> tuple[int, str]:
    """Dispatch a single real HTTP request through Pravaha's compiled RV64I ELF64 router."""
    script = f"GET {path} {auth_token}\n"
    raw_out, _ = execute_prv(script, include_banner=False, include_summary=False)
    # Parse raw HTTP/1.1 emitted by the Sassembly binary
    status_code = 200
    body = raw_out
    if "\r\n\r\n" in raw_out:
        head, body_part = raw_out.split("\r\n\r\n", 1)
        first_line = head.splitlines()[0]
        parts = first_line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            status_code = int(parts[1])
        # First line of body is the JSON emitted by router.sas (ignore trailing microtask logs)
        body = body_part.splitlines()[0]
    return status_code, body

def serve_http(port: int):
    class PravahaHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            token_hdr = self.headers.get("X-Auth-Token", "0")
            token = int(token_hdr) if token_hdr.isdigit() else 0
            status, body = dispatch_single_http_request(self.path, token)
            payload = (body + "\n").encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-Powered-By", "Pravaha-RV64I-Sassembly")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    srv = http.server.HTTPServer(("127.0.0.1", port), PravahaHandler)
    print(f"प्रवाह (Pravaha) RV64I Backend Server listening on http://127.0.0.1:{port}")
    print("Routes: GET /  |  GET /health  |  GET /api/fib  |  GET /api/admin (X-Auth-Token: 108)")
    srv.serve_forever()

def main():
    p = argparse.ArgumentParser(description="Pravaha — Sanskrit Async Backend Runner (Node.js Alternative)")
    sub = p.add_subparsers(dest="cmd", required=True)
    r_p = sub.add_parser("run", help="Compile & run a .prv backend script")
    r_p.add_argument("file")
    s_p = sub.add_parser("serve", help="Start live HTTP server backed by Pravaha RV64I ELF64")
    s_p.add_argument("--port", type=int, default=8080)
    args = p.parse_args()

    if args.cmd == "run":
        with open(args.file, "r", encoding="utf-8") as f:
            out, elf = execute_prv(f.read())
        print(out)
        print(f"[Compiled native RV64 ELF64: {len(elf)} bytes | Header: {elf[:4].hex(' ')}]")
    elif args.cmd == "serve":
        serve_http(args.port)

if __name__ == "__main__":
    main()
