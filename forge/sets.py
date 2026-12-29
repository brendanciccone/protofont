"""The sets a text family has beyond its letters: small capitals, old-style figures, f and t joined, and the default zero.

sets(m, G) adds them to the glyphs of one master, drawn by the letters' own code at their own height with the lowercase's
strokes, never scaled. They wait with an advance of 0 (fixed), so the letters' spacing passes them by; fit(s) then
spaces and kerns them: small capitals as the capitals of a smaller master, old-style figures as figures.
Names: a.sc, one.osf, one.osf.tf (tabular), zero.sc (as high as small capitals), f_t, zero.plain (where the zero is slashed).
"""
import copy
import unicodedata

from forge import latin, letters, signs, space
from forge.core import across, moved, oval, poly, rect, slab, turned
from forge.letters import Glyph, Pen, flat

RISE = 0.17          # small capitals stand this share of the way from the x-height up to the capitals
WIDE = 1.06          # their widths against capitals scaled to that height
INK = 1.02           # their strokes against the lowercase's: they hold more white
LOOSE = 1.05         # their letterspacing against the capitals'
LEVEL = 0.212        # the most a level stroke takes of a small height: an E holds three and two whites
ROOMY = 2.75         # a small figure's or question mark's least width, in stems: under it the 4 and the ? close
DEEP = 0.94          # how far an old-style figure hangs, share of the descender
FIGURES = signs.FIGURES
ZEROS = "", ".tf", ".osf", ".osf.tf", ".sc"                        # the sets that have a zero, each plain, slashed and dotted
SPECIAL = {"ae": "AE", "oe": "OE", "oslash": "Oslash", "eth": "Eth", "dcroat": "Dcroat", "hbar": "Hbar", "tbar": "Tbar", "lslash": "Lslash",
           "ldot": "Ldot", "lcaron": "Lcaron", "thorn": "Thorn", "eng": "Eng", "ij": "IJ", "schwa": "Schwa", "uni1E9E": "uni1E9E"}
SIGNS = "ampersand", "question", "exclam"                          # what small capitals bring at their own height
SHORT = 0.86                                                       # how much of its reach an f's hook keeps where a letter is joined to it
JOINED = "f_f", "f_t", "t_t", "f_f_t", "f_i", "f_l", "f_f_i", "f_f_l"      # not t_f: the t's top and the f's hook knot together in a Black (panel, 22 Dec 2026)


def shift(cons, dx=0, dy=0):
    return [moved(c, dx, dy) for c in cons]


def ink(g):
    """Sets a glyph's edges to its ink's."""
    xs = [o[-1][0] for c in g.cons for o in c]
    g.x0, g.x1 = min(xs), max(xs)
    return g


def sets(m, G):
    for g in "zero.slashed", "zero.dotted":                        # with the zero's own bearings and kerning, so a line stays put when they are turned on
        G[g].base = "zero"
    small_capitals(m, G)
    oldstyle(m, G)
    joined(m, G)
    default_zero(m, G)


# ---------------------------------------------------------------- small capitals
def lesser(m):
    """A master whose capitals are the small capitals of m."""
    t = copy.copy(m)
    t.C = m.X + RISE * (m.C - m.X)
    s = t.C / m.C
    t.CV, t.CH, t.D, t.J = m.V * INK, min(m.H * INK, t.C * LEVEL), m.D * INK / 1.05, m.J * INK / 1.05      # letters.glyphs gives capitals 1.05 of D and J
    t.H, t.footed, t.small = min(m.H, t.CH), True, True            # footed: see letters.spur; small: see the question mark in signs.points
    t.O = max(m.O * s * WIDE, 2 * t.CV + 130 * s)                  # 130: the least white in a capital O, as in dna.tidy
    t.fig, t.fit = max(m.fig * s * WIDE, t.CV * ROOMY), m.fit * LOOSE
    return t


def small_capitals(m, G):
    t = lesser(m)
    S = letters.glyphs(t)
    k = latin.Marks(t)
    latin.horned(t, S, k)
    latin.specials(t, S, k)
    P = Pen(t, (t.V + t.CV) / 2, (t.H + t.CH) / 2, t.J)

    def put(name, sides, x0, x1, *cons, fixed=None):
        S[name] = Glyph(sides, x0, x1, flat(cons))
    signs.points(t, S, P, t.fig * m.scale.get("figures", 1), 0, put, lambda *a: None, lambda *a: None)
    big = m.sets = {}                                              # {the capital a small capital stands for: its name}

    def add(cap, name, g, base=None, left=None, right=None):
        big[cap] = name
        G[name] = Glyph(g.sides, g.x0, g.x1, g.cons, base, left, right, fixed=0)
    for c in space.UPPER:
        add(c, c.lower() + ".sc", S[c])
    for low, cap in SPECIAL.items():
        g = S[cap]
        add(cap, low + ".sc", g, *(big.get(x) for x in (g.base, g.left, g.right)))
    s = S["S"]
    gap = max((m.n - 2 * m.V) * 0.30, 34) * m.fit                  # two S in one glyph, as near as two S stand: 0.30 of an n's white, at least 34
    add("S.S", "germandbls.sc", Glyph("oo", 0, 2 * s.x1 + gap, s.cons + shift(s.cons, s.x1 + gap)), left="s.sc", right="s.sc")
    for g in SIGNS:
        add(g, g + ".sc", S[g])
    for g in "question", "exclam":
        x = S[g]
        add(g + "down", g + "down.sc", Glyph(x.sides[::-1], x.x0, x.x1, turned(x.cons, (x.x0 + x.x1) / 2, t.C / 2)))
    for g in FIGURES:
        add(g, g + ".sc", S[g])
    zeros(m, G, ".sc", P, t.C)
    accents(m, t, G, S, add)
    m.lesser = t


def accents(m, t, G, S, add):
    """Every accented lowercase letter as a small capital, with the lowercase's own accents."""
    at, up = latin.tops(m, G), latin.tops(t, S)
    lift = t.C - m.X
    for g in list(G):
        u = latin_code(g)
        b, *ms = unicodedata.normalize("NFD", chr(u)) if u else " "
        if not ms or b not in space.LOWER or unicodedata.category(chr(u)) != "Ll" or g + ".sc" in G:
            continue
        B = b.upper()
        base = B + "horn" if "\u031b" in ms else B
        bare, (top, below, og, y) = S[base], up[B]
        over = [c for c in ms if unicodedata.combining(c) == 230]
        cons = []
        for c in ms:                                               # drawn round x = -o / 2: see latin.accented
            if c == "\u0327":                                      # what Unicode calls a cedilla is a comma under g k l n r; under a t its neck moves to the stem
                neck = 0.27 * (0.21 * m.o + 0.34 * m.V) if b == "t" else 0
                cons += shift(G["uni0326" if b in "gklnr" else "uni0327"].cons, below + neck + m.o / 2)
            elif c == "\u0328":
                cons += shift(G["uni0328"].cons, og + m.o / 2)
            elif unicodedata.combining(c) in (202, 220):
                cons += shift(G[f"uni{ord(c):04X}"].cons, below + m.o / 2)
        if len(over) == 1 and b not in "ij":
            cons += shift(G[f"uni{ord(over[0]):04X}"].cons, top + m.o / 2, lift)
        elif over:                                                 # two marks, or the slim ones of an i: as the lowercase letter has them
            low = {"i": "dotlessi", "j": "dotlessj"}.get(b, b + "horn" if "\u031b" in ms else b)
            n = len(G[low].cons) + ("\u0323" in ms)
            two = shift(G[g].cons[n:], -at[b][0], -m.X)
            f = min(1, (latin.TOP - t.C) / max(p[1] for c in two for o in c for p in o[1:]))      # nothing may pass the font's ascent
            cons += [moved(c, top, t.C, f, f) for c in two]
        cap = latin.name_of(ord(chr(u).upper()))
        add(cap, g + ".sc", Glyph(bare.sides, bare.x0, bare.x1, bare.cons + cons), *((None, "o.sc" if b == "o" else "u.sc") if base != B else (b + ".sc",)))
    dot = shift(G["i"].cons[-1:], up["I"][0] - m.V / 2, lift)      # the Turkish i keeps its dot
    add("Idotaccent", "Idotaccent.sc", Glyph("ss", S["I"].x0, S["I"].x1, S["I"].cons + dot), base="i.sc")


def latin_code(g):
    from forge.font import code
    return code(g) if "." not in g and "_" not in g else None


def zeros(m, G, ext, P, C):
    """The slashed and the dotted form of the zero of a set, C high, by the numbers forge.signs has for the lining one."""
    z, V, H = G["zero" + ext], P.V, P.H
    w, c, t = z.x1 - z.x0, (z.x0 + z.x1) / 2, signs.thin(H, 0.62)
    q = (3 * m.k + 4) / 8                                          # the slash ends inside the ring's stroke
    dx, dy = (w / 2 - V * 0.5) * q, (C / 2 - H * 0.5) * (m.flat + (1 - m.flat) * q)
    r = min((w - 2 * V) * 0.27, V * 0.62)
    h = min(r * 1.25, (C / 2 - H) * 0.62)                          # half the dot's height: in a low zero it leaves white above and below
    for name, more in ("slashed", slab((c - dx, C / 2 - dy), (c + dx, C / 2 + dy), t)), ("dotted", oval(c - r, C / 2 - h, c + r, C / 2 + h, m.k)):
        G[f"zero.{name}{ext}"] = Glyph("oo", z.x0, z.x1, z.cons + [more], left="zero" + ext, right="zero" + ext, fixed=z.fixed)


# ---------------------------------------------------------------- old-style figures
def zed(w, x0, y0, y1, H, t, foot=True):
    """The diagonal of a 7 or a flat 3, as in letters.glyphs."""
    a = across(t, w - x0, y1 - y0)
    low = [(x0, y0), (x0, y0 - H / 2), (x0 + a, y0 - H / 2), (x0 + a, y0)] if foot else [(x0, y0), (x0 + a, y0)]
    return poly(*low, (w, y1), (w, y1 + H / 2), (w - a, y1 + H / 2), (w - a, y1))


def oldstyle(m, G):
    """0 1 2 stand at the x-height, 3 4 5 7 9 hang from it below the line, 6 and 8 rise over it."""
    X, ov, P = m.X, m.ov, Pen(m, m.V, m.H, m.J)
    f = m.fig * m.scale.get("figures", 1) * 0.97                   # a touch narrower than the lining figures, as they are lighter
    low, high = m.T * DEEP, m.C + (m.A - m.C) * 0.25               # where 3 to 9 end, and where 6 and 8 do: a little over the capitals
    tab = G["zero.tf"].fixed

    def ten(h, f, P=P, **own):
        """The letters' own figures, h high; own: what this height changes in the master."""
        u, out = copy.copy(m), {}
        u.__dict__.update(own)

        def put(name, sides, x0, x1, *cons):
            out[name] = ink(Glyph(sides, x0, x1, flat(cons)))
        letters.figures(u, P, put, f, zed, h, h + ov - P.hh, -ov + P.hh, m.D)
        return out
    flat_ = Pen(m, m.V, min(m.H, X * LEVEL), m.J)
    w = min(max(f * 0.92, m.V * ROOMY), X * 0.98)                  # so low a 2 looks wide: narrower, and never wider than high
    small = ten(X, w, flat_)
    small["zero"] = Glyph("oo", 0, f * 1.02, P.ring(0, -ov, f * 1.02, X + ov))
    # A 4's bar lies on the line, and the bowls of 6 and 9 are as high as the o; a curled one has 0.63 of the height.
    bowl = lambda h: (X + ov - P.hh) / h if m.form["six"] == "straight" else 0.63
    down, up = ten(X - low, f, bar4=(P.hh - low) / (X - low), bowl6=bowl(X - low)), ten(high, f, bowl6=bowl(high))
    foot = ten(X, w, flat_, form=dict(m.form, one="foot"))["one"]  # a tabular 1 fills its room
    for i, g in enumerate(FIGURES):
        x, dy = (small[g], 0) if i < 3 else (up[g], 0) if i in (6, 8) else (down[g], low)
        for name, x in (g + ".osf", x), (g + ".osf.tf", foot if i == 1 else x):
            G[name] = Glyph(x.sides, x.x0, x.x1, shift(x.cons, 0, dy), fixed=0)
    zeros(m, G, ".osf", P, X)
    for g in [g for g in G if g.endswith(".osf.tf")]:              # each in the tabular advance, the room shared by its two sides
        x = G[g]
        a, b = (signs.ROOM[s] for s in x.sides)
        d = (tab - x.x1 + x.x0) * a / (a + b) - x.x0
        G[g] = Glyph(x.sides, x.x0 + d, x.x1 + d, shift(x.cons, d), fixed=tab)
    zeros(m, G, ".osf.tf", P, X)


# ---------------------------------------------------------------- f and t joined
def joined(m, G):
    """f and t beside each other share one crossbar; an i or an l after an f ends it."""
    white, X, H = m.n - 2 * m.V, m.X, m.H
    level = [[(o[0], *((x, X if abs(y - X + m.top) < 0.01 else y) for x, y in o[1:])) for o in c] for c in G["i"].cons]     # the bar runs into a level top
    ink_ = {"i": level, "l": G["l"].cons}
    f = [[(o[0], *((m.V + (x - m.V) * SHORT if x > m.V else x, y) for x, y in o[1:])) for o in c] for c in G["f"].cons[:-1]]      # its hook, drawn in for what follows
    t = [[(o[0], *((m.V + (x - m.V) * 0.80 if x > m.V else x, y) for x, y in o[1:])) for o in c] for c in G["t"].cons[:-1]]        # and a t's foot, or the bar between the two is longer than a letter is wide (panel, 22 Dec 2026)
    bare = lambda g: f if g == "f" else t if g == "t" else G[g].cons[:-1]
    m.carets = {}
    for name in JOINED:
        part, at, cons = name.split("_"), [0], []
        for a, b in zip(part, part[1:]):                           # stems as far apart as the text's, or as the hook and the foot need
            foot = a == "t"                                        # the least air between them, 0.24 of an n's white and 16: less and a Bold's dot leans on the hook (22 Dec 2026)
            d = latin.clear(bare(a), ink_.get(b) or (bare(b) if b != part[-1] else G[b].cons[:-1]), white * (0.16 if foot else 0.24) * m.fit + 16)
            at.append(at[-1] + max(d, m.V + white * (0.74 if foot else 0.86) * m.fit))      # a joined pair stands a little nearer than two stems of an n
        for g, d in zip(part, at):
            cons += shift(ink_.get(g) or (G[g].cons[:-1] if g == part[-1] else bare(g)), d)
        x0 = min(o[-1][0] for o in G[part[0]].cons[-1])
        x1 = at[-1] + (m.V / 2 if part[-1] in ink_ else max(o[-1][0] for o in G[part[-1]].cons[-1]))
        cons.append(rect(x0, X - H, x1, X))
        G[name] = Glyph(G[part[0]].sides[0] + G[part[-1]].sides[1], G[part[0]].x0, at[-1] + G[part[-1]].x1, cons, left=part[0], right=part[-1], fixed=0)
        m.carets[name] = at[1:]


# ---------------------------------------------------------------- the zero a font starts with
def default_zero(m, G):
    """[form] zero: that drawing takes the zero's own name, in every set, and the plain one becomes zero.plain."""
    want = m.form["zero"]
    if want != "plain":
        for ext in ZEROS:
            z, x = G["zero" + ext], G.pop(f"zero.{want}{ext}")
            z.cons, x.cons = x.cons, z.cons
            G["zero.plain" + ext] = x


# ---------------------------------------------------------------- spacing and kerning
def fit(s):
    """Spaces and kerns what sets() added to a design (forge.font.Design), once its letters are."""
    Gs, G0 = s.Gs, s.Gs[0]
    text = [g for g in G0 if G0[g].fixed is None and G0[g].cons and "." not in g]
    caps = {}
    for g in text:                                                 # each capital, under the one it kerns like on its right
        if space.kind(g) == "u":
            caps.setdefault(g if g == "Lcaron" else space.root(G0, g, "right"), []).append(g)      # its caron stands beside it
    stops = [g for g in text if space.kind(g) == "s" and space.char(g) in space.KERNED]
    s.kern["more"] = [alone(Gs, [m.lesser for m in s.Ms], s.Ms[0].sets, [g for g in stops if g not in SIGNS], caps, s.Ms),
                      alone(Gs, [copy.copy(m) for m in s.Ms], {g: g + ".osf" for g in FIGURES}, [g for g in stops if space.char(g) in ".,:/-\u2013"])]
    forms = {a: [z for z in G0 if z.startswith("zero.") and G0[z].left == a] for a in ("zero.osf", "zero.sc")}
    for G in Gs:
        for a, zs in forms.items():                                # a zero's other forms stand as it does
            for z in zs:
                G[z].lsb, G[z].adv, G[z].fixed = G[a].lsb, G[a].adv, None
        for g in JOINED:
            a, b = G[G[g].left], G[G[g].right]
            G[g].lsb, G[g].adv, G[g].fixed = a.lsb, a.lsb + G[g].x1 - G[g].x0 + b.adv - b.lsb - b.x1 + b.x0, None
    for K in s.kern["more"]:
        for w in ("left", "right"):
            for gs in K[w].values():
                gs += [z for a in forms if a in gs for z in forms[a]]
    K, ends = s.kern, {"left": {g: G0[g].right for g in JOINED}, "right": {g: G0[g].left for g in JOINED}}
    for w, of in ends.items():                                     # f_t is followed as a t is, and follows as an f does
        for gs in K[w].values():
            gs += [g for g, a in of.items() if a in gs]
    for (a, b), v in list(K["pairs"].items()):
        K["pairs"].update({(p, q): v for p in [a] + [g for g, z in ends["left"].items() if z == a] for q in [b] + [g for g, z in ends["right"].items() if z == b]})
    for m, G, A in zip(s.Ms, Gs, s.anchors):                       # marks typed after a small capital
        for c, (top, below, og, y) in latin.tops(m.lesser, {c: G[c.lower() + ".sc"] for c in space.UPPER} | {c: G[c] for c in space.LOWER}).items():
            if c.isupper():
                g = c.lower() + ".sc"
                tail = min(o[-1][1] for k in G[g].cons for o in k)
                A[g] = {"top": (top, y), "bottom": (below, tail if tail < -m.ov * 2 else 0), "ogonek": (og, 0)}
    s.carets = {g: [[G[g].lsb - G[g].x0 + m.carets[g][i] for m, G in zip(s.Ms, Gs)] for i in range(len(s.Ms[0].carets[g]))] for g in JOINED}


def alone(Gs, Ts, own, stops, before={}, Ms=()):
    """Spaces a set by itself and gives its kerning. own: {the glyph each one is spaced as: its name}; Ts: the masters it is
    drawn from; stops: the text's signs, and before: {capital: those like it}, that stand beside it with bearings of their own."""
    back, subs = {g: k for k, g in own.items()}, []
    for G in Gs:
        d = {g: copy.copy(G[g]) for g in "noHO"}
        for k, g in own.items():
            x = d[k] = copy.copy(G[g])
            x.base, x.left, x.right, x.fixed = back.get(x.base), back.get(x.left), back.get(x.right), None
        for x in d.values():
            x.adv = x.lsb = None
        subs.append(d)
    space.space(Ts, subs)
    for i, (G, d) in enumerate(zip(Gs, subs)):
        for k, g in own.items():
            G[g].lsb, G[g].adv, G[g].fixed = d[k].lsb, d[k].adv, None
        d.update({g: copy.copy(G[g]) for g in stops})
        for g in before:                                           # a capital goes by another name beside the small one that has its own
            x = d[g + ".cap"] = copy.copy(G[g])
            x.base = x.left = x.right = None
            Ts[i].eased.update({(g + ".cap", side): v for (a, side), v in Ms[i].eased.items() if a == g})
    K = space.kern(Ts, subs)
    names = {w: {**{k: [g] for k, g in own.items()}, **{g: [g] for g in stops}} for w in ("left", "right")}
    names["left"].update({g + ".cap": gs for g, gs in before.items()})
    new, out, parts = set(own.values()), {w: {} for w in names}, {w: {} for w in names}
    for w in names:                                                # a class that holds both a small capital and one of the text's is parted: two glyphs of the text have their kerning already
        for c in {**names[w], **K[w]}:
            gs = [n for g in K[w].get(c, [c]) for n in names[w].get(g, ())]
            for key, some in (c, [g for g in gs if g in new]), (c + ".text", [g for g in gs if g not in new]):
                if some:
                    parts[w].setdefault(c, []).append((key, some, some[0] in new))
                    if c in K[w]:
                        out[w][key] = some
    pairs = {}
    for (a, b), v in K["pairs"].items():
        for ka, A, na in parts["left"].get(a, ()):
            for kb, B, nb in parts["right"].get(b, ()):
                if na or nb:
                    pairs.update({(p, q): v for p in ([ka] if a in K["left"] else A) for q in ([kb] if b in K["right"] else B)})
    return {**out, "pairs": pairs}
