#!/usr/bin/env python3
"""Automated integration test suite for Pravaha (Sanskrit Node.js Alternative)."""
import asyncio
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from link_and_run import link_pravaha
from pravaha_cli import execute_prv, dispatch_single_http_request

def test_event_loop_microtasks_timers_middleware_and_routes():
    with open(os.path.join(ROOT, "examples", "api_server.prv"), "r", encoding="utf-8") as f:
        out, elf = execute_prv(f.read())

    # 1. Genuine ELF64 header
    assert elf[:4] == b"\x7fELF", f"Invalid ELF magic: {elf[:4]}"

    # 2. Microtask #1 fired BEFORE the first HTTP 200 response (Node.js microtask priority!)
    idx_micro = out.find("[MICROTASK] Promise/Callback #1 -> value=108")
    idx_req1 = out.find('{"engine":"Pravaha"')
    assert idx_micro != -1 and idx_req1 != -1 and idx_micro < idx_req1, "Microtask priority violated!"

    # 3. Dynamic RV64I Fibonacci route + post-response microtask (value=55)
    assert '{"n":10,"fib":55}' in out, "GET /api/fib failed!"
    assert "[MICROTASK] Promise/Callback #2 -> value=55" in out, "Post-handler microtask missing!"

    # 4. Auth middleware rejected token=0 (401) and allowed token=108 (200)
    assert "HTTP/1.1 401 Unauthorized" in out
    assert '{"access":"granted","role":"architect","auth":"karaka-verified"}' in out

    # 5. Unknown route returned 404, timers fired, and telemetry counts match exactly
    assert "HTTP/1.1 404 Not Found" in out
    assert "[TIMER] setTimeout #1 fired at tick=2" in out
    assert "[TIMER] setTimeout #2 fired at tick=4" in out
    assert "Total Reqs: 6 | 200 OK: 4 | 401 Auth: 1 | 404 Miss: 1 | Microtasks: 2 | Timers: 2" in out, out
    print("✓ test_event_loop_microtasks_timers_middleware_and_routes PASSED")

def test_http_dispatch_bridge_and_mcp_verify():
    code_401, body_401 = dispatch_single_http_request("/api/admin", 0)
    assert code_401 == 401 and "unauthorized" in body_401
    code_200, body_200 = dispatch_single_http_request("/api/admin", 108)
    assert code_200 == 200 and "granted" in body_200
    code_fib, body_fib = dispatch_single_http_request("/api/fib", 0)
    assert code_fib == 200 and '"fib":55' in body_fib

    from sanskrit.mcp_server import handle_call_tool
    full_sas = link_pravaha()
    res = asyncio.run(handle_call_tool("verify_sassembly", {"code": full_sas, "kind": "boot-proof"}))[0].text
    assert res.startswith("Assembled OK. Ran OK."), res
    print("✓ test_http_dispatch_bridge_and_mcp_verify PASSED")

if __name__ == "__main__":
    test_event_loop_microtasks_timers_middleware_and_routes()
    test_http_dispatch_bridge_and_mcp_verify()
    print("\nALL PRAVAHA TESTS PASSED!")
