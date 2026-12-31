"""More ways to draw the letters people know a typeface by, beside the plain ones in forge.letters.

redraw(m, put, out, p, limb) runs once the plain letters are drawn and draws again those the design asks for in another
form. Widths are read from the plain letters, so these follow whatever is decided there.
"""
import math

import numpy as np

from forge.core import N, _at, add, area, moved, rect, slab, stroke, unit


def redraw(m, put, out, p, limb):
    """p: the lowercase's pen; limb: a slanted stroke with its ends thinned where the design is notched."""
    F, n, X, C, ov, V, H, hv, hh = m.form, m.n, m.X, m.C, m.ov, p.V, p.H, p.hv, p.hh
    P = type(p)(m, m.CV, m.CH, m.J * 1.05)                         # the capitals' pen
    fig = type(p)(m, (m.V + m.CV) / 2, (m.H + m.CH) / 2, m.J)      # the figures' pen
    wide = lambda g: out[g].x1
    if F["Q"] == "wave":
        O = wide("O")
        put("Q", "oo", 0, O, P.ring(0, -ov, O, C + ov), wave(m, P, O))
    if F["R"] == "curved":                                         # its leg turns down out of the bowl's foot
        w, y = wide("R") / 1.02, m.mid(0.455)
        # The leg leans out 11 degrees at every weight and ends a little past the bowl; its turn is long, a third of the height. It used to
        # stand: at 5 degrees and at 7 it read as stiff, with a slot beside it in a Bold (panel, twice on 22 Dec 2026).
        t, slope = P.V * 0.95, math.tan(math.radians(11))
        x = w * 1.03 - t / 2 / math.cos(math.radians(11))          # its middle on the line
        put("R", "sd", 0, w * 1.03, out["R"].cons[:-1], stroke([N(w * 0.34, y, 0, P.H), N(x - (y - C * 0.33) * slope, y - C * 0.33, 281, t), N(x + C * 0.05 * slope, -C * 0.05, 281, t, True)], m.k, m.ki, end=((0, 0), 0)))
    if F["I"] == "serif":
        s, h = n * 0.20, P.H * 0.95                                # how far its bars reach out, and their weight
        w = P.V + 2 * s
        put("I", "xx", 0, w, P.stem(s, 0, C), rect(0, 0, w, h), rect(0, C - h, w, C))
    if F["a"] == "tailed":
        a = out["a"]
        lift = [[(o[0], *((x, X * 0.40 if y < 1 and x > a.x1 * 0.5 else y) for x, y in o[1:])) for o in a.cons[0]]]
        far = a.x1 + n * (0.165 + 0.0010 * m.cut)                  # with a turn as wide: shorter and tighter, it was a tick, a leftover (panel, 22 Dec 2026)
        put("a", "ox", 0, far, lift, a.cons[1:], heel(m, p, a.x1 - hv, X * 0.45, far))
    if F["G"] == "open":
        w = wide("G")
        y = C * (0.435 + (m.waist - 0.5) * 0.5)                    # the top of its bar
        lack = max(C * 0.13 - (y - 2 * P.H + ov), 0)               # as under the plain G's: a Black's bar all but met its foot (31 Dec 2026)
        bar = P.H - min(lack * 0.55, P.H * 0.22)
        y += min(lack - P.H + bar, C * 0.045)
        r = [(w / 2, P.ry(C + 2 * ov))] * 4
        side = r[0][1] - ov                                        # where its curve turns straight: a cut a hair above would land there
        y = side + 5.2 if 0 < y - side < 5.2 else y
        q = P.RV / 2
        far = max(w * 0.46 - 2 * q, min((w - 4 * q) * 0.55, C * 0.11))      # how far its bar stands into the white: over half of a narrow one, or it is a small step on the side, not a bar (panel, 26 Dec 2026)
        put("G", "ox", 0, w, P.tube([(w - q, C / 2), (w - q, C + ov - P.hh), (q, C + ov - P.hh), (q, P.hh - ov), (w - q, P.hh - ov), (w - q, C / 2)],
                                    [P.V, P.H, P.V, P.H, P.V], r, start=(C + ov - P.reach(C + 2 * ov, 0.33, 0.14), m.cut, C * 0.07), end=((w, y), 0)), rect(w - 2 * q - far, y - bar, w - q, y))
    if F["seven"] != "plain":
        seven(m, put, out, fig)
    for g, h, t in ("w", X, m.D * 0.93), ("W", C, m.D * 1.05 * 0.92):
        if F[g] == "cross":
            w = max(wide(g) * 1.06, (2.3 * t + 40) / 0.464)        # room for a white between the tops of its strokes
            put(g, "dd", 0, w, *crossed(m, limb, w, h, t))
    if F["amp"] != "loop":
        (et if F["amp"] == "et" else unclosed)(m, put, wide("ampersand"), fig)


def pen(m):
    """pen(dx, dy): what a slanted stroke's thickness is multiplied by. Where the design has stress, a stroke that falls
    from left to right is heavier and one that rises lighter, as a broad pen leaves them: the more so the more stress
    there is and the thinner H is against V. (With H over V it is the other way round.)"""
    c = min(max(m.stress / 20 * (1 - m.H / m.V), -0.25), 0.42)

    def factor(dx, dy, much=1.0):
        a = math.degrees(math.atan2(abs(dy), abs(dx)))
        s = c * much * min(max((a - 25) / 20, 0), 1) * min(max((90 - a) / 20, 0), 1)       # not a bar that slants a little, nor a stem
        return 1 - 0.85 * s if dx * dy > 0 else 1 + 0.35 * s        # a rising stroke gives up more than a falling one gains: two of them meet in most of these letters
    return factor


# ---------------------------------------------------------------- tails, legs and feet
def wave(m, P, O):
    """A Q's tail that leaves the bowl's foot and lies under it, rising a little at its end."""
    C, t = m.C, P.H * 0.45 + P.V * 0.45
    return stroke([N(O * 0.40, P.H * 0.50, -52, t * 0.72), N(O * 0.76, -C * 0.135, -4, t), N(O * (1.07 - 0.08 * m.heavy), -C * 0.105, 17, t * 0.80)], 0.56)


def heel(m, p, x, y, x1):
    """The foot of a tailed a: the stem turns out into it, then it ends level, or comes up a little where ends are cut by a pen."""
    h = min(p.H * 0.92 + p.V * 0.05, m.X * 0.10 + p.V * 0.17)      # it stays a tail in a Bold and a Black, where a stroke as thick as the rest is a block (panel, 22 Dec 2026)
    yb = h / 2 - m.ov
    up = 0.6 * m.cut                                               # degrees: cut level all the same, it was a clipped stub (panel, 22 Dec 2026)
    ax, ex = x + (x1 - x) * (0.80 - 0.006 * m.cut), x1 + math.sin(math.radians(up)) * h / 2 + 2      # run on past x1, then cut there
    return stroke([N(x, y, 270, p.V), N(x, h + m.X * 0.165 - m.ov, 270, p.V, True), N(ax, yb, 0, h), N(ex, yb + (ex - ax) * math.tan(math.radians(up)) * 0.52, up, h)], m.k, m.ki, end=((x1, yb), 90 + up * 0.9))


# ---------------------------------------------------------------- 7, W and the ampersand
def seven(m, put, out, p):
    C, H, D, w = m.C, p.H, m.D, out["seven"].x1
    if m.form["seven"] == "bar":                                   # crossed, as many people write it
        xs = [q[0] for o in out["seven"].cons[1] for q in o[1:]]
        y = C * 0.43
        cx = min(xs) + (max(xs) - min(xs)) * 0.58
        put("seven", "xx", 0, w, out["seven"].cons, rect(cx - w * 0.31, y - H * 0.43, cx + w * 0.31, y + H * 0.43))
        return
    s = pen(m)(1, 2, 0.6)
    a, x0, x1 = D * 1.32 * s, w * 0.27, w * 0.27 + p.V * 1.02 * s   # its level width under the bar, and its foot
    y = C - H
    put("seven", "xx", 0, w, rect(0, y, w, C), [[("M", (x0, 0)), ("L", (x1, 0)), ("C", (x1 + p.V * 0.02, C * 0.30), (w - C * 0.17, C * 0.60), (w, y)), ("L", (w, C - H / 2)),
                                                ("L", (w - a, C - H / 2)), ("L", (w - a, y)), ("C", (w - a - C * 0.16, C * 0.56), (x0 + C * 0.005, C * 0.29), (x0, 0))]])


def crossed(m, limb, w, h, t):
    """w and W, the middle strokes run past each other up to the full height."""
    a, c, p = w * 0.262, w / 2, pen(m)
    q = t * 0.54
    d = t * 0.70 + w * 0.036                                       # from the middle to each inner stroke's top
    level = lambda dx, dy: t * p(dx, dy) * math.hypot(dx, dy) / h
    b, e = (a + abs(level(c + d - a, s * h) - level(q - a, s * h)) / 2 for s in (1, -1))      # the feet of a pair stand flush
    return limb(a, 0, q, h, t, 1), limb(b, 0, c + d, h, t, -1), limb(w - e, 0, c - d, h, t, 1), limb(w - a, 0, w - q, h, t, -1)


def slim(m, p):
    """An ampersand holds more strokes than any other sign: its strokes, thinner as they grow."""
    s = 1 - 0.0020 * max(p.V - 86, 0)
    return p.V * s, p.H * (1 + s) / 2, m.D * s


def et(m, put, w, p):
    """An E of two bowls whose foot runs up into a t; the E's middle arm is the t's bar."""
    C, ov = m.C, m.ov
    V, H, _ = slim(m, p)
    q = type(p)(m, V, H, m.J)
    hv, hh, w = V / 2, H / 2, w * 1.02
    y, x = C * 0.535, w * 0.80                                     # the bar, and the t's stem
    l, r = w * 0.075, max(w * 0.655, w * 0.075 + 2 * V + 70)       # the upper bowl's sides
    r1, r2 = q.ry(C + ov - y + hh), q.ry(y + hh + ov)
    put("ampersand", "ox", 0, w, q.tube([(r - hv, y), (r - hv, C + ov - hh), (l + hv, C + ov - hh), (l + hv, y), (w, y)], [V, H, V, H], [((r - l) / 2, r1)] * 3, start=(C + ov - q.reach(C, 0.24, 0.15), m.cut)),
        q.tube([(w * 0.46, y), (hv, y), (hv, hh - ov), (x, hh - ov), (x, C * 0.735)], [H, V, H, V], [(w * 0.40, r2), ((x + hv) / 2, r2), ((x + hv) / 2, r2)]))


def unclosed(m, put, w, p):
    """The loop with its head left open: one stroke over the head and down to the right, one bowl out of it."""
    C, ov = m.C, m.ov
    V, H, D = slim(m, p)
    hv, hh, w = V / 2, H / 2, w * 1.0
    l, r = w * 0.13, max(w * 0.70, w * 0.13 + 2 * V + 60)
    foot_, side = (w * 0.995 - D * 0.62, 0), (l + hv, C * 0.765)
    deg = math.degrees(math.atan2(0 - C * 0.60, foot_[0] - w * 0.27))
    top = C + ov
    end = top - p.reach(C, 0.20, 0.13)                             # where its head stops
    put("ampersand", "od", 0, w,
        stroke([N(r - hv, end - 36, 90, V), N((l + r) / 2, top - hh, 180, H), N(*side, 270, V), N(*add(foot_, (w * 0.27 - foot_[0], C * 0.60), 0.86), deg, D), N(*foot_, deg, D, True)], max(m.k * 0.97, 0.55),
               start=(end, m.cut), end=((0, 0), 0)),
        stroke([N(w * 0.27 + (foot_[0] - w * 0.27) * 0.125 + D * 0.12, C * 0.525, 200, H),      # it starts inside the other stroke, or a corner of it shows on the far side (31 Dec 2026)
                N(hv, C * 0.235, 270, V), N(w * 0.41, hh - ov, 0, H), N(w * 0.945 - hv * 0.8, C * 0.52, 82, V)], max(m.k * 0.97, 0.55), end=((0, C * 0.455), 0)))


# ---------------------------------------------------------------- flared ends
SPAN = 0.47          # a flare's length, share of its side: two of them make a stem waisted, with hardly a straight between
LONE = 0.94          # the same for a slanting side whose other end stays as it is: nearly all of it, or the legs of R, K and k and the arms of y ran straight, then bent near their ends (panel, 26 Dec 2026)
RUN = 0.30           # share of the x-height: a flare with less room than this is smaller in proportion
PLAIN = ("sups", "subs", "numr", "dnom")                           # figures too small to show one


def flared(Ms, Gs):
    """The free ends of upright and slanting strokes widen, their sides softly hollow: once, over the finished letters and
    figures of every master. The first master says which ends are free; all masters do the same, each with the room it has.
    A level stroke stays parallel. Most have one edge on a line, where it must stay, so they widened along the other
    alone: the bars of t, f, G, 2, 5 and 7 looked bent or damaged at poster size (panel, all three, 26 Dec 2026). Tried
    too: t and f widened along both edges were medieval crosses, at odds with their own level hooks and with the 7."""
    if not Ms[0].flare:
        return
    from forge.font import code
    import unicodedata
    was = {}
    for g, x in Gs[0].items():
        head, _, ext = g.partition(".")
        c = [code(h) for h in head.split("_")]                     # a joined pair (f_t) widens as its letters do: the one in "left" stood plain in every flared design (22 Dec 2026)
        if ext in PLAIN or not x.cons or not (g == "ampersand" or all(c) and all(unicodedata.category(chr(h)) in ("Lu", "Ll", "Nd") for h in c)):
            continue
        b = x.base if x.base in Gs[0] and x.base != g else g       # an accent stays as it is
        n = len(Gs[0][b].cons)
        old = [G[g].cons[:n] for G in Gs]
        if b == g or was.get(b, (None,))[0] != old:
            was[g] = old, _flare(old, Ms)
        new = was[g if b == g or g in was else b][1]
        for G, a, z in zip(Gs, old, new):
            edge = lambda cons, f: f(o[-1][0] for k in cons for o in k)
            G[g].x0 += (edge(z, min) - edge(a, min)) / 2           # the white is felt between the stems and between their feet
            G[g].x1 += (edge(z, max) - edge(a, max)) / 2
            G[g].cons = z + G[g].cons[n:]


def _segs(con):
    p = [o[-1] for o in con]
    return [(a, *o[1:]) for a, o in zip(p, con[1:])] + [(p[-1], p[0])]


def _winding(P, cons):
    """How many times contours go round each of the points P."""
    out = np.zeros(len(P), int)
    for con in cons:
        q = []
        for s in _segs(con):
            q += [_at(s, i / 8) for i in range(8)] if len(s) == 4 else [s[0]]
        a = np.array(q)
        b = np.roll(a, -1, 0)
        x, y = P[:, :1], P[:, 1:]
        side = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])
        out += ((a[:, 1] <= y) & (b[:, 1] > y) & (side > 0)).sum(1) - ((a[:, 1] > y) & (b[:, 1] <= y) & (side < 0)).sum(1)
    return out


def _way(p, q):
    n = math.dist(p, q) or 1
    return (q[0] - p[0]) / n, (q[1] - p[1]) / n


class _End:
    """A stroke's end in one master: edge e of a contour, seen from one of its corners (k: -1 its first, 1 its second)."""

    def __init__(s, segs, e, k, side=None):
        """side: which segment is its side, once the first master has said so."""
        n, i = len(segs), e if side is None else side
        while side is None:                                        # the nearest segment that is more than a stub
            i = (i + k) % n
            if max(math.dist(segs[i][0], p) for p in segs[i][1:]) > 12 or i == e:
                break
        s.i, s.line, a, b = i, len(segs[i]) == 2, *(segs[e] if k == -1 else segs[e][::-1])
        side = segs[i] if k == -1 else segs[i][::-1]               # towards the corner
        s.at, s.out, s.thick, s.long = a, _way(b, a), math.dist(a, b), math.dist(side[0], side[-1])
        s.d = _way(next((p for p in side[-2::-1] if math.dist(p, a) > 0.05), a), a)

    def run(s, others):
        """How far back from the corner its side lies bare."""
        t = np.linspace(0, 1, 41)[1:] * s.long
        z = s.out[0] * s.d[1] - s.out[1] * s.d[0]
        n = (s.d[1] * z, -s.d[0] * z)                              # square to the side, out of the ink
        spot = lambda t: np.stack([s.at[0] - s.d[0] * t + n[0] * 1.5, s.at[1] - s.d[1] * t + n[1] * 1.5], 1)
        hit = np.nonzero(_winding(spot(t), others))[0]
        if not len(hit):
            return s.long
        lo, hi = t[hit[0]] - t[0], t[hit[0]]
        for _ in range(5):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if _winding(spot(np.array([mid])), others)[0] else (mid, hi)
        return lo


def _flare(old, Ms):
    """One glyph's contours in every master, their free ends widened."""
    m, new = Ms[0], [[] for _ in Ms]
    least = 0.86 * min(m.V, m.H)                                   # thinner than any stroke of a letter: a bar through one, a mark
    for j, con in enumerate(old[0]):
        segs, other = _segs(con), [[c for i, c in enumerate(cons) if i != j] for cons in old]
        ends = {}
        for e, s in enumerate(segs):
            if len(s) != 2 or not least < math.dist(*s) < 1.9 * max(m.CV, m.CH) or area(con) < 0:
                continue
            a, b = _End(segs, e, -1), _End(segs, e, 1)
            turn = lambda u, v: u[0] * v[1] - u[1] * v[0]
            edge = _way(*s)
            if a.i == b.i or a.d[0] * b.d[0] + a.d[1] * b.d[1] < 0.75 or min(turn(a.d, edge), turn(edge, (-b.d[0], -b.d[1]))) < 0.4 or a.line != b.line or a.line and a.thick > 0.62 * min(a.long, b.long):
                continue
            # held: ink beside the corner, or the stroke carries on past it in another contour, or its side is covered at once. A
            # leaning stroke held at one corner widens at neither: the points of a narrow w, W and M grew to the left alone (26 Dec 2026)
            held = [_winding(np.array([[z.at[i] + (z.out[i] - z.d[i]) * w for i in (0, 1)] for w in (2, -2)]), other[0]).any() or z.line and z.run(other[0]) < 0.10 * m.X for z in (a, b)]
            for k, z, shut, mate in (-1, a, *held), (1, b, *held[::-1]):
                level = abs(z.d[1]) < 0.02 and z.line              # a bar or an arm: parallel (see flared)
                if shut or level or mate and abs(z.d[0]) > 0.02:
                    continue
                side = segs[z.i]
                if z.line:
                    ends[e, k] = z.i, 1.0, abs(z.d[0]) > 0.02
                elif turn(_way(*side[:2]), _way(*side[2:])) < 0:   # a curved end: its hollow side alone
                    ends[e, k] = z.i, 0.8, False
        for q, (cons, M) in enumerate(zip(old, Ms)):
            new[q].append(_widened(_segs(cons[j]), ends, other[q], M) if ends else cons[j])
    return new


def _widened(segs, ends, other, m):
    """A contour with the corners in ends ({corner: (its side, how much, whether its side leans)}) moved out along their
    cuts. Each gains one curve, so the masters still match."""
    sides = [side for side, *_ in ends.values()]
    segs, more = [list(s) for s in segs], {}
    fine, fat = max(0, min(1, (86 - m.V) / 26)), max(0, min(1, (m.V - 86) / 64))      # 1 in a Light, 1 in a Bold: neither in a Regular
    found = {q: _End([tuple(s) for s in segs], *q, side) for q, (side, *_) in ends.items()}
    ys = [y for s in segs for _, y in (s[0], s[-1])]
    span = SPAN - 0.05 * fine                                      # of a side that widens at both ends, each
    # An upright side with one free end widens over as much as a whole stem of its height does (an arch's, less the overshoot),
    # or of an n's where it is short as a Y's: an n's right leg, its share taken of the straight under its arch, stood upright down to a sudden foot beside
    # its waisted left one (panel, 26 Dec 2026).
    share = {q: z.long * span if sides.count(z.i) > 1 else z.long * LONE if ends[q][2] else min(z.long * LONE, span * max(max(ys) - min(ys) - m.ov, m.X)) for q, z in found.items() if z.line}
    bare = {q: found[q].run(other) * 0.92 for q in share}
    for (e, k), (_, much, _) in ends.items():
        z = found[e, k]
        i, last = z.i, -1 if k == -1 else 0
        room = min(share[e, k], bare[e, k]) if z.line else z.long * 0.5 * min(max(z.long - 30, 0) / 40, 1)      # a stub of a curve would only kink
        # a Bold's widens a fifth less: on heavy stems it was a wedge beside plain rounds (panel, all three, 22 Dec 2026)
        far = min(m.flare, z.thick * 0.2) * (1 - fat / 5) * min(1, room / (RUN * m.X)) * much
        to = add(z.at, z.out, far)
        if z.line:
            # Both sides of a stroke widen over one length, the side that is bare for less already inside the stroke that covers it:
            # each from where it came free, the two sides of a leg or of an x's arm curved one after the other, and it bent (26 Dec 2026).
            room = min(share[e, k], share.get((e, -k), share[e, k]), max(bare[e, k], bare.get((e, -k), 0)))
            p = add(z.at, z.d, -room)
            # its offset grows nearly with the square of the way: nearer the cube it was a wedge set on the end of a stem (panel, all
            # three, 22 Dec 2026). In a Light it stays nearer the cube, and shorter: else a fine stem was 7 units over its own a fifth of the way up
            curve = [p, add(z.at, z.d, -room * 2 / 3), add(add(z.at, z.d, -room / 3), z.out, far * (0.30 - 0.13 * fine)), to]
            segs[i][last] = p
        else:
            to = to[0], min(max(to[1], min(ys)), max(ys))          # an r's arm ends close under the line, which it may not pass
            p, near = to, -2 if k == -1 else 1
            segs[i][last], segs[i][near] = to, add(segs[i][near], z.out, far * 0.35)
        g = i
        while (g - k) % len(segs) != e:                            # what little lies between the side and the end goes with the side
            g = (g - k) % len(segs)
            segs[g] = [p] * len(segs[g])
        segs[e][0 if k == -1 else 1] = to
        if not z.line:
            curve = [to] * 4
        more[e, k] = curve if k == -1 else curve[::-1]
    out = [("M", tuple(more[0, -1][0] if (0, -1) in more else segs[0][0]))]
    for e, s in enumerate(segs):
        for t in [more[e, -1]] if (e, -1) in more else []:
            out.append(("C", *t[1:]))
        out.append(("L" if len(s) == 2 else "C", *map(tuple, s[1:])))
        for t in [more[e, 1]] if (e, 1) in more else []:
            out.append(("C", *t[1:]))
    return out
