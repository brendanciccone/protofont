"""Accents and the special letters of Latin-1 and Latin Extended-A, built on the letters of one master.

accented(m, G) adds them to G; anchors(m, G) gives the points a mark feature joins. A mark is drawn round x = 0 with
y = 0 at the top of its letter (a mark above) or on the baseline (a mark below), then moved onto the letter.
"""
import copy
import math
import unicodedata

import numpy as np
from fontTools.agl import UV2AGL

from forge.core import N, _at, across, meet, moved, oval, poly, rect, slab, stroke, turned, unit
from forge.forms import _segs
from forge.letters import Glyph, Pen, flat, glyphs, lighter

# combining code point: (mark, spacing glyph's name, side of the letter)
MARKS = {
    0x300: ("grave", "grave", "top"), 0x301: ("acute", "acute", "top"), 0x302: ("circumflex", "circumflex", "top"),
    0x303: ("tilde", "tilde", "top"), 0x304: ("macron", "macron", "top"), 0x306: ("breve", "breve", "top"),
    0x307: ("dotaccent", "dotaccent", "top"), 0x308: ("dieresis", "dieresis", "top"), 0x309: ("hookabove", None, "top"), 0x30A: ("ring", "ring", "top"),
    0x30B: ("hungarumlaut", "hungarumlaut", "top"), 0x30C: ("caron", "caron", "top"), 0x312: ("commaabove", None, "top"),
    0x31B: ("horn", None, "horn"),
    0x323: ("dotbelow", None, "bottom"), 0x326: ("commaaccent", None, "bottom"), 0x327: ("cedilla", "cedilla", "bottom"),
    0x328: ("ogonek", "ogonek", "ogonek"),
}
# mark: the letters that take it (Latin-1, Latin Extended-A, and Welsh)
TAKES = {
    "grave": "A E I N O U W Y a e i n o u w y", "acute": "A C E I L M N O R S U W Y Z a c e i l m n o r s u w y z",
    "circumflex": "A C E G H I J O S U W Y a c e g h i j o s u w y", "tilde": "A E I N O U Y a e i n o u y",
    "dieresis": "A E I O U W Y a e i o u w y", "macron": "A E I O U a e i o u", "breve": "A E G I O U a e g i o u",
    "dotaccent": "C E G I Z c e g z", "ring": "A U a u", "hungarumlaut": "O U o u",
    "caron": "A C D E I N O R S T U Z a c e i n o r s u z", "ogonek": "A E I U a e i u", "cedilla": "C S T c s t",
    "hookabove": "A E I O U Y a e i o u y", "dotbelow": "A E I O U Y a e i o u y",
    "commaaccent": "G K L N R k l n r uni0218 uni0219 uni021A uni021B",
}
# Letters with a horn or with two marks: all of Vietnamese, and pinyin's u with a dieresis and a tone.
DOUBLE = [*range(0x1EA0, 0x1EFA), *range(0x1D5, 0x1DD)]
BESIDE = {"acute": 1, "grave": -1, "hookabove": 1}                 # a tone stands beside the circumflex's peak, on this side
ROMANIAN = {"uni0218": "S", "uni0219": "s", "uni021A": "T", "uni021B": "t"}
TOP = 950                                                          # accents stay under this; the font's ascent is 960
TALL = "bdfhkl"


def name_of(ch):
    """A character's AGL name, or uniXXXX. Unicode's cedillas under G K L N R T go by their comma names."""
    n = UV2AGL.get(ch)
    if not n and unicodedata.decomposition(chr(ch)).endswith("0327"):
        n = unicodedata.normalize("NFD", chr(ch))[0] + "commaaccent"
    return n or f"uni{ch:04X}"


class Marks:
    """The accents of one master. cap: the height of the capitals or ascenders a flatter, tighter set stands on."""

    def __init__(s, m, cap=0, narrow=1.0, tiers=None):
        """tiers: two marks share the room, one "beside" the other's top or "over" it."""
        a = (m.V + m.H) / 2
        s.m, s.cap, s.narrow = m, cap, narrow
        s.w = 12 + 0.66 * a                                        # an acute's thickness
        s.t = s.w * 0.86                                           # the others'
        h = (0.10 * m.X + 0.33 * (m.A - m.X) + 0.22 * m.V) * (1 + 0.004 * m.cut)     # an end cut square looks shorter
        s.gap = 28 + 0.5 * (m.dot_y + 0.1 * h - h / 2 - m.X)       # half way to standing level with the i's dot
        s.h = h
        if cap:                                                    # room is short: nothing may pass the font's ascent
            s.gap *= 0.85
            s.h = min(h * 0.80, TOP - cap - s.gap)
        if tiers:
            top = cap or m.X
            s.gap *= 0.86
            s.air = 14 + 0.10 * a                                  # the white between the two
            room = max(TOP - top, 190) - s.gap
            s.h = min(h * (0.84 if cap else 0.90), room / 1.52 if tiers == "beside" else (room - s.air) / 1.58)
            s.w *= 0.90
            s.t *= 0.90
        s.w, s.t = min(s.w, s.h * 0.85), min(s.t, s.h * (0.50 if tiers else 0.62))
        s.deep = min(max(-m.T, 188), 248)                          # how far a mark hangs below the line
        s.span = (0.42 * m.o + 0.35 * m.V) * narrow
        s.p = Pen(m, s.t, s.t * 0.94, s.t)

    def leaning(s, x, y0, h, run, w):
        """An acute's stroke, its foot's middle at x: cut like the letters' ends, a little thinner at the foot."""
        top, cut = (x + run, y0 + h), unit(-s.m.cut)
        d = (run, h)
        n = (d[0] ** 2 + d[1] ** 2) ** 0.5
        r = (d[1] / n, -d[0] / n)
        f = 1 - 0.006 * s.m.cut
        at = lambda p, o: (p[0] + r[0] * o, p[1] + r[1] * o)
        out = []
        for o in (1, -1):                                          # the right side, then the left
            a, b = at((x, y0), o * w * f / 2), at(top, o * w / 2)
            e = (b[0] - a[0], b[1] - a[1])
            out += [meet(a, e, (x, y0), cut), meet(a, e, top, cut)][::o]
        c = poly(*out)
        low, high = min(o[1][1] for o in c), max(o[1][1] for o in c)      # a slanted cut must not change the height
        k = h / (high - low)
        return moved(c, 0, y0 - low * k, 1, k)

    def acute(s):
        run = s.h * 0.60
        return [s.leaning(-run * 0.30, s.gap, s.h, run, s.w)]

    def grave(s):
        return [moved(c, sx=-1) for c in s.acute()]

    def hungarumlaut(s):
        run, w = s.h * 0.42, s.w * 0.88
        d = w * 1.06 + 0.075 * s.m.o
        return [s.leaning(x - run * 0.36, s.gap, s.h, run, w) for x in (-d / 2, d / 2)]

    def roof(s):
        """The circumflex over y = 0, its peak cut level."""
        h, w, t, top = s.h * 0.86, s.span / 2, s.t, s.t * 0.46
        cut = unit(-s.m.cut * 0.8)
        d = (w - top, h)
        n = (d[0] ** 2 + d[1] ** 2) ** 0.5
        i = (d[1] / n * t, -d[0] / n * t)
        a, b = (-w, 0), (-top, h)
        end = meet((a[0] + i[0], a[1] + i[1]), d, a, cut)
        peak = meet((a[0] + i[0], a[1] + i[1]), d, (0, 0), (0, 1))
        c = poly(b, a, end, peak, (-end[0], end[1]), (w, 0), (top, h))
        low = min(o[1][1] for o in c)
        return moved(c, 0, -low * h / (h - low), 1, h / (h - low)), h

    def circumflex(s):
        c, h = s.roof()
        return [moved(c, 0, s.gap)]

    def caron(s):
        c, h = s.roof()
        return [moved(c, 0, s.gap + h, 1, -1)]

    def tilde(s):
        h, w = s.h * 0.42 + s.t * 0.52, s.span * 1.16
        t, low = s.t * 0.96, h
        if s.m.slender:                                            # thinner and lower over the narrow letters of a condensed face
            t = min(t, w * 0.285)
            low = min(h, t + w * 0.19)
        y, h, r = s.gap + s.h * 0.08 + (h - low) / 2, low, 50      # r: how steeply its ends rise
        x, q = w / 2 - t * 0.42, t * 0.42
        return stroke([N(-x, y + q * 0.9, r, t * 0.94), N(-w * 0.235, y + h - t / 2, 0, t), N(w * 0.235, y + t / 2, 0, t), N(x, y + h - q * 0.9, r, t * 0.94)], 0.60)

    def macron(s):
        w, t, y = s.span * 0.94, s.t * 0.98, s.gap + s.h * 0.16
        return [rect(-w / 2, y, w / 2, y + t)]

    def breve(s):
        """A shallow bowl, heaviest at its foot, its plain ends thinner."""
        w, h, t = s.span * 1.16, s.h * (0.80 if s.cap else 0.76), s.t
        e, r, y = t * 0.74, 14, s.gap + s.h * 0.02
        x = w / 2 - e / 2
        up = 14                                                    # the ends run past their level cut
        return stroke([N(-x - up * 0.25, y + h + up, 270 + r, e), N(0, y + t * 0.52, 0, t * 1.04), N(x + up * 0.25, y + h + up, 90 - r, e)], max(s.m.k * 0.98, 0.58),
                      start=((-x, y + h), 0), end=((x, y + h), 0))

    def hookabove(s):
        """A small question mark without its dot."""
        h, t = s.h * 1.04, min(s.t * 0.82, s.h * 0.40)
        w, y = h * 0.60 + t * 0.62, s.gap
        l, r = -w * 0.48, w * 0.52
        return stroke([N(l + t * 0.42, y + h * 0.68, 78, t * 0.88), N(l + w * 0.48, y + h - t / 2, 0, t * 0.92), N(r - t / 2, y + h * 0.655, 270, t),
                       N(0, y + h * 0.20, 232, t * 0.92), N(-h * 0.40, y + h * 0.20 - h * 0.40 * 1.28, 232, t * 0.92, True)], 0.58, end=((-h * 0.156, y), 0))

    def horn(s, back):
        """Grows from the right of a letter whose edge is x = 0 there, its foot's middle on y = 0, starting back inside it."""
        t = min(s.t * 0.96, s.m.V * 0.86)
        w, h = 0.105 * s.m.o + t * 0.62, 0.30 * (s.m.A - s.m.X) + 0.085 * s.m.X + t * 0.30
        return stroke([N(-back, 0, 0, t * 0.86), N(0, 0, 0, t * 0.86, True), N(w - t / 2, h, 86, t), N(w - t / 2 + 1, h + 16, 86, t, True)], 0.62,
                      end=((w - t / 2, h), min(s.m.cut, 24)))

    def ring(s):
        """It stands clear, with a counter to be seen at 16 px: small, heavy and let down
        into the A, it was a lump on it (two of three reviewers, twice, 22 Dec 2026)."""
        y = s.gap * 0.62
        d = 0.22 * s.m.o + 0.62 * s.m.V + 52
        d = min(d, TOP - s.m.C - y) if s.cap else d
        t = min(s.t * 0.80, d * 0.27)
        return Pen(s.m, t, t * 0.96, t).ring(-d / 2, y, d / 2, y + d * 0.98)

    def dot(s, x, y0, f=1.0):
        """The i's dot, f times the size, standing on y0."""
        c = s.m.dots(0)
        low = -min(o[-1][1] for o in c) + s.m.dot_y
        return moved(c, x, y0 + low * f - s.m.dot_y * f, f, f)

    def above(s, f):
        """The foot of a dot above: lowercase dots stand level with the i's."""
        low = s.m.dot_y - min(o[-1][1] for o in s.m.dots(0))
        return s.gap if s.cap else s.m.dot_y - low * f - s.m.X

    def fits(s, f, room):
        """A dot's size f, or what fills the room."""
        ys = [o[-1][1] for o in s.m.dots(0)]
        return min(f, room / (max(ys) - min(ys)))

    def dotaccent(s):
        f = s.fits(0.94, TOP - s.cap - s.gap) if s.cap else 1.0
        return [s.dot(0, s.above(f), f)]

    def dieresis(s):
        f = 0.90 if s.narrow == 1 else 0.80                        # over an i they must not reach the next letter
        f = s.fits(f, TOP - s.cap - s.gap) if s.cap else f
        d = s.m.dot_w * f * 0.5 + (0.075 * s.m.o + 4) * (1 if s.narrow == 1 else 0.62)
        return [s.dot(x, s.above(f), f) for x in (-d, d)]

    # ---------------------------------------- below the line, and commas
    def comma(s, f=1.0):
        """A comma, its top on y = 0: the font's own dot with a tail."""
        m = s.m
        w = m.dot_w * 0.92 * f
        h = w * 0.75 + 78 * f
        if m.form["dot"] == "round":
            w *= 0.86
            h = w * 1.10 + 64 * f
            r, k = w * 0.55, w * 0.55 * 0.5523
            return [("M", (0, 0)), ("C", (-k, 0), (-r, -r + k), (-r, -r)), ("C", (-r, -r - k), (-k * 1.1, -2 * r), (-r * 0.02, -2 * r)),
                    ("C", (-r * 0.05, -2.3 * r), (-r * 0.35, -h * 0.90), (-r * 0.80, -h * 0.97)), ("L", (-r * 0.42, -h * 1.12)),
                    ("C", (r * 0.55, -h * 0.98), (r, -2.05 * r), (r, -r)), ("C", (r, -r + k), (k, 0), (0, 0))]
        c = 0.25 * w * min(m.cut / 38, 1)                          # a pen's slant on its top and foot
        return poly((-w * 0.30, -c), (w * 0.56, 0), (w * 0.56, -w * 0.30), (w * 0.02, -h), (-w * 0.56, -h - c * 0.4))

    def commaaccent(s):
        c = s.comma(0.86)
        f = min(1, 202 / -min(p[1] for o in c for p in o[1:]))     # it stays over the font's descent
        return [moved(c, 0, -46, f, f)]

    def commaabove(s):
        c = turned([s.comma(0.86)], 0, 0)[0]
        return [moved(c, 0, s.gap * 0.9 - min(p[1] for o in c for p in o[1:]))]

    def dotbelow(s):
        c = s.dot(0, 0, s.fits(0.92, 200))
        return [moved(c, 0, -50 - max(p[1] for o in c for p in o[1:]))]

    def cedilla(s):
        """One stroke: a short neck out of the letter's foot, round a bowl that is heaviest on its right."""
        m = s.m
        t = 22 + 0.36 * m.H
        v, d = t * 1.16, s.deep * 0.98
        w = max(0.21 * m.o + 0.34 * m.V, (v + 11) / 0.54 if m.slender else 0)      # the bowl's reach either side, with room inside it in a condensed face
        r = w * 0.54
        end = (-w * 0.46, -d + t / 2)
        return stroke([N(-w * 0.27, m.H * 0.42, 314, v * 0.86), N(r - v / 2, -d * 0.56, 270, v), N(-w * 0.02, -d + t / 2, 180, t),
                       N(end[0] - 20, -d + t / 2 + 3, 176, t * 0.94)], max(m.k, 0.60), end=(end, 90 - m.cut * 0.7))

    def ogonek(s):
        """x = 0 is the right edge of the foot it grows from."""
        m = s.m
        t, d = s.t, s.deep * 0.96
        w = 0.20 * m.o + 0.38 * m.V
        f = max(0, min(1, (t - 62) / 38))                          # 1 in a Black: a thinner foot and a shorter reach, or the inside of its turn is a hard corner (31 Dec 2026)
        w, e = w * (1 - 0.12 * f), t * (0.86 - 0.24 * f)
        return stroke([N(-t * 0.62, m.H * 0.42, 236, t * (0.92 - 0.06 * f)), N(-w + t / 2, -d * 0.54, 270, t * (1 - 0.06 * f)), N(t * 0.85, -d + e / 2, 0, e)],
                      m.k, m.ki, end=((t * 0.14, -d + e / 2), 90 - m.cut * 0.5))

    def wedge(s):
        """The caron beside a tall letter: like an apostrophe, its left edge on x = 0 and its top on y = 0."""
        m = s.m
        w, h = s.w * 1.20, s.h * 1.36
        c = 0.18 * w * min(m.cut / 38, 1)
        return poly((w * 0.16, -c), (w, 0), (w * 0.60, -h), (0, -h))


def dots(cons):
    """Points all along the outlines, close enough to measure between."""
    out = []
    for c in cons:
        a = c[-1][-1]
        for o in c:
            n = 8 if o[0] == "C" else max(1, int(math.dist(a, o[-1]) // 8))
            out += [_at((a, *o[1:]), i / n) for i in range(1, n + 1)]
            a = o[-1]
    return out


def clear(A, B, air, up=False):
    """How far B must move right (up: upwards) to stand clear of A by air."""
    i, j = (1, 0) if up else (0, 1)
    a, b = (np.array(dots(x)) for x in (A, B))
    off = np.abs(a[:, None, j] - b[:, j])
    return float(np.where(off < air, a[:, None, i] - b[:, i] + np.sqrt(np.maximum(air ** 2 - off ** 2, 0)), -np.inf).max()) if (off < air).any() else 0


def pair(k, one, two):
    """Two marks on one letter: the tone beside the circumflex's peak or over the lower mark. k: a pen with tiers."""
    a, b = getattr(k, one)(), getattr(k, two)()
    lift = lambda f: [moved(c, 0, k.h * f) for c in b]
    if one == "circumflex" and two in BESIDE:
        b, way = lift(0.38), BESIDE[two]
        turn = lambda q: [moved(c, sx=way) for c in q]
        d = way * clear(turn(a), turn(b), k.air)
        return [moved(c, -way * k.h * 0.06) for c in a] + [moved(c, d - way * k.h * 0.06) for c in b]
    up = max(clear(a, b, k.air, True), k.h * 0.52)                 # an acute may sink a little into a breve
    cons = a + [moved(c, 0, up) for c in b]
    if k.cap:                                                      # what still passes the font's ascent is made smaller as one
        high = max(p[1] for p in dots(cons)) - k.gap
        f = min(1, max(TOP - k.cap - k.gap, 150) / high)
        cons = [moved(c, 0, k.gap * (1 - f), f, f) for c in cons]
    return cons


def tops(m, G):
    """Where accents centre on each bare letter: {letter: (x above, x below, ogonek's right edge, top)}."""
    V, CV, D = m.V, m.CV, m.D
    out = {}
    for g in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz":
        x = G[g]
        c = (x.x0 + x.x1) / 2
        out[g] = [c, c, x.x1, m.C if g.isupper() else m.A if g in TALL else m.X]
    for g, x in {"i": V / 2, "j": V / 2, "l": V / 2, "h": V / 2 + m.n * 0.07, "t": V / 2, "L": CV / 2 + m.o * 0.09, "J": G["J"].x1 - CV / 2,
                 "a": out["a"][0] + (V * -0.08 if m.form["a"] == "single" else V * 0.06 - (m.n * 0.06 if m.form["a"] == "tailed" else 0)), "g": out["g"][0] - V * (0.10 if m.form["g"] == "single" else 0.35),
                 "r": G["r"].x1 * 0.54, "E": G["E"].x1 * 0.52, "F": G["F"].x1 * 0.52, "R": G["R"].x1 * (0.43 if m.form["R"] == "curved" else 0.48), "D": G["D"].x1 * 0.47,
                 "c": G["c"].x1 * 0.52, "C": G["C"].x1 * 0.52, "G": G["G"].x1 * 0.52, "e": G["e"].x1 * 0.505, "d": G["d"].x1 - V / 2, "b": V / 2, "k": V / 2,
                 "f": V * 0.9}.items():
        out[g][0] = x
    for g, x in {"i": V / 2, "l": V / 2, "r": V / 2, "f": V / 2, "t": V / 2 if m.form["t"] == "cross" else G["t"].x1 * 0.60, "c": G["c"].x1 * 0.53, "C": G["C"].x1 * 0.53, "p": V / 2, "P": CV / 2,
                 "F": CV / 2, "q": G["q"].x1 - V / 2, "Y": G["Y"].x1 / 2, "G": G["G"].x1 * 0.52}.items():
        out[g][1] = x
    for g, x in {"e": G["e"].x1 * 0.70, "o": G["o"].x1 * 0.66, "O": G["O"].x1 * 0.62, "U": G["U"].x1 * 0.68, "i": V, "l": V}.items():
        out[g][2] = x
    if m.flare:                                                    # a foot that widens stands clear of the ogonek's left side, not a hair beside it
        q = [_at(s, i / 16) for s in _segs(Marks(m).ogonek()[0]) for i in range(17)]
        side = min(a[0] - a[1] * (b[0] - a[0]) / (b[1] - a[1]) for a, b in zip(q, q[1:]) if a[1] * b[1] < 0)      # where it crosses the baseline
        for g, v in {"a": V, "i": V, "u": V, "I": CV}.items():
            if g != "a" or m.form["a"] != "tailed":
                out[g][2] = max(out[g][2], G[g].x1 - v + 9 - side)
    return out


def accented(m, G):
    """Adds the accents and every accented and special letter to G."""
    low, cap, slim, slimcap, tower = Marks(m), Marks(m, m.C), Marks(m, narrow=0.86), Marks(m, m.C, 0.90), Marks(m, m.A)
    at, C = tops(m, G), m.C

    def shift(cons, dx, dy=0):
        return [moved(c, dx, dy) for c in cons]

    # the marks by themselves
    for u, (mark, spacing, side) in MARKS.items():
        y = m.X if side == "top" else 0
        c = shift(low.horn(4) if mark == "horn" else getattr(low, mark)(), 0, y)
        x = [p[0] for k in c for o in k for p in o[-1:]]
        x0, x1 = min(x), max(x)
        if spacing:
            G[spacing] = Glyph("xx", x0, x1, c)
        G[f"uni{u:04X}"] = Glyph("xx", x0 - m.o / 2, x1 - m.o / 2, shift(c, -m.o / 2), fixed=0)
        if side == "top" and u != 0x312:                           # the turned comma only ever sits on a g
            G[f"uni{u:04X}.case"] = Glyph("xx", x0 - m.o / 2, x1 - m.o / 2, shift(getattr(cap, mark)(), -m.o / 2, m.C), fixed=0)

    # letters with marks
    comb = {v[0]: chr(k) for k, v in MARKS.items()}
    for mark, takers in TAKES.items():
        for g in takers.split():
            b = ROMANIAN.get(g, g)
            if g in ROMANIAN:
                name = g
            elif mark == "commaaccent":
                name = name_of(ord(unicodedata.normalize("NFC", b + "\u0327")))    # Unicode calls these cedillas
            else:
                name = name_of(ord(unicodedata.normalize("NFC", b + comb[mark])))
            top, below, og, y = at[b]
            pen = tower if b in TALL else (slimcap if b == "I" else cap) if b.isupper() else slim if b in "ij" else low
            bare = G[{"i": "dotlessi", "j": "dotlessj"}.get(b, b)] if mark not in ("ogonek", "dotbelow") else G[b]
            if mark == "ogonek":
                add = shift(low.ogonek(), og)
            elif mark in ("cedilla", "commaaccent", "dotbelow"):
                neck = 0.27 * (0.21 * m.o + 0.34 * m.V) if mark == "cedilla" and b in "Tt" else 0      # a narrow foot has its neck in the middle
                add = shift(getattr(low, mark)(), below + neck)
            else:
                add = shift(getattr(pen, mark)(), top, y)
            G[name] = Glyph(bare.sides, bare.x0, bare.x1, list(bare.cons) + add, base=b)
    G["gcommaaccent"] = Glyph(G["g"].sides, G["g"].x0, G["g"].x1, G["g"].cons + shift(low.commaabove(), at["g"][0], m.X), base="g")
    horned(m, G, low)
    # Two marks, or a mark on a horned letter
    tiers = {(up, how): Marks(m, m.C if up else 0, tiers=how) for up in (0, 1) for how in ("beside", "over")}
    two = {}
    said = {v[0]: k for k, v in MARKS.items()}
    for u in DOUBLE:
        b, *ms = unicodedata.normalize("NFD", chr(u))
        name, ms = name_of(u), [MARKS[ord(c)][0] for c in ms]
        if name in G:
            continue
        up, (top, below, og, y) = b.isupper(), at[b]
        base = b + "horn" if "horn" in ms else b
        bare, ms = G[base], [k for k in ms if k != "horn"]
        add, over = [], [k for k in ms if MARKS[said[k]][2] == "top"]
        if "dotbelow" in ms:
            add += shift(low.dotbelow(), below)
        if len(over) == 1:
            add += shift(getattr(cap if up else low, over[0])(), top, y)
        elif over:
            if (up, *over) not in two:
                two[up, *over] = pair(tiers[up, "beside" if over[0] == "circumflex" and over[1] in BESIDE else "over"], *over)
            add += shift(two[up, *over], top, y)
        G[name] = Glyph(bare.sides, bare.x0, bare.x1, list(bare.cons) + add, base=base)
    # The dot under a y stands at the right of its tail
    y = G["y"]
    dot = low.dotbelow()
    d = clear(y.cons, dot, 26 + 0.12 * m.V)
    G["uni1EF5"] = Glyph(y.sides, y.x0, max(y.x1, d + max(q[0] for q in dots(dot))), y.cons + shift(dot, d), left="y")
    # An i with a mark below loses its dot under one above: see forge.features
    for g, add in ("iogonek", shift(low.ogonek(), at["i"][2])), ("uni1ECB", shift(low.dotbelow(), at["i"][1])):
        G[g + ".dotless"] = Glyph(G["i"].sides, G["i"].x0, G["i"].x1, G["dotlessi"].cons + add, base="i")
    specials(m, G, low)


def horned(m, G, k):
    """o and u with a horn, which gives them a right side of their own."""
    for g, h in ("o", m.X), ("O", m.C), ("u", m.X), ("U", m.C):
        cons, big = G[g].cons, g.isupper()
        horn, t = k.horn(4 if g in "uU" else m.V * 0.5), min(k.t * 0.96, m.V * 0.86) * 0.86
        y = h - t / 2 if g in "uU" else h * (0.845 + 0.07 * m.flat)
        x = max(p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]) for c in cons for d in [dots([c])] for p, q in zip(d, d[1:] + d[:1]) if (p[1] > y) != (q[1] > y))
        f = 1.12 if big else 1.0
        add = [moved(c, x - (m.V * 0.1 if g in "oO" else 0), y - (t * (f - 1) / 2 if g in "uU" else 0), f, f) for c in horn]
        x1 = max(p[0] for p in dots(add))
        G[g + "horn"] = Glyph(G[g].sides[0] + "x", G[g].x0, x1, list(cons) + add, left=g)



def specials(m, G, k):
    F, X, C, A, T, ov, D = m.form, m.X, m.C, m.A, m.T, m.ov, m.D
    p = Pen(m, m.V, m.H, m.J)
    V, H, J, hv, hh = p.V, p.H, p.J, p.hv, p.hh
    yt, yb = X + ov - hh, -ov + hh

    def put(name, sides, x0, x1, *cons, **kw):
        G[name] = Glyph(sides, x0, x1, flat(cons), **kw)

    def like(name, b, *cons, x0=0, x1=0, **kw):
        """Letter b with something more; x0, x1: room beyond its own edges."""
        g = G[b]
        put(name, g.sides, g.x0 + x0, g.x1 + x1, *g.cons, *cons, **{"base": b, **kw})
    wedge = lambda x, y: moved(k.wedge(), x, y)

    # ---------------------------------------- the caron as an apostrophe
    air, ww = 0.05 * m.o + 14, k.w * 1.20
    b = G["d"].x1
    like("dcaron", "d", wedge(b + air, A), x1=air + ww * 0.75, base=None, left="d", right=None)
    G["dcaron"].sides = "ox"
    like("lcaron", "l", wedge(V + air, A), base=None, left="l", right=None)
    G["lcaron"].sides, G["lcaron"].x1 = "sx", V + air + ww * 0.75
    f = min(1, 0.80 * (A - X) / (k.h * 1.36))                      # over the t's bar, clear of it
    like("tcaron", "t", moved(k.wedge(), V + air * 1.15, X + (A - X) * 1.05, f ** 0.5, f), base=None, left="t", right=None)
    G["tcaron"].x1 = max(G["t"].x1, V + air + ww * 0.85)
    like("Lcaron", "L", wedge(m.CV + air * 1.9, C), left="L", right="L")

    # ---------------------------------------- bars and slashes
    t = 0.72 * H + 6                                               # a bar through a letter, light so as not to clot
    n = m.n
    t = min(t, max(A - m.top - 14 - X - ov - 20, 26))
    hy = min((X + A) / 2 + 0.03 * (A - X), A - m.top - t / 2 - 14)  # clear of a slanted top's low end
    bar = lambda x0, x1, y, t=t: rect(x0, y - t / 2, x1, y + t / 2)
    like("hbar", "h", bar(-n * 0.15, V + n * 0.27, hy))
    like("dcroat", "d", bar(b - V - n * 0.27, b + n * 0.13, hy))
    g = G["t"]
    like("tbar", "t", bar(g.x0 * 0.95, g.x1 - n * 0.04, (X - H) * 0.50, t * 0.92))
    d = (n * 0.21, n * 0.135)                                      # a slash's reach and rise from the stem's middle
    slash = lambda x, y, f=1: slab((x - hv * 0.9 - d[0] * f, y - d[1] * f), (x + hv * 0.9 + d[0] * f, y + d[1] * f), t, (0, 1), (0, 1))
    like("lslash", "l", slash(hv, X * 0.70), x0=-d[0] * 0.45, x1=d[0] * 0.45, left="l", right="l")
    like("ldot", "l", moved(k.dot(0, 0), G["l"].x1 + air + m.dot_w / 2, X * 0.45), x1=air + m.dot_w, base=None, left="l", right=None)
    o = G["o"].x1
    s = 0.62 * H + 8
    e = (o * 0.06, 0.045 * X + 12)                                 # how far a slash passes the bowl's corners
    like("oslash", "o", slab((e[0], -ov - e[1]), (o - e[0], X + ov + e[1]), s, (1, 0), (1, 0)))
    P = Pen(m, m.CV, m.CH, m.J * 1.05)
    cv, ch, chv, chh = P.V, P.H, P.hv, P.hh
    O = G["O"].x1
    like("Oslash", "O", slab((O * 0.09, -ov - e[1]), (O * 0.91, C + ov + e[1]), s * 1.04, (1, 0), (1, 0)))
    T_ = G["T"].x1
    like("Tbar", "T", bar(T_ / 2 - chv - n * 0.24, T_ / 2 + chv + n * 0.24, C * 0.45))
    U = G["H"].x1
    like("Hbar", "H", bar(-n * 0.12, U + n * 0.12, max(C * 0.79, (C + m.mid(0.515) + chh) / 2), t * 0.94))      # midway over the H's own bar where that is high
    for name in ("Eth", "Dcroat"):
        like(name, "D", bar(-n * 0.13, cv + min(n * 0.27, (G["D"].x1 - 2 * cv) * 0.5), C * 0.515), x0=-n * 0.06, left=None, right="D", base=None)      # at most half way over the counter
    like("Lslash", "L", slash(chv, C * 0.47, 1.12), x0=-n * 0.08, left=None, right="L", base=None)
    like("Ldot", "L", moved(k.dot(0, 0), cv + air * 1.6 + m.dot_w / 2, C * 0.42), left="L", right="L")

    # ---------------------------------------- ae, oe, AE, OE
    e0, two = G["e"], G["a"]                                       # ae always has the two-storey a
    if F["a"] != "double":
        alt = copy.copy(m)
        alt.form = {**F, "a": "double"}
        two = glyphs(alt)["a"]
    ew, aw = e0.x1, two.x1
    lift = [[(q[0],) + tuple((x, X * 0.46 if y < 1 and x > aw * 0.5 else y) for x, y in q[1:]) for q in two.cons[0]]]
    put("ae", "ox", 0, aw - V + ew, lift, two.cons[1:], [moved(c, aw - V) for c in e0.cons], left="a", right="e")
    put("oe", "oo", 0, o - V + ew, G["o"].cons, [moved(c, o - V) for c in e0.cons], left="o", right="e")
    E = G["E"].x1
    x = O * 0.60                                                   # the E's stem: its left edge
    c0, c1 = chh, C - chh
    put("OE", "ox", 0, x + E, P.tube([(x + chv, c1), (chv, c1), (chv, c0), (x + chv, c0)], [ch, cv, ch], (O * 0.52, P.ry(C))),
        [moved(c, x) for c in G["E"].cons], left="O", right="E")
    CD = D * 1.05
    q, Av = CD * 0.52, G["A"].x1
    x = Av * 0.55 + cv * 0.55 - chv
    ay = C * 0.255
    at = (ay + ch * 0.47) / C                                      # a narrow heavy A keeps a white over its bar
    x = max(x, (46 + across(CD * 0.94, x + V, C)) / (1 - at))
    lean = x - V * 0.03
    a = across(CD * 0.94, lean + V, C)
    put("AE", "dx", 0, x + E * 0.98, poly((0, 0), (a, 0), (lean + a, C), (lean, C)), rect((lean * ay / C) + a * 0.5, ay - ch * 0.47, x + chv, ay + ch * 0.47),
        [moved(c, x, 0, 0.98 if i else 1) for i, c in enumerate(G["E"].cons)], left="A", right="E")

    # ---------------------------------------- eth, thorn, sharp s
    w, xh = o * 0.99, X * 0.90
    ew = H * 0.88                                                  # the ascender leaves the bowl's side and leans over to the left, the bar across its middle
    cx, cy, lean = w * 0.50, X + (A - X) * 0.50, 148
    tip = (cx - (A - cy) / math.tan(math.radians(180 - lean)) * 0.96, A)
    foot = xh * (0.52 + 0.50 * m.flat)
    b, r = (w * 0.37, w * 0.145), t * 0.84
    put("eth", "oo", 0, w, p.ring(0, -ov, w, xh + ov), stroke(
        [N(w - hv, xh * 0.50, 90, V), N(w - hv, foot, 90, V, True), N(cx, cy, lean, ew), N(tip[0] - 40, A + 40 * math.tan(math.radians(180 - lean)), lean, ew, True)], m.k, m.ki,
        end=(tip, 90 - m.cut * 0.4)),
        slab((cx - b[0], cy - b[1]), (cx + b[0], cy + b[1]), r, (0, 1), (0, 1)), right="o")
    g = G["p"]
    put("thorn", "so", 0, g.x1, p.stem(0, T, A, m.top), g.cons[1:], base="p")
    B = G["P"].x1
    lo, hi = C * 0.185, C * 0.79
    put("Thorn", "so", 0, B, P.stem(0, 0, C), P.tube([(chv, hi - chh), (B - chv, hi - chh), (B - chv, lo + chh), (chv, lo + chh)], [ch, cv, ch],
                                                    (B * 0.5, P.ry(hi - lo))), left="D")
    w = V + n * 0.86
    # The lower bowl's corners are at most 1.25 times as wide as high: wider, a Black's low bowl ran out to a nose, like a jaw. Where
    # strokes crowd its top stands higher, for the same reason (31 Dec 2026).
    ym, u, nx = X * (0.575 + 0.055 * p.full), w * 0.055, V + (w - 2 * V) * 0.34
    f1, f2 = A + ov - ym + hh, ym + hh + ov
    turn = min((w - nx) * 0.86, max(p.ry(f2) * 1.25, V * 1.35))
    put("germandbls", "so", 0, w, p.tube([(hv, 0), (hv, A + ov - hh), (w - u - hv, A + ov - hh), (w - u - hv, ym), (nx, ym)], [V, H, V, H],
                                         [((w - u) / 2, p.ry(f1) * 1.05), ((w - u) / 2, p.ry(f1)), ((w - u - nx) * 0.86, p.ry(f1))]),
        p.tube([(nx, ym), (w - hv, ym), (w - hv, yb), (nx - H * 0.12, yb)], [H, V, H], (turn, p.ry(f2))), left="h")
    w = G["B"].x1 * 1.14
    ym, nx, xr = C * 0.565, w * 0.42, w * 0.93
    a = across(D * 0.93, xr - nx, C - ch - ym - chh)
    put("uni1E9E", "so", 0, w, P.tube([(chv, 0), (chv, C - chh), (xr - a * 0.5, C - chh)], [cv, ch], (w * 0.46, P.ry(C) * 0.86)),
        poly((nx, ym - chh), (nx + a, ym - chh), (nx + a, ym + chh), (xr, C - ch), (xr, C), (xr - a, C), (xr - a, C - ch), (nx, ym + chh)),
        P.tube([(nx, ym), (w - chv, ym), (w - chv, -ov + chh), (nx - ch * 0.1, -ov + chh)], [ch, cv, ch], ((w - nx) * 0.80, P.ry(ym + chh + ov))), left="D")

    # ---------------------------------------- schwa: an e turned round, the capital drawn as an e of its height
    ew = G["e"].x1
    put("schwa", "oo", 0, ew, turned(G["e"].cons, ew / 2, X / 2))
    big = copy.copy(m)
    big.X, big.V, big.H, big.J, big.o = C, m.CV, m.CH, m.J * 1.05, m.O * 0.94
    e = glyphs(big)["e"]
    put("Schwa", "oo", 0, e.x1, turned(e.cons, e.x1 / 2, C / 2))
    # The f ligatures' code points, as text pasted from elsewhere has them: f and the letter where they stand anyway
    f = G["f"]
    for g in "il":
        d = max(f.x1 + (n - 2 * V) * 0.24 * m.fit, clear(f.cons, G[g].cons, (n - 2 * V) * 0.16 * m.fit + 10))
        put("f" + g, "xs", f.x0, d + G[g].x1, f.cons, [moved(c, d) for c in G[g].cons], left="f", right=g)

    # ---------------------------------------- eng, kra, long s, digraphs
    like("eng", "n", p.hook(n - V, n - 2 * V - n * (0.34 - 0.12 * m.heavy), X * 0.4), base=None, left="n", right="n")
    U = G["N"].x1
    cn = cv * lighter(m)                                           # its hook goes on from the N's own upright
    like("Eng", "N", Pen(m, cn, P.H, P.J).hook(U - cn, U - 2 * cv - n * 0.32, C * 0.4), base=None, left="N", right="N")
    put("kgreenlandic", "sd", 0, G["k"].x1, p.stem(0, 0, X, m.top), G["k"].cons[1:], left="n", right="k")
    f = G["f"]
    put("longs", "xx", f.x0, f.x1, f.cons[0], rect(f.x0, X - H, hv, X), left="f", right="f")
    gap = (n - 2 * V) * 0.52 * m.fit
    I = G["I"].x1
    ig = max(gap * 1.1, m.dot_w * 1.40 - V)                        # the dots keep apart too
    put("IJ", "s" + G["J"].sides[1], 0, I + gap * 1.05 + G["J"].x1, G["I"].cons, [moved(c, I + gap * 1.05) for c in G["J"].cons], left="I", right="J")
    put("ij", "s" + G["j"].sides[1], 0, V + ig + V, G["i"].cons, [moved(c, V + ig) for c in G["j"].cons], left="i", right="j")
    c = G["quoteright"].cons if "quoteright" in G else [moved(k.comma(1.0), 0, A)]
    x = [q[0] for con in c for o in con for q in o[1:]]
    w = max(x) - min(x)
    put("napostrophe", "xs", 0, w + air + n, [moved(q, -min(x)) for q in c], [moved(q, w + air) for q in G["n"].cons], right="n")


def k_(m):
    """The horn's thickness where it leaves the letter."""
    return min(Marks(m).t * 0.96, m.V * 0.86) * 0.86


def anchors(m, G):
    """{glyph: {"top": (x, y), "bottom": (x, y), "ogonek": (x, y)}} for letters, in their contours' coordinates; for the
    combining marks "_top", "_bottom" or "_ogonek" (the point laid on the letter's), and where the next mark stacks."""
    from forge.font import code
    at, out = tops(m, G), {}
    for g, (top, below, og, y) in at.items():
        out[g] = {"top": (top, y), "bottom": (below, m.T if g in "gjpqy" else 0), "ogonek": (og, 0)}
    for g, b in (("dotlessi", "i"), ("dotlessj", "j"), ("oslash", "o"), ("Oslash", "O"), ("oe", None), ("OE", None), ("ae", None), ("AE", None), ("eng", "n"), ("Eng", "N"), ("longs", "f")):
        out[g] = dict(out[b]) if b else {"top": (G[g].x1 * (0.56 if g == "AE" else 0.5), m.C if g.isupper() else m.X), "bottom": (G[g].x1 / 2, 0)}
    out["i"]["top"], out["j"]["top"] = [(m.V / 2, m.dot_y + m.dot_h / 2)] * 2          # over its dot; a layout rule drops the dot instead
    for g in ("schwa", "Schwa"):
        out[g] = {"top": (G[g].x1 / 2, m.C if g == "Schwa" else m.X), "bottom": (G[g].x1 / 2, 0)}
    # An accented letter takes the next mark clear of those it has.
    for g in G:
        bare = g == "iogonek.dotless" or g == "uni1ECB.dotless"
        c = code(g.split(".")[0]) if bare or "." not in g else None
        d = unicodedata.normalize("NFD", chr(c)) if c else ""
        if len(d) < 2 or d[0] not in at or g in out:
            continue
        ys = [p[1] for c in G[g].cons for o in c for p in o[-1:]]
        top, below, og, y = at[d[0]]
        some = lambda way: any(unicodedata.combining(k) in way for k in d[1:])
        up = m.X if bare else max(ys) if some((230, 232)) or d[0] in "ij" else y
        out[g] = {"top": (top, up), "bottom": (below, min(ys) if some((220, 202, 240)) else out[d[0]]["bottom"][1]), "ogonek": (og, 0)}
    e = [G[g].x1 for g in ("o", "O")]
    for g, (a, h) in {"o": (e[0], m.X * (0.845 + 0.07 * m.flat)), "O": (e[1], m.C * (0.845 + 0.07 * m.flat)), "u": (G["u"].x1, m.X - k_(m) / 2), "U": (G["U"].x1, m.C - k_(m) / 2)}.items():
        out[g]["horn"] = (a - (m.V * 0.25 if g in "oO" else 0), h)
    x = -m.o / 2
    for u, (mark, _, side) in MARKS.items():
        for g in (f"uni{u:04X}", f"uni{u:04X}.case"):
            if g not in G:
                continue
            ref = (m.C if g.endswith("case") else m.X) if side == "top" else 0
            ys = [p[1] for c in G[g].cons for o in c for p in o[-1:]]
            out[g] = {"_" + side: (x, ref)}
            if side == "top":
                out[g]["top"] = (x, max(ys))
            elif side == "bottom":
                out[g]["bottom"] = (x, min(ys))
    return out
