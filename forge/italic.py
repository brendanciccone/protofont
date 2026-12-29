"""The italic of a design: python -m forge italic fonts/x.toml writes <Name>-Italic[wght].ttf beside the upright.

It is drawn, not only slanted. In order:
1. settings   the design file's own numbers a little narrower and lighter, half the stress, with forms that suit an italic
2. redrawn    a round finish on the e, a tail on the f where the design is a humanist one
3. balance    strokes changed so that the slant gives them back their weight, and the points of a curve slid to keep it even
4. spacing and kerning, still standing up: a slant moves whole levels, so the white between two letters stays the same
5. lean       everything slanted about half the x-height, and the curves' side points put back on the extremes
Signs that stay upright are leaned back before 4 and so come out of 5 straight, with room that fits their neighbours.

A design file may say otherwise in one table. It takes the names of [form] and [number], and four of its own:
    [italic]
    italic_angle = 10     # degrees, 8 to 11
    narrow = 0.96         # widths against the upright's
    light = 0.985         # strokes against the upright's
    long_f = true         # the f runs on below the line; so by default where the upright has stress or a slanted e
    a = "double"
"""
import copy
import math
import os
import re
import unicodedata

import numpy as np

from forge import dna, font, forms, letters
from forge.core import _split, area, ease, slanted, soften

OWN = {"italic_angle": (9.5, 8, 11), "narrow": (0.96, 0.92, 1.0), "light": (0.985, 0.94, 1.0)}     # default, least, most
ROUNDER = 0.30       # how much of a slanted curve's own distortion is taken back: 0 a sheared oval, 1 the upright's
EVEN = 60.0          # units of a curve's middle that a wholly uneven bend at a point is worth
WIDTHS, STROKES = ("o", "n", "O", "fig", "sp"), ("V", "H", "J", "D", "CV", "CH")
# Signs that do not say anything about a voice, and those that are read by their angles, stand up.
UPRIGHT = set("""degree copyright registered plus minus multiply divide equal notequal less greater lessequal greaterequal plusminus approxequal
    asciitilde asciicircum logicalnot infinity lozenge bullet arrowright arrowleft arrowup arrowdown arrowboth arrowupdn uni2196 uni2197 uni2198 uni2199
    bar brokenbar underscore plussuperior plusinferior minussuperior minusinferior equalsuperior equalinferior .notdef""".split())
HALF = {"slash", "backslash", "fraction", "at"}                    # these lean already, or are a drawing within a ring: half the slant


# ---------------------------------------------------------------- 1. what is asked for
def settings(d):
    """(the italic's own design, its angle, whether its f is long) from an upright's."""
    own = dict(d.get("italic", {}))
    odd = set(own) - set(OWN) - set(dna.FORMS) - set(dna.NUMBERS) - {"long_f"}
    if odd:
        raise ValueError(f"[italic] does not know {sorted(odd)}; it takes {sorted(OWN)}, long_f, and the names of [form] and [number]")
    val = {}
    for k, (v, lo, hi) in OWN.items():
        val[k] = own.get(k, v)
        if isinstance(val[k], bool) or not isinstance(val[k], (int, float)) or not lo <= val[k] <= hi:
            raise ValueError(f"[italic] {k} = {val[k]!r}: must be a number from {lo} to {hi}")
    if not isinstance(own.get("long_f", True), bool):
        raise ValueError(f"[italic] long_f = {own['long_f']!r}: must be true or false")
    e = {k: copy.deepcopy(v) for k, v in d.items() if k != "italic"}
    up = dna.masters(e)
    form, number = e.setdefault("form", {}), e.setdefault("number", {})
    set_ = set(number)
    for k in WIDTHS + STROKES:                                     # those that follow another number follow it here too
        if k in set_ or not callable(dna.NUMBERS[k]):
            f = val["narrow"] if k in WIDTHS else val["light"]
            lo, hi = dna.RANGE[k]
            v = number.get(k, dna.NUMBERS[k])
            v = list(v) if isinstance(v, (list, tuple)) else [v]
            number[k] = [round(min(hi, max(lo, x * f)), 2) for x in (v * 2)[:2]]
    if "stress" in number:                                          # the slant puts a stress of its own on every round: the design's would fight it
        v = number["stress"]
        number["stress"] = [round(x * 0.5, 2) for x in ((v if isinstance(v, (list, tuple)) else [v]) * 2)[:2]]
    for name in ("light", "black"):                                 # what the design says itself about these two is changed the same way
        for k, v in e.get(name, {}).items():
            f = val["narrow"] if k in WIDTHS else val["light"] if k in STROKES else 0.5 if k == "stress" else 1
            lo, hi = dna.OUTER[name].get(k, dna.RANGE.get(k, (v, v)))
            e[name][k] = round(min(hi, max(lo, v * f)), 2) if f != 1 else v
    e["kept"] = {"o": up[3].o, "n": up[3].n}                        # narrowing takes all of its units out of the white, and a Black has none to give: its a closed to a slit (panel, 22 Dec 2026)
    e["slender"] = up[0].slender                                    # a little narrower does not make it a condensed face
    humanist = up[0].stress >= 8 or up[0].form["e"] == "slant"
    form["a"] = form["g"] = "single"                               # one storey each: the written forms
    if up[0].form["y"] == "straight" and up[0].flat < 0.2:
        form["y"] = "curved"
    form.update({k: v for k, v in own.items() if k in dna.FORMS})
    number.update({k: v for k, v in own.items() if k in dna.NUMBERS})
    return e, val["italic_angle"], own.get("long_f", humanist)


# ---------------------------------------------------------------- 2. redrawn
def redrawn(m, G, long_f):
    """The letters an italic draws its own way, put into G."""
    if m.flat < 0.2:                                               # the e's end carries on round, square to its stroke
        r = copy.copy(m)
        r.cut, r.ap = min(45, max(m.cut + 14, 30)), max(m.ap - 0.05, 0)
        G["e"].cons = letters.glyphs(r)["e"].cons
    if long_f:                                                     # the f runs on below the line
        G["f"].cons = [[(o[0], *((x, m.T * 0.96 if abs(y) < 0.5 else y) for x, y in o[1:])) for o in c] for c in G["f"].cons]


# ---------------------------------------------------------------- 3. balance
def _curve(s, n=16):
    t = np.linspace(0, 1, n + 1)[:, None]
    if len(s) == 2:
        return np.array(s, float)
    a, b, c, d = (np.array(p, float) for p in s)
    u = 1 - t
    return a * u ** 3 + 3 * b * u * u * t + 3 * c * u * t * t + d * t ** 3


def _segs(con):
    pts = [o[-1] for o in con]
    return [(p, *o[1:]) for p, o in zip(pts, con[1:])] + [(pts[-1], pts[0])]


def _head(s, end=False):
    """A segment's heading (a unit vector) where it starts or ends."""
    q = s[::-1] if end else s
    p = next((p for p in q[1:] if math.dist(p, q[0]) > 0.05), None)
    if p is None:
        return (1.0, 0.0)
    n = math.dist(p, q[0]) * (-1 if end else 1)
    return ((p[0] - q[0][0]) / n, (p[1] - q[0][1]) / n)


class Balance:
    """Ink lies to the left of every contour, so (dy, -dx) of a heading points out of it.

    Slanted by t, a stroke heading (c, s) gets thinner by the factor sqrt(1 + 2 t c s) and more: its sides are moved out
    by half of what it will lose. Upright and level strokes keep still, so nothing hidden in a stem comes loose."""

    def __init__(s, m, t):
        s.V, s.X, s.t, s.done = m.CV, m.X, t, {}
        s.hold = 0.03 + 0.2 * m.heavy                              # how firmly a point is kept from sliding: more in the Black, where a slid side would step out from the arm on it

    def glyph(s, cons):
        box = [(min(p[0] for o in c for p in o[1:]), min(p[1] for o in c for p in o[1:]), max(p[0] for o in c for p in o[1:]), max(p[1] for o in c for p in o[1:])) for c in cons]
        hole = [area(c) < 0 for c in cons]
        out = []
        for i, c in enumerate(cons):
            a = box[i]
            inside = lambda p, q: p[0] >= q[0] - 1 and p[1] >= q[1] - 1 and p[2] <= q[2] + 1 and p[3] <= q[3] + 1
            with_ = [cons[j] for j, b in enumerate(box) if j != i and (hole[j] != hole[i]) and (inside(b, a) if hole[j] else inside(a, b))]
            free = not any(j != i and not hole[j] and b[0] < a[2] and b[2] > a[0] and b[1] < a[3] and b[3] > a[1] for j, b in enumerate(box))
            key = repr((c, with_, free))
            if key not in s.done:
                s.done[key] = s.contour(c, with_) if with_ or not s.is_dot(c) else s.dot(c) if free else c
            out.append(s.done[key])
        return out

    def is_dot(s, con):
        """A plain oval, four curves and nothing else."""
        return [len(x) for x in _segs(con) if math.dist(x[0], x[-1]) > 0.01] == [4] * 4

    def dot(s, con):
        """A round dot stays round: leaned back, for the slant to undo. A comma's leans with its tail."""
        y = [o[-1][1] for o in con]
        return slanted(con, -math.degrees(math.atan(s.t)), (min(y) + max(y)) / 2)

    def gain(s, h):
        return math.sqrt(1 + 2 * s.t * h[0] * h[1]) - 1

    def contour(s, con, others):
        segs = _segs(con)
        n = len(segs)
        real = [max(math.dist(x[0], p) for p in x[1:]) > 0.5 for x in segs]
        if sum(real) < 2:
            return con
        lines = []
        for c in [con] + others:
            p = np.concatenate([_curve(x)[:-1] for x in _segs(c)])
            lines.append(np.hstack([p, np.roll(p, -1, 0)]))
        E = np.concatenate(lines)

        def thick(p, h):
            """How far it is across the ink from p."""
            nx, ny = -h[1], h[0]
            ax, ay, bx, by = E[:, 0] - p[0], E[:, 1] - p[1], E[:, 2] - p[0], E[:, 3] - p[1]
            u, v = ax * h[0] + ay * h[1], bx * h[0] + by * h[1]
            on = (u <= 0) != (v <= 0)
            if not on.any():
                return 9999.0
            u, v = u[on], v[on]
            f = u / (u - v)
            z = (ax[on] + (bx - ax)[on] * f) * nx + (ay[on] + (by - ay)[on] * f) * ny
            z = z[z > 4]
            return float(z.min()) if len(z) else 9999.0

        def half(p, h, long=None):
            w = thick(p, h)
            if long is not None and w > 1.3 * long:                # the end of a stroke, not its side
                return 0.0, w
            return 0.5 * min(w, 1.8 * s.V) * max(0.0, min(1.0, (2.4 * s.V - w) / (0.6 * s.V))) * s.gain(h), w
        move, info = {}, []
        for i, (x, r) in enumerate(zip(segs, real)):
            if not r:
                info.append(None)
                continue
            a, b = _head(x), _head(x, True)
            if len(x) == 2:
                mid = ((x[0][0] + x[1][0]) / 2, (x[0][1] + x[1][1]) / 2)
                before, after = (next(segs[(i + k * q) % n] for q in range(1, n) if real[(i + k * q) % n]) for k in (-1, 1))
                u, v = _head(before, True), _head(after)
                end = min(u[0] * a[1] - u[1] * a[0], a[0] * v[1] - a[1] * v[0]) > 0.4 and u[0] * v[0] + u[1] * v[1] < 0
                d, _ = half(mid, a, math.dist(*x) if end else None)
                d *= max(0.0, min(1.0, (abs(a[1]) - 0.12) / 0.2))  # a bar that only just climbs stays flush with what it meets
                info.append((a, b, d, d, None))
                continue
            # A curve: at its ends as thick as it is there, in the middle what its middle needs, and less drawn out.
            mid = tuple((x[0][i] + 3 * x[1][i] + 3 * x[2][i] + x[3][i]) / 8 for i in (0, 1))
            v = tuple(x[3][i] + x[2][i] - x[1][i] - x[0][i] for i in (0, 1))
            z = math.hypot(*v) or 1
            v = (v[0] / z, v[1] / z)
            turn = math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])
            rho = min(math.dist(x[0], x[3]) / (2 * math.sin(max(abs(turn), 0.5) / 2)), 0.8 * s.X)
            share = ROUNDER * min(1.0, abs(turn) / 1.5) ** 2 * (1 if turn > 0 else -1)

            def out(p, h, on=0):                                   # on: looked at a little way in, off the cut itself
                d, w = half((p[0] + h[0] * on, p[1] + h[1] * on), h)
                return d, share * s.t * h[0] * h[1] * (rho + (0 if turn > 0 else min(w, 1.5 * s.V)))
            (da, ea), (db, eb) = out(x[0], a, 3), out(x[3], b, -3)
            info.append((a, b, da, db, (mid, v, sum(out(mid, v)), ea, eb)))
        order = [i for i in range(n) if real[i]]
        smooth = lambda a, b: a[0] * b[0] + a[1] * b[1] > 0.99
        for i, j, k in zip(order, order[1:] + order[:1], order[2:] + order[:2]):
            if len(segs[j]) == 2:                                  # a stub of straight at a curve's end goes where the curve goes
                a, b, d, _, _ = info[j]
                near = ([info[i][3]] if len(segs[i]) == 4 and smooth(info[i][1], a) else []) + ([info[k][2]] if len(segs[k]) == 4 and smooth(b, info[k][0]) else [])
                if near:
                    u = max(0.0, min(1.0, (math.dist(*segs[j]) - 15) / 25))
                    d = d * u + sum(near) / len(near) * (1 - u)
                    info[j] = (a, b, d, d, None)
        for i, j in zip(order, order[1:] + order[:1]):             # each corner, or run of coinciding points
            (_, a, _, da, ci), (b, _, db, _, cj) = info[i], info[j]
            if ci and cj and smooth(a, b):                         # where a curve runs on; a cut end only has its thickness seen to
                da, db = da + ci[4], db + cj[3]
            na, nb = (a[1], -a[0]), (b[1], -b[0])
            z = na[0] * nb[1] - na[1] * nb[0]
            if abs(z) > 0.2:
                q = ((da * nb[1] - db * na[1]) / z, (na[0] * db - nb[0] * da) / z)
                far, most = math.hypot(*q), 3 * max(abs(da), abs(db), 0.01)
                q = q if far <= most else (q[0] * most / far, q[1] * most / far)
            else:                                                  # a straight run into a curve keeps its heading
                line = [d for x, d in ((segs[i], da), (segs[j], db)) if len(x) == 2]
                k = line[0] if len(line) == 1 and smooth(a, b) else (da + db) / 2
                q = (na[0] * k, na[1] * k)
            for g in range(i, j if j > i else j + n):
                move[(g + 1) % n] = q                              # the vertex that starts segment g + 1
        for i, j, k in zip(order, order[1:] + order[:1], order[2:] + order[:2]):
            u = max(0.0, min(1.0, (math.dist(*segs[j]) - 15) / 25)) if len(segs[j]) == 2 else 1.0
            for on, c, v, w in ((i, info[i][1], j, (j + 1) % n), (k, info[k][0], (j + 1) % n, j)):      # and all of it as its cut end goes
                if u < 1 and len(segs[on]) == 4 and smooth(c, info[j][0]):
                    move[v] = tuple(p * u + q * (1 - u) for p, q in zip(move[v], move[w]))
                    break
        at = lambda i: (segs[i][0][0] + move[i][0], segs[i][0][1] + move[i][1])
        new = settle(segs, order, info, [at(i) for i in range(n)], smooth, s.hold)
        return [("M", new[0][0])] + [("L", x[1]) if len(x) == 2 else ("C", *x[1:]) for x in new[:-1]]


def _corner(p, a, q, b):
    """Where the headings at a curve's two ends meet, as lengths from either end; None for a curve that hardly turns or turns back."""
    z = a[0] * b[1] - a[1] * b[0]
    if abs(z) < 0.12:
        return None
    dx, dy = q[0] - p[0], q[1] - p[1]
    la, lb = (dx * b[1] - dy * b[0]) / z, (a[0] * dy - a[1] * dx) / z
    return (la, lb) if min(la, lb) > 6 else None


def settle(segs, order, info, at, smooth, hold=0.03):
    """The contour through its moved corners, each curve's middle where it is wanted.

    Handles alone would do that, but leave a lump at every top and side: full on one side of the point, flat on the
    other. So the points between curves slide along the outline too, as they do in a drawn italic (the outside of an o
    leans less than its counter), and the bend at each stays as even as it was. Both are found together by least squares."""
    n, N = len(segs), len(order)
    X, bend0 = {}, {}

    def bend(la, lb, k0, k1):                                      # a curve's sharpness at its start and its end, as logarithms
        return math.log(max(1 - k1, 0.03) * lb / (k0 * la) ** 2), math.log(max(1 - k0, 0.03) * la / (k1 * lb) ** 2)
    for i in order:
        x = segs[i]
        if len(x) == 4:
            c = _corner(x[0], info[i][0], x[3], info[i][1])
            if c:
                k = math.dist(x[0], x[1]) / c[0], math.dist(x[2], x[3]) / c[1]
                if 0.1 < min(k) and max(k) < 0.98:
                    X[i], bend0[i] = k, bend(*c, *k)
    # What may slide: the point between order[u] and order[u + 1], known by u.
    free = {}
    for u in range(N):
        i, j = order[u], order[(u + 1) % N]
        if not smooth(info[i][1], info[j][0]) or not (i in X or j in X):
            continue
        room = [0.3 * math.dist(*segs[g]) for g in (i, j) if len(segs[g]) == 2]
        if all(g in X or len(segs[g]) == 2 for g in (i, j)) and not (room and min(room) < 15):
            free[u] = min(room + [0.22 * min(_corner(segs[g][0], info[g][0], segs[g][3], info[g][1])) for g in (i, j) if g in X])
    T, K = dict.fromkeys(free, 0.0), dict.fromkeys(X, 0.0)

    def ends(v):
        """Curve order[v]'s ends, slid."""
        i = order[v]
        p, q, (a, b) = at[i], at[(i + 1) % n], info[i][:2]
        s, t = T.get((v - 1) % N, 0), T.get(v, 0)
        return (p[0] + a[0] * s, p[1] + a[1] * s), (q[0] + b[0] * t, q[1] + b[1] * t)
    cols = {("t", u): c for c, u in enumerate(free)}
    cols |= {("k", i): len(free) + c for c, i in enumerate(X)}
    for _ in range(4 if X else 0):
        rows, rhs, lin = [], [], {}
        for v, i in enumerate(order):
            if i not in X:
                continue
            (p, q), (a, b, _, _, (mid, w, dm, _, _)) = ends(v), info[i]
            c = _corner(p, a, q, b)
            if not c:
                continue
            la, lb = c
            k0, k1 = (min(0.95, max(0.2, k + K[i])) for k in X[i])
            o = (w[1], -w[0])
            dot = lambda d: d[0] * o[0] + d[1] * o[1]
            m = [(p[z] + q[z] + 0.75 * (a[z] * la * k0 - b[z] * lb * k1)) / 2 for z in (0, 1)]
            row = np.zeros(len(cols))
            before, after = cols.get(("t", (v - 1) % N)), cols.get(("t", v))
            if before is not None:
                row[before] += (4 - 3 * k0) / 8 * dot(a)
            if after is not None:
                row[after] += (4 - 3 * k1) / 8 * dot(b)
            row[cols["k", i]] = 0.375 * (la * dot(a) - lb * dot(b))
            rows.append(row)
            rhs.append(dot((mid[0] - m[0], mid[1] - m[1])) + dm)
            s, e = np.zeros(len(cols)), np.zeros(len(cols))        # how its sharpness at the start and at the end follow
            if before is not None:
                s[before], e[before] = 2 / la, -1 / la
            if after is not None:
                s[after], e[after] = 1 / lb, -2 / lb
            s[cols["k", i]], e[cols["k", i]] = -2 / k0 - 1 / max(1 - k1, 0.05), -2 / k1 - 1 / max(1 - k0, 0.05)
            now = bend(la, lb, k0, k1)
            lin[i] = s, now[0] - bend0[i][0], e, now[1] - bend0[i][1]
        for u in free:
            i, j = order[u], order[(u + 1) % N]
            if i in lin and j in lin:
                turn = [info[g][0][0] * info[g][1][1] - info[g][0][1] * info[g][1][0] for g in (i, j)]
                if turn[0] * turn[1] > 0:                          # not where an s turns the other way
                    rows.append(EVEN * (lin[i][2] - lin[j][0]))
                    rhs.append(EVEN * (lin[j][1] - lin[i][3]))
        now = [T[u] for u in free] + [K[i] for i in X]
        for (kind, _), c in cols.items():
            row = np.zeros(len(cols))
            row[c] = hold if kind == "t" else 8.0
            rows.append(row)
            rhs.append(-row[c] * now[c])
        d = np.linalg.lstsq(np.array(rows), np.array(rhs), rcond=None)[0]
        for (kind, g), c in cols.items():
            if kind == "t":
                T[g] = max(-free[g], min(free[g], T[g] + d[c]))
            else:
                K[g] = max(-0.12, min(0.12, K[g] + d[c]))
    new, spot = [None] * n, list(at)
    for u, t in T.items():
        i, j = order[u], order[(u + 1) % N]
        h = info[i][1]
        for g in range(i, j if j > i else j + n):
            v = (g + 1) % n
            spot[v] = (at[v][0] + h[0] * t, at[v][1] + h[1] * t)
    for i, x in enumerate(segs):
        p, q = spot[i], spot[(i + 1) % n]
        if len(x) == 2:
            new[i] = (p, q)
            continue
        h0, h1 = ((x[1][0] - x[0][0], x[1][1] - x[0][1]), (x[2][0] - x[3][0], x[2][1] - x[3][1]))
        f = g = 1.0
        if info[i]:
            a, b = info[i][:2]
            c = _corner(p, a, q, b) if i in X else None
            if c:
                f, g = ((min(0.95, max(0.2, k + K[i])) * l) / math.hypot(*h) for k, l, h in zip(X[i], c, (h0, h1)))
            elif info[i][4]:
                mid, v, dm = info[i][4][:3]
                o = (v[1], -v[0])
                reach = 0.375 * ((h0[0] + h1[0]) * o[0] + (h0[1] + h1[1]) * o[1])
                want = (mid[0] - (p[0] + q[0]) / 2) * o[0] + (mid[1] - (p[1] + q[1]) / 2) * o[1] + dm
                if abs(reach) > 6:
                    f = g = max(0.72, min(1.3, want / reach))
        new[i] = (p, (p[0] + h0[0] * f, p[1] + h0[1] * f), (q[0] + h1[0] * g, q[1] + h1[1] * g), q)
    return new


# ---------------------------------------------------------------- 5. lean
def _root(s):
    """Where a cubic's x turns, nearest its start, or None."""
    a, b, c, d = (p[0] for p in s)
    A, B, C = d - 3 * c + 3 * b - a, 2 * (c - 2 * b + a), b - a
    rs = np.roots([A, B, C]) if abs(A) > 1e-9 else np.roots([B, C])
    rs = sorted(r.real for r in np.atleast_1d(rs) if abs(r.imag) < 1e-9 and 0.01 < r.real < 0.6)
    return rs[0] if rs else None


def _one(s, r):
    """The cubic nearest to s followed by r, with their outer ends and headings, and how far off it is."""
    a, b = (np.array(p, float) for p in (s[0], r[-1]))
    u, v = np.array(_head(s)), -np.array(_head(r, True))
    P = np.concatenate([_curve(s, 24), _curve(r, 12)[1:]])
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    t = L / L[-1]
    for _ in range(12):
        w = 1 - t
        b1, b2 = 3 * w * w * t, 3 * w * t * t
        R = P - np.outer(w ** 3 + b1, a) - np.outer(t ** 3 + b2, b)
        M = np.array([[(b1 * b1).sum(), (b1 * b2).sum() * (u @ v)], [(b1 * b2).sum() * (u @ v), (b2 * b2).sum()]])
        x, y = np.linalg.solve(M, [(b1 * (R @ u)).sum(), (b2 * (R @ v)).sum()])
        c, d = a + u * x, b + v * y
        w = w[:, None]
        T = t[:, None]
        F = a * w ** 3 + 3 * c * w * w * T + 3 * d * w * T * T + b * T ** 3
        D = 3 * ((c - a) * w * w + 2 * (d - c) * w * T + (b - d) * T * T)
        t = np.clip(t + ((P - F) * D).sum(1) / np.maximum((D * D).sum(1), 1e-9), 0, 1)
    return (tuple(map(float, a)), tuple(map(float, c)), tuple(map(float, d)), tuple(map(float, b))), float(np.hypot(*(P - F).T).max()), min(x, y)


def _turned(p, q):
    """The two curves p and q meeting smoothly on a slanted side, met instead where the side reaches furthest, and whether
    that lies on p: or None, where they meet nowhere near an upright or one curve could not do the work of the two."""
    a, b = _head(p, True), _head(q)
    if min(math.dist(p[0], p[3]), math.dist(q[0], q[3])) < 8 or a[0] * b[0] + a[1] * b[1] < 0.9998 or not 0.08 < abs(a[0]) < 0.25:
        return None
    r, back = _root(q), False
    if r is None:
        p, q, back = q[::-1], p[::-1], True
        r = _root(q)
    if r is None:
        return None
    first = _split(q, r)
    rest = _split(q[::-1], 1 - r)[::-1]
    e = first[-1]
    first = (first[0], first[1], (e[0], first[2][1]), e)           # exactly upright there
    rest = (e, (e[0], rest[1][1]), *rest[2:])
    one, off, short = _one(p, first)
    if off > 1.2 or short < 2:                                     # one curve cannot do it well: the point stays, some 40 units off
        return None
    return (rest[::-1], one[::-1], back) if back else (one, rest, back)


def extremes(*cons):
    """The masters' slanted contours with the point on each curved side moved round to where the side now reaches furthest.
    The first two, the design's own weights, settle together which points move; the others follow where they can."""
    S = [_segs(c) for c in cons]
    shut = len(S[0]) > 2 and all(math.dist(*s[-1]) < 0.01 for s in S[:2])  # the last op comes back to the first point by itself
    if shut:
        for s in S:
            s.pop()
            s[-1] = (*s[-1][:-1], s[0][0])
    n = len(S[0])
    for j in range(n):
        i = (j - 1) % n
        if any(len(s[i]) != 4 or len(s[j]) != 4 for s in S):
            continue
        new = [_turned(s[i], s[j]) for s in S[:2]]
        if None in new or len({x[2] for x in new}) > 1:
            continue
        for s, x in zip(S, new + [_turned(s[i], s[j]) for s in S[2:]]):
            if x and x[2] == new[0][2]:
                s[i], s[j] = x[:2]
    return [[("M", s[0][0])] + [("L", x[1]) if len(x) == 2 else ("C", *x[1:]) for x in (s if shut else s[:-1])] for s in S]


# ---------------------------------------------------------------- the design
def share(g):
    """How much of the slant a glyph takes."""
    b = g.split(".")[0] or g
    return 0.0 if b in UPRIGHT else 0.5 if b in HALF else 1.0


def design(d):
    """(the italic as forge.font.Design; the same before its slant, to be measured; its numbers; its angle)."""
    from forge import latin, sets, signs, space
    e, angle, long_f = settings(d)
    t = math.tan(math.radians(angle))
    s = font.Design()
    s.dna, s.missing, s.Ms = e, [], dna.masters(e)
    for m, upright in zip(s.Ms, dna.masters(d)):
        m.line = upright.line                                      # a family has one underline (22 Dec 2026: the italic's was 1 or 2 units thinner)
    s.Gs = [letters.glyphs(m) for m in s.Ms]
    for m, G in zip(s.Ms, s.Gs):
        redrawn(m, G, long_f)
        signs.signs(m, G)
        latin.accented(m, G)
        sets.sets(m, G)
        for x in G.values():
            x.cons = ease(x.cons, m.ease)
    forms.flared(s.Ms, s.Gs)
    for m, G in zip(s.Ms, s.Gs):
        fix = Balance(m, t)
        for g, x in G.items():
            k = share(g)
            if k == 1:
                x.cons = fix.glyph(x.cons)
            elif x.cons:                                           # leaned back about its own middle, for the slant to undo
                ys = [p[1] for c in x.cons for o in c for p in o[1:]]
                x.cons = [slanted(c, -math.degrees(math.atan(t * (1 - k))), (min(ys) + max(ys)) / 2) for c in x.cons]
    soften(s.Ms, s.Gs)
    space.space(s.Ms, s.Gs)
    s.kern = space.kern(s.Ms, s.Gs)
    for G in s.Gs:
        for ext, long in (("sups", "superior"), ("subs", "inferior")):
            for g in [g for g in G if g.endswith("." + ext) and g[:-5] + long in G]:
                del G[g]
    s.anchors = [latin.anchors(m, G) for m, G in zip(s.Ms, s.Gs)]
    sets.fit(s)
    for m, G in zip(s.Ms, s.Gs):
        G[".notdef"] = font.notdef(m)
    font.same(s.Gs)
    s.names = [".notdef", "space"] + [g for g in s.Gs[0] if g not in (".notdef", "space")]
    s.shift = [{g: 0 if x.lsb is None else x.lsb - x.x0 for g, x in G.items()} for G in s.Gs]
    it = copy.copy(s)
    it.pivot = s.Ms[0].X / 2
    it.Gs = [{g: copy.copy(x) for g, x in G.items()} for G in s.Gs]
    for g in s.names:
        if g != ".notdef":
            every = [[slanted(c, angle, it.pivot) for c in G[g].cons] for G in s.Gs]
            done = [extremes(*c) for c in zip(*every)]
            for i, G in enumerate(it.Gs):
                G[g].cons = [c[i] for c in done]
    it.anchors = [{g: {k: (x + (y - it.pivot) * t, y) for k, (x, y) in a.items()} for g, a in A.items()} for A in s.anchors]
    return it, s, e, angle


# ---------------------------------------------------------------- tables
STYLES = {"Italic" if n == "Regular" else f"{n} Italic": w for n, w in font.WEIGHTS.items()}


def _stat(f, ital):
    """Weight and italic, so that a menu can go from either file to the other."""
    from fontTools.otlLib.builder import buildStatTable
    buildStatTable(f, [
        dict(tag="wght", name="Weight", ordering=0, values=[
            dict(value=w, name=n, flags=2 if w == 400 else 0, **({"linkedValue": 700} if w == 400 else {})) for n, w in font.WEIGHTS.items()]),
        dict(tag="ital", name="Italic", ordering=1, values=[
            dict(value=1, name="Italic") if ital else dict(value=0, name="Roman", flags=2, linkedValue=1)])], elidedFallbackName=2, macNames=False)


def _heights(f, up, down):
    f["hhea"].ascent, f["hhea"].descent = up, -down
    o = f["OS/2"]
    o.sTypoAscender, o.sTypoDescender, o.usWinAscent, o.usWinDescent = up, -down, up, down


def variable(s, angle):
    """The italic variable font, named and linked as its upright's italic."""
    f = font.variable(s)
    name, t = f["name"], math.tan(math.radians(angle))
    fam = s.dna["name"].strip()
    ps = re.sub(r"[^A-Za-z0-9]", "", unicodedata.normalize("NFKD", fam))
    put = lambda i, v: name.setName(v, i, 3, 1, 0x409)
    put(2, "Italic")
    put(3, re.sub(r"-Regular$", "-Italic", name.getDebugName(3)))
    put(4, f"{fam} Italic")
    put(6, f"{ps}-Italic")
    put(25, f"{ps}Italic")
    for x, (style, w) in zip(f["fvar"].instances, STYLES.items()):
        x.subfamilyNameID = 2 if w == 400 else name.addMultilingualName({"en": style}, ttFont=f, windows=True, mac=False)
        x.postscriptNameID = 6 if w == 400 else name.addMultilingualName({"en": f"{ps}-{style.replace(' ', '')}"}, ttFont=f, windows=True, mac=False)
    _stat(f, True)
    name.removeUnusedNames(f)
    o = f["OS/2"]
    o.fsSelection = o.fsSelection & ~(1 << 6) | 1
    o.panose.bLetterForm = 9
    o.ySubscriptXOffset, o.ySuperscriptXOffset = round(-o.ySubscriptYOffset * t), round(o.ySuperscriptYOffset * t)
    f["head"].macStyle |= 2
    f["post"].italicAngle = -float(angle)
    h = f["hhea"]
    h.caretSlopeRise, h.caretSlopeRun, h.caretOffset = font.EM, round(font.EM * t), round(-s.pivot * font.SCALE * t)
    return f


def check(ttf, twin, e):
    """The plain checks. What is measured level by level is measured on the letters before their slant."""
    from forge import check as C
    bad = C.check(twin, e)
    R = C.Report()
    face, shape = C.Face(ttf), C.Shaper(ttf)
    for part in (C.characters, C.masters, C.kinks, C.slivers, C.metrics):
        part(face, R)
    C.works(face, shape, R)
    f = face.font
    if not (f["OS/2"].fsSelection & 1 and f["head"].macStyle & 2 and f["post"].italicAngle < 0 and f["hhea"].caretSlopeRun > 0):
        R.add("the font does not say it is an italic")
    return bad + [f"slanted: {x}" for x in R.done() if x not in bad]


def make(path, out_dir=None, woff2=True, checked=True):
    """Builds a design file's italic, and its upright if that is not there or older. Gives {"ttf", "woff2", "upright", "design", "bad"}."""
    from fontTools.ttLib import TTFont
    d = path if isinstance(path, dict) else dna.load(path)
    plain = {k: v for k, v in d.items() if k != "italic"}
    out_dir = out_dir or os.path.join("build", "forge", font.slug(d))
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, re.sub(r"[^A-Za-z0-9]", "", d["name"]) or "Font")
    up, out = f"{base}[wght].ttf", {"ttf": f"{base}-Italic[wght].ttf"}
    if isinstance(path, dict) or not os.path.exists(up) or os.path.getmtime(up) < os.path.getmtime(path):
        font.make(plain, out_dir, woff2=woff2)
    s, flat, e, angle = design(d)
    f, u = variable(s, angle), TTFont(up, recalcTimestamp=False)
    # The two are one family: the same line height, and each names the other's place on the italic axis.
    tall = [max(a, b) for a, b in ((f["hhea"].ascent, u["hhea"].ascent), (-f["hhea"].descent, -u["hhea"].descent))]
    for x, ital in ((f, True), (u, False)):
        _heights(x, *tall)
        if not ital:
            _stat(x, False)
            x["name"].removeUnusedNames(x)
    f.save(out["ttf"])
    u.save(up)
    if woff2:
        for p in (out["ttf"], up):
            x = TTFont(p, recalcTimestamp=False)
            x.flavor = "woff2"
            x.save(p[:-3] + "woff2")
        out["woff2"] = out["ttf"][:-3] + "woff2"
    out.update(upright=up, design=s, bad=[])
    if checked:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            twin = os.path.join(tmp, "twin.ttf")
            font.variable(flat).save(twin)
            out["bad"] = check(out["ttf"], twin, e)
    return out


def pair(upright, italic, out):
    """The picture to judge an italic by: beside its upright, large and in a paragraph."""
    from forge.proof import TEXT, Sheet
    s = Sheet(italic, tall=3000)
    u = Sheet(upright, tall=1)
    u.d, u.im = s.d, s.im
    s.y = 6

    def two(text, size, w, leads):
        for sheet, lead in zip((u, s), leads):
            sheet.y = s.y
            sheet.line(text, size, w, lead)
            s.y = sheet.y
    for w in (400, 700):
        two("abcdefghijklmnopqrstuvwxyz", 82, w, (1.12, 1.0))
        s.line("ABCDEFGHIJKLMNOPQRSTUVWXYZ &?!", 62, w, 1.22)
        s.line("0123456789 (a) [b] {c} $\u20ac\u00a3 % @ # \u00a7 1/2 \u201cQuote\u201d \u00abno\u00bb +\u2212\u00d7\u00f7=<> \u00a9\u00ae\u2122 20\u00b0 \u2192 *", 37, w, 1.36)
        s.line("\u00c0\u00c5\u00c7\u011e\u0141\u00d8\u0150\u0218\u017d\u00c6\u0152 \u00e0\u00e1\u00e2\u00e3\u00e4\u00e5\u00e7\u0119\u011f\u00ed\u00ef\u0142\u00f8\u0151\u0219\u0165\u017e\u00e6\u0153\u00f0\u00fe\u00df AVATAR To. fjord affix f\u201d f) fly", 41, w, 1.3)
        s.rule(18)
    for w in (300, 900):                                           # the two ends of the weight axis
        two("abcdefghijklmnopqrstuvwxyz", 62, w, (1.14, 1.0))
        s.line("ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789 &?$%@", 41, w, 1.28)
        s.rule(16)
    for w, t in (400, "Judge my six quick brown hives"), (700, "Harbour to lighthouse by night"):
        s.line(t, 74, w, 1.08)
    s.rule(26)
    y, half = s.y + 6, (s.wide - 100) // 2
    ends = [k.block(x, y, half, TEXT, 20, 400) for k, x in ((u, 30), (s, 70 + half))]
    ends = [k.block(x, max(ends) + 10, half, TEXT.split(" The answers")[0], 16, 700) for k, x in ((u, 30), (s, 70 + half))]
    s.y = max(ends) + 12
    for w in (400, 700):                                           # the two mixed on one line
        s.y += 52
        x, bits = 30, ((u, "The review of "), (s, "Every Other Tuesday (1851), "), (u, "he said, was "), (s, "very"), (u, " long; nobody "), (s, "finished"), (u, " it."))
        size = min(40, 40 * (s.wide - 60) / sum(k.width(text, 40, w) for k, text in bits))
        for k, text in bits:
            k.text(x, s.y, text, size, w)
            x += k.width(text, size, w)
    return s.save(out)


def command(paths, bakery=False):
    """python -m forge italic: 1 when a check fails. bakery: fontbakery reads the upright and the italic as the pair they are."""
    import sys
    import time
    worst = 0
    for path in paths:
        t = time.time()
        try:
            o = make(path)
        except (ValueError, KeyError) as e:
            sys.exit(f"{path}: {e}")
        if bakery:
            from forge import check as C
            o["bad"] += C.bakery(o["upright"], o["ttf"])
        img = pair(o["upright"], o["ttf"], os.path.join(os.path.dirname(o["ttf"]), "italic.png"))
        s = o["design"]
        print(f"{s.dna['name']} Italic: {len(s.names)} glyphs, {len(s.kern['pairs'])} kerning pairs (made and checked in {time.time() - t:.1f} s)\n  {o['ttf']}  {img}")
        for x in o["bad"]:
            print("  - " + x)
        print("  every check passes" if not o["bad"] else f"  {len(o['bad'])} kinds of problem")
        worst = max(worst, bool(o["bad"]))
    return int(worst)
