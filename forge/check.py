"""Exact checks of a built font: check(font_path, dna) gives a list of plain-language problems, empty when all is well.

Everything is read from the font file itself, at twelve weights. Lengths in the messages are thousandths of the em.
"""
import math
import subprocess
import sys
import unicodedata

import numpy as np
from fontTools.ttLib import TTFont

from forge import dna as D

WEIGHTS = (300, 350, 400, 450, 500, 550, 600, 650, 700, 750, 800, 900)
MASTERS = D.WEIGHT                                                 # the weights that are drawn: Regular, Bold, Light, Black
SOME = (300, 350, 400, 550, 700, 800, 900)                         # the masters and the middles between them, for what is slow to measure
# The promised character set.
CHARSET = ("".join(map(chr, [*range(0x20, 0x7F), *range(0xA0, 0x149), *range(0x14A, 0x17F)])) + "\u0218\u0219\u021a\u021b\u0237\u1e80\u1e81\u1e82\u1e83\u1e84\u1e85\u1e9e\u1ef2\u1ef3"
           "\u2013\u2014\u2018\u2019\u201a\u201c\u201d\u201e\u2020\u2021\u2022\u2026\u2030\u2039\u203a\u2044\u20ac\u2122\u2212\u2248\u2260\u2264\u2265"
           "\u2190\u2191\u2192\u2193\u02c6\u02c7\u02d8\u02d9\u02da\u02db\u02dc\u02dd\u0300\u0301\u0302\u0303\u0304\u0306\u0307\u0308\u030a\u030b\u030c\u0326\u0327\u0328")
# Vietnamese, pinyin, schwa, primes, numero, lira, dong, the f ligatures' code points, more dashes, superior and inferior signs, joiners.
CHARSET += "".join(map(chr, [*range(0x1EA0, 0x1EFA), 0x1A0, 0x1A1, 0x1AF, 0x1B0, *range(0x1CD, 0x1DD), 0x1F8, 0x1F9, 0x1E3E, 0x1E3F, 0x18F, 0x259, 0x2BB, 0x2BC, 0x309, 0x31B, 0x323,
                             0x2012, 0x2015, 0x2032, 0x2033, 0x2116, 0x20BA, 0x20AB, 0xFB01, 0xFB02, 0x2070, *range(0x2074, 0x2080), *range(0x2080, 0x208F), 0x200B, 0x200C, 0x200D]))
CHARSET = "".join(c for c in CHARSET if c not in "\u0132\u0133\u013f\u0140")  # digraphs nobody types
# Strings whose letters like to touch or gap.
HARD = ("rnmrvrtrararyr ffifflfjfbfhfkff\u00ef ftttytzkxkyvyxxzz AVAWATAYLTLYLVTATyToTaP,F,T.V,Y.W,r,y.v, KOKvKyRYRTRV fTfV\"f'f)f]f? (jgqyQ){fT}[gj] "
        "LAFABJDJ/\u00c5 \u0164a\u0162o\u010fa\u013ea \u0129\u0129 \u00ef\u00ef \u00ee\u00ef i\u00efi n\u00efve \u0128\u00cf \u00ce\u00cf\u00ce l\u00ef l\u00ee \"A\" 'A' 1147 747 4/7 \u201cA\u201d\u2018J\u2019 QjQgQ,Q; gygjjjqj www WAWVWYVY")
SHAPED = {"frac": "1234/567", "sups": "123", "subs": "123", "numr": "12", "dnom": "12", "ordn": "1a 1o", "case": "(-)", "zero": "0", "tnum": "0123456789", "ss01": "0",
          "calt": "10:17", "sinf": "123", "kern": "AVATo", "locl": "\u015f\u0163", "ccmp": "i\u0323\u0302j\u0301", "mark": "x\u0301m\u0301q\u0323", "mkmk": "m\u0302\u0301",
          "smcp": "a\u00e9\u00e6\u00df", "c2sc": "A\u00c9\u00c6 1", "onum": "0123456789", "liga": "off left"}
# Hard for the other sets: small capitals under and beside capitals and signs, old-style figures among themselves.
SETS = [(x, {"smcp": True}) for x in "Typ Water Vault Yto AVa Tav Lto Fja Play T\u00f6t W\u00e4x Y\u00efk V\u00e5t \u013d\u0165\u010f avatar f\u00eel k\u00f8p qjay r\u0177t \u0163\u0119q\u0323 Ta. ya, 'at' (joy) f/a t-t r?v!".split()] + \
       [(x, {"onum": True}) for x in "01234567890 86429753108 1174477 5968 2047 46.8 7,43 9/6/75 3-4 7.4 1:47".split()] + [(x, {"c2sc": True}) for x in "A1 V4 T2 7A 1968".split()]


class Outline:
    """A glyph at one weight: contours of (points, on-curve flags), and as straight runs for measuring."""

    def __init__(s, pts, on, ends):
        s.pts, s.on, s.ends = pts, on, ends
        s.cons = []
        a = 0
        for e in ends:
            s.cons.append((pts[a:e + 1], on[a:e + 1]))
            a = e + 1
        s._lines = None

    def quads(s):
        """Every contour as (p0, control or None, p1) runs."""
        for p, on in s.cons:
            n = len(p)
            k = next((i for i in range(n) if on[i]), None)
            if k is None or n < 2:
                continue
            at, c, out = p[k], None, []
            for i in range(k + 1, k + n + 1):
                q, o = p[i % n], on[i % n]
                if o:
                    out.append((at, c, q))
                    at, c = q, None
                else:
                    if c is not None:
                        mid = (c + q) / 2
                        out.append((at, c, mid))
                        at = mid
                    c = q
            yield out

    def lines(s):
        if s._lines is None:
            t = np.linspace(0, 1, 9)[:, None]
            rows = []
            for con in s.quads():
                for a, c, b in con:
                    q = np.array([a, b]) if c is None else (1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b
                    rows.append(np.hstack([q[:-1], q[1:]]))
            s._lines = np.vstack(rows) if rows else np.zeros((0, 4))
        return s._lines

    def ink(s, at, axis=1):
        """The runs of ink on the level line y = at (axis 1) or the upright x = at (axis 0)."""
        L = s.lines()
        at += 0.013
        u0, u1, v0, v1 = L[:, axis], L[:, axis + 2], L[:, 1 - axis], L[:, 3 - axis]
        hit = (u0 > at) != (u1 > at)
        if not hit.any():
            return []
        x = v0[hit] + (at - u0[hit]) / (u1[hit] - u0[hit]) * (v1[hit] - v0[hit])
        w = np.where(u1[hit] > u0[hit], 1, -1)
        runs, n = [], 0
        for i in np.argsort(x, kind="stable"):
            if n == 0:
                start = x[i]
            n += w[i]
            if n == 0 and x[i] - start > 0.01:
                if runs and start - runs[-1][1] < 0.5:
                    runs[-1][1] = x[i]
                else:
                    runs.append([start, x[i]])
        return runs

    def box(s):
        L = s.lines()
        return (0, 0, 0, 0) if not len(L) else (L[:, [0, 2]].min(), L[:, [1, 3]].min(), L[:, [0, 2]].max(), L[:, [1, 3]].max())

    def fused(s):
        """The outline with its overlaps removed: contours as lists of (p0, control or None, p1)."""
        import pathops

        def one(hair):
            path = pathops.Path()
            pen = path.getPen()
            for i, con in enumerate(s.quads()):
                at = lambda p: (p[0] + hair * i, p[1])
                pen.moveTo(at(con[0][0]))
                for a, c, b in con:
                    pen.lineTo(at(b)) if c is None else pen.qCurveTo(at(c), at(b))
                pen.closePath()
            path.simplify(fix_winding=True, keep_starting_points=False)
            return path
        try:
            path = one(0)
        except pathops.PathOpsError:                               # two curves lie all but on each other: a hair apart it can tell them
            path = one(0.03)
        out, con, at = [], [], None
        for op, pts in path.segments:
            if op == "qCurveTo" and pts[-1] is None:               # a contour with no point on the curve
                off = pts[:-1]
                at = first = ((off[-1][0] + off[0][0]) / 2, (off[-1][1] + off[0][1]) / 2)
                con, pts = [], (*off, first)
            if op == "moveTo":
                con, at = [], pts[0]
                first = at
            elif op == "lineTo":
                con.append((at, None, pts[0]))
                at = pts[0]
            elif op == "qCurveTo":
                off = list(pts[:-1])
                for i, c in enumerate(off):
                    b = pts[-1] if i == len(off) - 1 else ((c[0] + off[i + 1][0]) / 2, (c[1] + off[i + 1][1]) / 2)
                    con.append((at, c, b))
                    at = b
            else:
                if at != first:
                    con.append((at, None, first))
                out.append([r for r in con if r[0] != r[2] or r[1]])
        return [c for c in out if c]


class Face:
    """A variable font opened for measuring."""

    def __init__(s, path):
        from fontTools.varLib.iup import iup_delta
        s.font = f = TTFont(path)
        s.k = f["head"].unitsPerEm / 1000
        s.names, s.cmap = f.getGlyphOrder(), f.getBestCmap()
        s.map = sorted((f["avar"].segments["wght"] if "avar" in f else {-1: -1, 0: 0, 1: 1}).items())
        axis = next(a for a in f["fvar"].axes if a.axisTag == "wght")
        s.lo, s.mid, s.hi = axis.minValue, axis.defaultValue, axis.maxValue
        s.spot = [s.place(w) for w in MASTERS]
        s.raw, s.adv = {}, {}                                      # each master's points and advance, in the order of MASTERS
        for g in s.names:
            x, (adv, lsb) = f["glyf"][g], f["hmtx"][g]
            on = getattr(x, "numberOfContours", 0) > 0
            pts = np.array(x.coordinates if on else [], float).reshape(-1, 2)
            full = np.vstack([pts, [[0, 0], [adv, 0], [0, 0], [0, 0]]])
            ends = list(x.endPtsOfContours) if on else []
            at = [full.copy() for _ in MASTERS]
            for v in f["gvar"].variations.get(g, ()) if "gvar" in f else ():
                peak = v.axes["wght"]
                share = [_scalar(t, peak) for t in s.spot]
                if any(share):
                    d = np.array(iup_delta(v.coordinates, list(map(tuple, full)), ends), float) if None in v.coordinates else np.array(v.coordinates, float)
                    for m, t in zip(at, share):
                        m += d * t
            s.adv[g] = [round(m[-3, 0] - m[-4, 0]) / s.k for m in at]
            if on:
                s.raw[g] = ([m[:-4] / s.k for m in at], [q & 1 for q in x.flags], ends)
        s.memo = {}

    def place(s, w):
        """Where a weight stands on the font's own axis, -1 to 1."""
        t = (w - s.mid) / ((s.hi if w >= s.mid else s.mid if s.lo == s.mid else s.lo) - s.mid or 1) * (1 if w >= s.mid else -1)
        return float(np.interp(t, *zip(*s.map)))

    def between(s, w):
        """The two masters a weight lies between, and how far it is from the first (0) to the second (1)."""
        i, j = (2, 0) if w < 400 else (0, 1) if w <= 700 else (1, 3)
        a, b = s.spot[i], s.spot[j]
        return i, j, (s.place(w) - a) / (b - a)

    def t(s, w):
        """How far a weight from 400 to 700 sits from the Regular (0) to the Bold (1)."""
        return (s.place(w) - s.spot[0]) / (s.spot[1] - s.spot[0])

    def mix(s, w, of):
        """What the masters give (of(their place in MASTERS)), at a weight."""
        i, j, t = s.between(w)
        return of(i) + (of(j) - of(i)) * t

    def at(s, g, w):
        if (g, w) not in s.memo:
            pts, on, ends = s.raw.get(g, ([np.zeros((0, 2))] * len(MASTERS), [], []))
            s.memo[g, w] = Outline(s.mix(w, pts.__getitem__), on, ends)
        return s.memo[g, w]


def _scalar(t, tent):
    """How much of a variation applies at the place t, whose tent is (start, peak, end)."""
    a, p, b = tent
    return 1.0 if t == p else 0.0 if not a < t < b else (t - a) / (p - a) if t < p else (b - t) / (b - p)


class Report(list):
    """Problems, each said once with the glyphs it concerns."""

    def __init__(s):
        s.by = {}

    def add(s, what, who=None):
        s.by.setdefault(what, []).append(who)

    def done(s):
        for what, who in s.by.items():
            seen = {}
            for w in who:                                          # "a at 400 (x)", "a at 550 (y)": once, with the first
                if w:
                    seen.setdefault(w.partition(" at ")[0], w)
            # An accented letter has its letter's own faults, a small figure its figure's: said once.
            who = [w for g, w in seen.items() if not _bare(g) or _bare(g) not in seen]
            s.append(what + (": " + ", ".join(who[:8]) + (f" and {len(who) - 8} more" if len(who) > 8 else "") if who else ""))
        return list(s)


def _bare(g):
    """The glyph an accented letter or a figure's other form is made from."""
    from forge.font import code
    if g.endswith(".sc"):                                          # drawn from another small capital, not from its lowercase letter
        b = _bare(g[:-3])
        return b and b + ".sc"
    if "." in g:
        return g.partition(".")[0]
    for end in ("superior", "inferior"):
        if g.endswith(end):
            return g[:-len(end)]
    c = code(g)
    d = unicodedata.normalize("NFD", chr(c)) if c else ""
    return d[0] if len(d) > 1 else None


def _turns(p, on):
    """At each on-curve point of a contour: (index, turn in degrees, the shorter neighbour's distance, touches a curve)."""
    n = len(p)
    for i in range(n):
        if not on[i]:
            continue
        a = next((j % n for j in range(i - 1, i - n, -1) if math.dist(p[j % n], p[i]) > 0.6), None)
        b = next((j % n for j in range(i + 1, i + n) if math.dist(p[j % n], p[i]) > 0.6), None)
        if a is None or b is None:
            continue
        u, v = p[i] - p[a], p[b] - p[i]
        turn = abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))
        yield i, turn, min(math.hypot(*u), math.hypot(*v)), not on[a] or not on[b]


def kinks(face, R):
    for g, (pts, on, ends) in face.raw.items():
        s = 0
        for e in ends:
            turns = [{i: x for i, *x in _turns(p[s:e + 1], on[s:e + 1])} for p in pts]
            for w in WEIGHTS:
                ta, tb = (turns[k] for k in face.between(w)[:2])
                soft = {i for i in ta if i in tb and max(ta[i][0], tb[i][0]) < 5 and ta[i][2]}
                for i, turn, near, curve in _turns(face.at(g, w).pts[s:e + 1], on[s:e + 1]):
                    # The rounding to whole units may turn a very short handle a little: allow for it.
                    if curve and near > 4 and turn > 1.2 + 40 / near and (i in soft or turn < 9):
                        R.add("a smooth curve has a kink", f"{g} at {w} ({turn:.1f} degrees)")
                        break
            s = e + 1


def characters(face, R):
    for c in CHARSET:
        if ord(c) not in face.cmap:
            R.add("missing characters", f"{c if c.isprintable() and not unicodedata.combining(c) else ''}(U+{ord(c):04X})")
    for u, g in face.cmap.items():
        if g not in face.raw and not unicodedata.category(chr(u)).startswith(("Z", "Cf")) and u != 0xAD:
            R.add("empty glyphs", g)


STEPS, NAMES = ((2, 0), (0, 1), (1, 3)), ("Regular", "Bold", "Light", "Black")     # each master and the next heavier, by their place in MASTERS


def masters(face, R):
    for g, (_, on, ends) in face.raw.items():
        s = 0
        for e in ends:
            sizes = []
            for w in SOME:
                p = face.at(g, w).pts[s:e + 1]
                q = np.roll(p, -1, 0)
                sizes.append(float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() / 2))
            if min(sizes) < 0 < max(sizes):
                R.add("a contour turns inside out between the weights", g)
            s = e + 1
        if not on or not all(on[(0 if i == 0 else ends[i - 1] + 1)] for i in range(len(ends))):
            R.add("a contour does not start on a point", g)
    # Words grow with the weight. One wide or round letter may lose a little when the DNA asks for it, never much.
    for u, g in face.cmap.items():
        for i, j in STEPS if unicodedata.category(chr(u)) in ("Lu", "Ll", "Nd") else ():
            a, b = face.adv[g][i], face.adv[g][j]
            if b < a * 0.95 - 1:
                R.add(f"the {NAMES[j]} is much narrower than the {NAMES[i]}", f"{g} ({a:.0f} to {b:.0f})")
    for word in ("abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789"):
        for i, j in STEPS:
            a, b = (sum(face.adv[face.cmap[ord(c)]][k] for c in word if ord(c) in face.cmap) for k in (i, j))
            if b < a:
                R.add(f"the {NAMES[j]} sets narrower than the {NAMES[i]}", f"{word[0]} to {word[-1]} ({a:.0f} to {b:.0f})")


def slivers(face, R):
    done = set()
    for g in face.names:
        if g not in face.raw or g == ".notdef":
            continue
        for w in SOME:
            for con in face.at(g, w).fused():
                n = len(con)
                size = 0
                for a, c, b in con:
                    size += (a[0] * b[1] - b[0] * a[1]) / 2 + (0 if c is None else ((a[0] * c[1] - c[0] * a[1]) + (c[0] * b[1] - b[0] * c[1]) + (b[0] * a[1] - a[0] * b[1])) / 3)
                if abs(size) < 220:
                    if abs(size) > 1.5:
                        R.add("a speck of ink or white is left where strokes overlap", f"{g} at {w}")
                    continue
                for i in range(n):
                    p, c, q = con[i]
                    d0 = (p, con[i - 1][1] or con[i - 1][0])
                    out = c or q
                    u, v = (d0[0][0] - d0[1][0], d0[0][1] - d0[1][1]), (out[0] - p[0], out[1] - p[1])
                    lu, lv = math.hypot(*u), math.hypot(*v)
                    if min(lu, lv) > 6 and (u[0] * v[1] - u[1] * v[0]) * size > 0 and u[0] * v[0] + u[1] * v[1] < -0.985 * lu * lv:
                        R.add("an outline doubles back in a spike", f"{g} at {w}")
                    if c is None and 0.8 < math.dist(p, q) < 7:   # a short step between two long runs that carry on in line
                        r, t = con[i - 1], con[(i + 1) % n]
                        rl, tl = math.dist(r[0], r[2]), math.dist(t[0], t[2])
                        if min(rl, tl) > 12 and (g, "nick") not in done:
                            e = r[1] or r[0]
                            u, v = (p[0] - e[0], p[1] - e[1]), ((t[1] or t[2])[0] - q[0], (t[1] or t[2])[1] - q[1])
                            off = abs(u[0] * (q[1] - p[1]) - u[1] * (q[0] - p[0])) / math.hypot(*u)
                            if off > 1.5 and u[0] * v[0] + u[1] * v[1] > 0.97 * math.hypot(*u) * math.hypot(*v):
                                done.add((g, "nick"))
                                R.add("a small step where two strokes should be flush", f"{g} at {w} near ({p[0]:.0f}, {p[1]:.0f}), {off:.1f} high")


def blades(face, R, least=55):
    """A curved stroke's end is cut across it, so none of its corners is a point thinner than 55 degrees: seen from
    each corner, the outline 16 units before it and 16 after it."""
    t = np.linspace(0, 1, 13)[:-1, None]
    for g in "acegsCGJS23569":
        g = face.cmap.get(ord(g))
        if g not in face.raw:
            continue
        for w in (400, 550, 700):
            cons = face.at(g, w).fused()
            sizes = [sum(a[0] * b[1] - b[0] * a[1] for a, _, b in con) for con in cons]
            way = math.copysign(1, max(sizes, key=abs))            # which side of the outline the ink lies on
            for con in cons:
                P = np.vstack([np.array([a], float) if c is None else (1 - t) ** 2 * a + 2 * t * (1 - t) * np.array(c) + t * t * b for a, c, b in con])
                far = np.concatenate([[0], np.cumsum(np.hypot(*(np.roll(P, -1, 0) - P).T))])
                Q = np.vstack([P, P[:1]])
                at = lambda s: np.array([np.interp(s % far[-1], far, Q[:, k]) for k in (0, 1)])
                turn = lambda u, v: math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u @ v))
                for p, s in zip(P, far):
                    a0, a, b, b0 = (at(s + d) - p for d in (-44, -16, 16, 44))
                    z = turn(b, a) * way                           # the ink's angle at this corner
                    if 0 < z < least and max(abs(turn(a, a0 - a)), abs(turn(b, b0 - b))) > 1.5:      # and a curve leads to it
                        R.add("an end is cut to a thin blade", f"{g} at {w} near ({p[0]:.0f}, {p[1]:.0f}), {z:.0f} degrees")


def strokes(face, Ms, R):
    """Rays through the letters that show a stroke bare, against the DNA's strokes."""
    for w in WEIGHTS if len(Ms) > 2 else [w for w in WEIGHTS if 400 <= w <= 700]:
        m = lambda k: face.mix(w, lambda i: getattr(Ms[i], k))
        X, C = m("X"), m("C")

        def see(g, what, runs, want, i=0, slack=0.07):
            got = runs[i][1] - runs[i][0] if len(runs) > (i if i >= 0 else -i - 1) else 0
            if abs(got - want) > want * slack + 1.5:
                R.add(f"{what} is not the DNA's", f"{g} at {w} ({got:.0f}, not {want:.0f})")
        L = lambda g, y: face.at(g, w).ink(y)
        U = lambda g, share: (lambda o: o.ink(o.box()[0] + (o.box()[2] - o.box()[0]) * share, 0))(face.at(g, w))
        see("n", "the stem", L("n", X * 0.2), m("V"))
        see("n", "the right leg", L("n", X * 0.2), m("V"), -1)
        see("H", "the capital stem", L("H", C * 0.2), m("CV"))
        see("H", "the crossbar", U("H", 0.5), m("CH"))
        for g, h, V, H in (("o", X, "V", "H"), ("O", C, "CV", "CH")):
            see(g, "the bowl's side", L(g, h / 2), m(V))
            see(g, "the bowl's side", L(g, h / 2), m(V), -1)
            see(g, "the bowl's top", U(g, 0.5), m(H), -1)
            see(g, "the bowl's foot", U(g, 0.5), m(H))
        # An end cut on the wrong side of its bowl takes the bowl's top away.
        for c in "?&2356890SCGOQ":
            g = face.cmap.get(ord(c))
            if g in face.raw and face.at(g, w).box()[3] < C - 3:
                R.add("a glyph stops short of the capitals' height", f"{g} at {w}")
        # Level strokes of the freer shapes, where they are thinnest: stress and forms move them.
        for g in ("e", "s", "a"):
            rs = [r for r in (U(g, share) for share in np.linspace(0.38, 0.62, 9)) if r]
            for i, what in (0, "the foot's stroke"), (-1, "the top stroke"):
                see(g, what, [min((r[i] for r in rs), key=lambda q: q[1] - q[0])] if rs else [], m("H"), 0, 0.16)
        rs = [r[0] for r in (L("e", X * y) for y in np.linspace(0.24, 0.44, 9)) if r]
        see("e", "the left side", [min(rs, key=lambda q: q[1] - q[0])] if rs else [], m("V"), 0, 0.10)


def white(face, R):
    """Counters and apertures in the Bold and the Black keep some white."""
    for w, name in ((700, "Bold"), (900, "Black")):
        _white(face, R, w, name)


def _white(face, R, w, name):
    for g in "abdegopqABDOPQR04689":
        g = face.cmap.get(ord(g))
        if g not in face.raw:
            continue
        sizes = []
        for con in face.at(g, w).fused():
            P = np.array([p for a, c, b in con for p in ([a] if c is None else [a, (np.array(a) + b) / 4 + np.array(c) / 2])])
            q = np.roll(P, -1, 0)
            sizes.append(((P[:, 0] * q[:, 1] - q[:, 0] * P[:, 1]).sum() / 2, np.hypot(*(q - P).T).sum()))
        ink = max(sizes, key=lambda x: abs(x[0]))[0]
        for size, round_ in sizes:
            if size * ink < 0 and abs(size) > 200 and 2 * abs(size) / round_ < 22:
                R.add(f"a counter nearly closes in the {name}", f"{g} ({2 * abs(size) / round_:.0f} wide)")
    for g, share in (("c", 0.90), ("e", 0.90), ("s", 0.90), ("s", 0.08), ("C", 0.92), ("G", 0.92), ("S", 0.90), ("S", 0.08), ("a", 0.10), ("three", 0.08), ("five", 0.08), ("two", 0.08), ("six", 0.92), ("nine", 0.08)):
        if g not in face.raw:
            continue
        o = face.at(g, w)
        x0, _, x1, _ = o.box()
        r = o.ink(x0 + (x1 - x0) * share, 0)
        gaps = [q[0] - p[1] for p, q in zip(r, r[1:])]
        if gaps and min(gaps) < 26:
            R.add(f"an opening nearly closes in the {name}", f"{g} ({min(gaps):.0f} wide)")


def accents(face, R):
    """Every accented letter: its accent clears the letter, unless it is made to touch."""
    touch = {0x327, 0x328, 0x31B, 0x338}                           # cedilla, ogonek, horn, slash
    for u, g in face.cmap.items():
        dec = unicodedata.normalize("NFD", chr(u))
        if len(dec) < 2 or g not in face.raw or chr(u) in "\u00c5\u01fa" or any(ord(c) in touch for c in dec):
            continue
        for w in MASTERS:
            o = face.at(g, w)
            y0, y1 = o.box()[1], o.box()[3]
            b = face.cmap.get(ord(dec[0]))
            if b not in face.raw:
                continue
            b = {"i": "dotlessi", "j": "dotlessj"}.get(b, b)
            top, low = face.at(b, w).box()[3], face.at(b, w).box()[1]
            side = "\u010f\u0165\u013e\u013d".find(chr(u)) >= 0      # d, t and l with a caron: beside, not above
            if side:
                continue
            below = unicodedata.combining(dec[1]) == 220
            n0, n1 = len(face.raw[b][2]) if b in face.raw else 0, len(o.ends)
            if n1 <= n0:
                R.add("no accent on", g)
                continue
            rest = o.pts[o.ends[n0 - 1] + 1:]
            gap = low - rest[:, 1].max() if below else rest[:, 1].min() - top
            if gap < 14:
                mark = Outline(o.pts, o.on, o.ends[:n0]).lines(), Outline(rest, o.on[o.ends[n0 - 1] + 1:], [e - o.ends[n0 - 1] - 1 for e in o.ends[n0:]]).lines()
                if _near(*mark) < 14:
                    R.add("an accent touches its letter", f"{g} at {w}")


STACKED = "e\u0302\u0301 e\u0302\u0303 \u1ec5\u0301 o\u0308\u0304 i\u0328\u0301 \u0117\u0301 a\u0323\u0308 a\u0323\u0302\u0303 x\u0308\u0301 E\u0302\u0301\u0304 A\u0328\u0301 N\u0323\u0304 o\u031b\u0308 \u012f\u0303 i\u0323\u0301 \u01b0\u0304 l\u0323\u0304 \u0259\u0301".split()


def stacks(face, shape, R):
    """Several marks on one letter: each finds its place, and none runs into the letter or another mark."""
    for w in MASTERS:
        for text in STACKED:
            x, seen = 0, []
            for gid, _, adv, dx, dy in shape(text, w):
                g = face.names[gid]
                if g in face.raw:
                    L = face.at(g, w).lines() + [x + dx, dy, x + dx, dy]
                    if seen:
                        if not seen[0][:, 0].min() - 20 < (L[:, 0].min() + L[:, 0].max()) / 2 < seen[0][:, 0].max() + 60:
                            R.add("a mark has no place on its letter", f"{text} at {w}")
                        near = min(_near(L, M) for M in seen)
                        if near < 12:
                            R.add("two marks touch or nearly", f"{text} at {w} ({near:.0f})")
                    seen.append(L)
                x += adv


def _near(A, B):
    """The least distance between two outlines' points (their straight runs are short, long ones get points added)."""
    def fine(L):
        n = np.maximum(1, np.ceil(np.hypot(L[:, 2] - L[:, 0], L[:, 3] - L[:, 1]) / 12)).astype(int)
        i = np.repeat(np.arange(len(L)), n)
        t = (np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)) / n[i]
        return L[i, :2] + (L[i, 2:] - L[i, :2]) * t[:, None]
    if not len(A) or not len(B):
        return 1e9
    A, B = fine(A), fine(B)
    return float(np.sqrt(((A[:, None] - B[None]) ** 2).sum(2).min()))


class Shaper:
    def __init__(s, path):
        import uharfbuzz as hb
        s.hb, s.font = hb, hb.Font(hb.Face(hb.Blob.from_file_path(path)))
        s.k = s.font.face.upem / 1000

    def __call__(s, text, w=400, features=None, lang=None):
        """[(glyph id, cluster, advance, x offset, y offset)]"""
        s.font.set_variations({"wght": w})
        b = s.hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        if lang:
            b.language = lang
        s.hb.shape(s.font, b, features or {})
        return [(i.codepoint, i.cluster, p.x_advance / s.k, p.x_offset / s.k, p.y_offset / s.k) for i, p in zip(b.glyph_infos, b.glyph_positions)]


def texts(face, shape, R):
    """Hard strings shaped at each weight: no two glyphs touch, and the rhythm of plain letters is even."""
    seen = {}
    for w in (300, 350, 400, 500, 550, 600, 700, 800, 900):
        for word, on in [(x, None) for x in HARD.split()] + SETS:
            if any(ord(c) not in face.cmap for c in word):
                continue
            x, last = 0, None
            for gid, cl, adv, dx, dy in shape(word, w, on):
                g = face.names[gid]
                now = (g, x + dx)
                if last and g in face.raw and last[0] in face.raw:
                    key = (last[0], g, w, round(now[1] - last[1]))
                    if key not in seen:
                        A, B = face.at(last[0], w).lines(), face.at(g, w).lines()
                        off = now[1] - last[1]
                        # Only the parts that face each other can touch.
                        A = A[A[:, [0, 2]].max(1) > off + B[:, [0, 2]].min() - 40]
                        B = B + [off, dy, off, dy]
                        B = B[B[:, [0, 2]].min(1) < (A[:, [0, 2]].max() if len(A) else -1e9) + 40]
                        seen[key] = _near(A, B)
                    if seen[key] < 13:
                        R.add("two glyphs touch or nearly", f"{last[0]} {g} at {w} ({seen[key]:.0f})")
                last, x = now, x + adv
    for w in SOME:
        for flat, rnd, h in (("n", "o", "X"), ("H", "O", "C")):
            if flat not in face.raw or rnd not in face.raw:
                continue
            H = face.at(flat, w).box()[3] - 1
            ys = np.arange(H * 0.04, H * 0.96, H / 24)

            def between(a, b):
                x = 0
                r = shape(a + b, w)
                A, B = face.at(a, w), face.at(b, w)
                A_, B_ = A.box()[2], r[0][2] + B.box()[0]
                room = [min(r[0][2] + B.ink(y)[0][0], B_ + 60) - max(A.ink(y)[-1][1], A_ - 60) for y in ys]
                return sum(room) / len(room)
            nn, no, on, oo = between(flat, flat), between(flat, rnd), between(rnd, flat), between(rnd, rnd)
            for pair, v in ((flat + rnd, no), (rnd + flat, on), (rnd + rnd, oo)):
                if not 0.78 < v / nn < 1.18:
                    R.add(f"uneven spacing against {flat}{flat}", f"{pair} at {w} ({v / nn:.0%})")


def _dots(o):
    """Points some 12 units apart along a glyph's outline: those of its right half, and those of its left."""
    out = []
    for con in o.fused():
        for a, c, b in con:
            n = max(2, int(math.dist(a, b) / 12))
            t = np.arange(n) / n
            out.append(np.outer(1 - t, a) + np.outer(t, b) if c is None else np.outer((1 - t) ** 2, a) + np.outer(2 * t * (1 - t), c) + np.outer(t * t, b))
    P = np.concatenate(out).astype("f4")
    half = (P[:, 0].min() + P[:, 0].max()) / 2
    return P[P[:, 0] >= half], P[P[:, 0] <= half]


def kerning(face, shape, R):
    if "GPOS" not in face.font or not any(f.FeatureTag == "kern" for f in face.font["GPOS"].table.FeatureList.FeatureRecord):
        R.add("no kerning")
        return
    caps, low = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
    adv = {w: {g: a[i] for g, a in face.adv.items()} for i, w in enumerate(MASTERS)}

    def k(a, b, w):
        r = shape(a + b, w)
        return r[0][2] - adv[w][face.names[r[0][0]]]
    for w in MASTERS:
        n, dots = face.at("n", w).box(), {}
        most = 1.1 * (adv[w]["n"] - (n[2] - n[0]))                 # against the white between two n's: pairs that kerning opens stand 0.44 to 0.94 of it apart
        for a in caps + low + ".,-'\"":
            for b in (caps + low if a in caps else low) + ".,-":
                if ord(a) in face.cmap and ord(b) in face.cmap:
                    v = k(a, b, w)
                    if abs(v) > 170:
                        R.add("very large kerning", f"{a}{b} at {w} ({v:.0f})")
                    if v > 30 and a.isalpha() and b.isalpha():     # opened so that the two do not crowd
                        for c in (a, b):
                            if c not in dots:
                                dots[c] = _dots(face.at(face.cmap[ord(c)], w))
                        (x, y), (x_, y_) = dots[a][0].T, dots[b][1].T
                        far = math.sqrt((np.subtract.outer(x - adv[w][face.cmap[ord(a)]] - v, x_) ** 2 + np.subtract.outer(y, y_) ** 2).min())
                        if far > most:
                            R.add("kerning leaves a hole between two letters", f"{a}{b} at {w} ({far:.0f} apart, not {most:.0f})")
        for p in ("nn", "HH", "oo", "OO", "no", "on"):
            if abs(k(*p, w)) > 3:
                R.add("plain letters are kerned", f"{p} at {w}")
        for p in ("AV", "To", "LT", "P."):
            if k(*p, w) > -8:
                R.add("a pair that needs kerning has none", f"{p} at {w}")


def figures(face, shape, R):
    for w in WEIGHTS:
        r = shape("0123456789", w, {"tnum": True})
        a = [x[2] for x in r]
        if max(a) - min(a) > 0.6:
            R.add("tabular figures differ in width", f"at {w}")


def sets(face, shape, R):
    """Small capitals, old-style figures and joined letters: complete, at their heights, and of the text's own weight."""
    name = lambda text, w=400, **on: [face.names[g[0]] for g in shape(text, w, on)]
    if "a.sc" not in face.raw:
        return
    latin = [c for c in map(chr, face.cmap) if unicodedata.category(c) in ("Ll", "Lu") and unicodedata.name(c).startswith("LATIN") and c != "\u0192"]     # not the florin
    for c in latin:
        tag = "smcp" if unicodedata.category(c) == "Ll" else "c2sc"
        if not name(c, **{tag: True})[-1].endswith(".sc"):
            R.add("a letter has no small capital", f"{c} ({tag})")
    for w in WEIGHTS:
        box = lambda text, **on: face.at(name(text, w, **on)[0], w).box()
        side = lambda g, y: (lambda r: r[0][1] - r[0][0] if r else 0)(face.at(g, w).ink(y))
        X, C, foot = box("x")[3], box("H")[3], box("p")[1]
        sc = box("h", smcp=True)[3]
        if not X * 1.02 < sc < X + (C - X) * 0.4:
            R.add("small capitals are not a little over the x-height", f"h at {w} ({sc:.0f}, x is {X:.0f})")
        for g, y in ("h.sc", sc / 4), ("one.osf", X / 4), ("one.sc", sc / 4):
            if not 0.93 < side(g, y) / side("n", X / 4) < 1.12:
                R.add("a set is not of the text's weight", f"{g} at {w} ({side(g, y):.0f}, not {side('n', X / 4):.0f})")
        for f in "0123456789":
            _, y0, _, y1 = box(f, onum=True)
            up, down = f in "68", f in "34579"
            if (y0 < foot * 0.75) != down or (y1 > X + (C - X) * 0.8) != up or not (down or abs(y0) < 14) or not (up or abs(y1 - X) < 16):
                R.add("an old-style figure is not at its height", f"{f} at {w} ({y0:.0f} to {y1:.0f})")
        wide = {round(a[2], 1) for on in ({"tnum": True}, {"tnum": True, "onum": True}, {"tnum": True, "onum": True, "zero": True}) for a in shape("0123456789", w, on)}
        if max(wide) - min(wide) > 0.6:
            R.add("old-style tabular figures are not as wide as the lining ones", f"at {w}")
        for g in [g for g in face.raw if "_" in g]:                # one bar, unbroken from the first letter's to the last's
            r = face.at(g, w).ink(X - side("n", X / 4) * 0.35)
            if len(r) != 1:
                R.add("a joined pair has a gap in its bar", f"{g} at {w}")
    for text, on, off in ("1968", "onum", "lnum"), ("1968", "tnum", "pnum"):
        if name(text, **{on: True, off: True}) != name(text):
            R.add("a feature is not undone by its opposite", f"{on} by {off}")
    kern = lambda text, **on: shape(text, 400, on)[0][2] - shape(text, 400, {**on, "kern": False})[0][2]
    for p in "av", "lt", "ta", "Va", "Ya":                         # as the same two capitals are: a square A asks for less
        want, got = kern(p.upper()), kern(p, smcp=True)
        if want < -15 and got > -8:
            R.add("a pair that needs kerning has none", f"{p} in small capitals ({got:.0f}, {want:.0f} in capitals)")


def works(face, shape, R):
    """Every feature in the font does something to the text it is for."""
    for tab in ("GSUB", "GPOS"):
        if tab not in face.font:
            continue
        for tag in sorted({f.FeatureTag for f in face.font[tab].table.FeatureList.FeatureRecord}):
            text = SHAPED.get(tag)
            if not text or any(ord(c) not in face.cmap for c in text):
                continue
            on, off = (shape(text, 400, {tag: v}, "ro" if tag == "locl" else None) for v in (True, False))
            if on == off:
                R.add("a feature does nothing", tag)
    if any(f.FeatureTag == "frac" for f in face.font["GSUB"].table.FeatureList.FeatureRecord) if "GSUB" in face.font else False:
        n = [face.names[g[0]] for g in shape("3 1234/567", 400, {"frac": True})]
        plain = face.names[shape("3", 400)[0][0]]
        if n[0] != plain or any(x in face.cmap.values() and x in n[2:6] for x in (face.cmap[ord("1")], face.cmap[ord("4")])) or n[6] != "fraction":
            R.add("a long fraction is not set as one", " ".join(n))


def metrics(face, R):
    h, o = face.font["hhea"], face.font["OS/2"]
    if (h.ascent, -h.descent) != (o.usWinAscent, o.usWinDescent) or (h.ascent, h.descent) != (o.sTypoAscender, o.sTypoDescender):
        R.add("the vertical metrics disagree")
    for g in face.raw:
        for w in MASTERS:
            _, y0, _, y1 = face.at(g, w).box()
            if y1 * face.k > h.ascent or y0 * face.k < h.descent:
                R.add("taller than the line", g)


def check(path, dna=None):
    """Plain-language problems of a font; dna: the design file it came from (a path or its contents)."""
    R = Report()
    face, shape = Face(path), Shaper(path)
    characters(face, R)
    masters(face, R)
    kinks(face, R)
    slivers(face, R)
    blades(face, R)
    if dna:
        strokes(face, D.masters(D.load(dna) if isinstance(dna, str) else dna), R)
    white(face, R)
    accents(face, R)
    stacks(face, shape, R)
    texts(face, shape, R)
    kerning(face, shape, R)
    figures(face, shape, R)
    sets(face, shape, R)
    works(face, shape, R)
    metrics(face, R)
    return R.done()


def bakery(*paths):
    """The FAILs of fontbakery's universal and opentype profiles, one line each. An upright and its italic go together."""
    import json
    import os
    import tempfile
    out, exe = [], os.path.join(os.path.dirname(sys.executable), "fontbakery")
    for prof in ("universal", "opentype"):
        with tempfile.TemporaryDirectory() as t:
            j = os.path.join(t, "r.json")
            subprocess.run([exe, f"check-{prof}", "--json", j, "-q", "--no-progress", "--skip-network", *paths], capture_output=True)
            if not os.path.exists(j):
                out.append(f"fontbakery {prof} did not run")
                continue
            with open(j) as f:
                for sec in json.load(f)["sections"]:
                    for c in sec["checks"]:
                        if c["result"] in ("FAIL", "ERROR", "FATAL"):
                            msg = next((str(x["message"].get("message", x["message"]) if isinstance(x["message"], dict) else x["message"]) for x in c["logs"] if x["status"] in ("FAIL", "ERROR", "FATAL")), "")
                            line = f"fontbakery {str(c['key'][1] if isinstance(c['key'], list) else c['key']).strip('<>').rpartition(':')[2]}: {' '.join(msg.split())[:220]}"
                            if line not in out:
                                out.append(line)
    return out
