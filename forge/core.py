"""Strokes and shapes. A contour is a list of ops: ("M", p), ("L", p), ("C", h1, h2, p); points are (x, y).

Ink contours all run anticlockwise and may overlap; counters run clockwise. No function here branches on a
measured size, only on what it is asked for, so two masters always come out with the same structure.
"""
import math

MIN = 10          # units: the least a curve's inside keeps of its corner when a heavy stroke fills it
BITE = 68         # degrees: the least angle between an end's cut and its stroke; a sharper one leaves a thin blade


def unit(deg):
    return (math.cos(math.radians(deg)), math.sin(math.radians(deg)))


def add(p, d, t):
    return (p[0] + d[0] * t, p[1] + d[1] * t)


def meet(p, d, q, e):
    """Where the line from p along d meets the line from q along e; None if they run level with each other."""
    z = d[0] * e[1] - d[1] * e[0]
    if abs(z) < 1e-3:
        return None
    return add(p, d, ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / z)


def _pts(con):
    out = []
    for o in con:
        out += o[1:]
    return out


def area(con):
    p = [q for o in con for q in o[1:]]
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def flip(con):
    p = [o[-1] for o in con]
    out = [("M", p[-1])]
    for i in range(len(con) - 1, 0, -1):
        out.append((con[i][0], *reversed(con[i][1:-1]), p[i - 1]))
    return out


def wind(con, way=1):
    """Ink (way 1) anticlockwise, a counter (-1) clockwise."""
    return con if area(con) * way > 0 else flip(con)


def moved(con, dx=0, dy=0, sx=1, sy=1):
    """Scaled about the origin, then moved. A mirror (one negative scale) is wound back the right way."""
    out = [(o[0],) + tuple((x * sx + dx, y * sy + dy) for x, y in o[1:]) for o in con]
    return flip(out) if sx * sy < 0 else out


def turned(cons, cx, cy):
    """Half a turn about (cx, cy)."""
    return [moved(c, 2 * cx, 2 * cy, -1, -1) for c in cons]


def slanted(con, deg, y0=0):
    t = math.tan(math.radians(deg))
    return [(o[0],) + tuple((x + (y - y0) * t, y) for x, y in o[1:]) for o in con]


def poly(*p):
    return wind([("M", p[0])] + [("L", q) for q in p[1:]])


def rect(x0, y0, x1, y1):
    return poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def oval(x0, y0, x1, y1, k=0.5523, way=1):
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    a, b = rx * k, ry * k
    return wind([("M", (x1, cy)), ("C", (x1, cy + b), (cx + a, y1), (cx, y1)), ("C", (cx - a, y1), (x0, cy + b), (x0, cy)),
                 ("C", (x0, cy - b), (cx - a, y0), (cx, y0)), ("C", (cx + a, y0), (x1, cy - b), (x1, cy))], way)


def slab(p, q, w, cp=None, cq=None):
    """A straight stroke w thick from p to q, each end cut along the direction given (default: square)."""
    d = (q[0] - p[0], q[1] - p[1])
    n = math.hypot(*d)
    d = (d[0] / n, d[1] / n)
    m = (-d[1], d[0])
    a, b = add(p, m, w / 2), add(p, m, -w / 2)
    cp, cq = cp or m, cq or m
    return poly(meet(a, d, p, cp), meet(b, d, p, cp), meet(b, d, q, cq), meet(a, d, q, cq))


def diag(x0, y0, x1, y1, w):
    """A slanted stroke w thick between two levels, cut level; x0 and x1 are its middle."""
    return slab((x0, y0), (x1, y1), w, (1, 0), (1, 0))


def across(w, dx, dy):
    """The level width of a stroke w thick that rises dy while its box is dx wide (a z's diagonal)."""
    q = max(dy * dy - w * w, 0.6 * w * w)                          # hardly any room to rise: as if there were a little more
    return min((math.sqrt(w ** 4 * dx * dx + q * w * w * (dx * dx + dy * dy)) - w * w * dx) / q, dx * 0.9)


def _split(s, t):
    """A cubic's part before t."""
    a, b, c, d = s
    f = lambda p, q: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    ab, bc, cd = f(a, b), f(b, c), f(c, d)
    abc, bcd = f(ab, bc), f(bc, cd)
    return a, ab, abc, f(abc, bcd)


def reached(con, p, d):
    """How far from p, going along d, the outline of a contour is first met: 0 if it is not."""
    at, far = con[0][-1], []
    for o in con[1:] + con[:1]:
        s = (at, *o[1:])
        P = [_at(s, i / 48) for i in range(49)] if len(s) == 4 else list(s)
        S = [(q[0] - p[0]) * d[1] - (q[1] - p[1]) * d[0] for q in P]
        for a, b, u, v in zip(P, P[1:], S, S[1:]):
            if u * v <= 0 and u != v:
                x = [m + (n - m) * u / (u - v) for m, n in zip(a, b)]
                far.append((x[0] - p[0]) * d[0] + (x[1] - p[1]) * d[1])
        at = o[-1]
    return min((x for x in far if x > 0), default=0)


def _side(p, d):
    return lambda q: (q[0] - p[0]) * d[1] - (q[1] - p[1]) * d[0]


def _trim(segs, cut):
    """A side's segments up to where the cut line crosses it, looked for from the end back. What is cut off stays
    as segments of no length, so two masters whose cuts land on different segments still match."""
    kept = _upto(segs, cut)
    e = kept[-1][-1]
    if len(kept[-1]) == 2 and len(kept) > 1 and math.dist(*kept[-1]) < 5:
        kept = kept[:-1]
    n = len(kept)
    if n < len(segs) and len(kept[-1]) == 4 and len(segs[n]) == 2:   # the other weight may stop on the straight after this curve: give it one
        kept = kept[:-1] + _tail(kept[-1])
    elif math.dist(kept[-1][-1], e) > 0:
        kept = segs[:n] + [(segs[n][0], e)]
    return kept + [(e,) * len(s) for s in segs[len(kept):]]


TAIL = 5                                                           # the straight a curved end closes with, where the other weight's may stop on one


def _tail(s):
    """A curve whose last few units are made a straight, smoothly joined."""
    e = s[-1]
    a, b, c, d = _cut(s, min(TAIL, math.dist(s[0], e) * 0.2))
    n = math.dist(d, e)
    return [(a, b, add(d, (d[0] - e[0], d[1] - e[1]), math.dist(c, d) / n) if n > 0.1 else c, d), (d, e)]


def _upto(segs, cut):
    f = _side(*cut)
    for i in range(len(segs) - 1, -1, -1):
        s = segs[i]
        if len(s) == 2:
            a, b = f(s[0]), f(s[1])
            if a * b <= 0 and a != b:
                t = a / (a - b)
                return segs[:i] + [(s[0], (s[0][0] + (s[1][0] - s[0][0]) * t, s[0][1] + (s[1][1] - s[0][1]) * t))]
        else:
            n, prev = 48, f(s[3])
            for j in range(n - 1, -1, -1):
                now = f(_split(s, j / n)[3])
                if now * prev <= 0:
                    lo, hi = j / n, (j + 1) / n
                    flo = now
                    for _ in range(30):
                        m = (lo + hi) / 2
                        v = f(_split(s, m)[3])
                        lo, hi, flo = (m, hi, v) if v * flo > 0 else (lo, m, flo)
                    return segs[:i] + [_split(s, (lo + hi) / 2)]
                prev = now
    raise ValueError("a stroke's cut misses it")


def _at(s, t):
    if len(s) == 2:
        return tuple(a + (b - a) * t for a, b in zip(*s))
    return _split(s, t)[3]


def _across(A, B, cut):
    """The line an end is cut along, from the stroke's two sides."""
    if isinstance(cut[0], tuple):
        return cut[0], unit(cut[1])
    y, most, room = (*cut, 12)[:3]
    half = lambda d: d - 180 if d > 90 else d + 180 if d <= -90 else d
    prev, been = None, []
    for a, b in zip(reversed(A), reversed(B)):
        for j in range(64, -1, -1):
            p, q = _at(a, j / 64), _at(b, j / 64)
            now = (p[1] + q[1]) / 2 - y
            if prev and now * prev[0] <= 0:
                t = prev[0] / (prev[0] - now) if prev[0] != now else 0
                p, q = (tuple(u + (v - u) * t for u, v in zip(m, n)) for m, n in zip(prev[1:], (p, q)))
                spots = [((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, half(math.degrees(math.atan2(u[1] - v[1], u[0] - v[0])))) for u, v in [(p, q)] + been[::-1]]
                for o, n in zip(spots, spots[1:] + spots[-1:]):    # too sharp a cut: on along the stroke, and turned, a degree for every two units gone
                    c = max(-most, min(most, o[2]))
                    square = half(math.degrees(math.atan2(n[1] - o[1], n[0] - o[0])) + 90) if n is not o else o[2]
                    lack, gone = BITE - 90 + abs(half(square - c)), abs(o[1] - y)
                    if lack <= gone / 2 or gone >= room:
                        break
                c += math.copysign(max(lack, 0), half(square - c))
                y = o[1]
                if len(a) == len(b) == 2:                          # just past a curve: stop where it ends, as the other weight may
                    way = 1 if a[1][1] > a[0][1] else -1
                    u = max(a[0][1] * way, b[0][1] * way) * way + 0.05 * way
                    y = u if abs(y - u) < 24 else y
                return (o[0], y), unit(c)
            if prev:
                been.append(prev[1:])
            prev = now, p, q
    raise ValueError("a stroke's end lies past the stroke")


class N:
    """A stroke's node: centre, heading in degrees, thickness. line: the run arriving is straight.
    lean: how far (left side, right side) slide back or on along the heading, for slanted stress."""
    __slots__ = "p", "d", "w", "line", "lean"

    def __init__(s, x, y, deg, w, line=False, lean=(0, 0)):
        s.p, s.d, s.w, s.line, s.lean = (x, y), unit(deg), w, line, lean


def _halves(a, b, c, d, k):
    i = meet(a, b, c, d)
    if i is None:
        t = math.dist(a, c) / 2.6
        return add(a, b, t), add(c, d, -t)
    if isinstance(k, tuple):                                       # its own fullness where it leaves and where it arrives
        return tuple((p[0] + (i[0] - p[0]) * t, p[1] + (i[1] - p[1]) * t) for p, t in zip((a, c), k))
    z = math.acos(max(-1, min(1, b[0] * d[0] + b[1] * d[1])))       # k is for a quarter turn: a lesser turn takes longer handles
    k = min(k * 2.4142 * math.tan(z / 4) / math.tan(z / 2), 0.85) if 0.05 < z < math.pi / 2 else k
    return (a[0] + (i[0] - a[0]) * k, a[1] + (i[1] - a[1]) * k), (c[0] + (i[0] - c[0]) * k, c[1] + (i[1] - c[1]) * k)


def stroke(nodes, k, ki=None, start=None, end=None, closed=False, sink=0):
    """A stroke through its nodes. k: curve fullness, 0.5523 an ellipse, more is squarer; ki: the inside's; each one
    for all, or a list with one for the run that leaves each node, or a pair for that run's two ends (0 to 1, how far to where they meet).
    start, end: a cut across the stroke, else it ends square: a line (point, degrees), or (height, most degrees) for
    a curved end that stops where its middle is at that height, cut level or turned towards square to the stroke by
    up to so many degrees; one that would leave a blade goes on a little (a third number: how far it may) and turns more. closed: a bowl, two contours.
    sink: the end runs on straight down so far (a 2's neck into its foot)."""
    ki = ki or k
    n = len(nodes)
    sides = []
    for s in (1, -1):
        pts = [add(add(q.p, (-q.d[1] * s, q.d[0] * s), q.w / 2), q.d, q.lean[0 if s == 1 else 1]) for q in nodes]
        runs = [(i, (i + 1) % n) for i in range(n if closed else n - 1)]
        inner = {}
        for a, b in runs:                                          # a heavy stroke's inside keeps a small corner
            if nodes[b].line:
                continue
            z = nodes[a].d[0] * nodes[b].d[1] - nodes[a].d[1] * nodes[b].d[0]
            inner[a] = z * s > 0
            i = meet(pts[a], nodes[a].d, pts[b], nodes[b].d)
            if i is None or not inner[a]:
                continue
            for j, w in ((a, 1), (b, -1)):
                dj = nodes[j].d
                room = ((i[0] - pts[j][0]) * dj[0] + (i[1] - pts[j][1]) * dj[1]) * w
                if room < MIN:
                    pts[j] = add(i, dj, -w * MIN)
        if end and nodes[-1].line:                                 # a cut may slant past the end: run on to meet it
            pts[-1] = add(pts[-1], nodes[-1].d, nodes[-1].w * 1.5)
        if start and nodes[1].line:
            pts[0] = add(pts[0], nodes[0].d, -nodes[0].w * 1.5)
        segs = []
        for a, b in runs:
            if nodes[b].line:
                segs.append((pts[a], pts[b]))
            else:
                f = ki if inner[a] else k
                h, g = _halves(pts[a], nodes[a].d, pts[b], nodes[b].d, f[a] if isinstance(f, (list, tuple)) else f)
                segs.append((pts[a], h, g, pts[b]))
        sides.append(segs)
    back = lambda segs: [tuple(reversed(x)) for x in reversed(segs)]
    if end:
        cut = _across(*sides, end)
        sides = [_trim(x, cut) for x in sides]
    if start:
        sides = [back(x) for x in sides]
        cut = _across(*sides, start)
        sides = [back(_trim(x, cut)) for x in sides]

    def ops(segs):
        return [("L", x[1]) if len(x) == 2 else ("C", *x[1:]) for x in segs]
    L, R = sides
    if closed:
        cons = [[("M", x[0][0])] + ops(x) for x in (L, R)]
        big = max((0, 1), key=lambda i: abs(area(cons[i])))
        return [wind(cons[big]), wind(cons[1 - big], -1)]
    R = [tuple(reversed(x)) for x in reversed(R)]
    foot = [("L", (x, y - sink)) for x, y in (L[-1][-1], R[0][0])] if sink else []
    return [wind([("M", L[0][0])] + ops(L) + foot + [("L", R[0][0])] + ops(R))]


def tube(pts, w, R, k, ki=None, stress=0, shift=0, deep=0, **ends):
    """A stroke of level and upright runs with softened corners. w: each run's thickness; R: each corner's
    (width, height) outside, one for all or a list; (0, 0) is sharp. stress slides the inside of the level
    runs, tops left and bottoms right, as a slanted pen would; shift slides them to the right, one for all or a list. deep: how much
    further along its upright run a corner's inside goes, one for all or a list: a heavy stroke's inside stays open."""
    closed = ends.get("closed")
    n = len(pts)
    runs = [(pts[i], pts[(i + 1) % n]) for i in range(n if closed else n - 1)]
    deg = [0 if b[0] > a[0] else 180 if b[0] < a[0] else 90 if b[1] > a[1] else 270 for a, b in runs]
    for c, i in enumerate(range(n) if closed else range(1, n - 1)):      # a narrow counter has less room to slide in
        r, a, b = (R[c] if isinstance(R, list) else R)[0], (i - 1) % len(runs), i % len(runs)
        if r and stress:                                           # what the inside's top may slide is measured from where shift puts it
            right = 1 if (deg[a] == 0 or deg[b] == 180) else -1    # the corner's end of its level run
            stress = min(stress, max(0, r - w[b if deg[a] % 180 == 0 else a] - right * (shift[c] if isinstance(shift, list) else shift)) * 0.19)
    nodes = [] if closed else [N(*pts[0], deg[0], w[0])]
    cons = []
    for c, i in enumerate(range(n) if closed else range(1, n - 1)):
        a, b = (i - 1) % len(runs), i % len(runs)
        rx, ry = R[c] if isinstance(R, list) else R
        da, db = unit(deg[a]), unit(deg[b])
        if not rx:                                                 # sharp: the run overshoots by half the next stroke
            nodes.append(N(*add(pts[i], da, w[b] / 2), deg[a], w[a], True))
            cons += stroke(nodes, k, ki, start=ends.get("start") if not cons else None)
            nodes = [N(*add(pts[i], db, -w[a] / 2), deg[b], w[b])]
            continue
        la, lb = (rx, ry) if deg[a] % 180 == 0 else (ry, rx)
        left = da[0] * db[1] - da[1] * db[0] > 0
        dp = (deep[c] if isinstance(deep, list) else deep) * (-1 if deg[a] % 180 else 1)     # back along a run that arrives, on along one that leaves

        def lean(d, x):                                            # x: unit heading of a level run
            if d % 180:
                return (dp, 0) if left else (0, dp)
            if not (stress or shift):
                return (0, 0)
            under = (x[0] > 0) != left                             # the inside lies below: a top
            s = ((-stress if under else stress) + (shift[c] if isinstance(shift, list) else shift)) * x[0]
            return (s, 0) if left else (0, s)
        nodes.append(N(*add(pts[i], da, w[b] / 2 - la), deg[a], w[a], True, lean(deg[a], da)))
        nodes.append(N(*add(pts[i], db, lb - w[a] / 2), deg[b], w[b], False, lean(deg[b], db)))
    if closed:
        return stroke(nodes, k, ki, closed=True)
    nodes.append(N(*pts[-1], deg[-1], w[-1], True))
    return cons + stroke(nodes, k, ki, start=ends.get("start") if not cons else None, end=ends.get("end"))


def soften(Ms, Gs):
    """Every corner that turns outwards rounded to about the radius each master's soft gives. The outlines gain the same
    points at every weight. Changes the glyphs in place."""
    if not any(m.soft for m in Ms):
        return
    for g in Gs[0]:
        X = [G[g] for G in Gs]
        found = [[_corners(c, m.soft, _others(x.cons, k)) for k, c in enumerate(x.cons)] for x, m in zip(X, Ms)]
        for k in range(len(X[0].cons)):
            at = [f[k] for f in found]
            # hidden at every weight that has the corner: hidden at some only, it is rounded, or it would come and go in between
            shut = {i for i in set().union(*(f[1] for f in at)) if all(i in f[1] or not f[0][i] for f in at)}
            for x, m, (back, _) in zip(X, Ms, at):
                x.cons[k] = _soft(x.cons[k], [0.0 if i in shut else b for i, b in enumerate(back)])
            for x, c in zip(X, _agree([x.cons[k] for x in X], [m.soft for m in Ms])):
                x.cons[k] = c


def _agree(cons, r):
    """One rounded contour at every weight, joined smoothly between them too. The short straight a curved end closes with leans
    another way in each weight, and the weights between are smooth there only if it stands in one proportion to the curves on its
    two sides: with 5 units in one and 18 in the next the join had a kink of 8 degrees at Medium (28 Dec 2026). So a longer
    one gives length to its curve, and the corner's handle follows."""
    S = [[[a[-1], *b[1:]] for a, b in zip(c, c[1:])] for c in cons]
    real = [[i for i, s in enumerate(c) if max(math.dist(s[0], p) for p in s[1:]) > 0.3] for c in S]
    for i in range(len(S[0])):
        if len(S[0][i]) != 2 or not all(i in c for c in real):
            continue
        sides = {(c[c.index(i) - 1], c[(c.index(i) + 1) % len(c)]) for c in real}
        p, q = next(iter(sides))
        if len(sides) > 1 or len(S[0][p]) != 4 or len(S[0][q]) != 4 or any(abs(_turned(c[a], c[b])) > 0.03 for c in S for a, b in ((p, i), (i, q))):
            continue
        way = [_heading(c[i], False) for c in S]
        if not 0.1 < max(abs((a - b + math.pi) % (2 * math.pi) - math.pi) for a in way for b in way) < 2:
            continue
        chord = lambda c, j: math.dist(c[j][0], c[j][-1])
        ends = [all(chord(c, j) < 2.2 * x for c, x in zip(S, r)) for j in (p, q)]
        if ends[0] == ends[1]:                                     # neither is a corner, or both
            continue
        corner, curve, after = (p, q, False) if ends[0] else (q, p, True)
        was, bent = [list(c) for c in S], _bent(S, curve, i, corner, after)
        if max(bent) < 0.04:                                       # smooth enough as it is: 2.3 degrees
            continue
        most = 1.4 * min(chord(c, i) for c in S)
        for c in S:
            e = min(chord(c, i) - most, 0.4 * chord(c, curve))
            if e > 0:
                c[curve] = _reach(c[curve], after, e)
                v, j = c[curve][3 if after else 0], (curve if after else i) + 1
                c[i] = [v, c[i][1]] if after else [c[i][0], v]
                while j % len(c) != (i if after else curve):       # the points with no length between the two
                    c[j % len(c)] = [v] * len(c[j % len(c)])
                    j += 1
        held = [math.dist(*(c[corner][:2] if after else c[corner][2:])) for c in S]
        share = math.exp(sum(math.log(h / chord(c, i)) for h, c in zip(held, S)) / len(S))
        for c, h in zip(S, held):
            u, k = min(1.5 * h, max(0.6 * h, share * chord(c, i))) / h, c[corner]
            if after:
                c[corner] = [k[0], add(k[0], (k[1][0] - k[0][0], k[1][1] - k[0][1]), u), *k[2:]]
            else:
                c[corner] = [*k[:2], add(k[3], (k[2][0] - k[3][0], k[2][1] - k[3][1]), u), k[3]]
        now = _bent(S, curve, i, corner, after)
        if sum(now) > sum(bent) * 0.8 or max(now) > max(bent):
            S = was
    return [[c[0], *((o[0], *s[1:]) for o, s in zip(c[1:], d))] for c, d in zip(cons, S)]


def _bent(S, curve, i, corner, after):
    """How sharply, in radians, the weights half way between two masters turn at the ends of the straight i."""
    found = []
    for a, b in ((2, 0), (0, 1), (1, 3)) if len(S) == 4 else ((0, 1),):
        s, t, u = ([tuple((x + y) / 2 for x, y in zip(p, q)) for p, q in zip(S[a][j], S[b][j])] for j in ((curve, i, corner) if after else (corner, i, curve)))
        found += [abs(_turned(s, t)), abs(_turned(t, u))]
    return found


def _others(cons, k):
    """ink(p): whether another contour than the one numbered k covers the point p."""
    flat = []
    for c in cons[:k] + cons[k + 1:]:
        p, pts = c[0][-1], [c[0][-1]]
        for o in c[1:]:
            pts += [o[1]] if len(o) == 2 else [_at((p, *o[1:]), i / 6) for i in range(1, 7)]
            p = o[-1]
        xs, ys = zip(*pts)
        flat.append((min(xs), min(ys), max(xs), max(ys), pts))

    def ink(p):
        x, y = p
        n = 0
        for x0, y0, x1, y1, pts in flat:
            if x0 < x < x1 and y0 < y < y1:
                a = pts[-1]
                for b in pts:
                    if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
                        n += 1 if b[1] > a[1] else -1
                    a = b
        return n > 0
    return ink


def _cut(s, d, most=None):
    """A segment without its last d units (at most 0.45 of it, or most)."""
    whole = math.dist(s[0], s[-1])
    d = min(d, whole * 0.45 if most is None else most)
    if len(s) == 2 and most is not None:                           # the end of a stroke: both corners get the same share of it
        return (s[0], add(s[0], (s[1][0] - s[0][0], s[1][1] - s[0][1]), 1 - d / max(whole, 0.01)))
    lo, hi = 0.3 if most is None else 0.02, 1.0
    for _ in range(24 if d > 0.01 else 0):
        t = (lo + hi) / 2
        lo, hi = (t, hi) if math.dist(_at(s, t), s[-1]) > d else (lo, t)
    return (s[0], _at(s, hi)) if len(s) == 2 else _split(s, hi)


def _pieces(con):
    """(a contour's segments, which of them have a length here)"""
    pts = [o[-1] for o in con]
    segs = [(p, *o[1:]) for p, o in zip(pts, con[1:])] + [(pts[-1], pts[0])]
    return segs, [max(math.dist(s[0], p) for p in s[1:]) > 0.5 for s in segs]


def _heading(s, end):
    q = s[::-1] if end else s
    p = next(p for p in q[1:] if math.dist(p, q[0]) > 0.05)
    return math.atan2(q[0][1] - p[1], q[0][0] - p[0]) if end else math.atan2(p[1] - q[0][1], p[0] - q[0][0])


def _turned(s, t):
    """How far the outline turns from the segment s to the segment t: outwards is above 0."""
    return (_heading(t, False) - _heading(s, True) + math.pi) % (2 * math.pi) - math.pi


def _corners(con, r, ink):
    """How far each vertex's corner is set back for the radius r (vertex i ends segment i), and the vertices whose corner
    another part of the letter hides."""
    segs, real = _pieces(con)
    n, back, shut = len(segs), [0.0] * len(segs), set()
    if area(con) < 0 or not any(len(s) == 2 for s in segs):        # a counter, or a plain oval
        return back, shut
    for i in range(n):
        j = (i + 1) % n
        if not real[j]:                                            # the last of a run of coinciding points takes the corner
            continue
        h = i
        while not real[h]:
            h = (h - 1) % n
        turn = _turned(segs[h], segs[j])
        if turn > 0.15:
            back[i] = min(r * math.tan(min(turn, 2.4) / 2), r * 1.5)
            if _hidden(segs[i][-1], _heading(segs[h], True), _heading(segs[j], False), r, ink):
                shut.add(i)
    return back, shut


def _hidden(v, a, b, r, ink):
    """Whether the corner at v, reached along the heading a and left along b, lies inside another part of the letter, or on
    its edge where that runs on: the whole letter has no corner there, and a rounding would show as a nick (measured 23 Dec
    2026: 8 units at the foot of a tailed a, soft = 36). It runs on where it goes 0.85 of the radius past the corner: the end of
    it is rounded too, and a corner left alone there stands out of that by a hundredth of the radius (from 1.05, 28 Dec 2026:
    the raised e of a round Bold Italic, whose bowl runs on 0.95, had a nick of 1.5 units under its bar)."""
    a, b = unit(math.degrees(a)), unit(math.degrees(b))
    for u, far in ((a, r * 0.85), (b, -r * 0.85)):
        q, side = add(v, u, far), (-u[1], u[0])
        if ink(add(q, side, r * 0.16)) and not ink(add(q, side, -r * 0.16)):
            return True
    out = (a[0] - b[0], a[1] - b[1])
    return ink(add(v, out, r * 0.5 / math.hypot(*out)))


BEND = 0.62                                                        # how far a curve may have turned, in radians, where a corner at its end cuts it


def _soft(con, back):
    segs, real = _pieces(con)
    n = len(segs)
    if area(con) < 0 or not any(len(s) == 2 for s in segs):
        return con
    new, last, tail = list(segs), {}, {}

    def shorten(k, d, way):
        """Takes d units off a segment, at its end (way 1) or its start (-1). A curved end closes with a few units of straight,
        too short to round (measured 23 Dec 2026: 15 of 65 letters and figures of a soft Regular kept sharp ends, a c e g s
        C G J S 2 3 6 9 ? among them). There the curve gives what is missing, and TAIL more, to be the straight now."""
        flip = (lambda s: s) if way > 0 else (lambda s: s[::-1])
        s, p = flip(new[k]), (k - way) % n
        while not real[p]:
            p = (p - way) % n
        long = math.dist(s[0], s[-1])
        if len(s) == 4 or len(new[p]) == 2 or long >= d + TAIL or abs(_turned(*(segs[p], segs[k])[::way])) > 0.05:
            whole = math.dist(segs[k][0], segs[k][-1])
            q, both = (k - 1) % n if way > 0 else k, False         # does its other end give to a corner too?
            while not both:
                both = bool(back[q])
                if way > 0 and real[q] or way < 0 and real[(q + 1) % n]:
                    break
                q = (q - way) % n
            new[k] = flip(_cut(s, d, min(d, whole * (0.485 if len(s) == 2 else 0.45 if both else 0.86))))
            return
        c = flip(new[p])
        lo = take = min(d + TAIL - long, math.dist(c[0], c[3]) * 0.86)
        bend = lambda t: abs(_turned(_cut(c, t, t), s))
        if bend(take) > BEND:                                      # small, tight ends are rounded less
            lo, hi = 0.0, take
            for _ in range(12):
                lo, hi = ((lo + hi) / 2, hi) if bend((lo + hi) / 2) < BEND else (lo, (lo + hi) / 2)
        take = max(lo, TAIL - long * 0.55)
        a, b, e, f = _cut(c, take, take)
        end = _cut(c, take - TAIL, take)[3] if take > TAIL else add(s[0], (s[1][0] - s[0][0], s[1][1] - s[0][1]), (TAIL - take) / long)
        far = math.dist(f, end)
        new[p] = flip((a, b, add(f, (f[0] - end[0], f[1] - end[1]), math.dist(e, f) / far) if far > 0.1 else e, f))
        new[k] = flip((f, end))
    for i in range(n):
        j, h = (i + 1) % n, i
        if back[i]:
            while not real[h]:
                h = (h - 1) % n
            last[i] = h
            shorten(h, back[i], 1)
            g = (h + 1) % n
            if g != j and len(segs[g]) == 2 and len(new[h]) == 4:  # as in _trim: a straight with no length here may have some at the other weight
                new[h], tail[g] = _tail(new[h])
            shorten(j, back[i], -1)
    out = [("M", new[0][0] if real[0] else new[max(i for i in range(n) if real[i])][-1])]
    for i in range(n):
        s, v = new[i], segs[i][-1]
        if not real[i]:                                            # coinciding points stay together, where the corner starts
            s = tail.get(i) or (out[-1][-1],) * len(s)
        out.append(("L", s[1]) if len(s) == 2 else ("C", *s[1:]))
        j = (i + 1) % n
        if len(segs[i]) == 2 or len(segs[j]) == 2:
            a = out[-1][-1]
            b = new[j][0] if real[j] and back[i] else a
            if back[i]:
                go = lambda p, s, end: add(p, unit(math.degrees(_heading(s, end))), math.dist(p, v) * (0.56 if end else -0.56)) if max(math.dist(s[0], q) for q in s[1:]) > 0.06 else p
                out.append(("C", go(a, new[last[i]], True), go(b, new[j] if real[j] else (b, v), False), b))
            else:
                out.append(("C", a, a, a))
    return out


def ease(cons, much=1):
    """Every contour of a glyph eased (see _ease), each up to where another stroke's corner lies on the same edge."""
    pts = [[o[-1] for o in c] for c in cons]
    return [_ease(c, much, [p for j, q in enumerate(pts) if j != i for p in q]) for i, c in enumerate(cons)]


def _reach(s, end, e):
    """The curve s run on by e past its end (or before its start), through its old middle."""
    s = s if end else list(reversed(s))
    a, h1, h2, b = s
    t = math.dist(h2, b)
    d = ((b[0] - h2[0]) / t, (b[1] - h2[1]) / t)
    far_ = add(b, d, e)
    # along d: the middle is (a + 3 h1 + 3 h2 + b) / 8, so h2 gives back a third of what b gains
    h = add(h2, d, -e / 3)
    lead = (h1[0] - h2[0]) * d[0] + (h1[1] - h2[1]) * d[1]    # never back past the other handle's level
    if lead > -e / 3:
        h = add(h2, d, min(0, max(lead, -e / 3)))
    out = [a, h1, h, far_]
    return out if end else list(reversed(out))


def _ease(con, much, marks):
    """Where a curve runs smoothly into a straight, the curve takes over some of it and still passes through
    its old middle. A side between two curves is shared out to its middle (much 1) or keeps some of its straight (less);
    a straight that goes on to an end gives up little, so stems and bars stay straight, and a short one nothing.
    marks: corners of the glyph's other strokes. One that lies on the straight must stay flush, so the curve stops there. A straight that meets a full curve shows as a kick at display sizes, since the
    bend starts all at once; this way it starts from almost nothing. The points stay the same in number."""
    pts = [o[-1] for o in con]
    segs = [[pts[-1], pts[0]]] + [[pts[i - 1], *con[i][1:]] for i in range(1, len(con))]      # segs[0] closes the contour
    n = len(segs)
    size = lambda s: max(math.dist(s[0], p) for p in s[1:])
    real = [i for i in range(n) if size(segs[i]) > 0.3]
    if len(real) < 2 or all(len(segs[i]) == 2 for i in real):
        return con

    def smooth(u, v):
        a, b = math.hypot(*u), math.hypot(*v)
        return a > 0.3 and b > 0.3 and (u[0] * v[0] + u[1] * v[1]) / a / b > 0.9995

    for x, i in enumerate(real):
        s = segs[i]
        if len(s) != 2:
            continue
        p, q = real[x - 1], real[(x + 1) % len(real)]
        v = (s[1][0] - s[0][0], s[1][1] - s[0][1])
        before = len(segs[p]) == 4 and smooth((segs[p][3][0] - segs[p][2][0], segs[p][3][1] - segs[p][2][1]), v)
        after = len(segs[q]) == 4 and smooth(v, (segs[q][1][0] - segs[q][0][0], segs[q][1][1] - segs[q][0][1]))
        if not (before or after):
            continue
        whole = math.hypot(*v)
        d = (v[0] / whole, v[1] / whole)
        a = b = 0
        both, one = 0.1 + 0.4 * much, 0.08 + 0.12 * much           # shares of a curve's own reach
        reached = lambda c: abs((c[3][0] - c[0][0]) * d[0] + (c[3][1] - c[0][1]) * d[1])
        if before and after:
            a, b = (min(both * reached(c), whole / 2) for c in (segs[p], segs[q]))
        else:
            c = reached(segs[p] if before else segs[q])
            a = b = min(one * c, max(0, whole - 0.35 * c) * 0.85)
        for m in marks:
            u = (m[0] - s[0][0], m[1] - s[0][1])
            t = u[0] * d[0] + u[1] * d[1]
            if -0.5 < t < whole + 0.5 and abs(u[0] * d[1] - u[1] * d[0]) < 1:
                a, b = min(a, max(0, t)), min(b, max(0, whole - t))
        if before:
            segs[p] = _reach(segs[p], True, a)
        if after:
            segs[q] = _reach(segs[q], False, b)
        segs[i] = [add(s[0], d, a) if before else s[0], add(s[1], d, -b) if after else s[1]]
    # segments with no length stand between two real ones: they move with the end of the one before
    at = segs[real[-1]][-1]
    for i in range(n):
        if i not in real:
            segs[i] = [at] * len(segs[i])
        at = segs[i][-1]
    return [("M", segs[0][-1])] + [("L" if len(s) == 2 else "C", *s[1:]) for s in segs[1:]]
