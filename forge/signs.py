"""Punctuation, currency, mathematics, arrows, spaces and the figure sets, on the letters' own strokes.

signs(m, G) adds them to the glyphs letters.glyphs(m) gave. Small figures and letters are drawn again by the letter
code from a scaled master (small), never scaled as outlines, so they keep a text weight.
"""
import copy
import math

from forge import letters
from forge.core import N, across, add, diag, flip, moved, oval, poly, rect, slab, slanted, stroke, turned, unit, wind
from forge.letters import Glyph, Pen, at_, flat, past

FIGURES = "zero one two three four five six seven eight nine".split()
CURRENCY = "dollar cent sterling yen Euro currency florin uni20B9 uni20BA uni20BD uni20BF dong".split()
MATH = "plus minus multiply divide equal notequal less greater lessequal greaterequal plusminus approxequal asciitilde logicalnot".split()
CASE = """hyphen uni00AD endash emdash parenleft parenright bracketleft bracketright braceleft braceright guilsinglleft guilsinglright
guillemotleft guillemotright at periodcentered bullet colon exclamdown questiondown""".split()
LETTERS = "abcdefghijklmnopqrstuvwxyz"                             # superior letters: 1st, 2e, M.lle, and the n of mathematics
SMALL = 0.60                                                       # a superior figure's height, share of the capitals'
ROOM = {"s": 1, "o": 0.8, "p": 0.7, "x": 0.65, "d": 0.5}           # how a fixed advance's spare width is shared out


def thin(v, s):
    """A stroke of v on a drawing s times the size: thinner than the text's, thicker than scaling would leave it."""
    return v * s + 43 * (1 - s)


def small(m, s, wide=1.06, light=1):
    """A master for the letter code to draw at s times the size with strokes that hold up in text."""
    t = copy.copy(m)
    for k in ("X", "C", "A", "T", "ov", "stress", "top"):
        setattr(t, k, getattr(m, k) * s)
    t.ov *= 0.1                                                    # overshoot is for the eye at text size
    light *= 1 - 0.12 * m.heavy                                    # the Black's strokes would fill a small figure
    for k in ("V", "H", "CV", "CH", "D", "J"):
        setattr(t, k, thin(getattr(m, k), s) * light)
    t.A = max(t.A, t.X + t.H * 1.7)                                # an f's hook has to clear its bar
    t.J *= 0.36                                                    # small joins fill in soonest
    for k in ("o", "n", "O", "fig", "sp"):
        setattr(t, k, getattr(m, k) * s * wide)
    return t


def small_letters(m, *a):
    """The letters on a small master. Its a always has a foot of its own: a spurless one is too slight to read."""
    t = small(m, *a)
    out = letters.glyphs(t)
    if t.form.get("spur") == "no":
        t.form = {**t.form, "spur": "yes"}
        out["a"] = letters.glyphs(t)["a"]
    return out


def shift(cons, dx=0, dy=0):
    return [moved(c, dx, dy) for c in cons]


def mirror(cons, x):
    """Left to right about the upright at x / 2."""
    return [moved(c, x, 0, -1, 1) for c in cons]


def signs(m, G):
    F = m.form
    X, C, A, T, ov = m.X, m.C, m.A, m.T, m.ov
    P = Pen(m, (m.V + m.CV) / 2, (m.H + m.CH) / 2, m.J)            # the figures' pen
    V, H, hv, hh = P.V, P.H, P.hv, P.hh
    f = m.fig * m.scale.get("figures", 1)
    sb = max((m.n - 2 * m.V) * 0.28, 24) * m.fit                   # a stem's bearing, near enough for what is fixed here
    tab = f * 1.02 + 2 * 0.72 * sb                                 # the tabular figures' advance

    def put(name, sides, x0, x1, *cons, fixed=None):
        G[name] = Glyph(sides, x0, x1, flat(cons), fixed=fixed)

    def same(new, old, dy=0):
        g = G[old]
        G[new] = Glyph(g.sides, g.x0, g.x1, shift(g.cons, 0, dy), left=g.left, right=g.right, fixed=g.fixed)

    def flipped(new, old):
        g = G[old]
        put(new, g.sides[::-1], g.x0, g.x1, mirror(g.cons, g.x0 + g.x1))

    def stand(name, sides, x0, x1, cons, adv):
        """Fixed: the ink from x0 to x1 stands in adv, the spare room shared by what each side is."""
        a, b = ROOM[sides[0]], ROOM[sides[1]]
        lsb = (adv - x1 + x0) * a / (a + b)
        put(name, sides, lsb, lsb + x1 - x0, shift(cons, lsb - x0), fixed=adv)

    points(m, G, P, f, tab, put, same, flipped)
    marks(m, G, P, f, put)
    for name, (sides, x0, x1, cons) in currency(m, P, f).items():
        put(name, sides, x0, x1, *cons)
    maths(m, G, P, f, put, same)
    arrows(m, P, put)

    # ------------------------------------------------ small figures
    t = small(m, SMALL)
    S = letters.glyphs(t)
    dy = {"sups": C * 1.04 - t.C, "subs": -C * 0.17, "numr": C - t.C, "dnom": 0}
    pad = sb * 0.62
    z = S["zero"]
    sw, ph, mid = (z.x1 - z.x0) * 0.88, thin(H, 0.62), t.C / 2     # signs near a figure's width, on its middle
    S["plus"] = Glyph("xx", 0, sw, [rect(0, mid - ph / 2, sw, mid + ph / 2), rect(sw / 2 - ph / 2, mid - sw / 2, sw / 2 + ph / 2, mid + sw / 2)])
    S["minus"] = Glyph("xx", 0, sw, [rect(0, mid - ph / 2, sw, mid + ph / 2)])
    gap = ph * 0.5 + t.C * 0.11
    S["equal"] = Glyph("xx", 0, sw, [rect(0, mid + s * gap - ph / 2, sw, mid + s * gap + ph / 2) for s in (-1, 1)])
    pw, pc = paren(t, thin(V, SMALL), t.C * 1.10, -t.C * 0.10)
    S["parenleft"], S["parenright"] = Glyph("ox", 0, pw, pc), Glyph("xo", 0, pw, mirror(pc, pw))
    drawn = small_letters(m, SMALL, 1.12, 0.90)                    # letters are busier than figures: wider and lighter
    S.update({g: drawn[g] for g in LETTERS})
    small_set = FIGURES + ["plus", "minus", "equal", "parenleft", "parenright"]
    for ext, y in dy.items():
        for name in small_set + list(LETTERS if ext == "sups" else ()) if ext in ("sups", "subs") else FIGURES:
            g = S[name]
            lsb, rsb = pad * ROOM[g.sides[0]] + 4, pad * ROOM[g.sides[1]] + 4
            put(f"{name}.{ext}", g.sides, lsb, lsb + g.x1 - g.x0, shift(g.cons, lsb - g.x0, y), fixed=lsb + g.x1 - g.x0 + rsb)
    for name in small_set:
        sign = small_set.index(name)                           # figures 0 to 9, then + - = ( ), as the code points run
        for u, ext, long in (0x2070, ".sups", "superior"), (0x2080, ".subs", "inferior"):
            same(name + long if name in FIGURES else f"uni{u + sign:04X}", name + ext)
            if name not in FIGURES:
                del G[name + ext]
    same("uni207F", "n.sups")
    del G["n.sups"]

    # the fraction bar tucks under the numerator and over the denominator
    fw = thin(m.D, 0.55)
    reach, a = C * 0.40, across(fw, C * 0.40 + fw, C)
    gap = pad * 0.75 + 13
    x = gap - pad * 0.8 - (1 - SMALL) * reach + a / 2
    fadv = x + SMALL * reach + a / 2 + gap - pad * 0.8
    put("fraction", "dd", x - a / 2, x + reach + a / 2, diag(x, 0, x + reach, C, fw), fixed=fadv)
    for name, n, d in (("onehalf", 1, 2), ("onequarter", 1, 4), ("threequarters", 3, 4), ("onethird", 1, 3), ("twothirds", 2, 3), ("oneeighth", 1, 8),
                       ("threeeighths", 3, 8), ("fiveeighths", 5, 8), ("seveneighths", 7, 8)):
        n, d = G[FIGURES[n] + ".numr"], G[FIGURES[d] + ".dnom"]
        end = n.fixed + fadv
        put(name, "xx", n.x0, end + d.x1, n.cons, shift(G["fraction"].cons, n.fixed), shift(d.cons, end), fixed=end + d.fixed)

    low = small_letters(m, 0.64, 1.10, 0.93)
    for name, g in ("ordfeminine", low["a"]), ("ordmasculine", low["o"]):
        put(name, g.sides, g.x0, g.x1, shift(g.cons, 0, C - m.X * 0.64))
    o_, N_, th = low["o"], G["N"], thin(H, 0.55)
    x = N_.x1 + sb * 1.05
    put("uni2116", "so", N_.x0, x + o_.x1, N_.cons, shift(o_.cons, x, C - m.X * 0.64), rect(x, C - m.X * 0.64 - C * 0.10 - th, x + o_.x1, C - m.X * 0.64 - C * 0.10))
    G["uni2116"].left = "N"
    i = letters.glyphs(small(m, 0.52, 1.20, 0.84))
    tm = i["T"].x1 + sb * 0.4
    put("trademark", "xs", 0, tm + i["M"].x1, shift(i["T"].cons, 0, C * 0.48), shift(i["M"].cons, tm, C * 0.48))
    w, rt, i = C * 1.10, thin(H, 0.45), letters.glyphs(small(m, 0.60 - 0.06 * m.heavy, 1.08, 0.86))   # the Black's ring is thicker: its letter is smaller
    circle = Pen(m, rt * 1.06, rt, rt).ring(0, C / 2 - w / 2, w, C / 2 + w / 2, ry=w / 2 * (1 - m.flat * 0.7))
    for name, g, by in ("copyright", i["C"], -0.01), ("registered", i["R"], 0.02):
        put(name, "oo", 0, w, circle, shift(g.cons, w * (0.5 + by) - (g.x0 + g.x1) / 2, C * (0.20 + 0.03 * m.heavy)))

    # ------------------------------------------------ tabular figures, currency and mathematics
    most = tab - 2 * 0.30 * sb                                     # the widest ink that stands in the advance
    u = copy.copy(m)
    u.form = dict(F, one="foot")
    drawn = letters.glyphs(u)
    for name in FIGURES:
        g = drawn[name]
        want = most * (0.86 if name == "one" else 1)
        u.fig = m.fig * min(1, want / (g.x1 - g.x0))
        g = letters.glyphs(u)[name] if u.fig < m.fig else g
        stand(name + ".tf", g.sides, g.x0, g.x1, g.cons, tab)
    wide = currency(m, P, f)
    for name in CURRENCY:
        s, x0, x1, cons = wide[name]
        s, x0, x1, cons = currency(m, P, f * min(1, most / (x1 - x0)))[name]
        stand(name + ".tf", s, x0, x1, flat(cons), tab)
    for name in MATH:
        g = G[name]
        stand(name + ".tf", g.sides, g.x0, g.x1, g.cons, tab)

    # ------------------------------------------------ zeros told from the O
    for ext in ("", ".tf"):
        zeros(m, G, P, ext)

    # ------------------------------------------------ beside capitals: centred on their height
    for name in CASE:
        mid = {"colon": X / 2, "at": m.at_mid, "exclamdown": X - C / 2, "questiondown": X - C / 2}.get(name, m.fence_mid if name[:5] in ("paren", "brack", "brace") else X * m.dash)
        same(name + ".case", name, C / 2 - mid)

    # ------------------------------------------------ spaces
    sp = G["space"].fixed
    for name, w in {"uni00A0": sp, "uni2002": 500, "uni2003": 1000, "uni2004": 1000 / 3, "uni2005": 250, "uni2006": 1000 / 6, "uni2007": tab,
                    "uni2008": m.dot + 1.4 * sb, "uni2009": sp * 0.62, "uni200A": sp * 0.30, "uni202F": sp * 0.62, "uni205F": 1000 * 4 / 18, "uni200B": 0, "uni200C": 0, "uni200D": 0}.items():
        put(name, "xx", 0, 0, fixed=w)


def paren(m, V, y1, y0):
    """An opening parenthesis: full in the middle, thinner to its ends. Gives its width and contours."""
    h, tip = y1 - y0, V * 0.76
    w = V * 0.80 + h * 0.15 + m.flat * 20
    mid, fl = (y0 + y1) / 2, h * (0.05 + 0.20 * m.flat)
    r = 32
    e = w - tip * 0.62                                             # the ends' middles, run a little past their level cuts
    dy = tip * 0.42 + 4
    dx = math.tan(math.radians(r)) * dy
    k = min(m.k * 0.96, 0.62)
    return w, stroke([N(e + dx, y1 + dy, 270 - r, tip), N(V * 0.48, mid + fl, 270, V * 0.96), N(V * 0.48, mid - fl, 270, V * 0.96, True), N(e + dx, y0 - dy, 270 + r, tip)],
                     k, start=((0, y1), 0), end=((0, y0), 0))


def zeros(m, G, P, ext=""):
    """The slashed and the dotted form of a lining zero."""
    z, V, H, C = G["zero" + ext], P.V, P.H, m.C
    w, c, t = z.x1 - z.x0, (z.x0 + z.x1) / 2, thin(H, 0.62)
    q = (3 * m.k + 4) / 8                                          # the slash ends inside the ring's stroke, where its corners are
    dx, dy = (w / 2 - V * 0.5) * q, (C / 2 - H * 0.5) * (m.flat + (1 - m.flat) * q)
    G["zero.slashed" + ext] = Glyph("oo", z.x0, z.x1, z.cons + [slab((c - dx, C / 2 - dy), (c + dx, C / 2 + dy), t)], fixed=z.fixed)
    r = min((w - 2 * V) * 0.27, V * 0.62)
    G["zero.dotted" + ext] = Glyph("oo", z.x0, z.x1, z.cons + [oval(c - r, C / 2 - r * 1.25, c + r, C / 2 + r * 1.25, m.k)], fixed=z.fixed)


def asked(m, P, f, foot):
    """A question mark without its dot, whose stem ends at foot: its stroke, its width, and where the stem stands.
    One line: the hook, round into a slant, and down into an upright stem. Each of its two outlines changes sides in the middle of its own
    slant, and bends as much just after the bowl's side as just before it: with both at one place the Black's neck kinked, for its outer
    line had no room left to turn into the stem, nor its inner one out of the bowl (26 Dec 2026)."""
    V, H, C, ov = P.V, P.H, m.C, m.ov
    w = f * 0.50 + C * 0.23 + max(V - C * 0.115, 0) * 0.25         # half as much wider as the figures in a wide face: wider, its slant lies flat (63 degrees off upright in a Bold)
    qv, qh = V * (1 - 0.20 * m.heavy), H * (1 - 0.10 * m.heavy)    # the Black's hook is thinner, higher and nearer its dot: there is white to keep inside it, and a stem under it
    foot -= C * 0.012 * m.heavy
    square = m.flat >= 0.2                                         # a squared design's bowl keeps its straight side and shoulders
    cx, yr, stem = w * 0.485, C * (0.695 if square else 0.745), foot + C * 0.03
    fall = yr - foot
    # Where a big dot leaves it little height (a heavy, low face; a small capital) the slant would lie flat: the stem then
    # stands further right, and the sign is narrower (22 Dec 2026).
    over = max(w - qv / 2 - cx - fall * 0.58, 0) / 2
    cx, w = cx + over, w - over
    qv = min(qv, w * 0.46)                                         # the hook keeps a white inside, or there is no curve to draw there
    x, xt, yt = w - qv / 2, w * 0.49, C + ov - qh / 2
    k, ks, js, je = m.k, min(m.k, 0.58) + 0.05 * max(0, min(1, (m.k - 0.60) / 0.10)), 0.80, 0.60      # how full its curves are: the hook's, at the bowl's side; the turn's into the slant, at the side and at the slant
    side = max(yr, C + ov - P.ry(C * 0.60)) if square else yr
    y1, y2 = yr - fall * 0.20, foot + fall * 0.30                  # where the slant's middle line crosses the bowl's and the stem's
    for _ in range(12):
        z, long = math.atan2(x - cx, y1 - y2), math.dist((x, y1), (cx, y2))
        y1 = y1 if square else yr - (yt - yr) * past(x - xt, k, ks, long / 2 * (1 - je), z, js)
    d = unit(270 - math.degrees(z))
    b = 0.94 * math.hypot(d[1], d[0] * qh / qv)                    # the slant's share of the hook's weight: so near level a stroke is lighter than an upright
    a = 0.97 - 0.06 * max(0, min(1, (V - 86) / 64))                # the stem's: a Bold's a little less, and a Black's has to come out of a thin slant
    a -= (a - b) * 0.5 * m.heavy
    mid, high, middle, low = ((x + cx) / 2, (y1 + y2) / 2), [], [], []      # how far each outline's own points lie from the middle line's
    for o in (0.5, -0.5):                                          # the outline on the right, then on the left
        p = add(mid, (-d[1], d[0]), o * qv * b)
        i, j = (add(p, d, (u - p[0]) / d[0]) for u in (x + o * qv, cx + o * qv * a))
        middle.append(sum((i[n] + j[n]) / 2 * d[n] - mid[n] * d[n] for n in (0, 1)))
        half, top = math.dist(i, j) / 2, yt + o * qh
        high.append(0 if square else yr - top + (top - i[1]) / (1 + past(x + o * qv - xt, k, ks, half * (1 - je), z, js)))
        low.append(stem - j[1] + min((j[1] - foot) * 0.96, half * 0.9))
    return stroke([N(qv / 2, yr - C * 0.12, 90, qv), N(qv / 2, side, 90, qv, True), N(xt, yt, 0, qh, lean=(0, -m.stress * 0.5)), N(x, side, 270, qv, lean=high)]
                  + ([N(x, yr, 270, qv, True)] if square else [])
                  + [N(*mid, 270 - math.degrees(z), qv * b, lean=middle), N(cx, stem, 270, qv * a, lean=low), N(cx, foot, 270, qv * a, True)],
                  [k, (ks, k), (k, ks)] + ([k] if square else []) + [(js, je), (je, js), k], None, start=(C + ov - P.reach(C, 0.30, 0.20), m.cut)), w, cx


def points(m, G, P, f, tab, put, same, flipped):
    """Stops, quotes, dashes, brackets and slashes."""
    F, X, C, A, T, ov = m.form, m.X, m.C, m.A, m.T, m.ov
    V, H, hv, hh = P.V, P.H, P.hv, P.hh
    dw = V * 0.98 + 28                                             # a light stop needs more than a light stem: 1.29 of it in the Regular, 1.17 in the Bold
    shape = F["dot"]
    dh = {"round": dw * 1.10, "diamond": dw * 1.18}.get(shape, min(dw, H * 1.24 + 22))
    dw = {"square": dw}.get(shape, dh)
    m.dot = dw

    def dot(x, y, s=1.0):
        """A stop centred on (x, y)."""
        a, b = dw / 2 * s, dh / 2 * s
        if shape == "round":
            return oval(x - a, y - b, x + a, y + b)
        if shape == "diamond":
            return poly((x - a, y - b / 4), (x + a / 4, y - b), (x + a, y + b / 4), (x - a / 4, y + b))
        return rect(x - a, y - b, x + a, y + b)
    low = dh / 2 - (0 if shape == "square" else ov * 0.6)
    drop = C * 0.165 + dh * 0.30                                   # how far a comma's tail falls below its dot: 0.21 of the capitals in all (22 Dec 2026: at 0.15 it read as a stop)
    put("period", "pp", 0, dw, dot(dw / 2, low))

    def comma(x, y):
        """A comma whose dot is centred on (x, y)."""
        a, b, f = dw / 2, dh / 2, y - dh / 2 - drop
        if shape == "round":
            return [dot(x, y), wind([("M", (x + a, y)), ("C", (x + a, y - b * 1.05), (x + a * 0.62, f + drop * 0.33), (x - a * 0.52, f)), ("L", (x - a * 0.98, f + drop * 0.34)),
                                     ("C", (x - a * 0.28, f + drop * 0.62), (x - a * 0.10, y - b * 1.0), (x - a * 0.12, y - b * 0.55)), ("L", (x, y))])]
        if shape == "diamond":
            return [poly((x - a, y - b / 4), (x - a / 4, y + b), (x + a, y + b / 4), (x - a * 0.26, f), (x - a * 0.98, f + drop * 0.16), (x - a * 0.22, y - b * 0.72))]
        return [poly((x - a, y - b), (x - a, y + b), (x + a, y + b), (x + a, y - b * 0.60), (x + a * 0.30, f), (x - a * 0.86, f), (x - a * 0.24, y - b))]
    put("comma", "pp", 0, dw, comma(dw / 2, low))
    high = X - dh / 2 + (0 if shape == "square" else ov * 0.6)
    put("colon", "pp", 0, dw, dot(dw / 2, low), dot(dw / 2, high))
    put("semicolon", "pp", 0, dw, comma(dw / 2, low), dot(dw / 2, high))
    pitch = dw + max((m.n - 2 * m.V) * 0.40, 40) * m.fit
    put("ellipsis", "pp", 0, dw + 2 * pitch, *[dot(dw / 2 + i * pitch, low) for i in range(3)])
    m.dash = 0.50                                                  # the dashes' middle, share of x-height
    dy = X * m.dash
    put("periodcentered", "pp", 0, dw, dot(dw / 2, dy))
    b = C * 0.17 + V * 0.42
    put("bullet", "pp", 0, b, poly((0, dy), (b / 2, dy - b / 2), (b, dy), (b / 2, dy + b / 2)) if shape == "diamond" else oval(0, dy - b / 2, b, dy + b / 2, m.k))

    # exclamation and question
    w = max(dw, V * 1.10)
    a, b = V * 0.56, V * 0.40
    ds = min(1, C * 0.35 / dh)                                     # among small capitals a Black's round stop would take half of their height, and in a low Black it left the ? no room for its neck (26 Dec 2026)
    low_ = low - dh / 2 * (1 - ds)
    foot = low_ + dh / 2 * ds + C * 0.135 - V * 0.20                # the white over the dot: more in a light face
    put("exclam", "pp", w / 2 - max(dw / 2, a), w / 2 + max(dw / 2, a), poly((w / 2 - a, C), (w / 2 - b, foot), (w / 2 + b, foot), (w / 2 + a, C)), dot(w / 2, low_, ds))
    q, w, cx = asked(m, P, f, foot)
    put("question", "xo", 0, w, q, dot(cx, low_, ds))
    for new, old in ("exclamdown", "exclam"), ("questiondown", "question"):
        g = G[old]
        put(new, g.sides[::-1], g.x0, g.x1, turned(g.cons, (g.x0 + g.x1) / 2, X / 2))

    # quotes hang from between the capitals' height and the ascenders'
    hang = (A + C) / 2 + ov
    qy, step = hang - dh / 2, dw + max((m.n - 2 * m.V) * 0.17, 26)
    a, b, qh = V * 0.52, V * 0.38, C * 0.245 + H * 0.35
    tick = lambda x: poly((x - a, hang), (x - b, hang - qh), (x + b, hang - qh), (x + a, hang))
    put("quotesingle", "pp", 0, 2 * a, tick(a))
    s = 2 * a + max((m.n - 2 * m.V) * 0.24, 34)
    put("quotedbl", "pp", 0, 2 * a + s, tick(a), tick(a + s))
    r = comma(dw / 2, qy)
    l = turned(r, dw / 2, hang - (dh + drop) / 2)
    put("quoteright", "pp", 0, dw, r)
    put("quoteleft", "pp", 0, dw, l)
    put("quotedblright", "pp", 0, dw + step, r, shift(r, step))
    put("quotedblleft", "pp", 0, dw + step, l, shift(l, step))
    same("uni02BC", "quoteright")                                  # the letters that look like quotes: apostrophe and okina
    same("uni02BB", "quoteleft")
    p = [slanted(moved(tick(a), 0, hang * (1 - 1.1), 0.80, 1.1), 14, hang - qh * 1.1)]
    a, b = a * 0.8, b * 0.8
    pw = 2 * a + qh * 1.1 * math.tan(math.radians(14))                   # primes: feet and inches, minutes and seconds
    put("minute", "pp", a - b, pw, p)
    put("second", "pp", a - b, pw + s * 0.84, p, shift(p, s * 0.84))
    b = G["comma"].cons
    put("quotesinglbase", "pp", 0, dw, b)
    put("quotedblbase", "pp", 0, dw + step, b, shift(b, step))
    ch, t = X * 0.29 + H * 0.12, thin(m.D, 0.72)
    cw = ch * 0.72
    g = across(t, cw + t, ch)
    chev = lambda x: poly((x, dy), (x + cw, dy + ch), (x + cw + g, dy + ch), (x + g, dy), (x + cw + g, dy - ch), (x + cw, dy - ch))
    s = g + max((m.n - 2 * m.V) * 0.26, 50)
    put("guilsinglleft", "xx", 0, cw + g, chev(0))
    put("guillemotleft", "xx", 0, cw + g + s, chev(0), chev(s))
    flipped("guilsinglright", "guilsinglleft")
    flipped("guillemotright", "guillemotleft")

    # dashes
    dash = lambda w, t=H * 0.98: rect(0, dy - t / 2, w, dy + t / 2)
    hw = m.o * 0.48 + V * 0.42
    put("hyphen", "xx", 0, hw, dash(hw))
    same("uni00AD", "hyphen")
    t = H * 0.90
    put("endash", "xx", 0, m.o * 1.05, dash(m.o * 1.05, t))
    put("emdash", "xx", 0, m.o * 1.85, dash(m.o * 1.85, t))
    put("uni2015", "xx", 0, m.o * 1.85, dash(m.o * 1.85, t))       # the bar that opens a quotation
    put("uni2012", "xx", tab * 0.06, tab * 0.94, shift([dash(tab * 0.88, t)], tab * 0.06), fixed=tab)       # as wide as a figure
    u = thin(H, 0.7)
    put("underscore", "xx", 0, m.o * 1.05, rect(0, T * 0.5 - u, m.o * 1.05, T * 0.5), fixed=m.o * 1.05)

    # brackets
    y1, y0 = (A + C) / 2 + 14, T * 0.74
    m.fence_mid = (y0 + y1) / 2
    w, cons = paren(m, V, y1, y0)
    put("parenleft", "ox", 0, w, cons)
    flipped("parenright", "parenleft")
    bv, bh = V * 0.90, H * 0.88
    w = bv + m.n * 0.27
    put("bracketleft", "sx", 0, w, rect(0, y0, bv, y1), rect(bv / 2, y1 - bh, w, y1), rect(bv / 2, y0, w, y0 + bh))
    flipped("bracketright", "bracketleft")
    w = bv + m.n * 0.42
    cx, mid = w * 0.50, m.fence_mid
    r = min(w - cx + bv / 2, cx + bv / 2)
    B = Pen(m, bv, bh, bv)
    half = B.tube([(w, y1 - bh / 2), (cx, y1 - bh / 2), (cx, mid), (0, mid)], [bh, bv, bh], (r * 0.94, min(r * 1.15, (y1 - mid) * 0.48)))
    put("braceleft", "xx", 0, w, half, [moved(c, 0, 2 * mid, 1, -1) for c in half])
    flipped("braceright", "braceleft")
    t = (V * 0.45 + H * 0.55) * 0.92
    w = (y1 - y0) * 0.36 + t
    a = across(t, w, y1 - y0) / 2
    put("slash", "dd", 0, w, diag(a, y0, w - a, y1, t))
    flipped("backslash", "slash")
    b0, b1 = T, A + 20
    put("bar", "ss", 0, t, rect(0, b0, t, b1))
    g = C * 0.09
    put("brokenbar", "ss", 0, t, rect(0, b0, t, (b0 + b1) / 2 - g), rect(0, (b0 + b1) / 2 + g, t, b1))


def marks(m, G, P, f, put):
    """The signs of a text page: asterisk, at, section and the like."""
    X, C, T, ov = m.X, m.C, m.T, m.ov
    V, H, hv, hh = P.V, P.H, P.hv, P.hh
    r, t = C * 0.21 + V * 0.24, thin(H, 0.66)
    y = C + ov - r
    arm = [math.radians(90 + 72 * i) for i in range(5)]
    e = r * math.cos(math.radians(18)) + t * 0.15
    put("asterisk", "xx", 0, 2 * e, *[slab((e, y), (e + r * math.cos(a), y + r * math.sin(a)), t) for a in arm])

    t, w = thin(H, 0.80), f * 1.20
    lean = C * 0.075
    put("numbersign", "xx", 0, w, *[diag(w * x - lean, 0, w * x + lean, C, t * 1.04) for x in (0.315, 0.685)],
        *[rect(d, C * y - t / 2, w - lean * 0.6 + d, C * y + t / 2) for y, d in ((0.325, 0), (0.675, lean * 0.6))])

    # percent: two small zeros and a bar
    s = 0.52
    Q = Pen(m, thin(V, s * 1.10) * (1 - 0.14 * m.heavy), thin(H, s) * (1 - 0.06 * m.heavy), V)
    zw, zh, t = f * 0.58 + V * 0.08, C * s, thin(m.D, 0.55)
    z = lambda x, y0: Q.ring(x, y0, x + zw, y0 + zh)
    reach, a = C * 0.44, across(t, C * 0.44 + t, C) / 2
    gap = V * 0.16 + 14
    x0 = zw + gap + a - (1 - s) * reach                            # the bar clears the first zero's shoulder
    x2 = x0 + s * reach + a + gap
    bar = diag(x0, 0, x0 + reach, C, t)
    put("percent", "oo", 0, x2 + zw, z(0, C + ov - zh), bar, z(x2, -ov))
    x3 = x2 + zw + gap * 1.15
    put("perthousand", "oo", 0, x3 + zw, z(0, C + ov - zh), bar, z(x2, -ov), z(x3, -ov))

    # at: a one-storey a whose stem runs round it
    fat = max(0, min(1, (V - 86) / 64))                            # 0 in a Regular, 1 in a Bold, where the inner letter closed up (panel, all three, 22 Dec 2026)
    t, h0, h1 = thin(V, 0.66) * (1 - 0.07 * fat - 0.05 * m.heavy), T * 0.62, C - ov * 0.3      # as high as the capitals and not so deep as a g: from T * 0.78 to a round's top it hung large and low beside the figures (panel, all three, 22 Dec 2026). Its ring: 0.62 of a level stroke looked light in a Bold (panel, 22 Dec 2026)
    m.at_mid = (h0 + h1) / 2
    h = h1 - h0
    w = m.O * 0.97 + h * 0.19                                      # it follows the capitals' width: a narrow face's is narrow. At O * 1.10 + 0.22 of its height it was wider than high in a geometric (22 Dec 2026)
    iv, ih = (q * (1 - 0.13 * fat - 0.05 * m.heavy) for q in (thin(V, 0.62), thin(H, 0.70)))
    iw, iy = w * (0.53 - 0.02 * m.heavy), h * (0.535 - 0.035 * m.heavy)      # in a Black the stem's corner has to clear the ring
    x, ry = w * 0.215, P.ry(h) if m.flat else h / 2
    ring = [(w / 2, h1 - t), (w / 2 + m.ki * (w / 2 - t), h1 - t), (w - t, h1 - ry + m.ki * (ry - t)), (w - t, h1 - ry)]
    ring = [at_(ring, i / 32) for i in range(33)]                  # the ring's inner edge, over the stem
    lo, hi = 0.86, 1
    for _ in range(24):                                            # as much smaller as leaves white between the two: a round, heavy ring all but touched it
        u = (lo + hi) / 2                                          # (1 to 9 units in the Bold or Black of eight designs of 26; Ragaz's Black has 20; 28 Dec 2026)
        lo, hi = (u, hi) if min(math.dist(q, (x + iw * u, m.at_mid + iy * u / 2 + h * 0.005)) for q in ring) > h * 0.021 else (lo, u)
    iw, iy = iw * hi, iy * hi
    y0 = m.at_mid - iy / 2 + h * 0.005
    Q = Pen(m, iv, ih, thin(m.J, 0.75))
    xs, xe, yb = x + iw - iv / 2, w - t * 0.52, y0 + ih / 2
    R, big = (xe - xs + (iv + t) / 2) / 2, (w / 2, P.ry(h) if m.flat else h / 2)
    far = w * (0.73 + 0.09 * m.flat)                               # its tail ends here, already on its way up: cut on the level it was a bar left hanging (panel, all three, 22 Dec 2026)
    c = [(w / 2, h0 + t / 2), (w / 2 + m.k * (w - t) / 2, h0 + t / 2), (w - t / 2, h0 + big[1] * (1 - m.k)), (w - t / 2, h0 + big[1])]
    lo, hi = 0, 1
    for _ in range(24):
        u = (lo + hi) / 2
        lo, hi = (u, hi) if at_(c, u)[0] < far else (lo, u)
    put("at", "oo", 0, w, Q.ring(x, y0, x + iw, y0 + iy, jr=True), Q.tube(
        [(xs, y0 + iy), (xs, yb), (xe, yb), (xe, h1 - t / 2), (t * 0.52, h1 - t / 2), (t * 0.52, h0 + t / 2), (w - t / 2, h0 + t / 2), (w - t / 2, m.at_mid)],
        [iv, t, t * 1.04, t, t * 1.04, t, t], [(R, R * 1.15), (R, h * 0.235), big, big, big, big], end=(at_(c, lo)[1], 90)))

    # section: one path from the top end to the middle ring's foot, and the same again half a turn round
    w, y0, y1 = f * 0.88, -C * 0.13, C + ov
    sv, sh = thin(V, 0.86), thin(H, 0.76)
    h, cx, mid = y1 - y0, w / 2, (y0 + y1) / 2
    b = (h - sh) / 3.0                                             # between the level strokes' middles
    ys, d = mid + b * 0.50, 8 + m.spine * 0.5
    yt = (ys + y1 - sh / 2) / 2
    fl, slope, inner = b * m.flat * 0.35, math.tan(math.radians(d)), w / 2 - sv

    def side(x, out, ins, up):
        """A bowl's side at x: its outline and its counter each turn at their own height, so neither is pinched."""
        at, head = (out + ins) / 2, 1 if up else -1
        for z in (-1, 1):
            a, c = ((q + z * head * fl - at) * head for q in (out, ins))
            yield N(x, at, 90 if up else 270, sv, z == 1, (a, c) if (x < cx) == up else (c, a))
    top = ((y1 + ys - sh / 2 + slope * w * 0.40) / 2, (y1 - sh + ys + sh / 2 + slope * inner) / 2)
    ring = (mid - slope * w * 0.24, mid - slope * inner * 0.92)
    half = stroke([*side(w - sv / 2, yt, yt, True), N(cx, y1 - sh / 2, 180, sh, lean=(m.stress * 0.4, 0)), *side(sv / 2, *top, False), N(cx, ys, -d, sh * 1.06),
                   *side(w - sv / 2, *ring, False), N(cx, 2 * mid - ys, 180 - d, sh * 1.06)], m.k, m.ki,
                  start=(y1 - min(max(sh * (1.25 + 0.75 * min(m.flat, 0.3)), b * 0.62), y1 - yt - fl - 0.5), m.cut))
    put("section", "oo", 0, w, half, turned(half, cx, mid))

    t, y0 = V * (0.86 - 0.16 * m.heavy), T * 0.60
    g = (m.n - 2 * m.V) * 0.30 + V * 0.26                          # the white between its stems, open in the Bold too
    w = f * 0.62 + 2 * t + g
    x, r, k = w - 2 * t - g, C * 0.285, m.k
    rf, rx = r * (1 - m.flat * 0.8), min(x, r * 1.1)
    bowl = wind([("M", (x + t / 2, C)), ("L", (rx, C)), ("C", (rx * (1 - k), C), (0, C - rf + rf * k), (0, C - rf)), ("L", (0, C - 2 * r + rf)),
                 ("C", (0, C - 2 * r + rf - rf * k), (rx * (1 - k), C - 2 * r), (rx, C - 2 * r)), ("L", (x + t / 2, C - 2 * r))])
    put("paragraph", "os", 0, w, bowl, rect(x, y0, x + t, C), rect(w - t, y0, w, C), rect(x, C - H * 0.86, w, C))
    w, t = f * 0.80, V * 0.92
    b = H * 0.92
    post, bar = rect(w / 2 - t / 2, y0, w / 2 + t / 2, C), lambda y: rect(0, y - b / 2, w, y + b / 2)
    put("dagger", "xx", 0, w, post, bar(C * 0.70))
    put("daggerdbl", "xx", 0, w, post, bar(C * 0.74), bar(C + y0 - C * 0.74))
    t = thin(H, 0.62)
    w = C * 0.25 + t * 1.35
    put("degree", "oo", 0, w, Pen(m, t * 1.04, t, t).ring(0, C + ov - w, w, C + ov))


def currency(m, P, f):
    """{name: (sides, x0, x1, contours)} for figures f wide."""
    X, C, T, ov, D = m.X, m.C, m.T, m.ov, m.D
    V, H, hv, hh = P.V, P.H, P.hv, P.hh
    out = {}
    Ct, Cb = C + ov - hh, -ov + hh
    slim = 1 - 0.20 * m.heavy                                      # the Black's bars leave a white between them
    t = thin(H, 0.80) * slim                                       # the bars across
    pole = thin(V, 0.80) * slim
    top = C + ov

    def put(name, sides, x0, x1, *cons):
        out[name] = (sides, x0, x1, flat(cons))
    Q = Pen(m, V * 0.98, thin(H, 0.94), P.J)
    up = C * 0.105                                                 # what a pole shows past a letter
    pole_at = lambda x, y0, y1, w=pole: rect(x - w / 2, y0, x + w / 2, y1)
    put("dollar", "oo", 0, f, Q.ess(f, -ov, top), pole_at(f / 2, Ct, top + up), pole_at(f / 2, -ov - up, Cb))
    w, y0, y1 = f * 0.93, C * 0.11, C * 0.89
    put("cent", "ox", 0, w, P.cee(w, y0, y1), pole_at(w * 0.51, y1 - hh, y1 + up), pole_at(w * 0.51, y0 - up, y0 + hh))
    # sterling
    x = f * 0.20
    r = (f * 0.97 - x) / 2
    v = min(V, r * 0.76)                                           # its two uprights leave a quarter of its width white between them: a narrow Black's met (31 Dec 2026)
    put("sterling", "xx", 0, f, P.tube([(f * 0.97 - v / 2, C * 0.6), (f * 0.97 - v / 2, Ct), (x + v / 2, Ct), (x + v / 2, hh)], [v, H, v], (r, P.ry(C) * 0.62), start=(top - P.reach(C, 0.32, 0.25), m.cut)),
        rect(0, 0, f, H), rect(0, C * 0.44 - t / 2, f * 0.80, C * 0.44 + t / 2))
    # yen
    w, ya, v = f * 1.12, C * 0.43, V * 0.96
    b = D * 0.97 * (1 + ((w / 2 - v / 2) / (C - ya)) ** 2) ** 0.5
    arm = poly((0, C), (w / 2 - v / 2, ya), (w / 2 + v * 0.4, ya), (b, C))
    bars = [rect(w * 0.12, C * y - t * 0.46, w * 0.88, C * y + t * 0.46) for y in (0.355, 0.165)]
    put("yen", "dd", 0, w, arm, mirror([arm], w), rect(w / 2 - v / 2, 0, w / 2 + v / 2, ya + 20), bars)
    # euro
    w, x = f * 1.12, f * 0.12
    s = C * 0.095 + t * 0.10
    c = P.cee(w - x, -ov, top)
    far = min(x + (w - x) * 0.72, w - P.RV - max(24, w * 0.045))     # its bars stop short of the two ends: a wide Black's ran into them (31 Dec 2026)
    put("Euro", "xx", 0, w, shift(c, x), *[rect(0, C / 2 + d * s - t * 0.45, far, C / 2 + d * s + t * 0.45) for d in (-1, 1)])
    # the general currency sign
    w, t2 = f * 0.98, thin(H, 0.84)
    r, c, e = w * 0.36, w / 2, w * 0.5
    y = C * 0.5
    i = r * 0.70
    legs = [slab((c + a * i, y + b * i), (c + a * (e - t2 * 0.35), y + b * (e - t2 * 0.35)), t2) for a in (-1, 1) for b in (-1, 1)]
    put("currency", "xx", 0, w, Pen(m, t2 * 1.05, t2, t2).ring(c - r, y - r, c + r, y + r), legs)
    # florin: an f that leans and hooks at both ends
    w, x, y0, b = f * 1.0, f * (0.40 - 0.03 * m.heavy), T * 0.72, 0.09 * m.heavy      # b: the Black's hooks and bar reach out past its thicker stem
    a = math.tan(math.radians(9))
    e0, e1 = w * (0.12 - b), w * (0.86 + b)
    r = [((e1 - x) * 0.98, C * 0.24), ((x + V - e0) * 0.92, C * 0.24)]
    cons = P.tube([(e1, Ct), (x + hv, Ct), (x + hv, y0 + hh), (e0, y0 + hh)], [H, V, H], r) + [rect(f * (0.17 - b), C * 0.55 - t / 2, w * (0.80 + b), C * 0.55 + t / 2)]
    put("florin", "xx", e0 - C * 0.05, e1 + a * C * 0.66, [slanted(c, 9, C * 0.35) for c in cons])
    # rupee
    w, th = f * 0.98, thin(H, 0.76) * slim
    y1, y2, yl = C - th / 2, C * 0.70, C * 0.415
    Q = Pen(m, V * 0.96, th, P.J)
    x = w * 0.86
    put("uni20B9", "xx", 0, w, Q.tube([(w * 0.06, y1), (x - Q.hv, y1), (x - Q.hv, yl), (0, yl)], [th, Q.V, th], (w * 0.42, Q.ry(y1 - yl + th))), rect(0, C - th, w, C),
        rect(0, y2 - th * 0.48, w, y2 + th * 0.48), diag(w * 0.98 - D * 0.62, 0, w * 0.03 + D * 0.62, yl, D * 0.96))
    # lira: a stem that turns up on the right, two bars climbing across it
    lv = V * (1 - 0.30 * m.heavy)                                  # the Black's is thinner: there is white to keep between its stem and its hook
    w = max(f * (1 + 0.05 * m.heavy), (2 * lv + 80) / 0.76 if m.slender else 0)      # its two uprights and a white between them, in a condensed face too
    x, th = w * (0.24 - 0.02 * m.heavy), thin(H, 0.76) * slim
    y1, rise = C * 0.40, 0.42
    put("uni20BA", "xx", 0, w, P.tube([(x + lv / 2, C), (x + lv / 2, hh), (w - lv / 2, hh), (w - lv / 2, y1)], [lv, H, lv], [(lv * 0.5 + (w - x) * 0.16, H * 0.5 + C * 0.07), ((w - x) * 0.80, min(P.ry(C * 0.86), y1 * 0.98))]),
        *[slab((0, C * y), (w * 0.82, C * y + w * 0.82 * rise), th * 0.96, (0, 1), (0, 1)) for y in (0.325 - 0.02, 0.515 - 0.02)])
    # dong: a small d with a bar through its stem, over a line
    lt = thin(H, 0.70)
    dy = lt + C * 0.065                                            # the d stands over the line
    d = letters.glyphs(small(m, (C - dy) / m.A, 1.0))["d"]
    k = (C - dy) / m.A
    room = (m.A - m.X) * k                                         # over the bowl, where the bar crosses
    b, y, bt = d.x1, C - room * 0.47, min(lt, room * 0.42)
    put("dong", "xx", 0, b * 1.13, shift(d.cons, 0, dy + m.ov * k), rect(b * 0.44, y - bt / 2, b * 1.13, y + bt / 2), rect(b * 0.03, 0, b, lt))
    # ruble
    w, x, yl = f * 1.06, f * 0.16, C * 0.40
    lobe = lambda x0, w, y0, y1, Q, r: Q.tube([(x0, y1), (w - Q.hv, y1), (w - Q.hv, y0), (x0, y0)], [Q.H, Q.V, Q.H], (min((w - x) * r, (y1 - y0 + Q.H) * 0.75), Q.ry(y1 - y0 + Q.H)))
    put("uni20BD", "xo", 0, w, rect(x, 0, x + V, C), lobe(x + hv, w, yl, C - hh, P, 0.5), rect(0, yl - hh, x + V, yl + hh), rect(0, C * 0.19 - t / 2, w * 0.66, C * 0.19 + t / 2))
    # bitcoin
    w, x = f * 1.04, f * 0.07
    Q = Pen(m, V * 0.98, thin(H, 0.94), P.J)
    ym, q = C * 0.525, thin(V, 0.66)
    p1 = x + (w - x) * 0.36 - q * 0.1
    p2 = p1 + q + max((f - 2 * V) * 0.16, 30)
    put("uni20BF", "xo", 0, w, rect(x, 0, x + V, C), lobe(x + hv, w * 0.95, ym, C - Q.hh, Q, 0.46), lobe(x + hv, w, Q.hh, ym, Q, 0.48), rect(0, 0, x + V * 0.8, Q.H), rect(0, C - Q.H, x + V * 0.8, C),
        *[pole_at(p, y, z, q) for p in (p1, p2) for y, z in ((C - Q.hh, C + up), (-up, Q.hh))])
    return out


def wave(w, y, t, r):
    """A tilde w wide about the level y, cut upright; its ends stand r from the level, thicker upright as they rise."""
    a, b = t * 0.67, t * 0.56
    side = lambda e, c: ((0, y - r + e), (w * 0.35, y + 3.2 * r + c), (w * 0.65, y - 3.2 * r + c), (w, y + r + e))
    up, low = side(a, b), side(-a, -b)
    return [wind([("M", up[0]), ("C", *up[1:]), ("L", low[3]), ("C", low[2], low[1], low[0])])]


def maths(m, G, P, f, put, same):
    X, C, T, ov, D = m.X, m.C, m.T, m.ov, m.D
    V, H, hv, hh = P.V, P.H, P.hv, P.hh
    y, w = C * 0.485, f * 0.99                                     # their middle and width
    t = (H * 0.72 + V * 0.28) * 0.95                               # one thickness for level strokes and slanted
    r = w / 2
    level = lambda y, x0=0, x1=w, t=t * 0.98: rect(x0, y - t / 2, x1, y + t / 2)
    post = lambda y0, y1, t=t * 1.02: rect(r - t / 2, y0, r + t / 2, y1)
    put("plus", "xx", 0, w, level(y), post(y - r, y + r))
    put("minus", "xx", 0, w, level(y))
    d = r * 0.80
    put("multiply", "xx", r - d - t * 0.3, r + d + t * 0.3, slab((r - d, y - d), (r + d, y + d), t), slab((r - d, y + d), (r + d, y - d), t))
    b = t * 0.64
    e = t / 2 + b + C * 0.075
    s = C * 0.065 + t * 0.52                                       # the equals bars, from the middle
    dot = oval if m.form["dot"] == "round" else lambda x0, y0, x1, y1: rect(x0, y0, x1, y1)
    put("divide", "xx", 0, w, level(y), dot(r - b, y + e - b, r + b, y + e + b), dot(r - b, y - e - b, r + b, y - e + b))
    put("equal", "xx", 0, w, level(y - s), level(y + s))
    tn = thin(t, 0.85)
    put("notequal", "xx", 0, w, level(y - s), level(y + s), diag(r - w * 0.21, y - r * 0.98, r + w * 0.21, y + r * 0.98, tn))

    def less(y, h, w=w, t=t):
        """A less-than sign h from its middle to its ends, cut upright."""
        v = t * math.hypot(w, h - t / 2) / w
        g = (h - v / 2) / w
        return poly((0, y + v / 2), (w, y + h), (w, y + h - v), (w - (h - v) / g, y), (w, y - h + v), (w, y - h), (0, y - v / 2))
    h = C * 0.30 + t * 0.35
    put("less", "xx", 0, w, less(y, h))
    put("greater", "xx", 0, w, mirror([less(y, h)], w))
    base = C * 0.10                                                # their bar; the sign above stands about 0.1 of the capitals clear of it
    lift, h2, t2 = C * 0.085 + t * 0.40, C * 0.25 + t * 0.32, thin(t, 0.88)
    under = level(base + t2 / 2, t=t2)
    put("lessequal", "xx", 0, w, less(y + lift, h2, t=t2), under)
    put("greaterequal", "xx", 0, w, mirror([less(y + lift, h2, t=t2)], w), under)
    a = C * 0.29
    yp = base + t2 + C * 0.075 + a
    put("plusminus", "xx", 0, w, level(yp, t=t2), post(yp - a, yp + a, t2), under)
    rise = C * 0.062 + t * 0.10
    put("asciitilde", "xx", 0, w, wave(w, y, t, rise))
    s2 = C * 0.085 + t2 * 0.60
    put("approxequal", "xx", 0, w, wave(w, y + s2, t2, rise * 0.80), wave(w, y - s2, t2, rise * 0.80))
    cw, ch = f * 0.90, C * 0.42
    g = across(t, cw / 2, ch)
    put("asciicircum", "xx", 0, cw, poly((0, C - ch), (cw / 2 - g * 0.5, C), (cw / 2 + g * 0.5, C), (cw, C - ch), (cw - g, C - ch), (cw / 2, C - ch * g * 0.5 / (cw / 2 - g * 0.5)), (g, C - ch)))
    put("logicalnot", "xx", 0, w, level(y + s), rect(w - t * 1.02, y + s - C * 0.24 - t * 0.2, w, y + s))
    # infinity: two loops whose strokes cross in the middle
    iw, ih = f * 1.42, C * 0.215 + t * 0.42
    cx, q = iw / 2, iw * 0.245
    s = math.degrees(math.atan2(ih - t / 2, q)) + 6
    dx, dy = math.cos(math.radians(s)) * t * 0.4, math.sin(math.radians(s)) * t * 0.4
    loop = stroke([N(cx + dx, y - dy, 180 - s, t), N(cx - dx, y + dy, 180 - s, t, True), N(q, y + ih - t / 2, 180, t), N(t / 2, y, 270, t * 1.05), N(q, y - ih + t / 2, 0, t),
                   N(cx - dx, y - dy, s, t), N(cx + dx, y + dy, s, t, True)], 0.56)
    put("infinity", "oo", 0, iw, loop, mirror(loop, iw))
    g = G["u"]
    put("mu", "ss", 0, g.x1, g.cons, rect(0, T, m.V, X * 0.6))
    same("uni03BC", "mu")

    # the larger signs
    w, yb = f * 1.02, X * 0.90
    put("partialdiff", "oo", 0, w, P.ring(0, -ov, w, yb), P.tube([(w * 0.10 + hv, C * 0.6), (w * 0.10 + hv, C + ov - hh), (w - hv, C + ov - hh), (w - hv, yb * 0.48)], [V, H, V],
                                                                [(w * 0.45, P.ry(C) * 0.72), (w * 0.45, P.ry(C) * 0.85)], start=(C + ov - max(C * 0.21, P.least() * 1.1), m.cut)))
    y0, y1 = T * 0.45, C
    w, mid = f * 1.12, (y0 + y1) / 2
    a = across(D * 0.95, w * 0.5, mid - y0)
    tip = w * 0.55
    put("summation", "xx", 0, w, rect(0, y1 - H, w * 0.97, y1), rect(0, y0, w, y0 + H),
        poly((0, y1), (tip - a, mid), (0, y0), (a, y0), (tip, mid), (a, y1)))
    w = f * 1.28
    put("product", "ss", 0, w, rect(w * 0.07, y0, w * 0.07 + V, y1), rect(w * 0.93 - V, y0, w * 0.93, y1), rect(0, y1 - H, w, y1))
    # radical
    w, th, yt, ym = f * 1.34, thin(H, 0.86), C * 1.05, C * 0.52
    dd, x, vx, e = thin(D, 0.86), w * 0.10, w * 0.37, w * 0.64     # the tick's left, the foot, the rise's top right
    a, b = across(dd, e - vx, yt), across(dd, vx - x, ym)
    put("radical", "xx", 0, w, poly((vx - a * 0.5, 0), (e - a, yt), (e, yt), (vx + a * 0.5, 0)), rect(e - a * 0.5, yt - th, w, yt),
        poly((vx - a * 0.5, 0), (x, ym), (x + b, ym), (vx + a * 0.5, 0)), rect(0, ym - th * 0.9, x + b * 0.5, ym))
    w, y0, y1 = f * 0.92, T * 0.75, C * 1.07
    x = w / 2
    R = (w * 0.43 + hv * 0.86, C * 0.20)
    put("integral", "xx", 0, w, P.tube([(w, y1 - hh), (x, y1 - hh), (x, y0 + hh), (0, y0 + hh)], [H, V, H], R))
    # Omega
    w = m.O * 1.02
    V2, H2 = m.CV * 0.98, m.CH
    x, fw = w * 0.375, w * 0.42
    yc = C * 0.56
    fl = C * 0.5 * m.flat * 0.6
    put("Omega", "xx", 0, w, stroke(
        [N(x - V2 * 0.40, 0, 90, V2 * 0.90), N(x - V2 * 0.40, H2 * 0.9, 90, V2 * 0.90, True), N(V2 / 2 + w * 0.01, yc - fl, 90, V2), N(V2 / 2 + w * 0.01, yc + fl, 90, V2, True), N(w / 2, C + ov - H2 / 2, 0, H2),
         N(w * 0.99 - V2 / 2, yc + fl, 270, V2), N(w * 0.99 - V2 / 2, yc - fl, 270, V2, True), N(w - x + V2 * 0.40, H2 * 0.9, 270, V2 * 0.90), N(w - x + V2 * 0.40, 0, 270, V2 * 0.90, True)], m.k, m.ki),
        rect(0, 0, x, H2), rect(w - x, 0, w, H2))
    w = m.O * 0.98
    g = across(m.D * 1.02, w / 2, C)
    q = g * 0.52
    put("Delta", "dd", 0, w, diag(g / 2, 0, w / 2 - q * 0.3, C, m.D * 1.02), diag(w - g / 2, 0, w / 2 + q * 0.3, C, m.D * 1.02), rect(g * 0.4, 0, w - g * 0.4, H2))
    same("uni03A9", "Omega")                                       # the Greek letters; the two above are the ohm and the increment
    same("uni0394", "Delta")
    V2 = m.V * 0.98
    w = max(m.n * 1.16, (2 * V2 + 60 + 2 * m.flare) / 0.68) if m.slender or m.flare else m.n * 1.16      # and here, where feet may widen too
    put("pi", "xx", 0, w, rect(0, X - m.H, w, X), rect(w * 0.16, 0, w * 0.16 + V2, X), rect(w * 0.84 - V2, 0, w * 0.84, X))
    a, b = f * 0.50, C * 0.53
    y, h = C * 0.48, math.hypot(a, b)
    ring = lambda a, b: poly((a0 + a, y), (a0, y + b), (a0 - a, y), (a0, y - b))
    a0 = a
    put("lozenge", "dd", 0, 2 * a, ring(a, b), flip(ring(a - t * h / b, b - t * h / a)))


def arrows(m, P, put):
    C, t = m.C, (P.H * 0.72 + P.V * 0.28) * 0.95
    y, w = C * 0.485, C * 0.98 + P.V * 0.3
    h = C * 0.27 + t * 0.35                                        # half the head's spread
    a = t * 2 ** 0.5
    head = poly((w, y), (w - h, y + h), (w - h - a, y + h), (w - a, y), (w - h - a, y - h), (w - h, y - h))
    right = [head, rect(0, y - t / 2, w - a * 0.7, y + t / 2)]
    left = mirror(right, w)
    turn = lambda cons: [wind([(o[0],) + tuple((y0 + h, x) for x, y0 in o[1:]) for o in moved_down(c, y)]) for c in cons]
    d = y - w / 2
    put("arrowright", "xx", 0, w, right)
    put("arrowleft", "xx", 0, w, left)
    put("arrowup", "xx", 0, 2 * h, shift(turn(right), 0, d))
    put("arrowdown", "xx", 0, 2 * h, shift(turn(left), 0, d))
    e = C * 0.26 + t * 0.6
    both = shift([head], e) + [mirror([head], w)[0], rect(a * 0.7, y - t / 2, w + e - a * 0.7, y + t / 2)]
    put("arrowboth", "xx", 0, w + e, both)
    put("arrowupdn", "xx", 0, 2 * h, shift(turn(both), 0, d - e / 2))
    s = C * 0.72 + t * 0.2                                         # the slanted ones' box
    y0, y1, b = y - s / 2, y + s / 2, s * 0.68
    ne = [rect(s - b, y1 - t, s, y1), rect(s - t, y1 - b, s, y1), poly((0, y0 + a / 2), (0, y0), (a / 2, y0), (s, y1 - a / 2), (s, y1), (s - a / 2, y1))]
    down = lambda cons: [moved(c, 0, 2 * y, 1, -1) for c in cons]
    put("uni2197", "xx", 0, s, ne)
    put("uni2196", "xx", 0, s, mirror(ne, s))
    put("uni2198", "xx", 0, s, down(ne))
    put("uni2199", "xx", 0, s, down(mirror(ne, s)))


def moved_down(con, y):
    return moved(con, 0, -y)
