#!/usr/bin/env python3
"""
प्रवाह (Pravaha) Linker, Compiler & Verification Runner.
Links modular pure-Sassembly backend runtime modules (io, event_loop, router, main)
into build/pravaha_full.sas, compiles to native RV64I ELF64 (build/pravaha.elf),
and verifies execution on YantraMachine + official MCP verify_sassembly.
"""
import asyncio
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "src")
BUILD_DIR = os.path.join(ROOT, "build")
os.makedirs(BUILD_DIR, exist_ok=True)

DEVA_DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")

def to_deva(n: int) -> str:
    return str(n).translate(DEVA_DIGITS)

def bytes_directive(raw: bytes) -> str:
    lines = []
    for i in range(0, len(raw), 24):
        nums = " ".join(to_deva(b) for b in raw[i:i + 24])
        lines.append(f"॥ अष्टकाः {nums} ॥")
    return "\n".join(lines)

def u64_table_directive(values: list[int]) -> str:
    return bytes_directive(b"".join(struct.pack("<Q", v) for v in values))

def string_label(label: str, text: str) -> str:
    return f"{label}ॱॱ\n{bytes_directive(text.encode('utf-8') + b'\x00')}\n"

def generate_data_layout(extra_strings: dict[str, str] | None = None) -> str:
    parts = [
        "॰ ============================================================================",
        "॰ प्रवाह (Pravaha) — Runtime Data Layout (Event Queues, Timers, HTTP Buffers, Stack)",
        "॰ ============================================================================",
        "॥ कोष्ठकम् ॱदत्त ॥",
        "",
        "दशघाताःॱॱ",
        u64_table_directive([1000000, 100000, 10000, 1000, 100, 10, 1, 0]),
        "",
        "॰ 128-byte runtime control block (cur_tick, queues, metrics)",
        "प्रवाहस्थितिःॱॱ",
        bytes_directive(bytes(128)),
        "",
        "॰ 1024-byte Microtask Queue (32 tasks x 32 bytes)",
        "सूक्ष्मपङ्क्तिःॱॱ",
        bytes_directive(bytes(1024)),
        "",
        "॰ 2048-byte Macrotask / HTTP Request Queue (64 tasks x 32 bytes)",
        "स्थूलपङ्क्तिःॱॱ",
        bytes_directive(bytes(2048)),
        "",
        "॰ 512-byte Timer Wheel Table (16 timers x 32 bytes)",
        "कालसारणीॱॱ",
        bytes_directive(bytes(512)),
        "",
        "॰ 1024-byte Call Stack",
        "स्तूपक्षेत्रम्ॱॱ",
        bytes_directive(bytes(1024)),
        "स्तूपतलम्ॱॱ",
        bytes_directive(bytes(8)),
        "",
    ]

    strings = {
        "प्रवाहशीर्षकम्": "=== प्रवाह (Pravaha) — Sanskrit Async Backend Runner (RV64I) ===\n",
        "सूक्ष्ममुद्रणपाठः": "[MICROTASK] Promise/Callback #",
        "मानपाठः": " -> value=",
        "कालमुद्रणपाठः": "[TIMER] setTimeout #",
        "क्षणपाठः": " fired at tick=",
        "उत्तर१पाठः": 'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{"engine":"Pravaha","runtime":"RV64I-Sassembly","status":"ready"}\n',
        "उत्तर२अंश१": 'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{"ok":true,"ticks":',
        "उत्तर२अंश२": ',"requests":',
        "उत्तर३अंश१": 'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{"n":10,"fib":',
        "उत्तरसमापनम्": "}\n",
        "उत्तर४पाठः": 'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{"access":"granted","role":"architect","auth":"karaka-verified"}\n',
        "उत्तर४०१पाठः": 'HTTP/1.1 401 Unauthorized\r\nContent-Type: application/json\r\n\r\n{"error":"unauthorized","hint":"pass X-Auth-Token: 108"}\n',
        "उत्तर४०४पाठः": 'HTTP/1.1 404 Not Found\r\nContent-Type: application/json\r\n\r\n{"error":"route_not_found"}\n',
        "सारांश१": "\n[RUNTIME TELEMETRY] Total Reqs: ",
        "सारांश२": " | 200 OK: ",
        "सारांश३": " | 401 Auth: ",
        "सारांश४": " | 404 Miss: ",
        "सारांश५": " | Microtasks: ",
        "सारांश६": " | Timers: ",
    }
    if extra_strings:
        strings.update(extra_strings)

    for lbl, txt in strings.items():
        parts.append(string_label(lbl, txt))
    return "\n".join(parts)

def link_pravaha(main_sas: str | None = None, extra_strings: dict[str, str] | None = None) -> str:
    if main_sas is None:
        with open(os.path.join(SRC_DIR, "main_demo.sas"), "r", encoding="utf-8") as f:
            main_sas = f.read()

    modules = []
    for mod in ("io.sas", "event_loop.sas", "router.sas"):
        with open(os.path.join(SRC_DIR, mod), "r", encoding="utf-8") as f:
            modules.append(f.read())

    data_sas = generate_data_layout(extra_strings)
    if extra_strings is None:
        with open(os.path.join(SRC_DIR, "data_layout.sas"), "w", encoding="utf-8") as f:
            f.write(data_sas)
    return "\n\n".join([main_sas] + modules + [data_sas])

def main():
    from sanskrit.sadhana import SadhanaAssembler
    from sanskrit.yantra import YantraMachine
    from sanskrit.mcp_server import handle_call_tool

    full_sas = link_pravaha()
    sas_out = os.path.join(BUILD_DIR, "pravaha_full.sas")
    elf_out = os.path.join(BUILD_DIR, "pravaha.elf")
    with open(sas_out, "w", encoding="utf-8") as f:
        f.write(full_sas)

    asm = SadhanaAssembler()
    res = asm.assemble(full_sas)
    if not res["success"]:
        print("ASSEMBLY FAILED:\n", res["errors"], file=sys.stderr)
        sys.exit(1)

    elf = res["elf"]
    with open(elf_out, "wb") as f:
        f.write(elf)
    print(f"Assembled OK -> {elf_out} ({len(elf)} bytes, header: {elf[:4].hex(' ')})")

    vm = YantraMachine()
    run = vm.execute(elf, budget=100000, host_mode=False)
    print(f"Execution Code: {run['code']} | Halt: {run['halt_reason']}\n")
    print(run["output"])

    mcp = asyncio.run(handle_call_tool("verify_sassembly", {"code": full_sas, "kind": "boot-proof"}))
    if not mcp[0].text.startswith("Assembled OK. Ran OK."):
        print("MCP verify_sassembly FAILED:\n", mcp[0].text, file=sys.stderr)
        sys.exit(1)
    print("✓ Verified cleanly through official MCP verify_sassembly!")

if __name__ == "__main__":
    main()
