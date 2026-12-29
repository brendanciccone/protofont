"""What the studio page asks of the engine: JSON in, JSON out, run in the browser by Pyodide (studio/worker.js).

menu()        every form and number a design may set, with its range: the page's controls and Claude's list of options
quick(q)      a design's letters at the two masters a weight lies between, unspaced: for a slider while it moves
full(q)       every master, with signs and accents the text needs, spaced and kerned as in the finished font
refuse(q)     why a design cannot be drawn, in plain words, or null
make(q)       the finished fonts: files in /out, with what the checks say
"""
import importlib.util
import json
import os
import traceback

from fontTools.agl import UV2AGL

from forge import core, dna, forms, letters, signs

BASIC = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
SIGNS = " .,:;!?'\"\u2018\u2019\u201c\u201d-\u2013&/()"             # what the page's own words use


def menu():
    base = dna.masters({"name": "x"})
    now = {k: [round(getattr(m, k), 3) for m in base[:2]] for k in dna.NUMBERS}
    return json.dumps({"forms": dna.FORMS, "range": dna.RANGE, "now": now, "one": list(dna.ONE)})


def _name(c):
    return UV2AGL.get(ord(c)) or f"uni{ord(c):04X}"


def _draw(m, text):
    """The glyphs of a text, and the letters every design is spaced by."""
    G = letters.glyphs(m)
    P = _figures(m)
    f = m.fig * getattr(m, "scale", {}).get("figures", 1)
    tab = f * 1.02 + 2 * 0.72 * max((m.n - 2 * m.V) * 0.28, 24) * m.fit      # as in signs.py

    def put(name, sides, x0, x1, *cons, fixed=None):
        G[name] = letters.Glyph(sides, x0, x1, letters.flat(cons), fixed=fixed)

    def same(new, old, dy=0):
        g = G[old]
        G[new] = letters.Glyph(g.sides, g.x0, g.x1, signs.shift(g.cons, 0, dy), left=g.left, right=g.right, fixed=g.fixed)

    def flipped(new, old):
        g = G[old]
        put(new, g.sides[::-1], g.x0, g.x1, signs.mirror(g.cons, g.x0 + g.x1))
    signs.points(m, G, P, f, tab, put, same, flipped)
    signs.marks(m, G, P, f, put)
    if set(text) & set("$\u00a3\u20ac\u00a5"):
        for name, (sides, x0, x1, cons) in signs.currency(m, P, f).items():
            put(name, sides, x0, x1, *cons)
    if any(ord(c) > 0xBF and c.isalpha() for c in text):
        from forge import latin
        latin.accented(m, G)
    put("space", "xx", 0, 0, fixed=m.sp)
    keep = {_name(c) for c in BASIC + SIGNS + text} | {"space"}
    keep |= {G[g].base for g in keep if g in G and G[g].base}
    return {g: G[g] for g in G if g in keep}


def _figures(m):
    """The pen of the figures and signs, between the small letters' and the capitals'."""
    return letters.Pen(m, (m.V + m.CV) / 2, (m.H + m.CH) / 2, m.J)


def _finish(Ms, Gs):
    """What font.design and sets.default_zero do to the drawings, in their order: the zero that was asked for, corners
    eased, free ends flared, corners softened."""
    for m, G in zip(Ms, Gs):
        want = m.form["zero"]
        if want != "plain" and "zero" in G:
            signs.zeros(m, G, _figures(m))
            G["zero"].cons = G[f"zero.{want}"].cons
        for g in "zero.slashed", "zero.dotted":
            G.pop(g, None)
        for x in G.values():
            x.cons = core.ease(x.cons, m.ease)
    forms.flared(Ms, Gs)
    core.soften(Ms, Gs)


def _packed(Ms, Gs, text):
    """{character: [the contours' letters, [points of each master], [its place in each], [its advance in each]]}."""
    out = {}
    for c in sorted(set(BASIC + SIGNS + text)):
        g = _name(c)
        if any(g not in G for G in Gs):
            continue
        ops = "".join(o[0] for con in Gs[0][g].cons for o in con)
        pts = [[round(v, 1) for con in G[g].cons for o in con for p in o[1:] for v in p] for G in Gs]
        if len({len(p) for p in pts}) > 1:
            continue
        lsb = [None if G[g].lsb is None else round(G[g].lsb - G[g].x0, 1) for G in Gs]
        adv = [None if G[g].lsb is None else round(G[g].adv, 1) for G in Gs]
        out[c] = [ops, pts, lsb, adv, [round(G[g].x0, 1) for G in Gs], [round(G[g].x1, 1) for G in Gs]]
    return out


def _weight(m, i):
    return getattr(m, "weight", (400, 700)[min(i, 1)])


def quick(q):
    q = json.loads(q)
    own = dna.masters(q["design"])                                 # in the engine's own order: the Regular first
    Ms = sorted(own, key=lambda m: _weight(m, m.bold))
    at = [_weight(m, m.bold) for m in Ms]
    i = max(min(sum(a <= q["weight"] for a in at) - 1, len(Ms) - 2), 0)
    two = Ms[i:i + 2] if q["weight"] not in at else [Ms[at.index(q["weight"])]]
    # Soft corners are settled over all four masters together, so the preview needs them all, or it shows other corners than the font has.
    need = own if any(m.soft for m in own) else two
    Gs = [letters.glyphs(m) for m in need]
    _finish(need, Gs)
    Gs = [Gs[need.index(m)] for m in two]
    return json.dumps({"at": [_weight(m, m.bold) for m in two], "steps": _steps(dna.masters(q["design"])), "glyphs": _packed(two, Gs, ""), "metrics": _metrics(two), "now": _numbers(Ms)})


def _steps(Ms):
    """[[weight, its place among the masters: 0 the Light, 1 the Regular, 2 the Bold, 3 the Black]]: between them the finished
    font does not go by the weight's number but by its own steps, and the page has to show what the font will."""
    s = dna.steps(Ms)
    at = [s[w] for w in (300, 400, 700, 900)]
    out = []
    for w, v in sorted(s.items()):
        i = min(sum(v >= a for a in at) - 1, 2)
        out.append([w, round(i + (v - at[i]) / (at[i + 1] - at[i]), 4)])
    return out


def _numbers(Ms):
    """What every number came to, at the Regular and the Bold: what the page's controls show."""
    a, b = (next(m for i, m in enumerate(Ms) if _weight(m, i) == w) for w in (400, 700))
    return {k: [round(getattr(m, k), 3) for m in (a, b)] for k in dna.NUMBERS}


def _metrics(Ms):
    return [{k: round(getattr(m, k), 1) for k in ("X", "C", "A", "T")} for m in Ms]


def full(q):
    q = json.loads(q)
    from forge import space
    Ms = dna.masters(q["design"])                                  # in the engine's own order: the Regular first
    Gs = [_draw(m, q.get("text", "")) for m in Ms]
    _finish(Ms, Gs)
    places = _steps(Ms)
    now = _numbers(Ms)                                             # before the spacing keeps notes of its own on the masters
    space.space(Ms, Gs)
    k = space.kern(Ms, Gs)
    left = {g: c for c, gs in k["left"].items() for g in gs}
    right = {g: c for c, gs in k["right"].items() for g in gs}
    chars = [c for c in sorted(set(BASIC + SIGNS + q.get("text", ""))) if all(_name(c) in G for G in Gs)]
    order = sorted(range(len(Ms)), key=lambda i: _weight(Ms[i], i))
    pairs = {}
    for a in chars:
        for b in chars:
            x, y = _name(a), _name(b)
            v = next((k["pairs"][p] for p in ((x, y), (x, right.get(y)), (left.get(x), y), (left.get(x), right.get(y))) if p in k["pairs"]), None)
            if v and any(v):
                pairs[a + b] = [v[i] for i in order]
    Ms, Gs = [Ms[i] for i in order], [Gs[i] for i in order]
    return json.dumps({"at": [_weight(m, i) for i, m in enumerate(Ms)], "steps": places, "glyphs": _packed(Ms, Gs, q.get("text", "")), "kern": pairs, "metrics": _metrics(Ms), "now": now})


def refuse(q):
    """A design is refused for a form or number the engine does not know or cannot carry."""
    d = json.loads(q)["design"]
    try:
        for k, v in d.get("form", {}).items():
            if v not in dna.FORMS.get(k, ()):
                return json.dumps(f"[form] {k} = {v!r}: " + (f"choose one of {', '.join(dna.FORMS[k])}" if k in dna.FORMS else "there is no such form"))
        dna.check(d.get("number", {}))
        for m in dna.masters(d):
            letters.glyphs(m)
    except Exception as e:                                         # what the engine says is what Claude or the person must read
        return json.dumps(str(e) or traceback.format_exc(limit=1))
    return json.dumps(None)


class Shaper:
    """check.Shaper in the browser: the same HarfBuzz, which the page brings along (studio/worker.js)."""

    def __init__(s, path):
        import js
        from fontTools.ttLib import TTFont
        from pyodide.ffi import to_js
        with open(path, "rb") as f:
            s.run = js.shaper(to_js(f.read()))
        s.js, s.k = to_js, TTFont(path)["head"].unitsPerEm / 1000

    def __call__(s, text, w=400, features=None, lang=None):
        rows = s.run(text, w, s.js([[k, int(v)] for k, v in (features or {}).items()]), lang).to_py()
        return [(g, c, a / s.k, x / s.k, y / s.k) for g, c, a, x, y in rows]


def _fused(s):
    """check.Outline.fused in the browser, by the same Skia code."""
    import js
    from pyodide.ffi import to_js
    steps = []
    for con in s.quads():
        steps.append([0, *map(float, con[0][0])])
        steps += [[1, *map(float, b)] if c is None else [2, *map(float, c), *map(float, b)] for a, c, b in con]
        steps.append([5])
    out, con, at, first = [], [], None, None
    for op, *p in js.fuse(to_js(steps)).to_py():
        if op == 5:
            out.append([*con, *([(at, None, first)] if at != first else [])])
            continue
        b = (p[-2], p[-1])
        if op == 0:
            con, first = [], b
        elif op in (1, 2):
            con.append((at, (p[0], p[1]) if op == 2 else None, b))
        at = b
    return [c for c in ([r for r in con if r[0] != r[2] or r[1]] for con in out) if c]


def make(q):
    """Writes the finished fonts and says what the checks found: {"files": [...], "glyphs": n, "failed": [...]}."""
    q = json.loads(q)
    from forge import check, font
    if importlib.util.find_spec("js"):
        check.Shaper, check.Outline.fused = Shaper, _fused
    os.makedirs("/out", exist_ok=True)
    o = font.make(q["design"], "/out", woff2=False)
    return json.dumps({"files": [o["ttf"]], "glyphs": len(o["design"].names), "failed": [str(x) for x in check.check(o["ttf"], q["design"])]})
