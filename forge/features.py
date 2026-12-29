"""The OpenType features, written from the glyphs that exist: a feature with nothing to do is left out.

Glyph names carry the meaning: one.tnum, one.numr, one.dnom, one.sups (or onesuperior), one.subs (or oneinferior),
hyphen.case, zero.zero, and combining marks by their code points. Kerning and mark positions are variable.
"""
import unicodedata

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

FIGURES = "zero one two three four five six seven eight nine".split()
SUFFIX = {"tnum": ("tnum", "tf"), "pnum": ("pnum", "lf"), "case": ("case",), "zero": ("zero", "slash"), "numr": ("numr",), "dnom": ("dnom",),
          "sups": ("sups",), "subs": ("subs", "sinf"), "onum": ("osf",)}
SMALL = {"sups": "superior", "subs": "inferior"}
RAISED = "hyphen endash emdash parenleft parenright bracketleft bracketright braceleft braceright guilsinglleft guilsinglright guillemotleft guillemotright at exclamdown questiondown".split()
DOTTED = {"i": "dotlessi", "j": "dotlessj", "uni0456": "dotlessi", "uni0458": "dotlessj", "iogonek": "iogonek.dotless", "uni1ECB": "uni1ECB.dotless"}
TURKISH = "TRK AZE CRT KAZ TAT".split()                            # where the i keeps its dot as a small capital
SIGNS = {"plus": 0xA, "minus": 0xB, "equal": 0xC, "parenleft": 0xD, "parenright": 0xE}      # the small signs' code points, from U+2070 and U+2080


def swaps(names, tag):
    """{glyph: its form under a feature}."""
    out = {}
    for g in names:
        base, _, suf = g.rpartition(".")
        if base and suf in SUFFIX[tag] and base in names:
            out[base] = g
        if tag in SMALL and g.endswith(SMALL[tag]) and g[:-len(SMALL[tag])] in names:
            out[g[:-len(SMALL[tag])]] = g
    if tag in SMALL:                                               # figures named by their code points
        for i, f in enumerate(FIGURES):
            for g in ([f"uni{0x2080 + i:04X}"] if tag == "subs" else [f"uni{0x2070 + i:04X}"]):
                if g in names:
                    out.setdefault(f, g)
        for f, i in SIGNS.items():
            g = f"uni{(0x2080 if tag == 'subs' else 0x2070) + i:04X}"
            if g in names:
                out[f] = g
        if "minus" in out and "hyphen" in names:                   # typed with the key at hand
            out["hyphen"] = out["minus"]
        if tag == "sups" and "uni207F" in names:
            out["n"] = "uni207F"
    return out


def _cls(gs):
    return "[" + " ".join(gs) + "]"


def _swap(pairs):
    return f"sub {_cls(pairs)} by {_cls(pairs.values())};" if pairs else ""


def write(s, scale):
    """The feature code of a design (forge.font.Design)."""
    from forge.font import code, combining
    names, out = set(s.names), []
    num = lambda v: int(v * scale + (0.5 if v >= 0 else -0.5))
    at = [m.weight for m in s.Ms]
    var = lambda *v: str(num(v[0])) if len({num(x) for x in v}) == 1 else "(" + " ".join(f"wght={w}:{num(x)}" for w, x in sorted(zip(at, v))) + ")"      # one value a master
    order = {g: i for i, g in enumerate(s.names)}
    marks = [g for g in s.names if combining(g.split(".")[0])]
    uni = lambda g: chr(code(g.split(".")[0]) or 0)
    above = [g for g in marks if unicodedata.combining(uni(g)) in (230, 232, 234) and "." not in g]
    out.append("languagesystem DFLT dflt;\nlanguagesystem latn dflt;")
    langs = {"ROM": 1, "MOL": 1, "CAT": 1} | ({x: 1 for x in TURKISH} if "Idotaccent.sc" in names else {})
    romanian = {a: b for a, b in (("Scedilla", "uni0218"), ("scedilla", "uni0219"), ("Tcommaaccent", "uni021A"), ("tcommaaccent", "uni021B")) if {a, b} <= names}
    catalan = [(a, b) for a, b in (("L", "Ldot"), ("l", "ldot")) if {a, b, "periodcentered"} <= names]
    out += [f"languagesystem latn {x};" for x in langs]

    def feature(tag, *lines):
        body = [x for x in lines if x]
        if body:
            out.append(f"feature {tag} {{\n  " + "\n  ".join(body) + f"\n}} {tag};")

    # ---------------- how letters and marks are made up
    ccmp = []
    dots = {a: b for a, b in DOTTED.items() if {a, b} <= names}
    under = [g for g in marks if unicodedata.combining(uni(g)) in (202, 220, 240)]
    if dots and above:
        ccmp.append(f"sub {_cls(dots)}' {_cls(above)} by {_cls(dots.values())};" + (f" sub {_cls(dots)}' {_cls(under)} {_cls(above)} by {_cls(dots.values())};" if under else ""))
    tall = {g: g + ".case" for g in marks if g + ".case" in names}
    if tall:
        caps = [g for g in s.names if code(g) and unicodedata.category(chr(code(g))) == "Lu"] + [g for g in "bdfhkl" if g in names]
        go = f"{_cls(tall)}' by {_cls(tall.values())};"
        ccmp.append(f"sub {_cls(caps + list(tall.values()))} {go}" + (f" sub {_cls(caps)} {_cls(under)} {go}" if under else ""))
    feature("ccmp", *[f"lookup ccmp{i} {{ {x} }} ccmp{i};" for i, x in enumerate(ccmp)])
    loc = []
    if romanian:
        loc += [f"script latn; language ROM; lookup ro {{ {_swap(romanian)} }} ro; language MOL; lookup ro;"]
    if catalan:
        loc += [("" if loc else "script latn; ") + "language CAT; lookup ca { " + " ".join(f"sub {a}' periodcentered' {a} by {b};" for a, b in catalan) + " } ca;"]
    feature("locl", *loc)

    # A colon between figures stands on their middle: 10:17.
    near = _cls([g for f in FIGURES for g in (f, f + ".tf", *(["zero.slashed", "zero.dotted", "zero.plain"] if f == "zero" else [])) if g in names])
    colon = f"sub {near} colon' {near} by colon.case;" if {"colon", "colon.case", "one"} <= names else ""

    # ---------------- small capitals, from small letters and from capitals (then with the figures and signs beside them)
    small = {g[:-3]: g for g in s.names if g.endswith(".sc")}
    if "a.sc" in names:
        by = {code(g): g for g in s.names if code(g)}
        letter = {g: chr(code(g)) for g in small if code(g) and unicodedata.category(chr(code(g))) == "Ll"}
        upper = {by.get(ord(c.upper())): small[g] for g, c in letter.items() if len(c.upper()) == 1}
        upper = {a: b for a, b in {**upper, "Idotaccent": "Idotaccent.sc", "uni1E9E": "uni1E9E.sc", "Eth": "eth.sc", "Dcroat": "dcroat.sc"}.items() if a in names}
        signs = {g: sc for g, sc in small.items() if g.partition("down")[0] in ("ampersand", "question", "exclam")}
        lower = {**{g: small[g] for g in letter}, **signs,
                 **{a: b for a, b in (("dotlessi", "i.sc"), ("dotlessj", "j.sc"), ("longs", "s.sc"), ("kgreenlandic", "k.sc")) if a in names}}
        two = " ".join(f"sub {g} by {to};" for g, to in (("fi", "f i"), ("fl", "f l"), ("napostrophe", "quoteright n")) if {g, *to.split()} <= names)      # one code point, two letters: the lookups after it see each
        out += [f"lookup smcp_{x} {{ {rules} }} smcp_{x};" for x, rules in (("two", two), ("i", "sub i by Idotaccent.sc;"), ("all", _swap(lower)))]
        both = "lookup smcp_two; lookup smcp_all;"
        feature("smcp", both, "script latn; " + " ".join(f"language {x} exclude_dflt; lookup smcp_i; {both}" for x in TURKISH))
        feature("c2sc", _swap({**upper, **signs, **{g: sc for g, sc in small.items() if g.partition(".")[0] in FIGURES}}))

    # ---------------- figures
    sw = {t: swaps(names, t) for t in SUFFIX}
    sw["onum"].update({g[:-7] + ".tf": g for g in s.names if g.endswith(".osf.tf")})
    figs = [f for f in FIGURES if f in names]
    up, low = ({f: sw[t].get(f) or sw[alt].get(f) for f in figs} for t, alt in (("numr", "sups"), ("dnom", "subs")))
    if figs and all(up.values()) and all(low.values()) and {"fraction", "slash"} <= names:
        # A slash between figures turns into a fraction bar; what follows it goes down, what leads to it goes up,
        # however long, and a whole number before the fraction stays as it is.
        F, U, D = _cls(figs), _cls(up.values()), _cls(low.values())
        feature("frac", f"lookup fracbar {{ sub {F} slash' {F} by fraction; }} fracbar;", f"lookup fraclow {{ sub [fraction {D[1:-1]}] {F}' by {D}; }} fraclow;",
                f"lookup fracup {{ rsub {F}' [fraction {U[1:-1]}] by {U}; }} fracup;")
        feature("numr", _swap(up))
        feature("dnom", _swap(low))
    feature("sups", _swap(sw["sups"]))
    feature("subs", _swap(sw["subs"]))
    if sw["subs"]:
        feature("sinf", _swap(sw["subs"]))
    if {"ordfeminine", "ordmasculine"} <= names:
        feature("ordn", f"sub {_cls(figs)} [a A]' by ordfeminine;", f"sub {_cls(figs)} [o O]' by ordmasculine;")
    feature("tnum", _swap(sw["tnum"]))
    feature("pnum", _swap(sw["pnum"]) or _swap({v: k for k, v in sw["tnum"].items()}))
    feature("onum", _swap({**sw["onum"], **{b[:-4] + ".sc": b for b in sw["onum"].values() if b[:-4] + ".sc" in names}}))
    feature("lnum", _swap({v: k for k, v in sw["onum"].items()}))
    # The zero the font does not start with, and a third form in ss01.
    zeros = lambda form: {"zero" + x: f"zero.{form}{x}" for x in ("", ".tf", ".osf", ".osf.tf", ".sc") if {"zero" + x, f"zero.{form}{x}"} <= names}
    feature("zero", _swap({**zeros("plain" if "zero.plain" in names else "slashed"), **sw["zero"]}))
    third = "dotted" if "zero.dotted" in names else "slashed"
    feature("ss01", zeros(third) and f'featureNames {{ name "{third.capitalize()} zero"; }};', _swap(zeros(third)))
    ligs = sorted((g for g in s.names if "_" in g and set(g.split("_")) <= names), key=lambda g: -len(g))
    feature("liga", *[f"sub {g.replace('_', ' ')} by {g};" for g in ligs])
    feature("case", _swap(sw["case"]))
    feature("calt", colon)

    # ---------------- kerning
    lookups = []
    for K in [s.kern, *s.kern.get("more", [])] if s.kern and s.kern["pairs"] else []:      # small capitals and old-style figures have lookups of their own
        side = {}
        for w in ("left", "right"):
            for c, gs in sorted(K[w].items()):
                gs = sorted((g for g in gs if g in names), key=order.get)
                if gs:
                    side[w, c] = f"@{w}{len(lookups) or ''}_{len(side)}"
                    out.append(f"{side[w, c]} = {_cls(gs)};")
        pick = lambda w, c: side.get((w, c)) or (c if c in names else None)
        rows = []
        for (a, b), v in K["pairs"].items():
            l, r = pick("left", a), pick("right", b)
            if l and r and any(map(num, v)):
                rows.append((l[0] == "@" and r[0] == "@", f"{'' if l[0] == r[0] else 'enum '}pos {l} {r} {var(*v)};"))
        rows.sort(key=lambda x: x[0])                              # single glyphs before classes
        name = f"kerning{len(lookups) or ''}"
        lookups += [f"lookup {name} {{ lookupflag IgnoreMarks;", *[x for _, x in rows], f"}} {name};"] if rows else []
    feature("kern", *lookups)

    # ---------------- marks. A combining glyph's own anchor has the name of the base anchor it sits on.
    Aa = s.anchors[0]
    known = [g for g in s.names if all(g in A for A in s.anchors)]
    spot = lambda g, k: "<anchor " + " ".join(var(*[A[g][k][i] + (0 if i else s.shift[j][g]) for j, A in enumerate(s.anchors)]) for i in (0, 1)) + ">"
    own = lambda g: [k for k in Aa[g] if k.startswith("_")] or ([k for k in list(Aa[g])[:1]] if g in marks else [])
    used, lines, stack = {}, [], []
    for g in known:
        if g in marks:
            for k in own(g)[:1]:
                used.setdefault(k.lstrip("_"), []).append(g)
                out.append(f"markClass {g} {spot(g, k)} @mark_{k.lstrip('_')};")
    for g in known:
        ks = [k for k in Aa[g] if k in used and all(k in A[g] for A in s.anchors)]
        if g not in marks and ks:
            lines.append(f"pos base {g} " + " ".join(f"{spot(g, k)} mark @mark_{k}" for k in ks) + ";")
        elif g in marks:
            for k in ks:
                if own(g)[0] != k:                                 # a mark that carries another: both its own anchor and the next
                    stack.append(f"pos mark {g} {spot(g, k)} mark @mark_{k};")
    feature("mark", *lines)
    feature("mkmk", *stack)
    if sw["case"] == {}:
        up_ = [g for g in RAISED if g in names]
        if up_:
            feature("case", f"pos {_cls(up_)} <0 {num((s.Ms[0].C - s.Ms[0].X) / 2)} 0 0>;")
    if marks:
        base = [g for g in s.names if g not in marks and g != ".notdef" and g not in ligs]
        carets = [f"LigatureCaretByPos {g} {' '.join(var(*v) for v in at)};" for g, at in getattr(s, "carets", {}).items()]
        out.append(f"table GDEF {{ GlyphClassDef {_cls(base)}, {_cls(ligs) if ligs else ''}, {_cls(marks)}, ; {' '.join(carets)} }} GDEF;")
    return "\n".join(out) + "\n"


def add(font, code):
    addOpenTypeFeaturesFromString(font, code)
