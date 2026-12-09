"""Translate a small subset of Python (see deflate_src.py) into Sassembly .t1.

Only what the subset needs: module-level scalars and slices, functions over
unsigned 64-bit words, while / if / else with ONE comparison, assignments,
calls.  Every nested expression is bracketed with आरभ्य ... समाप्तम्.
"""
import ast, sys, tokenize, io

DIG = "०१२३४५६७८९"
def num(n):
    assert n >= 0, n
    return "".join(DIG[int(c)] for c in str(n))

BIN = {ast.Add: "योगः", ast.Sub: "वियोगः", ast.Mult: "गुणनम्", ast.FloorDiv: "विभाजनम्",
       ast.Mod: "शेषः", ast.BitAnd: "युक्", ast.RShift: "दक्षिणसृ", ast.LShift: "वामसृ"}
CMP = {ast.Eq: "समम्", ast.NotEq: "असमम्", ast.Gt: "अधिकम्", ast.Lt: "न्यूनम्"}


class Gen:
    def __init__(self, src, names, public):
        self.tree = ast.parse(src)
        self.names, self.public = names, public
        self.comments = {}
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT and tok.line.strip().startswith("#"):
                self.comments[tok.start[0]] = tok.string[1:].strip()
        self.done_comments = set()
        self.gkind = {}      # global name -> 'S' scalar, 'B' byte slice, 'W' word slice
        self.funcs = {}      # name -> number of params
        self.out = []

    def nm(self, n):
        if n not in self.names:
            raise SystemExit(f"no Sanskrit name for {n!r}")
        return self.names[n]

    def flush_comments(self, lineno, ind):
        for ln in sorted(self.comments):
            if ln < lineno and ln not in self.done_comments:
                self.done_comments.add(ln)
                self.out.append("    " * ind + "॰ " + self.comments[ln])

    # ---- expressions ----
    def kind(self, name):
        if name in self.lkind: return self.lkind[name]
        return self.gkind.get(name, "S")

    def atom(self, e):
        if isinstance(e, ast.Constant): return True
        if isinstance(e, ast.Name): return True
        if isinstance(e, ast.Call) and not e.args: return True
        return False

    def opnd(self, e):
        s = self.expr(e)
        return s if self.atom(e) else f"आरभ्य {s} समाप्तम्"

    def expr(self, e):
        if isinstance(e, ast.Constant):
            return num(e.value)
        if isinstance(e, ast.Name):
            return self.nm(e.id)
        if isinstance(e, ast.Call):
            f = e.func.id
            assert f in self.funcs, f
            assert self.funcs[f] == len(e.args), f
            if not e.args: return self.nm(f)
            if len(e.args) == 1: return f"{self.nm(f)} {self.opnd(e.args[0])}"
            return f"{self.nm(f)} आरभ्य " + " ऽ ".join(self.opnd(a) for a in e.args) + " समाप्तम्"
        if isinstance(e, ast.Subscript):
            a = e.value.id
            s = f"{self.nm(a)} अङ्कः {self.opnd(e.slice)} अन्तः"
            k = self.kind(a)
            assert k in "BW", a
            if k == "B": return f"आरभ्य {s} समाप्तम् युक् २५५"
            return s
        if isinstance(e, ast.BinOp):
            return f"{self.opnd(e.left)} {BIN[type(e.op)]} {self.opnd(e.right)}"
        raise SystemExit(f"expression not in the subset: {ast.dump(e)}")

    def cond(self, t):
        assert isinstance(t, ast.Compare) and len(t.ops) == 1, ast.dump(t)
        return f"{self.opnd(t.left)} {CMP[type(t.ops[0])]} {self.opnd(t.comparators[0])}"

    # ---- statements ----
    def emit(self, ind, s): self.out.append("    " * ind + s)

    def stmts(self, body, ind):
        for st in body:
            self.flush_comments(st.lineno, ind)
            self.stmt(st, ind)

    def target(self, t):
        if isinstance(t, ast.Name): return self.nm(t.id)
        assert isinstance(t, ast.Subscript)
        return f"{self.nm(t.value.id)} अङ्कः {self.opnd(t.slice)} अन्तः"

    def stmt(self, st, ind):
        if isinstance(st, ast.Global): return
        if isinstance(st, ast.Assign):
            assert len(st.targets) == 1
            t = st.targets[0]
            if isinstance(t, ast.Name) and t.id in self.lazy:
                self.lazy.discard(t.id)
                self.emit(ind, f"चरः {self.nm(t.id)} ॱॱ न६४ भवति {self.expr(st.value)} ।")
                return
            self.emit(ind, f"{self.target(st.targets[0])} भवति {self.expr(st.value)} ।")
        elif isinstance(st, ast.AugAssign):
            t = st.target
            if isinstance(t, ast.Name): cur = self.nm(t.id)
            else: cur = f"आरभ्य {self.target(t)} समाप्तम्"
            self.emit(ind, f"{self.target(t)} भवति {cur} {BIN[type(st.op)]} {self.opnd(st.value)} ।")
        elif isinstance(st, ast.Expr):
            assert isinstance(st.value, ast.Call), ast.dump(st)
            self.emit(ind, f"{self.nm('tmp_')} भवति {self.expr(st.value)} ।")
        elif isinstance(st, ast.Return):
            self.emit(ind, f"प्रत्यागमनम् {self.expr(st.value)} ।")
        elif isinstance(st, ast.While):
            self.emit(ind, f"यावत् {self.cond(st.test)} आदि")
            self.stmts(st.body, ind + 1)
            self.emit(ind, "इति")
        elif isinstance(st, ast.If):
            self.emit(ind, f"यदि {self.cond(st.test)} आदि")
            self.stmts(st.body, ind + 1)
            if st.orelse:
                self.emit(ind, "इति अन्यथा आदि")
                self.stmts(st.orelse, ind + 1)
            self.emit(ind, "इति")
        else:
            raise SystemExit(f"statement not in the subset: {ast.dump(st)}")

    def func(self, fn):
        self.lkind = {}
        params = []
        for a in fn.args.args:
            k = a.annotation.id if a.annotation is not None else "S"
            self.lkind[a.arg] = k
            ty = {"S": "न६४", "B": "अङ्कः अन्तः अ८", "W": "अङ्कः अन्तः न६४"}[k]
            params.append(f"{self.nm(a.arg)} ॱॱ {ty}")
        glob = set()
        locs = []
        uses_tmp = False
        for n in ast.walk(fn):
            if isinstance(n, ast.Global): glob.update(n.names)
        for n in ast.walk(fn):
            if isinstance(n, (ast.Assign, ast.AugAssign)):
                t = n.targets[0] if isinstance(n, ast.Assign) else n.target
                if isinstance(t, ast.Name) and t.id not in glob and t.id not in self.lkind and t.id not in locs:
                    assert t.id not in self.gkind, f"{fn.name}: {t.id} is a global; declare it global"
                    locs.append(t.id)
            if isinstance(n, ast.Expr): uses_tmp = True
        # every name read must be a local, a parameter or a known global
        for n in ast.walk(fn):
            if isinstance(n, ast.Name) and n.id not in locs and n.id not in self.lkind \
                    and n.id not in self.gkind and n.id not in self.funcs and n.id not in ("B", "W"):
                raise SystemExit(f"{fn.name}: unknown name {n.id}")
        head = "सार्वजनिक वृत्तिः" if fn.name in self.public else "वृत्तिः"
        sig = f"{head} {self.nm(fn.name)}"
        if params: sig += " आदाय " + " ऽ ".join(params)
        self.emit(0, sig + " ददाति न६४ आदि")
        self.lazy = set()
        top = {st.targets[0].id: st for st in reversed(fn.body)
               if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name)}
        for l in list(locs):
            st = top.get(l)
            if st is None: continue
            first = min(n.lineno for n in ast.walk(fn) if isinstance(n, ast.Name) and n.id == l)
            uses_self = any(isinstance(n, ast.Name) and n.id == l for n in ast.walk(st.value))
            if first == st.lineno and not uses_self:
                self.lazy.add(l); locs.remove(l)
        if uses_tmp: locs = ["tmp_"] + locs
        for l in locs:
            self.emit(1, f"चरः {self.nm(l)} ॱॱ न६४ भवति ० ।")
        self.stmts(fn.body, 1)
        if not isinstance(fn.body[-1], ast.Return):
            self.emit(1, "प्रत्यागमनम् ० ।")
        self.emit(0, "इति")
        self.emit(0, "")

    def run(self):
        for st in self.tree.body:
            if isinstance(st, ast.FunctionDef):
                self.funcs[st.name] = len(st.args.args)
        for st in self.tree.body:
            if isinstance(st, (ast.Import, ast.ImportFrom)): continue
            if isinstance(st, ast.FunctionDef) and self.out and self.out[-1] != "": self.emit(0, "")
            self.flush_comments(st.lineno, 0)
            if isinstance(st, ast.Assign):
                n = st.targets[0].id
                v = st.value
                if isinstance(v, ast.Call):
                    k = v.func.id
                    self.gkind[n] = k
                    ty = "अङ्कः अन्तः अ८" if k == "B" else "अङ्कः अन्तः न६४"
                    self.emit(0, f"सार्वजनिक चरः {self.nm(n)} ॱॱ {ty} भवति ० ।")
                else:
                    self.gkind[n] = "S"
                    self.emit(0, f"सार्वजनिक चरः {self.nm(n)} ॱॱ न६४ भवति {num(v.value)} ।")
            elif isinstance(st, ast.FunctionDef):
                self.func(st)
            else:
                raise SystemExit(f"top-level statement not in the subset: {ast.dump(st)}")
        return "\n".join(self.out).rstrip("\n") + "\n"


def translate(src, names, public):
    return Gen(src, names, public).run()
