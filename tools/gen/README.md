# tools/gen — where the generated modules come from

Eight framework modules were written as Python in a small subset and translated to `.t1`.
The subset runs as ordinary Python, so each module is tested against a model or a
standard library before it is translated. The `.t1` files in `src/` are the source of
record: they are what is built, and they are committed. This directory is how to change
them without writing the same logic twice.

| Module | Source | Generator | Model test |
|---|---|---|---|
| `src/sankocha.t1` (gzip) | `deflate_src.py` | `gen_sankocha.py` | `test_deflate.py`: round trips and CRC-32 against `zlib` / `gzip` |
| `src/vistara.t1` (inflate) | `inflate_src.py` | `gen_vistara.py` | `test_inflate.py`: raw DEFLATE from `zlib` at every level, with a final block and as RFC 7692 sends it; the gzip module's own output; the limit; damaged input |
| `src/vastupathana.t1` (JSON reader) | `json_src.py` | `gen_json.py` | `test_json.py`: lookups against Python's `json`; the whole-text check against its strict reader |
| `src/bahukhanda.t1` (multipart) | `multipart_src.py` | `gen_multipart.py` | `test_multipart.py` (whole body; `filename*=` in UTF-8 and ISO-8859-1), `test_mpstream.py` (in pieces, random cuts, interleaved readers) |
| `src/satrakosha.t1` (session store) | `session_src.py` | `gen_session.py` | `test_session.py`: generated operations against a dictionary model; the store written out and read back, and damaged copies refused |
| `src/svikriti.t1` (Accept, Range) | `accept_src.py` | `gen_accept.py` | `test_accept.py`: Accept weights and Range answers against independent readings of RFC 9110 written with Python strings and regular expressions |
| `src/dvaya.t1` (HTTP/2, HPACK) | `h2_src.py` | `gen_h2.py` | `test_h2.py`: RFC 7541 C.4 and frames built by hand for the protocol's faults; with the package `h2` installed, whole conversations with it as the client (bodies, responses far larger than the window, resets, HEAD, GOAWAY, an upgrade) |
| `src/lipi.t1` (transliteration) | `lipi.tmpl` | `gen_lipi.py` (fills in the table) | — (covered by the suite in `tests/`) |

`t1gen.py` is the translator, `rt.py` the stand-ins that make the subset run as Python
(a slice grows only by a write at its end, as in `.t1`), `names.py` the Sanskrit names
for the gzip module. The other generators carry their own names.

## Use

```bash
make gen-check                                  # regenerate, compare with src/, run the models
python3 tools/gen/gen_json.py src/vastupathana.t1   # after changing json_src.py
python3 tools/gen/test_deflate.py sizes         # compressed sizes next to zlib, per chain limit
```

## The subset

Module-level numbers and slices (`B` octets, `W` 64-bit words); functions over unsigned
64-bit words; `while`, `if` / `else` with one comparison (`==`, `!=`, `>`, `<`, all
unsigned); `+ - * // % & >> <<`; assignments and calls. There is no `or`, no `and`, no
negative number and no `for`. Every identifier needs a Sanskrit name in the generator's
table; the translator stops at one that has none. A comment on a line of its own is
carried into the `.t1` file.

`src/seva.t1`, `src/sevaka.t1` and the applications are written by hand, in `.t1`.
