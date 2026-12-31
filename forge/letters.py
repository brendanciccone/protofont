"""The letters, figures and ampersand, drawn from one master's numbers.

glyphs(m) gives {glyph name: Glyph}. Everything is placed from outside edges: a bowl w wide spans 0 to w.
"""
import math

from forge import forms
from forge.core import N, _at as at_, _halves, across, add, diag as diag_, flip, moved, oval, poly, reached, rect, slab as slab_, stroke, tube, turned, unit, wind


class Glyph:
    """One glyph of one master.

    cons   contours, ink from x0 to x1 (the edges bearings are measured from; accents may pass them)
    sides  what each side is: s stem, o round, d diagonal, x open, p point: where spacing starts from
    base   a glyph whose bearings this one takes (an accented letter's bare letter); x0 and x1 are the base's
    left, right   glyphs it kerns like on each side (default: base, else itself)
    fixed  its advance is set here and its contours already stand in it (tabular figures; combining marks, 0)
    adv, lsb   set by forge.space for the rest: the contours are then moved by lsb - x0
    """
    __slots__ = "cons", "sides", "x0", "x1", "base", "left", "right", "fixed", "adv", "lsb"

    def __init__(s, sides, x0, x1, cons, base=None, left=None, right=None, fixed=None):
        s.sides, s.x0, s.x1, s.cons = sides, x0, x1, cons
        s.base, s.left, s.right, s.fixed = base, left, right, fixed
        s.adv, s.lsb = fixed, None


def flat(cons):
    out = []
    for c in cons:
        out += flat(c) if isinstance(c[0], list) else [c]
    return out


def lighter(m):
    """What of a stem an upright keeps beside a diagonal that is the pen's full stroke: an N's two and an M's first."""
    return 1 - 0.011 * m.stress


def lowest(con, x):
    """The lowest a contour's outline gets at x."""
    low, last = 1e9, con[-1][-1]
    for o in con:
        a = last
        for t in range(1, 17) if o[0] == "C" else (16,):
            b = at_((last, *o[1:]), t / 16) if o[0] == "C" else o[1]
            if min(a[0], b[0]) <= x <= max(a[0], b[0]) and a[0] != b[0]:
                low = min(low, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
            a = b
        last = o[-1]
    return low


def snug(draw, w):
    """draw(w) made so wide that its ink ends at w: an open shape stops short of the bowl it is cut from."""
    at = w
    for _ in range(5):
        cons = draw(at)
        at += w - max(o[-1][0] for c in cons for o in c)
    return cons


class Pen:
    """The shapes letters share, at one stroke pair (V upright, H level): lowercase and capitals differ in it."""

    def __init__(p, m, V, H, J):
        p.m, p.V, p.H, p.J, p.hv, p.hh = m, V, H, J, V / 2, H / 2
        p.RV = V * (1 + 0.035 * max(0, 1 - m.flat / 0.3))          # a curved side's thickest part looks thinner than a stem
        p.full = max(0, min(1.2, (H / m.X - 0.155) / 0.07))        # 0 to 1: how crowded three level strokes stand in the x-height
        p.tight = max(0, min(1, (H / m.C - 0.125) / 0.05))         # the same in the capitals' height, for the B and the figures

    def ry(p, h):
        """A bowl's corner height: half the bowl, less the part of its side that runs straight."""
        return h / 2 * (1 - p.m.flat)

    def bowl(p, h, H=None):
        """The same where the stroke is heavy for the bowl's height: 0.55 of half the white stays round. A squared Bold's B and 8
        had round outlines about counters with square corners (panel, 22 Dec 2026)."""
        H = H or p.H
        return min(h / 2, max(p.ry(h), H + (h / 2 - H) * 0.55))

    def crisp(p, h, much=0.335):
        """An arch's corner height, a share of the letter's: far shorter than a bowl's, so that its leg soon stands
        straight. Eased, the default's outside is upright after 0.40 of the height. A flat bowl's is as short."""
        return min(p.ry(h), h * much)

    def low(p, h):
        """The same for a shape much wider than high: a hint of straight side would leave its counter with corners."""
        return h / 2 * (1 - p.m.flat * min(1, p.m.flat / 0.25))

    def stem(p, x, y0, y1, top=0):
        return poly((x, y0), (x + p.V, y0), (x + p.V, y1), (x, y1 - top))

    def tube(p, pts, w, R, soft=(), **e):
        """soft: the corners whose outside turns nearly as an ellipse does. Where a squared face's curve leaves a stem, or
        meets another bowl, a full corner would come so close to it that only a nick is left between them."""
        k = p.m.k
        if soft and k > 0.60:
            runs = {2 * c + (not e.get("closed")) for c in soft}       # corner c is the run that leaves node 2c, or 2c + 1 after an open stroke's first
            k = [0.60 + (k - 0.60) * 0.1 if i in runs else k for i in range(2 * len(R) + 2)]
        return tube(pts, w, R, k, p.m.ki, p.m.stress, **e)

    def loose(p, much):
        """How much higher such a corner stands: the straighter a face's sides, the more."""
        return 1 + much * min(1, p.m.flat * 4)

    def ring(p, x0, y0, x1, y1, jl=False, jr=False, V=None, ry=None, waist=0):
        """A bowl. waist: its top (1) or foot (-1) turns softer, where an 8 is drawn in. jl, jr: its left or right side lies hidden in a stem, thinner, inside edge on the stem's."""
        V, H = V or p.RV, p.H
        J = min(p.J * (1.3 - 0.3 * p.m.notch), V)                  # a bowl meets its stem fuller than an arch leaves it
        l, r = x0 + (V - J if jl else 0), x1 - (V - J if jr else 0)
        wl, wr = J if jl else V, J if jr else V
        ry = ry or p.bowl(y1 - y0)
        joins = [(jl, 1), (jr, 1), (jr, -1), (jl, -1)]             # each corner: whether it lies at a stem, and top or foot
        R = [((r - l) / 2, min((y1 - y0) / 2, ry * p.loose(0.7 if side == waist else 0.35)) if side == waist or stem else ry) for stem, side in joins]
        soft = [c for c, (stem, side) in enumerate(joins) if stem or side == waist]
        odd, white = abs(wl - wr), max(r - l - wl - wr, 0)         # the counter's top and foot lie by its own middle, past it by at most 0.08 of it: further and a Black's counter goes flat on its far side (22 Dec 2026)
        off = min(odd * (0.5 - 0.425 * (1 - p.m.stress / 60)), white * 0.08)
        return p.tube([(l + wl / 2, y1 - H / 2), (r - wr / 2, y1 - H / 2), (r - wr / 2, y0 + H / 2), (l + wl / 2, y0 + H / 2)],
                      [H, wr, H, wl], R, soft, shift=math.copysign(odd / 2 - off, wl - wr), closed=True)

    def least(p):
        """The least a curved end may come down from the top: its inside corner has to clear the level stroke."""
        return p.H * 1.45 - p.V * 0.15 * math.sin(math.radians(p.m.cut)) * max(0, 1 - p.m.flat / 0.3)

    def reach(p, h, ap0, ap1, room=1e9):
        """How far an end's middle stops from the top or foot of a shape h high, at aperture 0 and 1."""
        return max(min(h * (ap0 + (ap1 - ap0) * p.m.ap), room), p.least())

    def steep(p, h, c, least=0.34, ry=None):
        """The corner height of a curve that ends c from the top or foot of a shape h high: short, so that the stroke stands
        steep where it is cut and its end is square, not a beak. A closed face's ends stand upright, as a grotesk's do; an
        open one's are still turning, and a true circle keeps half of its round."""
        ry = ry or p.ry(h)
        shut = max(0, min(1, (0.6 - p.m.ap) / 0.4)) * (1 - min(1, p.m.cut / 30))       # 1 closed and cut level, 0 open or cut by a pen
        more = min(1, 0.55 + 9 * (p.m.k - 0.5523))                 # how far it goes: 0.55 in a true circle, all of it from k 0.60
        return ry - (ry - min(ry, max(c * (1.5 - 0.44 * shut), h * least * (1 - 0.4 * shut)))) * (more + (1 - more) * shut)

    def arm(p, x, y, y1, x1, w=None, ry=None, at=0.62, turn=None, soft=False):
        """An upright from y, w thick with its middle at x, that turns over at the level y1 and ends, cut upright or, by a pen, square, as it
        starts down again: its ink reaches x1. An f's hook, an r's arm, and turned about a t's and a j's foot.
        ry: its corner's height; at: where its top lies, a share of the way; turn: how many degrees it comes down; soft: as a tube's soft corner."""
        if turn is None:                                           # degrees: none where cuts are level, or an upright cut leaves a beak (owner, 22 Dec 2026); 22 at a pen's steepest
            turn = min(0.75 * p.m.cut, 9 + 0.3 * p.m.cut)
            at += (0.86 - at) * (1 - min(1, turn / 9))             # and there it turns until just before the cut, or its end is a bar stuck on (panel, 22 Dec 2026)
        w, z = w or p.V, unit(turn)
        e = p.H + (p.V - p.H) * 0.10 * min(1, turn / 9)               # its end's thickness: as at its top when it stays level, or an r's arm flares (22 Dec 2026)
        ex = x1 + z[1] * e / 2 + 2                                    # run on past x1, then cut there
        ax, yt = x + (x1 - x) * at, y1 - p.hh
        ry = ry or min(p.ry(p.m.X), p.H + p.m.X * 0.13)               # room inside for a small round corner
        k = p.m.k
        return stroke([N(x, y, 90, w), N(x, y1 - ry, 90, w, True), N(ax, yt, 0, p.H), N(ex, yt - (ex - ax) * z[1] / z[0] * 0.52, -turn, e)],
                      [k, 0.60 + (k - 0.60) * 0.1 if soft and k > 0.60 else k, k], p.m.ki, end=((x1, yt), 90 - turn * min(1, p.m.cut / 25)))   # upright where cuts are level, square to the stroke from 25

    def hook(p, x, x0, y, soft=1.0):
        """A g's tail: an upright at x run down to the descender and round to the left as far as x0, where it comes up
        and ends as a c does; as a shelf it runs level and is cut upright."""
        T, V, H, hv = p.m.T - (p.m.ov if p.m.form["tail"] == "curled" else 0), p.V, p.H * (1 - 0.12 * p.full), p.hv  # a crowded heavy tail a little thinner; a round one passes the line as an o does
        dt = T + H / 2
        r = min(-T * 0.92 + p.m.ov, x + V - x0) * (soft if p.m.form["tail"] == "shelf" else 1)
        if p.m.form["tail"] == "shelf":
            return p.tube([(x + hv, y), (x + hv, dt), (x0, dt)], [V, H], (min(V + (x - x0) * 0.42, max(r, V) * 1.3), r))      # a wider corner sagged (31 Dec 2026)
        up = max(min(max(p.least(), -T * 0.77), -T - p.m.ov - p.m.X * 0.075), H * 1.15)   # clear of the bowl above it, and of its own foot
        return p.tube([(x + hv, y), (x + hv, dt), (x0 + hv, dt), (x0 + hv, 0)], [V, H, V],
                      [((x + V - x0) / 2, r), ((x + V - x0) / 2, min(r, up * (1.05 + p.m.cut / 75)))], end=(T + up, p.m.cut, 0))   # upright where it is cut level; a pen's cut finds it still turning

    def cee(p, w, y0, y1, tail=None, r=None, back=0, bar=None, slide=0):
        """c, C and the outline of G: open on the right. tail: on from the foot's right corner, r its height, bar its thickness. back: its lowest
        point lies so far left of the middle, share of the width; the counter's stays. slide: the counter's foot runs on level so far to the right."""
        V, H, hv, hh = p.RV, p.H, p.RV / 2, p.hh
        h, ry, cut = y1 - y0, p.ry(y1 - y0), p.m.cut
        c, mid = p.reach(h, 0.33, 0.14), (y0 + y1) / 2
        e = {} if tail else {"end": (y0 + c, cut, h * 0.07)}  # an end may go on 0.07 of the height rather than be cut to a blade
        pts = [(w - hv, mid), (w - hv, y1 - hh), (hv, y1 - hh), (hv, y0 + hh), (w - hv, y0 + hh)] + (tail or [(w - hv, mid)])
        rs = p.steep(h, c)
        return p.tube(pts, [V, H, V, H, V] + [bar or H] * (len(pts) - 6), [(w / 2, rs), (w / 2, ry), (w * (0.5 - back), ry), (w * (0.5 + back), r or rs)] + [(0, 0)] * (len(pts) - 6), start=(y1 - c, cut, h * 0.07),
                      shift=[0, 0, back * w, back * w + slide] + [0] * (len(pts) - 6) if back or slide else 0, **e)

    def ess(p, w, y0, y1, mid=0.515):
        """s and S: two bowls and a spine that falls between them."""
        m, V, H, hv, hh = p.m, p.RV, p.H, p.RV / 2, p.hh
        ym, u = y0 + (y1 - y0) * mid, w * 0.035
        half = w / 2 - u - V                                       # from the spine's middle to a counter's end
        room = min(y1 - H - ym, ym - y0 - H) - H * 0.55            # a counter's height at the spine's middle
        fall = min(m.spine, math.degrees(math.atan(max((0.31 - 0.10 * p.full) * room / half, 0))))   # a steep spine would pinch the counters' ends
        sw = H * 1.02 + (V - H) * 0.28 * min(fall, 25) / 25
        L, s, slope = min(m.stress, half * 0.19), -fall, math.tan(math.radians(fall))

        def side(x, way, up, V=V, low=0):
            """The two nodes of a bowl's side at x, way (1 the upper bowl): its outline and its counter each turn at
            their own middle height, so neither is pinched against the spine. low: an end's lies so much nearer the
            middle, so that it is cut before it stands upright and never curls back."""
            edge = y1 if way == 1 else y0
            out = ((edge) + ym - way * (sw / 2 - slope * (w / 2 - u))) / 2
            ins = ((edge - way * H) + ym + way * (sw / 2 + slope * half)) / 2
            out, ins = out - way * low, ins - way * low
            at = (out + ins) / 2
            some = m.flat * min(1, m.flat / 0.25)                   # as in low
            fo = abs(edge - out) * some
            fi = abs(edge - way * H - ins) * some * 1.25
            head = 1 if up else -1                                 # sliding along the heading is up or down
            both = []
            for z in (-1, 1):
                a, b = (out + z * head * fo - at) * head, (ins + z * head * fi - at) * head
                outside_left = (x < w / 2) == up                   # going up on the left, the outline is on the left hand
                both.append(N(x, at, 90 if up else 270, V, z == 1, (a, b) if outside_left else (b, a)))
            return both
        thin = V * 0.045                                           # half of what an end loses, all inside: its counter turns down softly, not in a tick
        nodes = [*side(w - u - hv + thin, 1, True, V - 2 * thin, (y1 - y0) * 0.06), N(w / 2, y1 - hh, 180, H, lean=(L, 0)), *side(u + hv, 1, False), N(w / 2, ym, s, sw),
                 *side(w - hv, -1, False), N(w / 2, y0 + hh, 180, H, lean=(0, -L)), *side(hv - thin, -1, True, V - 2 * thin, (y1 - y0) * 0.06)]
        c = p.reach(y1 - y0, 0.33, 0.205, (y1 - y0) * 0.40 - sw / 2)  # how far from top or foot an end stops, at aperture 0 and 1, and never into the spine
        more = min((y1 - y0) * 0.06, max((y1 - y0) * 0.40 - sw / 2 - c, 0))  # how much further it may go rather than be cut to a blade
        return stroke(nodes, m.k, m.ki, start=(y1 - c, m.cut, more), end=(y0 + c, m.cut, more))


def round_a(m, aw, V, am, ab, sag, rise, ha, va, Ja):
    """A round face's a: its bowl leaves the stem level, goes round and comes back as a branch; and the curve that leads
    the stem into the bowl's top. Without that curve the bowl is a stick against a post, and both whites end in wedges
    (the owner saw it, 22 Dec 2026)."""
    X, ov, x = m.X, m.ov, aw - V
    Ja *= 0.56                                                     # the branch slips into the stem, for a clear notch beside it: 0.11 of X high
    low, foot = (x + Ja) * (0.50 + (0.10 + 0.08 * m.heavy) * m.notch), (ha + m.H) / 2      # the middle of its foot, a little heavier than the strokes that crowd over it
    # Its top runs on level and turns late, or its white is a wedge (panel, 22 Dec 2026). That white stands straight along the
    # stem from 0.34 of X up, and under it the foot must not run thin before the stem: 0.56, 0.50, 0.51, 0.04
    # and 0.035 were searched for over seven designs at eight weights, and keep it at 0.86 of H or more (the check wants 0.84)
    # The lean: in a Black the white's lowest point stands a quarter of the way in, or it has a corner there.
    bowl = stroke([N(aw - V / 2, am + sag, rise, ha * 0.96), N(va / 2, ab / 2 - ov, 270, va), N(low, foot / 2 - ov, 0, foot, lean=(max(0, 0.25 * (x - va) - (low - va)), 0)), N(x + Ja / 2, ab * 0.51, 90, Ja, lean=(ab * 0.04, 0)), N(x + Ja / 2, am, 90, Ja, True)],
                  [m.k + 0.15, m.k + 0.06, m.k, m.k], [m.ki + 0.15, m.ki + 0.06, m.ki - 0.035, m.ki])
    (px, py), (dx, dy) = bowl_edge(bowl[0], x - X * 0.095)
    cy, high = py + X * 0.095 * dy / dx, min(py + X * 0.095, X * 0.682)      # where the bowl's edge, run on, meets the stem, and where the curve leaves it: under the shoulder's
    lead = [("M", (px, py)), ("C", add((px, py), (x - px, cy - py), 0.6), (x, high + (cy - high) * 0.6), (x, high)),
            ("L", (x + V * 0.4, high)), ("L", (x + V * 0.4, cy - ha * 0.5)), ("L", (px, py - ha * 0.5))]
    return bowl + [wind(lead)]


def rooted(m, Ja, aw, V, H, ab, ha):
    """A squared a's branch Ja, made thick enough to leave the foot of the bowl 0.87 of its stroke 0.62 of the way along:
    the corner's outside rises there sooner than its inside (22 Dec 2026, random designs: the foot fell to 0.73)."""
    def lift(u, r, k):                                             # how far a corner has risen, u of the way along it, as a superellipse
        e = math.log(0.5) / math.log(0.5 + 0.375 * k)
        return r * (1 - (1 - min(max(u, 0), 1) ** e) ** (1 / e))
    ry = ab * (0.78 - 0.26 * m.heavy)
    for _ in range(12):
        rx = (aw - V + Ja) * (0.5 - 0.09 * m.heavy)                # the corner, as the a below has it
        lost = max(lift(u / rx, ry, m.k) - lift(u / (rx - Ja), ry - ha, m.ki) for u in (aw * share - (aw - V + Ja - rx) for share in (0.50, 0.56, 0.62)))
        Ja += 2 * max(0.87 * H - ha + lost, 0)
    return Ja


def bowl_edge(con, x):
    """Where a contour's upper edge stands at x, and which way it runs there (to the right)."""
    best, at = None, None
    for o in con:
        if o[0] == "C" and (at[0] - x) * (o[3][0] - x) <= 0:
            lo, hi = 0.0, 1.0
            b = lambda t, i: (1 - t) ** 3 * at[i] + 3 * t * (1 - t) ** 2 * o[1][i] + 3 * t * t * (1 - t) * o[2][i] + t ** 3 * o[3][i]
            up = o[3][0] > at[0]
            for _ in range(40):
                t = (lo + hi) / 2
                if (b(t, 0) < x) == up:
                    lo = t
                else:
                    hi = t
            d = lambda i: 3 * (1 - t) ** 2 * (o[1][i] - at[i]) + 6 * t * (1 - t) * (o[2][i] - o[1][i]) + 3 * t * t * (o[3][i] - o[2][i])
            s = 1 if d(0) > 0 else -1
            if best is None or b(t, 1) > best[0][1]:
                best = ((x, b(t, 1)), (d(0) * s, d(1) * s))
        at = o[-1]
    return best


def glyphs(m):
    F, out = m.form, {}
    X, C, A, T, ov, D = m.X, m.C, m.A, m.T, m.ov, m.D
    scale = lambda name, w: w * m.scale.get(name, 1)
    p = Pen(m, m.V, m.H, m.J)
    V, H, J, hv, hh = p.V, p.H, p.J, p.hv, p.hh
    top, bot, yt, yb, dt = X + ov, -ov, X + ov - hh, -ov + hh, T + hh
    q = D * 0.52                                                   # half a diagonal's level width, near enough to place it
    pen = forms.pen(m)                                             # the pen's own weight of a slanted stroke
    diag = lambda x0, y0, x1, y1, w: diag_(x0, y0, x1, y1, w * pen(x1 - x0, y1 - y0))
    slab = lambda p, q, w, *cuts: slab_(p, q, w * pen(q[0] - p[0], q[1] - p[1]), *cuts)

    def put(name, sides, x0, x1, *cons):
        out[name] = Glyph(sides, x0, x1, flat(cons))

    # ------------------------------------------------ lowercase
    o, n = scale("o", m.o), scale("n", m.n)
    ry = p.ry(X + 2 * ov)
    put("o", "oo", 0, o, p.ring(0, bot, o, top))
    apex = m.shoulder
    ra = p.crisp(X)

    def arch(x0, x1, p=p):
        """From the stem at x0 over to a leg whose outside is x1."""
        V, J, hv, y0 = p.V, p.J, p.hv, 0
        s, w = x0 + V - J, x1 - x0 - V + J
        apex = min(m.shoulder, 1 - (V + 14) / w)                    # a heavy leg's inside keeps its corner
        slide = x0 + V + (x1 - x0 - 2 * V) * (m.shoulder + 0.015) - s - w * apex     # the white has its top at its own middle
        return p.tube([(s + J / 2, X * 0.42), (s + J / 2, yt), (x1 - hv, yt), (x1 - hv, y0)], [J, H, V], [(w * apex, min(X / 2, ry * p.loose(0.35))), (w * (1 - apex), ra)], (0,), deep=[0, H * 0.25], shift=slide)

    def cup(x0, x1):
        """The arch turned round: a leg at x0 under to the stem whose outside is x1."""
        s, w = x1 - V + J, x1 - x0 - V + J
        apex = min(m.shoulder, 1 - (V + 14) / w)
        slide = V + (x1 - x0 - 2 * V) * (0.985 - m.shoulder) - w * (1 - apex)  # as in the arch
        return p.tube([(x0 + hv, X), (x0 + hv, yb), (s - J / 2, yb), (s - J / 2, X * 0.58)], [V, H, J], [(w * (1 - apex), ra), (w * apex, min(X / 2, ry * p.loose(0.35)))], (1,), deep=[H * 0.25, 0], shift=slide)

    curled = F["tail"] == "curled"
    put("dotlessi", "ss", 0, V, p.stem(0, 0, X, m.top))
    bare = F["spur"] == "no"                                       # the curves then grow straight out of the stems

    def bow(x0, x1, p=p):
        """An arch whose stem runs on into it."""
        w = x1 - x0
        return p.tube([(x0 + p.hv, 0), (x0 + p.hv, yt), (x1 - p.hv, yt), (x1 - p.hv, 0)], [p.V, H, p.V], [(w / 2, ra), (w / 2, ra)], deep=H * 0.25)
    put("n", "ss", 0, n, bow(0, n) if bare else [p.stem(0, 0, X, m.top), arch(0, n)])
    put("h", "ss", 0, n, p.stem(0, 0, A, m.top), arch(0, n))
    Vm = V * (1 - 0.0008 * max(V - 80, 0))                          # three stems share the room of two
    mw = scale("m", 3 * Vm + (n - 2 * V) * 1.74)
    mm = (mw + Vm) / 2
    pm = Pen(m, Vm, H, J * Vm / V)
    put("m", "ss", 0, mw, bow(0, mm, pm) if bare else [pm.stem(0, 0, X, m.top), arch(0, mm, pm)], arch(mm - Vm, mw, pm))
    put("u", "ss", 0, n, turned(bow(0, n), n / 2, X / 2) if bare else [p.stem(n - V, 0, X, m.top), cup(0, n)])
    b = scale("b", o * 0.985)
    half = X / 2
    left, right = (p.ring(0, bot, b, top, jl=not bare, jr=False), p.ring(0, bot, b, top, jl=False, jr=not bare))
    put("b", "so", 0, b, p.stem(0, half if bare else 0, A, m.top), left)
    put("p", "so", 0, b, p.stem(0, T, half if bare else X, 0 if bare else m.top), left)
    put("d", "os", 0, b, p.stem(b - V, half if bare else 0, A, m.top), right)
    put("q", "os", 0, b, p.stem(b - V, T, half if bare else X), right)
    # g
    big_ = max(0, min(1, (V - 86) / 64))                            # 0 in a Regular, 1 in a Bold
    if F["g"] == "single":
        lift = X * (0.045 - 0.007 * max(0, min(1, (V - 86) / 64))) if curled else 0          # a g's bowl stands higher than an o, for its tail's sake
        put("g", "os", 0, b, p.ring(0, bot + lift, b, top, jl=False, jr=not bare) if lift is not None else right, p.hook(b - V, b * 0.01 if curled else V * 0.42, half if bare else X))
    else:
        put("g", "ox", 0, o * (0.93 + 0.04 * m.heavy), storeys(m, p, o * (0.93 + 0.04 * m.heavy), big_))
    # a
    aw = max(scale("a", o * 0.88), 2 * V + o * (0.24 if m.slender else 0.20))
    if F["a"] == "single":
        foot = p.stem(b - V, 0, half if bare else X, 0 if bare else m.top)
        if bare:                                                   # where the bowl all but reaches the line beside the stem, its foot runs on to the bowl, or a nick is left there (31 Dec 2026)
            lift = lowest(right[0], b - V)
            far = max(b / 2, b - V * (1 + max(0, min(1, (40 - lift) / 24))))       # the bowl's lowest point at most
            foot = poly((b, 0), (b, half), (b - V, half), (b - V, lift + H * 0.5), (far, lift + H * 0.5), (far, 0))
        put("a", "os", 0, b, right, foot)
    else:
        pa = Pen(m, V, max(H * (1 - 0.125 * p.full) - 1.5 * max(0, H - X * 0.245), H * 0.885), J)      # three level strokes and two whites: thinner where they crowd, as in a small a, but never under 0.885, or it looks light
        ha = pa.H
        hb = ha * (1 - 0.07 * big_ + 0.02 * m.heavy)               # a Bold's bowl is a little lighter than its top, and higher, or its white is a slit: 0.21 of the height (panel, 22 Dec 2026)
        am = X * (0.615 + 0.024 * big_ - 0.014 * m.heavy) - hb / 2                   # the bowl's top stroke: a Black's two whites share what is left, 0.16 and 0.19 of the height (lowered, it left its bowl 0.13: panel, 22 Dec 2026)
        ab = am + hb / 2 + ov
        sag = X * (0.018 + 0.012 * m.spine / 18) if m.flat < 0.2 else 0      # a round face's bowl leaves the stem a little lower than it runs
        ae = p.reach(X, 0.32, 0.235)                               # how far under its top the end stops
        ax = V * 0.12                                              # its top starts this far in from the bowl's side
        va = V * (1 - 0.12 * m.heavy)                              # the bowl's side: the Black's gives some of its ink to the counter
        Ja = J + (ha - J) * 0.45 * m.notch if F["a"] == "tailed" else J      # the corner of a tail is a notch already
        Ja += max(min(ha * 0.92, V * 0.94) - Ja, 0) * min(max((H / V - 0.94) / 0.10, 0), 1)      # where level strokes are the heavy ones the bowl's foot must not run thin
        Ja *= 1 - (0.30 * p.full + 0.15 * m.heavy if m.flat >= 0.2 else 0)      # a squared a's foot leaves a heavy stem thinner, or the notch beside it is a nick (panel, 22 Dec 2026)
        if m.flat >= 0.2:
            Ja = rooted(m, Ja, aw, V, H, ab, ha)
        wa = aw - V + Ja
        rise = 180 + math.degrees(math.atan(sag / (aw * 0.4)))
        put("a", "os", 0, aw, 
            pa.tube([(ax + hv, X * 0.5), (ax + hv, top - ha / 2), (aw - hv, top - ha / 2), (aw - hv, 0)], [V, ha, V], [((aw - ax) / 2, p.steep(X, ae)), ((aw - ax) / 2, p.crisp(X, 0.40 if m.flat >= 0.2 else 0.315))],
                                     start=(top - ae, min(m.cut, 24), X * 0.05)),
            round_a(m, aw, V, am, ab, sag, rise, hb, va, Ja) if m.flat < 0.2 else
            pa.tube([(aw - hv, am), (va / 2, am), (va / 2, ha / 2 - ov), (aw - V + Ja / 2, ha / 2 - ov), (aw - V + Ja / 2, am)], [ha, va, ha, Ja],
                   [(wa / 2, ab / 2 * (1 - m.flat * 0.3))] * 2 + [(wa * (0.5 - 0.09 * m.heavy), ab * (0.78 - 0.26 * m.heavy))]))   # its foot leaves the stem as a branch, clear of the stem's own
    # e c s
    ew = scale("e", o * 0.985)
    cw = scale("c", o * 0.935)
    put("c", "ox", 0, cw, snug(lambda w: p.cee(w, bot, top), cw))
    he = H * (1 - 0.115 * p.full)                                  # an e holds three level strokes: thinner where they crowd
    et, ef, eb = top - he / 2, bot + he / 2, X * m.bar
    ec = bot + Pen(m, V, H + (he - H) * m.heavy, J).reach(X + 2 * ov, 0.31, 0.15, eb - he * 0.95 - bot)   # the Black's end clears the e's own stroke
    if F["e"] == "level":
        bh = he * (0.94 - 0.08 * p.full)  # the bar, thinner than the top and the foot
        low, start, bar_ = eb - bh / 2, None, rect(hv, eb - bh / 2, ew - hv * 1.2, eb + bh / 2)
    else:
        over = max(0, H / V - 1, (H / X - 0.222) * 3)            # heavy level strokes leave its left side less room to fall
        tilt, eb, bh = max(0, 1 - 20 * over), eb + X * min(over * 0.6, 0.035), he * (0.90 - 0.5 * over)
        y0, y1 = eb - min(ew * 0.08, X * 0.075) * tilt, eb + min(ew * 0.04, X * 0.0375) * (1.5 - 0.5 * tilt)   # the bar's middle at the two sides
        fall = (y1 - y0) / (ew - V)
        low = y1 + fall * hv - bh / 2                           # its lower edge, carried on to the right side
        start, bar_ = ((ew, low), math.degrees(math.atan(fall))), slab((hv, y0), (ew - hv, y1), bh, (0, 1), (0, 1))
    put("e", "oo", 0, ew, bar_, p.tube([(ew - hv, low), (ew - hv, et), (hv, et), (hv, ef), (ew - hv, ef), (ew - hv, half)], [V, he, V, he, V],
                                       [(ew / 2, min(ry, top - low - he * (0.62 if start is None else 0.5)))] + [(ew / 2, ry)] * 2 + [(ew / 2, p.steep(X + 2 * ov, ec - bot))], start=start, end=(ec, m.cut, min(X * 0.07, max(eb - he * 0.95 - ec, 0)))))
    sw = max(scale("s", o * (0.86 + 0.05 * m.heavy)), 2.09 * V + 60 if m.slender else 0)      # a condensed s keeps its counters open; 0.98 of the n; the Black's is wider and thinner at its sides: two counters have to live in it
    put("s", "oo", 0, sw, Pen(m, V * (0.97 - 0.13 * m.heavy), H * (1 - 0.115 * min(1, p.full)), J).ess(sw, bot, top))  # thinner where level strokes crowd, as in the e
    # r t f l i j
    big = max(0, min(1, (V - 86) / 64))                             # 0 in a Regular, 1 in a Bold, whose short arms stay as long as they were
    # What the arms of r, t and f reach is measured on an n that grows half as fast past 0.88 of the x-height, and a tenth less in
    # the Black: along with a wide or a black n they left a hole before the next letter (panel, 22 Dec 2026).
    na = (n - 0.5 * max(n - X * 0.88, 0)) * (1 - 0.10 * m.heavy)
    rw = scale("r", V + na * (0.42 - 0.035 * big)) + m.soft * 0.35      # a hook needs a straight as long as its end is round
    s = V - J
    if bare:
        put("r", "sx", 0, rw, p.arm(hv, 0, top, rw, ry=ry * 0.85, at=0.70, turn=m.cut * 0.45))  # its arm is highest 0.70 of the way along and comes down by under half of the cut
    else:
        jr = J * (1 - 0.40 * m.heavy)                              # the Black's joins thinner: its short arm has to leave the stem below the stem's top
        put("r", "sx", 0, rw, p.stem(0, 0, X, m.top), p.arm(V - jr / 2, X * 0.42, top, rw, jr, min(X / 2, ry * p.loose(0.35)), min(0.74, 1 - m.soft * 1.2 / (rw - V + jr / 2)), m.cut * 0.45, True))      # it leaves the stem as an n's arch does: a squared r had a nick there, no notch (panel, 22 Dec 2026)
    tl, tr, tt = na * (0.185 - 0.025 * big), na * ((0.29 if curled else 0.24) - 0.03 * big), X + (A - X) * 0.62
    foot = min(ry, X * 0.40)
    bar = lambda x0, x1: rect(x0, X - H, x1, X)
    if F["t"] == "cross":
        put("t", "xx", -tl * 1.12, V + tr, p.stem(0, 0, tt, m.top * 2), bar(-tl * 1.12, V + tr))
    else:
        put("t", "xx", -tl, V + tr, 
            [moved(c, sy=-1) for c in p.arm(hv, -X * 0.8, -bot, V + tr, at=0.66)] if curled else p.tube([(hv, X * 0.8), (hv, yb), (V + tr, yb)], [V, H], ((V + tr) * 0.80, foot)),
            p.stem(0, X * 0.6, tt, min((tt - X) * 0.38, V * 0.46) * (1 - 0.22 * big - 0.22 * m.heavy) if F["t"] == "cut" else m.top * 2), bar(-tl, V + tr - H * 0.04))      # cut: its top slants, as an early grotesque's does, by at most 25 degrees: at 32 it was a spike in a headline; a Black's by no more than its Regular's rises, or it is a wedge (panel, 22 Dec 2026)
    fr = m.soft * 0.35 + na * ((0.32 if curled else 0.29) - 0.05 * big)  # how far the hook of the f reaches past its stem
    # The hook of the f has to clear its bar: by 0.36 of a level stroke, a third of what lacks taken from the hook itself, the rest by standing
    # taller. Asked of the Black alone, a Bold with heavy level strokes under a low ascender left 7 units there, a hair (panel, 26 Dec 2026).
    close = max(0, X + H * 1.36 - A - ov)
    pf = Pen(m, V, H - min(close * 0.35, H * 0.10), J)
    fa = A + ov + close - (H - pf.H)
    fy = fa - pf.hh
    put("f", "xx", -tl * 0.95, V + fr, pf.arm(hv, 0, fa, V + fr) if curled else
        p.tube([(hv, 0), (hv, fy), (V + fr, fy)], [V, pf.H], (min((V + fr) * 0.80, V + fr - m.soft * 1.15), min(foot, (A - X) * 0.55 + H))), bar(-tl * 0.95, V + fr * 0.80))
    if F["l"] == "tail":
        lt = V + n * (0.21 if curled else 0.17)  # and the foot of the l
        put("l", "sx", 0, lt, p.stem(0, X * 0.5, A, m.top), [moved(c, sy=-1) for c in p.arm(hv, -X * 0.6, -bot, lt, at=0.66)] if curled else p.tube([(hv, X * 0.6), (hv, yb), (lt, yb)], [V, H], (lt * 0.82, foot * 0.8)))
    else:
        put("l", "ss", 0, V, p.stem(0, 0, A, m.top))
    tall = {"round": 0.55, "diamond": 0.7875, "square": 0.5}[F["dot"]]     # half the dot's height, share of its width
    dw = V * 0.92 + 26                                             # a light dot needs more than a light stem
    clear = 62 + V * 0.05                                          # from the stem to its dot
    space_ = max(A * 1.03 - X - clear, (A - X) * 0.53)             # how high a dot may be: its top hardly above the ascender's
    if F["dot"] != "square":
        dw = min(dw, space_ / (2 * tall))
    dh = min(dw, space_) if F["dot"] == "square" else dw * 2 * tall      # a Black's square dot is wider than high
    dy = max(min(A, X * 1.2 + dh) - dh / 2, X + clear + dh / 2)    # the dot's middle: its top level with the ascender's, but never far from its stem nor close to it

    def dots(x):
        """One dot centred on x."""
        if F["dot"] == "round":
            return oval(x - dw * 0.55, dy - dw * 0.55, x + dw * 0.55, dy + dw * 0.55)
        if F["dot"] == "diamond":
            r, t = dw * 0.63, dw * 0.63 * 0.25
            return poly((x - r, dy - t), (x + t, dy - r), (x + r, dy + t), (x - t, dy + r))
        return rect(x - dw / 2, dy - dh / 2, x + dw / 2, dy + dh / 2)
    m.dots, m.dot_y, m.dot_w, m.dot_h = dots, dy, dw, dh                        # the accents use the same dot
    put("i", "ss", 0, V, p.stem(0, 0, X, m.top), dots(hv))
    jx = -V * 0.28 - n * (0.20 if curled else 0.14)  # how far left the j reaches: at 0.16 of the x-height three reviewers of three called it a stub (22 Dec 2026)
    jay = p.stem(0, T, X, m.top) if F["j"] == "straight" else flat([p.stem(0, max(0, T + min(ry, H + X * 0.16)), X, m.top), turned(p.arm(-hv, -X * 0.5, -T, -jx, ry=min(ry, H + X * 0.16, -T - 4), at=0.66), 0, 0) if curled else p.hook(0, jx, X * 0.5, 0.8)])
    put("dotlessj", "ss" if F["j"] == "straight" else "xs", 0, V, jay)
    put("j", out["dotlessj"].sides, 0, V, jay, dots(hv))
    # diagonals
    v = scale("v", n * 1.07 + V * 0.16)                             # wider than the n, or its foot fills: 1.11 of it
    w = scale("w", v * 1.54)  # 1.70 of the n
    xw, yw = scale("x", v * 0.96), scale("y", v)  # the x 1.07 of the n
    # q below is the case's own: it is set again before the capitals
    vee = lambda w, h, t=D: (limb(w / 2 - q * 0.16, 0, q * 1.02, h, t, 1), limb(w / 2 + q * 0.16, 0, w - q * 1.02, h, t, -1))
    deep = 0.24 * m.notch + 0.0018 * max(0, m.V - 86) * (1 - m.notch)     # how much of itself a diagonal loses where it meets another: a heavy one 0.11, or its corner clogs

    def limb(x0, y0, x1, y1, t, side0=0, side1=0, over=0.32):
        """diag, its ends thinned from the right (1) or the left (-1) where they meet another stroke; over: the share of its height, from the top, that thins."""
        dx, dy = x1 - x0, y1 - y0
        a = t * pen(dx, dy) * math.hypot(dx, dy) / abs(dy)
        z = a * deep                                               # in a condensed face too: with half of it M, W and w filled up where their strokes meet (two of three reviewers, 22 Dec 2026)

        def edge(s):                                               # one side, foot to top: straight, or by a notch straight but for its thinned ends
            e = [(x0 + dx * u + s * a / 2, y0 + dy * u) for u in ((0, min(0.32, (1 - over) / 2), 1 - over, 1) if m.notch else (0, 1))]
            return [(e[0][0] - s * z * (side0 == s), y0), *e[1:-1], (e[-1][0] - s * z * (side1 == s), y1)]
        return poly(*edge(1), *reversed(edge(-1)))

    def double(w, h, t, low):
        """w and W; low: its middle point stops short of the top."""
        a, c, hm = w * (0.270 if low else 0.283), w / 2, h * (0.70 if low else 1)
        level = lambda dx, dy: t * pen(dx, dy) * math.hypot(dx, dy) / abs(dy)      # a stroke's level width
        flush = abs if m.stress else float
        b, e = (a + flush(level(c - a, s * hm) - level(q - a, s * h)) / 2 for s in (1, -1))      # the inner strokes' feet stand flush with the outer ones'
        less = (level(a - c, hm) - level(c - a, hm)) / 2           # and so do the two tops in the middle, where one is lighter
        z, y = (max(q * 0.05, d - q * 0.05) for d in (less, -less))
        return [limb(a, 0, q, h, t, 1), limb(b, 0, c - z, hm, t, -1, 1), limb(w - e, 0, c + y, hm, t, 1, -1), limb(w - a, 0, w - q, h, t, -1)]
    put("v", "dd", 0, v, *vee(v, X))
    put("w", "dd", 0, w, *double(w, X, D * 0.93, F["w"] == "low"))
    put("x", "dd", 0, xw, diag(q * 1.05, 0, xw - q * 1.25, X, D), diag(xw - q * 1.05, 0, q * 1.25, X, D))
    if F["y"] == "u":
        put("y", "ss", 0, n, cup(0, n), p.hook(n - V, V * 0.42, X))
    else:
        t0, t1 = (yw / 2 + q * 0.16, 0), (yw - q * 1.02, X)          # the right arm, run on below the line
        g = (t0[0] - t1[0]) / X
        at = lambda y: (t0[0] - g * y, y)
        left = slab(at(X * 0.08), (q * 1.02, X), D, (-g, 1), (1, 0))   # its end hidden along the right arm
        if F["y"] == "straight":
            put("y", "dd", 0, yw, left, diag(*at(T), *t1, D))
        else:
            deg, D_ = math.degrees(math.atan2(-X, g * X)), D * pen(-g, 1)
            turn = dt + H / 2 + X * 0.085                          # it runs on straight below the line, then turns: at once it would sweep away in one long arc (22 Dec 2026; it is straight to -0.16 of X)
            lift = min(1, m.cut / 12)                              # 0 where cuts are level
            low = at(turn)[0] - (turn - dt) * (1.55 - 0.12 * min(1, m.cut / 25))      # where the turn is done: nearer, it bends in a corner (panel, 22 Dec 2026)
            far = min(yw * 0.08, low - X * 0.06)                   # and where its short end stops, lifted and cut as the j's is
            low += (far + X * 0.05 - low) * (1 - lift)             # a level tail turns until just before its cut
            up, e = (16 + 0.22 * m.cut) * lift, (H + (V * 0.10 - H * 0.10) * lift) * (1 - 0.06 * big * lift)      # it comes up by 16 degrees or more, or ends level as the j does: between them it is a foot and not a hook (panel, 22 Dec 2026)
            ex = far - math.sin(math.radians(up)) * e / 2 - 2
            put("y", "dd", 0, yw, left, diag(*at(0), *t1, D), stroke([N(*at(X * 0.2), deg, D_), N(*at(turn), deg, D_, True, (0, -X * 0.09)), N(low, dt, 180, H), N(ex, dt + (low - ex) * math.tan(math.radians(up)) * 0.52, 180 - up, e)], m.k, m.ki, end=((far, dt), 90 - up)))      # cut square to itself: nearer upright, its tip was a beak; its inside turns from the arms' own corner on (owner, 22 Dec 2026)

    def arms(w, h, y0, u, t=D):
        """k and K: the arm out of the stem at y0 of the height, and the leg off it, u of the way along."""
        if F["K"] == "branch":                                     # both straight out of the stem
            y = h * (y0 + 0.155)
            return slab((hv, y - t * 0.1), (w - t * 0.70, h), t * 0.94, (0, 1), (1, 0)), slab((hv, y + t * 0.1), (w - t * 0.58, 0), t, (0, 1), (1, 0))
        P, E = (hv, h * y0), (w - t * 0.70, h)
        g = (E[0] - P[0], E[1] - P[1])
        j = add(P, g, u)
        return slab(P, E, t * 0.94, (0, 1), (1, 0)), slab(j, (w - t * 0.58, 0), t, g, (1, 0))
    kw = scale("k", n * 1.01 + V * 0.24)  # 1.06 of the n
    put("k", "sd", 0, kw, p.stem(0, 0, A, m.top), *arms(kw, X, 0.33, 0.40))

    def zed(w, x0, y0, y1, H, t=D, foot=True):
        """The diagonal from under a bar's right end (w, y1) down to x0 at y0; foot: on into the bar below."""
        a = across(t, w - x0, y1 - y0)
        low = [(x0, y0), (x0, y0 - H / 2), (x0 + a, y0 - H / 2), (x0 + a, y0)] if foot else [(x0, y0), (x0 + a, y0)]
        return poly(*low, (w, y1), (w, y1 + H / 2), (w - a, y1 + H / 2), (w - a, y1))

    def zee(w, h, H, t):
        a = across(t, w, h - 2 * H)
        return poly((0, 0), (w, 0), (w, H), (a, H), (w, h - H), (w, h), (0, h), (0, h - H), (w - a, h - H), (0, H))
    z = scale("z", sw * 0.99)
    put("z", "xx", 0, z, zee(z, X, H, D * 0.96))

    # ------------------------------------------------ capitals
    P = Pen(m, m.CV, m.CH, m.J * 1.05)
    V, H, hv, hh, CD = P.V, P.H, P.hv, P.hh, D * 1.05
    q = CD * 0.52
    O = scale("O", m.O)
    cap, sway = m.caps, m.waist - 0.5
    mid = lambda share, much=1.0, H=H: min(max(C * (share + sway * much), H * 1.5 + C * 0.105), C - H * 1.5 - C * 0.105)   # where a capital's middle bar sits. H=H: the capitals' own, also when it is asked after H has become the figures'
    m.mid = mid                                                    # for the capitals drawn elsewhere
    ay = C * (0.338 - 0.02 * big + sway * 0.8)                      # the middle of an A's bar
    au = (ay + H * 0.47) / C                                       # an A's white starts here; a narrow heavy A is widened to keep some
    U, B, E, Av = max(scale("H", O * 0.885 * cap), 2 * V + 120), max(scale("B", O * 0.80 * cap), 2 * V + 100), scale("E", O * 0.715 * cap), max(scale("A", O * (0.985 + 0.04 * big) * cap), (68 + q * (2 - 0.6 * au)) / (1 - au) + 2.04 * q)
    room = lambda w, k: w + max(0, k * V - w) * 0.5                 # a narrow heavy capital gets half of the width its whites lack: k is its share of stems
    B = room(B, 3.45)
    Ry = P.ry(C + 2 * ov)
    Ct, Cb, Ch, Cl = C + ov - hh, -ov + hh, C - hh, hh             # level strokes: round letters', and those that end on a stem
    put("O", "oo", 0, O, P.ring(0, -ov, O, C + ov))
    qt = CD * (0.86 - 0.17 * big - 0.04 * m.heavy)                 # Q's tail, thinner than a stem (at 0.76 of our diagonals the Bold's clogged the counter: panel, 22 Dec 2026)
    qt = min(qt, (O - 2 * V) * 0.55)                               # and never much more than half of the white it crosses: a small capital's Black was shut by it (22 Dec 2026)
    if F["Q"] == "upright":
        tail = rect(O * 0.60 - qt / 2, -C * 0.15, O * 0.60 + qt / 2, H - ov + C * 0.085)      # through the bowl: a peg under it is lost at text size, and the Q reads as an O (panel, 22 Dec 2026)
    elif F["Q"] == "level":                                        # along the line, out of the bowl's foot and as thick: it goes past a straight side by more, or it is a nub there
        tail = rect(O * 0.52, -ov, O * (1.045 + 0.18 * m.flat), H * (1 - 0.06 * big) - ov)
    else:                                                          # both its ends are cut level, as the K's and the R's are; square ends look stuck on (panel, 22 Dec 2026)
        x1, y1, y0 = O * 0.965, -C * 0.085, C * (0.335 + 0.015 * big + 0.015 * m.heavy)      # its right end, its foot, its top inside the counter (at 0.24 of the capitals' height our Black's was a wedge with a sliver of white under it: panel, 22 Dec 2026)
        lean = (O * 0.37 - qt * 0.2) / (C * 0.42)                  # to the right for each unit down: about 50 degrees in a round O, steeper in a narrow one
        if F["Q"] == "cross":
            qt = min(qt, (O - 2 * V) * 0.44 / math.hypot(1, lean))      # white on both sides: at most half of the counter as drawn (our Blacks' filled 0.53 to 0.69: 22 Dec 2026)
        wide = qt * math.hypot(1, lean)                            # its width along a level cut
        foot = (x1 - wide / 2, y1)
        if F["Q"] == "below":                                      # it grows out of the bowl's stroke, a little longer, and leaves the counter alone
            qt = CD * (0.94 - 0.14 * big - 0.05 * m.heavy)         # a firm one, and longer: it looked timid beside the G and the R (panel, 22 Dec 2026)
            wide = qt * math.hypot(1, lean)
            foot, up = (O * 1.02 - wide / 2, -C * 0.135), unit(math.degrees(math.atan2(1, -lean)))
            ring = P.ring(0, -ov, O, C + ov)
            tail = slab(add(foot, up, (reached(ring[0], foot, up) + reached(ring[1], foot, up)) / 2), foot, qt, None, (1, 0))
        else:
            tail = slab((foot[0] - lean * (y0 - y1), y0), foot, qt, (1, 0), (1, 0))
    put("Q", "oo", 0, O, P.ring(0, -ov, O, C + ov), tail)
    cw = scale("C", O * 0.95)
    put("C", "ox", 0, cw, snug(lambda w: P.cee(w, -ov, C + ov), cw))
    gw, gb = scale("G", O * 0.965), C * (0.505 + sway * 0.5)
    gr = P.RV / 2
    # Under its bar a G keeps 0.13 of its height in white: where heavy strokes leave less the bar turns thinner, by up to 0.22, and
    # stands higher. Low Blacks had 0.03 there, and the counter ran out in a sliver (panel, 26 Dec 2026).
    lack = max(C * 0.13 - (gb - 2 * H + ov), 0)
    Hb = H - min(lack * 0.55, H * 0.22)                            # the bar's thickness
    gb += min(lack - H + Hb, C * 0.045)
    open_ = max(gw / 2 - 2 * gr - 1.6 * (gb - Hb - H + ov), 0) * 0.5      # and where that white is long and low its foot runs on level, so that it ends in an open corner, not a point

    def spur(x, y, cons, V):
        """The G's stem down to the line. Where the bowl all but reaches the line beside it, its foot runs on to the bowl,
        its edge upright at every weight between. In small capitals (footed) it always does, from inside the bowl's stroke to
        where the bowl is well under the line: a gap so small, or one at one weight only, would leave a sliver."""
        under = lambda t: min(lowest(c, x - V * (1 + t / 100)) for c in cons)
        if hasattr(m, "footed"):
            most = max(50, round(((x / 2) / V - 1) * 100))         # the bowl's own middle, its lowest point
            on = next((t for t in range(50, most, 5) if under(t) < -0.35 * ov), most) / 100
            return [poly((x, 0), (x, y), (x - V, y), (x - V, under(0) + H * 0.55), (x - V * (1 + on), 0))]
        lift = under(0)
        on = next((t for t in range(50, 200, 5) if under(t) < -0.35 * ov), 200) / 100   # where the bowl is well under the line, or a weight between would show a step
        far = x - V * (1 + on * max(0, min(1, (18 - lift) / 4)))
        hid = lift + H * 0.5                                       # inside the bowl's stroke
        return [poly((x, 0), (x, y), (x - V, y), (x - V, hid), (far, hid), (far, 0))]
    gees = lambda back: P.cee(gw, -ov, C + ov, [(gw - gr, gb - Hb / 2), (gw * 0.55, gb - Hb / 2)], min(Ry, gb - Hb + ov), back, Hb, open_)
    # A spurred G's bowl runs on up inside the stem, as far as its bar's top: with so tall a corner it leaves the line sooner, and
    # what stands beside its spur is a notch, not a nick (panel, 22 Dec 2026).
    stemmed = lambda back: P.cee(gw, -ov, C + ov, [(gw - gr, gb)], min(Ry, gb - Hb / 2 + ov), back) + [rect(gw * 0.55, gb - Hb, gw, gb)]
    # Without a spur its curve runs on up to the top of the bar, as round on the right as on the left. Ended under the bar, it was
    # squashed there and bulged like a jaw, the heavier the more (owner's note, 31 Dec 2026).
    G = gees(0) if F["G"] == "hook" else P.cee(gw, -ov, C + ov, [(gw - gr, gb)], min(Ry, gb + ov)) + [rect(gw * 0.55, gb - Hb, gw - gr, gb)]
    foot_ = V * (1 - 0.18 * big - 0.14 * m.heavy)                  # the foot of its spur, narrower as the stem grows
    if F["G"] == "hook" and not hasattr(m, "footed"):              # and the bowl leaves the line sooner, so that a notch 0.10 of the height stays between them, or as much of it as 0.05 of the width gives: a lower one looks like a nick (panel, 22 Dec 2026)
        G = next((g for g in (stemmed(b / 100) for b in range(6)) if lowest(g[0], gw - foot_) >= C * 0.10), stemmed(0.05))
    put("G", "os", 0, gw, G, *(spur(gw, gb - Hb / 2, G, V if hasattr(m, "footed") else foot_) if F["G"] == "hook" else []))
    put("I", "ss", 0, V, P.stem(0, 0, C))
    put("H", "ss", 0, U, P.stem(0, 0, C), P.stem(U - V, 0, C), rect(hv, mid(0.515) - hh, U - hv, mid(0.515) + hh))
    put("E", "sx", 0, E, P.stem(0, 0, C), rect(hv, 0, E, H), rect(hv, C - H, E, C), rect(hv, mid(0.52) - hh, E * 0.94, mid(0.52) + hh))
    put("F", "sx", 0, E * 0.96, P.stem(0, 0, C), rect(hv, C - H, E * 0.96, C), rect(hv, mid(0.485) - hh, E * 0.89, mid(0.485) + hh))
    put("L", "sx", 0, E * 0.93, P.stem(0, 0, C), rect(hv, 0, E * 0.93, H))
    tw = scale("T", E * 1.19)
    tb = H - m.heavy * min(max(X + 18 - (C - H), 0), H * 0.14)     # a Black's bar leaves small letters 18 units under it where at most 14 percent of it can
    put("T", "xx", 0, tw, rect(0, C - tb, tw, C), P.stem(tw / 2 - hv, 0, C))
    zw = scale("Z", E * 1.03)
    put("Z", "xx", 0, zw, zee(zw, C, H, CD * 0.96))
    dw_ = scale("D", O * 0.90 * (1 + cap) / 2)
    put("D", "so", 0, dw_, P.stem(0, 0, C), P.tube([(hv, Ch), (dw_ - hv, Ch), (dw_ - hv, Cl), (hv, Cl)], [H, V, H], (dw_ * 0.56, P.ry(C))))

    def lobe(w, y0, y1, r=0.5, waist=0, Hm=H, tight=0):
        """A bowl on the capital stem between two level strokes' middles. waist: its top (1) or foot (-1) meets another; Hm: how
        thick the stroke is that they share; tight: how much narrower its foot's corner turns outside, its counter's stays."""
        h = y1 - y0 + (H + Hm) / 2
        rx, ry = min(w * r, h * 0.62 + w * 0.12), P.bowl(h)
        return P.tube([(hv, y1), (w - hv, y1), (w - hv, y0), (hv, y0)], [Hm if waist == 1 else H, V, Hm if waist == -1 else H], [(rx - tight * (side == -1), min(h / 2, ry * P.loose(0.7)) if side == waist else ry) for side in (1, -1)], {1: (0,), -1: (1,)}.get(waist, ()), shift=[0, -tight])
    bm = mid(0.525)
    Hm = H * (1 - 0.18 * P.tight)                                  # a B's middle stroke gives way first where three crowd
    put("B", "so", 0, B, P.stem(0, 0, C), lobe(B * 0.945, bm, Ch, 0.48, -1, Hm), lobe(B, Cl, bm, 0.50, 1, Hm))
    pw = scale("P", B * 0.98)
    put("P", "so", 0, pw, P.stem(0, 0, C), lobe(pw, mid(0.455), Ch))
    rw = scale("R", B * 1.0)
    rj = mid(0.455)
    if F["R"] == "upright":
        # Where the bowl and the leg meet, a Bold's notch goes 0.28 of a stem deep, a Black's 0.065 of the height: both corners turn tighter outside, and the whites stay as they
        # are. Turning as the whites do they left a sharp nick, and beside it a bridge of 0.6 of a stem (panel, 26 Dec 2026).
        hb, ry = Ch - rj + H, min(rj * 0.62, C * 0.30)
        corners = (min(hb / 2, P.bowl(hb) * P.loose(0.7)), min(m.k, 0.60 + (m.k - 0.60) * 0.1)), (ry, m.k)      # each one's height and fullness, the bowl's as a tube's soft corner has it
        turn, leg = (max(rw * 0.5 - max(min(V * 0.28, C * 0.065) / shy(hh / high, k), V + 10), 0) * max(0, min(1, (max(V, H) - 90) / 67)) for high, k in corners)
        put("R", "ss", 0, rw, P.stem(0, 0, C), lobe(rw, rj, Ch, waist=-1, tight=turn), P.tube([(hv, rj), (rw - hv, rj), (rw - hv, 0)], [H, V], (rw * 0.5 - leg, ry), shift=[-leg]))
    else:
        put("R", "sd", 0, rw * 1.02, P.stem(0, 0, C), lobe(rw * 0.975, rj, Ch), diag(rw * 1.02 - q * 1.05, 0, rw * 0.56, rj, CD))
    ssw = scale("S", B * (1.03 + 0.03 * m.heavy))
    put("S", "oo", 0, ssw, Pen(m, V * (1 - 0.10 * m.heavy), H * (1 - 0.04 * m.heavy), P.J).ess(ssw, -ov, C + ov, 0.515 + sway * 0.6))
    put("U", "ss", 0, U * 0.985, P.tube([(hv, C), (hv, Cb), (U * 0.985 - hv, Cb), (U * 0.985 - hv, C)], [V, H, V], (U * 0.985 / 2, P.crisp(C, 0.30)), deep=H * 0.12))  # its corner, eased, ends at 0.36 of the height; its inside a little lower
    jw = max(scale("J", E * (0.80 if F["J"] == "flat" else 0.84) + V * (0.24 if F["J"] == "flat" else 0.50)), 2 * V + 70, 0 if F["J"] == "flat" else V * (2 + 0.90 * big - 0.30 * m.heavy))      # a Bold's white is never a slot (it was 0.6 of a stem: panel, 22 Dec 2026)
    if F["J"] == "flat":
        put("J", "xs", 0, jw, turned(P.arm(hv - jw, -C, ov, 0, ry=P.crisp(C, 0.27), at=0.60), 0, 0) if curled else P.tube([(jw - hv, C), (jw - hv, Cb), (0, Cb)], [V, H], (jw * 0.68, min(Ry, C * 0.36))))
    else:
        jay = P.tube([(jw - hv, C), (jw - hv, Cb), (hv, Cb), (hv, C * 0.5)], [V, H, V], (jw / 2, P.crisp(C, 0.27)), deep=H * 0.12, end=(-ov + P.reach(C, 0.335, 0.25), m.cut))
        put("J", "os", min(o[-1][0] for o in jay[0]), jw, jay)
    nw = scale("N", room(U * 1.02, 4.1))
    a = across(CD * 0.95 * pen(V - nw, C), nw - V * 0.3, C)
    Vn = V * lighter(m)                                            # where the diagonal is the pen's full stroke the uprights are its lighter ones: else a contrast Bold's N was a spot in the line (two of three reviewers, 22 Dec 2026)
    put("N", "ss", 0, nw, rect(0, 0, Vn, C), rect(nw - Vn, 0, nw, C), limb(nw - V * 0.10 - a / 2, 0, V * 0.10 + a / 2, C, CD * 0.95, 1, -1))
    mw = max(scale("M", room(U * 1.25 + V * 0.12, 5.0)), 2 * V + 1.9 * CD)
    if F["M"] == "upright":
        my = 0.0
        ends = []
        for s in (-1, 1):                                          # each diagonal's top corner lies 0.3 of a stem past the stem's inside edge: the white beside it runs well up
            a = V * 0.9
            for _ in range(6):
                top_ = max(V * 1.3 - a / 2, a / 2 + 1)
                a = CD * 0.90 * pen(s * (mw / 2 - top_), C - my) * math.hypot(mw / 2 - top_, C - my) / (C - my)
            ends.append((top_, a))
        (tl, al), (tr, ar) = ends                                  # the lighter one's foot stands flush with the other's
        put("M", "ss", 0, mw, rect(0, 0, Vn, C), P.stem(mw - V, 0, C), limb(mw / 2 - max(ar - al, 0) / 2, my, tl, C, CD * 0.90, 1, -1),
            limb(mw / 2 + max(al - ar, 0) / 2, my, mw - tr, C, CD * 0.90, -1, 1))
    else:
        mw *= 1.07
        sp = mw * 0.085
        side, ends = sp + hv + V * 0.485 * math.hypot(sp, C) / C, []
        for s in (-1, 1):                                          # as above, against the slanted stem
            a = V * 0.9
            for _ in range(6):
                a = CD * 0.88 * pen(s * (mw / 2 - side), C) * math.hypot(mw / 2 - side + a / 2, C) / C
            ends.append(max(side - a / 2, sp + a / 2))
        put("M", "dd", 0, mw, limb(hv, 0, sp + hv, C, V * 0.97), limb(mw - hv, 0, mw - sp - hv, C, V * 0.97),
            limb(mw / 2 - q * 0.24, 0, ends[0], C, CD * 0.88, 1, -1), limb(mw / 2 + q * 0.24, 0, mw - ends[1], C, CD * 0.88, -1, 1))
    ax = q * 1.02 + (Av / 2 - q * 1.26) * ay / C                   # the middle of its leg there
    legs = 1 - ay / C                                              # notched, they thin from the bar up: from higher, a Black's white ended in a needle (31 Dec 2026)
    put("A", "dd", 0, Av, limb(q * 1.02, 0, Av / 2 - q * 0.24, C, CD, 0, 1, legs), limb(Av - q * 1.02, 0, Av / 2 + q * 0.24, C, CD, 0, -1, legs), rect(ax, ay - H * 0.47, Av - ax, ay + H * 0.47))
    if F["A"] == "round":
        aw = max(U * 0.98, 2 * V + 120)
        put("A", "ss", 0, aw, P.tube([(hv, 0), (hv, Ct), (aw - hv, Ct), (aw - hv, 0)], [V, H, V], (aw / 2, min(Ry, C * 0.44))), rect(hv, mid(0.40) - hh, aw - hv, mid(0.40) + hh))
    put("V", "dd", 0, Av * 0.985, *vee(Av * 0.985, C, CD))
    ww = scale("W", Av * 1.47)
    put("W", "dd", 0, ww, *double(ww, C, CD * 0.92, F["W"] == "low"))
    xw = scale("X", Av * 0.965)
    xf, xt = (xw * 0.55 * max(z, 0) for z in (-sway, sway))         # the strokes cross where their feet and tops say
    put("X", "dd", 0, xw, diag(q * 1.05 + xf, 0, xw - q * 1.3 - xt, C, CD), diag(xw - q * 1.05 - xf, 0, q * 1.3 + xt, C, CD))
    yw, ya = scale("Y", Av * 0.965), C * (0.40 + sway * 0.8)
    a = CD * (1 + ((yw / 2 - hv) / (C - ya)) ** 2) ** 0.5
    yi = hv * max(1 - 1.8 * pen(1, 2), -0.9)                       # where the right arm ends: inside the stem, whatever the pen does
    put("Y", "dd", 0, yw, poly((0, C), (yw / 2 - hv, ya), (yw / 2 - hv, ya - 12), (yw / 2 + hv * 0.8, ya - 12), (yw / 2 + hv * 0.8, ya), (a * pen(-1, 2), C)),
        poly((yw, C), (yw - a * pen(1, 2), C), (yw / 2 + yi, ya), (yw / 2 + yi, ya - 26), (yw / 2 + hv, ya - 26), (yw / 2 + hv, ya)), P.stem(yw / 2 - hv, 0, ya + 20))      # the arms end at two heights inside the stem, never edge on edge
    kw = scale("K", B * 1.04 + V * 0.1)
    put("K", "sd", 0, kw, P.stem(0, 0, C), *arms(kw, C, 0.345 + sway * 0.8, 0.38, CD))

    # ------------------------------------------------ figures, between the capitals' stroke and the lowercase's
    P = Pen(m, (m.V + m.CV) / 2, (m.H + m.CH) / 2, m.J)
    V, H, hv, hh = P.V, P.H, P.hv, P.hh
    f = scale("figures", m.fig)
    Ct, Cb = C + ov - hh, -ov + hh
    figures(m, P, put, f, zed, C, Ct, Cb, D)
    ampersand(m, P, put, f, C, Ct, Cb)
    forms.redraw(m, put, out, p, limb)                             # the letters a design wants in another form
    for name, g in out.items():                                    # the edges are the ink's; a tail, an ear or a hook may hang out
        if g.cons and name not in ("i", "j", "dotlessi", "dotlessj", "g", "Q"):
            xs = [x[-1][0] for con in g.cons for x in con]
            g.x0, g.x1 = min(xs), max(xs)
    out["space"] = Glyph("xx", 0, 0, [], fixed=m.sp * m.fit)
    return out


def figures(m, P, put, f, zed, C, Ct, Cb, D):
    F, V, H, hv, hh, ov = m.form, P.V, P.H, P.hv, P.hh, m.ov
    q = D * 0.52
    rise = D * forms.pen(m)(1, 2, 0.6)                              # 4 and 7 follow the pen too, less than the letters: figures are read apart
    top = C + ov
    Hm = H * (1 - 0.13 * P.tight)                                  # the middle stroke of a 3, 5, 6 and 9, thinner where three crowd
    put("zero", "oo", 0, f * 1.02, P.ring(0, -ov, f * 1.02, top))
    x1 = f * (0.50 if F["one"] == "foot" else 0.60) - hv
    left = f * 0.10 if F["one"] == "foot" else x1 + V - max(f * 0.545, V + C * 0.185)      # a flag that never stands out less than 0.185 of the height: narrow Bolds and Blacks had 0.13 to 0.15, and it looked clipped (22 Dec 2026)
    drop, flag = C * 0.165, V * 0.98
    fall = drop / (x1 - left)                         # the flag's slope
    one = [poly((x1, 0), (x1 + V, 0), (x1 + V, C), (x1, C), (left, C - drop), (left, C - drop - flag * 1.12), (x1, C - flag * 1.12))]
    if F["one"] == "foot":
        put("one", "xx", f * 0.06, f * 0.94, *one, rect(f * 0.06, 0, f * 0.94, H))
    else:
        put("one", "xs", left, x1 + V, *one)
    end = P.reach(C, 0.29, 0.20)                                   # how far from the top or foot an open end stops
    big = P.ry(top + ov)
    if F["two"] == "turn":
        ym = C * 0.50
        r = P.ry(Ct - ym + H)
        put("two", "xx", 0, f, P.tube([(hv, C * 0.62), (hv, Ct), (f - hv, Ct), (f - hv, ym), (hv, ym), (hv, hh), (f, hh)], [V, H, V, H, V, H],
                                      [(f / 2, r)] * 4 + [(0, 0)], start=(top - end, m.cut)))
    else:
        yr, two = C - C * 0.275, f * 0.95                          # 0.93 of the zero
        fl = C * 0.10 * m.flat
        knee, a = (two * 0.985 - hv, C * 0.60), D                    # where the bowl's side and the neck would meet
        for _ in range(80):                                        # the neck's lower left corner lands on the foot's
            deg = math.degrees(math.atan2(H - knee[1], a / 2 - knee[0]))
            a = (a + D * 0.98 / math.sin(math.radians(-deg))) / 2
        el = add(knee, unit(deg), math.dist(knee, (a / 2, H)) * 0.30)
        put("two", "xx", 0, two, rect(0, 0, two, H), stroke(
            [N(hv * 1.1, yr - fl - C * 0.12, 90, V), N(hv * 1.1, yr + fl, 90, V, True), N(two * 0.49, Ct, 0, H, lean=(0, -min(m.stress, (two / 2 - V) * 0.19))), N(two * 0.985 - hv, yr + fl, 270, V),
             N(two * 0.985 - hv, yr - fl, 270, V, True), N(*el, deg, D * 0.98), N(a / 2, H, deg, D * 0.98, True)], m.k, m.ki,
            start=(top - end, m.cut), end=((0, H), 0), sink=H / 2))
    # 3
    if F["three"] == "flat":
        y = C * 0.55
        r = P.ry(y - Cb + H)
        put("three", "xo", 0, f, rect(f * 0.05, C - H, f * 0.96, C), zed(f * 0.96, f * 0.27, y + hh, C - H, H, D * 0.93),
            P.tube([(f * 0.27, y), (f - hv, y), (f - hv, Cb), (hv, Cb), (hv, C * 0.4)], [H, V, H, V], [(f * 0.52, r), (f / 2, r), (f / 2, r)], end=(end - ov, m.cut)))
    else:
        y = C * 0.525
        r1, r2 = P.bowl(Ct - y + (H + Hm) / 2), P.bowl(y - Cb + (H + Hm) / 2)
        u = f * 0.05
        put("three", "xo", 0, f, P.tube([(u + hv, C * 0.6), (u + hv, Ct), (f - u - hv, Ct), (f - u - hv, y), (f * 0.36, y)], [V, H, V, Hm],
                                        [((f - 2 * u) / 2, r1), ((f - 2 * u) / 2, r1), ((f - 2 * u) * 0.47, min((Ct - y + (H + Hm) / 2) / 2, r1 * P.loose(0.7)))], (2,), start=(top - end, m.cut)),
            P.tube([(f * 0.36, y), (f - hv, y), (f - hv, Cb), (hv, Cb), (hv, C * 0.4)], [Hm, V, H, V], [(f * 0.48, min((y - Cb + (H + Hm) / 2) / 2, r2 * P.loose(0.7))), (f / 2, r2), (f / 2, r2)], (0,), end=(end - ov, m.cut)))
    # 4
    f4, y = f * 1.08, C * getattr(m, "bar4", 0.272)               # its bar's middle; forge.sets lowers it to the line
    if F["four"] == "open":
        a = across(rise, f4 * 0.36 + D, C - y - hh)
        put("four", "xx", 0, f4, rect(0, y - hh, f4, y + hh), poly((0, y + hh), (0, y), (a, y), (a, y + hh), (f4 * 0.36 + a, C), (f4 * 0.36, C)), P.stem(min(f4 * 0.60, f4 * 0.87 - V), 0, C * 0.53))
    else:
        s = f4 * 0.835 - V
        a = across(rise * 0.93, s + V * 0.55, C - y - hh)
        put("four", "xx", 0, f4, rect(0, y - hh, f4, y + hh), P.stem(s, 0, C), poly((0, y + hh), (0, y), (a, y), (a, y + hh), (s + V * 0.55, C), (s + V * 0.55 - a, C)))
    # 5: its top bar, upright and bowl
    if m.flat >= 0.2:                                              # squared: the bowl runs level out of the upright
        y = C * 0.585
        r = P.bowl(y - Cb + H)
        xl = f * 0.075
        put("five", "xo", 0, f, rect(xl, C - H, f * 0.93, C), poly((xl, C), (xl, y - hh), (xl + V * 0.93, y - hh), (xl + V * 0.93, C)),
            P.tube([(xl + hv, y - 0), (f - hv, y), (f - hv, Cb), (hv, Cb), (hv, C * 0.4)], [H, V, H, V], [(f * 0.50, r), (f / 2, r), (f / 2, r)], end=(end - ov, m.cut)))
    else:                                                          # the bowl grows out of the upright as an arch does out of a stem
        # Its white rises from the upright's foot to the bowl's top in one even arc. That rise is 0.07 of the height or more: where strokes crowd,
        # the bowl's top is thinner and higher, the foot lower. And the less it rises for the stroke's weight and for its length, the less steeply it
        # sets off: straight up and at once level, a wide or a heavy 5 had a nib there and a sliver over its counter (panel, 26 Dec 2026).
        h5 = H * (1 - 0.20 * P.tight)
        y, w5, j5 = C * (0.655 + 0.012 * P.tight), V * 0.94, m.J    # the bowl's top, the upright's width, the branch: it starts level with the foot's corner, or a step shows there
        up5, x5 = min(C * 0.44, y - h5 - C * 0.07), f * 0.035      # the upright's foot
        rise5 = y - h5 - up5
        leave = min(84.5, 40 + 55 * rise5 / V, 10 + 175 * rise5 / max(f * 0.53 - x5 - w5, 1))      # degrees
        lean = math.tan(math.radians(5.5))
        side = lambda h: x5 + (h - up5) * lean                     # the upright's left edge
        r = (y + ov) / 2
        put("five", "xo", 0, f, poly((x5, up5), (x5 + w5, up5), (side(C) + w5, C), (side(C), C)), rect(side(C) + w5 / 2, C - H, f * 0.93, C),
            sprung(stroke([N(x5 + w5 - j5 * 0.498, up5 + j5 * 0.048, 90 - 5.5, j5), N(f * 0.53, y - h5 / 2, 0, h5), N(f - hv, (y - ov) / 2, 270, V), N(f / 2, Cb, 180, H), N(hv, r - ov, 90, V)],
                   m.k, m.ki, end=(min(end, r * 0.96, max(up5 + ov - C * 0.125, H * 1.2)) - ov, m.cut)), (x5 + w5, up5), leave, m.ki))     # clear of the upright's foot while that is above the bowl's foot, and never above its last node: the cut would fall on the bowl's far side and take the lower half away, as it did in small heavy fives (22 Dec 2026)
    # 6 and 9
    y = C * getattr(m, "bowl6", 0.588 - 0.045 * m.heavy)                              # the bowl's top stroke; the Black's is lower: the open end needs a white above it
    if F["six"] == "straight" and m.flat < 0.3:                    # a square bowl has no shoulder for a straight one to land on
        a, knee = (f * 0.64, C), (hv, C * 0.49)
        deg, side = math.degrees(math.atan2(knee[1] - C, knee[0] - a[0])), (y + hh - ov) / 2
        six = flat([P.ring(0, -ov, f, y + hh), stroke([N(*a, deg, D * 0.98), N(*add(knee, unit(deg), side - knee[1]), deg, D * 0.98, True), N(hv, side, 270, V)], m.k, start=(a, 0))])
    elif m.flat >= 0.2:                                            # squared: one stroke wound into itself, its join nearly level: reviewers preferred it to the round faces' in each of three rounds (22 Dec 2026)
        up = min(end, P.reach(C, 0.24, 0.18))                      # its end stays well over the bowl
        # Its head stands over its foot: at 0.44 and 0.525 of the width its two shoulders left a 9 leaning by 4.5% (owner, 22 Dec 2026).
        full = [min(k + 0.04, 0.76) for k in (m.k, m.ki)]           # its tall shoulder is fuller than a bowl's corner, or it looks slumped
        ry, j = P.bowl(y + hh + ov), min(P.J * 1.15, V)
        six = tube([(f * 0.985 - hv, C * 0.6), (f * 0.985 - hv, Ct), (hv, Ct), (hv, Cb), (f - hv, Cb), (f - hv, y + hh - Hm / 2), (V - j / 2, y + hh - Hm / 2), (V - j / 2, y - ry)], [V, H, V, H, V, Hm, j],
                   [(f * 0.475, min(P.steep(C, up, 0.27), max(up * (1 + 0.45 * m.ap), H * 1.5))), (f * 0.50, max(big, (top - (y + hh - ov) / 2) * 0.86 * (1 - m.flat))),
                    (f / 2, ry), (f / 2, ry), (f / 2, ry), (f / 2 - V + j, ry)], [full[0]] * 5 + [m.k] * 8, [full[1]] * 5 + [m.ki] * 8, m.stress, start=(top - up, min(m.cut, 24)))
    else:
        # An even bowl, and one long curve against its side: widest near the middle of the height, its foot under its head, turning
        # as fast into each quarter as it leaves the last. As one stroke wound into itself the white had a corner and a lean, the
        # side was widest at 0.40 of the height, and a 9 looked about to fall over (owner, 22 Dec 2026).
        up = min(P.reach(C, 0.27, 0.20) * (1 + 0.07 * m.heavy), top - y - hh - C * 0.06)      # how far from the top its open end stops: well over the bowl
        less = max(H * 1.12 - up, 0)                               # and under its own curve: where level strokes are heavier than upright ones a small capital's bowl makes room, or the cut misses it (22 Dec 2026)
        y, up = y - less, up + less
        ry, J = P.bowl(y + hh + ov), min(max(P.J * 1.15, V * 0.36), P.RV)      # its join never under 0.36 of a stem: carved as thin as a deeply notched design's branches it was a long black sliver between two whites (panel, 26 Dec 2026)
        x0 = f * 0.018                                             # the bowl's left side is in the curve, thin (J): it leaves it at the top alone
        mid = (x0 + f) / 2
        l, low, kf = x0 + P.RV - J, C * 0.465, min(m.k + 0.04, 0.76)      # low: where its side is widest
        # From there it runs on straight as far down as it must for the bowl to stay inside it (at): a light join is as thick as the curve
        # itself, and the bowl's corner came out through the curve's side and left a notch in it (panel, 26 Dec 2026).
        under, at = low, ry - ov
        for i in range(12):
            t = (under + at) / 2 if i else low
            under, at = (under, t) if hidden(mid, ry, m.k, t + ov, kf) <= l else (t, at)
        head = mid + (P.RV - J) * 0.8                              # its top lies further on, for a notch as deep as the weight needs
        bowl = P.tube([(l + J / 2, y), (f - P.RV / 2, y), (f - P.RV / 2, Cb), (l + J / 2, Cb)], [H, P.RV, H, J],
                      [(head - l, min((y + hh + ov) / 2, ry * P.loose(0.35))), (f - head, ry), (f - mid, ry), (mid - l, ry)], (0,), shift=[mid - head, mid - head, 0, 0], closed=True)
        left, right = (((a, ry - ov), (mid, h - ov), k) for a, h, k in ((l, 0, m.k), (l + J, H, m.ki))), (((a, ry - ov), (mid, h - ov), k) for a, h, k in ((f, 0, m.k), (f - V, H, m.ki)))      # the bowl's lower quarters, outside and inside
        full = tucked((V, at), (mid, H * 0.44 - ov), *left)
        into = [sum(q) / 2 for q in zip(*(middle(*q) for q in right))]      # it ends inside the bowl's other half: at the foot, an italic shows its corner
        six = flat([bowl, stroke(
            [N(f * 0.985 - hv, C * 0.55, 90, V), N(f * 0.985 - hv, top - min(P.steep(C, up, 0.27), max(up * (1 + 0.45 * m.ap), H * 1.5)), 90, V, True),
             N(f * 0.53, Ct, 180, H, lean=(min(m.stress, (f / 2 - V) * 0.19), 0)), N(hv, low, 270, V), N(hv, at, 270, V, True), N(mid, H * 0.22 - ov, 0, H * 0.44),
             N(*into, math.degrees(math.atan2(ry - H / 2, f - V / 2 - mid)), H * 0.44)],
            [m.k] * 4 + [kf, 0.6], [m.ki] * 4 + [full, 0.6], start=(top - up, min(m.cut, 24)))])     # below its middle the curve's inside hides in the bowl's side: only the bowl shapes the white
    put("six", "oo", 0, f, six)
    put("nine", "oo", 0, f, turned(six, f / 2, C / 2))
    put("seven", "xx", 0, f * 0.93, rect(0, C - H, f * 0.93, C), zed(f * 0.93, f * 0.185, 0, C - H, H, rise, foot=False))
    y = C * 0.525
    P8 = Pen(m, V, H * (1 - 0.10 * P.tight), P.J)                  # its three level strokes are thinner where they crowd (they were 0.17 of the height)
    put("eight", "oo", 0, f * 1.01, P8.ring(f * 0.045, y - P8.hh, f * 0.965, top, V=V * 0.95, waist=-1), P8.ring(0, -ov, f * 1.01, y + P8.hh, V=V * 0.98, waist=1))


def hidden(a, b, k, high, full):
    """Two quarter turns end in one point at the foot, a from the side: one is high tall and full full, the other b tall and k full.
    How far in from the first one's side the other has to start to stay 2.5 units inside it."""
    turn = lambda t, k: (t ** 3 + 3 * (1 - t) * t * t * (1 - k), (1 - t) ** 3 + 3 * (1 - t) ** 2 * t * (1 - k))      # from its side to its foot: how far in, and how high
    line = [turn(i / 60, full) for i in range(61)]
    most = 0
    for i in range(41):
        x, y = turn(i / 60, k)
        y *= b / high
        u, v = next((u, v) for u, v in zip(line, line[1:]) if v[1] <= y)
        at = u[0] + (v[0] - u[0]) * (u[1] - y) / (u[1] - v[1])
        most = max(most, a - (a * (1 - at) - 2.5) / (1 - x))
    return most


def shy(drop, k):
    """How far a corner a unit wide and high, k full, is from its side where it has come down by drop from its top."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        t = (lo + hi) / 2
        u = 1 - t
        lo, hi = (t, hi) if 1 - (u ** 3 + 3 * u * u * t + 3 * u * t * t * k) < drop else (lo, t)
    return 1 - (3 * u * u * t * k + 3 * u * t * t + t ** 3)


def sprung(cons, p, deg, k):
    """The curve that rises from the corner p to a level top, drawn again so that it sets off to the right at so many degrees."""
    out = []
    for con in cons:
        at, new = con[-1][-1], []
        for o in con:
            if o[0] == "C" and min(math.dist(p, at), math.dist(p, o[3])) < 1:
                up = math.dist(p, at) < 1
                h, g = _halves(p, unit(deg), o[3] if up else at, (1, 0), k)
                o = (("C", h, g, o[3]) if up else ("C", g, h, o[3]))
            new.append(o)
            at = o[-1]
        out.append(new)
    return out


def middle(a, b, k):
    """The middle of a quarter turn from a (upright) to b (level), k full."""
    return a[0] + (b[0] - a[0]) * (0.5 - 0.375 * k), b[1] + (a[1] - b[1]) * (0.5 - 0.375 * k)


def tucked(a, b, out, into):
    """How full a quarter from a (upright) to b (level) is when it runs half way between two others, each (its a, its b, its fullness):
    a stroke's hidden inside, which may show neither in the white of the bowl that covers it nor outside its line."""
    x, y = ((u + v) / 2 for u, v in zip(middle(*out), middle(*into)))
    lo, hi = 0.4, 0.98
    for _ in range(14):
        k = (lo + hi) / 2
        t0, t1 = 0, 1                                              # where it passes x, and whether it is over the middle there
        for _ in range(20):
            t = (t0 + t1) / 2
            u = 1 - t
            at = a[0] * (u ** 3 + 3 * u * u * t) + (b[0] - k * (b[0] - a[0])) * 3 * u * t * t + b[0] * t ** 3
            t0, t1 = (t, t1) if at < x else (t0, t)
        high = a[1] * u ** 3 + (a[1] - k * (a[1] - b[1])) * 3 * u * u * t + b[1] * (3 * u * t * t + t ** 3) > y
        lo, hi = (k, hi) if high else (lo, k)
    return k


def past(a, kt, ks, room, turn, js):
    """A quarter of a bowl, a wide, stands upright at its side, and the outline turns on from there into a slant. How far past the side
    the slant's line has to cross the upright, a share of the quarter's height, for one curvature on both sides of it: nearer, it shows an elbow.
    kt, ks: the quarter's fullness at its top and at its side; js: the turn's at the side; room: how far along the slant its other handle lies; turn: radians."""
    return ks / js * math.sqrt(room * math.sin(turn) / ((1 - kt) * a))


def storeys(m, p, g, big):
    """The g with two storeys, g wide. Its link and its loop are one stroke: out of the bowl's foot, swelling through its turn at the left,
    across as the loop's top, round, and back under itself. As a wire between two rings the letter fell in three pieces (panel, 26 Dec 2026)."""
    X, T, V, H, k, top = m.X, m.T, p.V, p.H, m.k, m.X + m.ov
    gy, yt = X * (0.320 + 0.015 * big - 0.010 * m.heavy), H * 0.72 + X * (0.022 * big - 0.005)      # the upper bowl's foot; the loop's top, which stands higher in a Bold, for its counter
    up, Vu = Pen(m, V, H * (1 - 0.09 * p.full - 0.07 * m.heavy), p.J), V * (0.90 - 0.06 * big - 0.07 * m.heavy)      # five level strokes: the upper bowl's give way first, or its counter closes (panel, 22 Dec 2026)
    # The loop is thinner than a stem in a Bold, or its counter is a slot, and thinnest where it comes back at the left. At 0.66 of a stem all
    # round the letter looked light (panel, 22 Dec 2026): now its top and its link carry weight, most in a face of high contrast, where they were hairlines.
    sharp = max(0, min(1, (0.72 - H / V) / 0.35))
    foot = H * (0.83 - 0.05 * big - 0.03 * m.heavy)
    roof = foot + (V - H) * 0.22 * sharp
    right, left, neck = V * (0.84 - 0.12 * big - 0.03 * m.heavy), V * (0.76 - 0.12 * big - 0.03 * m.heavy), V * (0.66 - 0.09 * big)      # its two sides, and the link's turn
    yt += (roof - foot) * 0.35
    xr, xn, xt, ys, ym = g * 0.970 - right / 2, g * (0.055 + 0.02 * big) + neck / 2, g * 0.46, yt - roof / 2, (yt + T) / 2      # middles: of the right side, the link's turn and the top, across; of the top and the loop, up
    side, own = (yt - T) / 2 * m.flat * min(1, m.flat / 0.25), (roof - foot) / 2      # half of what runs straight at its sides; its counter's middle lies so much lower
    out, turn = N(g * 0.44, gy + H * 0.5, 204, H * 0.62), []        # 24 degrees down, from inside the bowl's foot
    for z, x, y in (1, xn + neck / 2, yt), (-1, xn - neck / 2, yt - roof):            # each outline stands upright where its bend is even: how far from the top's middle
        a = add(out.p, (-out.d[1], out.d[0]), z * out.w / 2)
        i = add(a, out.d, (x - a[0]) / out.d[0])
        turn.append(ys - y - (i[1] - y) / (1 + past(xt - x, 0.72, 0.60, math.dist(a, i) * 0.5, math.radians(66), 0.9)))
    loop = stroke([out, N(xn, ys, 270, neck, lean=turn), N(xt, ys, 0, roof), N(xr, ym + side, 270, right, lean=(0, own)), N(xr, ym - side, 270, right, True, (0, own)),
                   N(g * 0.485, T + foot / 2, 180, foot), N(left / 2, ym - side, 90, left, lean=(0, -own)), N(left / 2, ym + side, 90, left, True, (0, -own)), N(xt, yt - roof + foot / 2, 0, foot)],
                  [(0.5, 0.9), (0.60, 0.72), k, k, k, k, k, k])
    # the ear grows out of the bowl's shoulder, square to it, and ends over the loop's side: longer, it ran into the next letter (panel, 26 Dec 2026)
    e, q, t = H * (0.82 - 0.12 * p.full), (3 * k + 4) / 8 * math.sqrt(2), math.radians(45 - 8 * sharp)
    end, cut = e * (1.20 - 0.14 * big), math.tan(math.radians(m.cut * 0.4))
    ear = stroke([N(g * 0.475 + (g * 0.445 - Vu / 2) * q * math.cos(t), (gy + top) / 2 + ((top - gy) / 2 - up.H / 2) * q * math.sin(t), 48, e * 0.85),
                  N(g * (0.99 - 0.025 * sharp) - cut * end / 2, X - end / 2, 0, end, lean=(cut * end / 2, -cut * end / 2))], 0.60)
    return [up.ring(g * 0.03, gy, g * 0.92, top, V=Vu, ry=p.low(top - gy)), loop, ear]


def ampersand(m, P, put, f, C, Ct, Cb):
    """One stroke: the leg up and over the upper bowl, down across itself, round the big bowl and up to the arm. Its two outlines are
    drawn each by itself, so that both bend on past a bowl's side, into the slant, as much as they did before it. Drawn from one middle
    line they stood upright for a moment at every side and then turned in an elbow, and the counters too (26 Dec 2026)."""
    V, H, D, ov = P.V, P.H, m.D, m.ov
    s, big = 1 - 0.0018 * max(V - 86, 0), max(0, min(1, (V - 86) / 64))      # it holds more strokes than any other: thinner as they grow
    V, H, D, w = V * s, H * (1 + s) / 2 * (1 - 0.06 * P.tight), D * s, C * (0.272 + 0.028 * big) + f * (0.805 - 0.026 * big)      # it widens by two thirds of what the figures do: as wide as they, a wide face's bowls were flat, with a pointed end (panel, 22 Dec 2026)
    H = min(H * (1 - 1.5 * max(0, H / C - 0.16)), C * 0.20)        # level strokes this heavy left the counters of a reversed face as slits (26 Dec 2026), and heavier ones no upper bowl at all
    thin = min(1, w * (0.57 + 0.045 * big) / (2.35 * V))           # and a narrow Black's upper bowl, among small capitals, keeps a counter of a third of its stroke: it had none left (26 Dec 2026)
    V = V * thin
    D = min(max(D * thin, V * 0.6), V * 1.15)                      # a leg much heavier than the bowls' sides would run over the upper bowl's white
    hv, hh, k = V / 2, H / 2, max(m.k * 0.97, 0.55)
    Ct, Cb, Hs = C + ov - hh, hh - ov, H * 1.06 - max(0, H - V) * 0.5      # the slant: where level strokes are the heavy ones, between them and the uprights
    square = max(0, min(1, (m.k - 0.60) / 0.10))
    ks = min(k, 0.58) + 0.05 * square                              # a quarter's fullness at the bowl's side: even a squared face's sides give a little, or the turn after them would be an elbow
    js, je = 0.90 - 0.10 * square, 0.50 + 0.06 * square            # the same of the turn into a slant, at the side and at the slant; a squared face's keeps a shoulder
    xl, xr = w * (0.125 - 0.025 * big) + hv, w * (0.695 + 0.02 * big) - hv      # the upper bowl's sides, wider in a Bold, which would fill it
    foot, xa, ya, Va = (w * 0.995 - D * 0.62, 0), w * 0.93 - hv, C * (0.445 + 0.040 * big), V * (1 - 0.07 * big)      # the leg's foot; the arm's end
    yu, yl = C * 0.795, C * 0.245                                  # where the bowls are widest
    ease = (0.08 + 0.12 * m.ease) * 0.38                           # what core.ease will take from the leg's turn, into its straight

    def turns(x0, x1, h0, h1):
        """Where between two sides a bowl turns that rises h0 to the one and h1 to the other: the taller, the wider."""
        return (x1 + math.sqrt(h1 / h0) * x0) / (1 + math.sqrt(h1 / h0))
    y1, y2, y3, xb = yu - C * 0.1, yu - C * 0.1, yl + C * 0.1, turns(hv, xa, yl - Cb, ya - Cb)      # where the slants' middle lines cross the sides'
    for _ in range(20):
        up, down = math.atan2(y1, xl - foot[0]), math.atan2(y3 - y2, hv - xr)
        leg, fall, half = math.dist(foot, (xl, y1)), math.dist((xr, y2), (hv, y3)), (xr - xl) / 2
        y1 = yu - (Ct - yu) * past(half, k, ks, leg * 0.24 * (1 - je - ease), up - math.pi / 2, js)
        y2 = yu - (Ct - yu) * past(half, k, ks, fall / 2 * (1 - je), -down - math.pi / 2, js)
        y3 = yl + (yl - Cb) * past(xb - hv, k, ks, fall / 2 * (1 - je), -down - math.pi / 2, js)
    u, d, rise, dive = unit(math.degrees(up)), unit(math.degrees(down)), up - math.pi / 2, -down - math.pi / 2
    to = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    sides, least = [], C * 0.012                                   # the least a quarter rises: where strokes leave no white, it is still drawn, for the checks to refuse
    for z in (1, -1):                                              # the outline on the left hand of the way the stroke is written, then on the right
        x1, x2, x3, x4, yt, yb = xl - z * hv, xr + z * hv, hv + z * hv, xa - z * Va / 2, Ct + z * hh, Cb + z * hh
        a = add(add(foot, u, leg * 0.76), (-u[1], u[0]), z * D / 2)                 # where the leg starts to turn
        c = add(((xr + hv) / 2, (y2 + y3) / 2), (-d[1], d[0]), z * Hs / 2)      # on the slant
        i1, i2, i3 = add(a, u, (x1 - a[0]) / u[0]), add(c, d, (x2 - c[0]) / d[0]), add(c, d, (x3 - c[0]) / d[0])
        b = to(i2, i3, 0.5)                                        # its middle, where the one bend gives way to the other
        xt, foot_ = (x1 + x2) / 2 - (0 if z > 0 else min(m.stress, (x2 - x1) * 0.095)), min(m.stress, (xb - V) * 0.19) if z > 0 else 0
        k1 = k2 = k3 = k
        x, n3 = xb, yl - Cb
        for _ in range(8):                                         # the quarters' heights, and handles that give the top and the foot one curvature too
            n1 = max(least, (yt - i1[1]) / (1 + past(xt - x1, k1, ks, math.dist(a, i1) * (1 - je - ease), rise, js)))
            n2 = max(least, (yt - i2[1]) / (1 + past(x2 - xt, k2, ks, math.dist(b, i2) * (1 - je), dive, js)))
            n3 = max(least, (i3[1] - yb) / (1 + past(x - x3, k3, ks, math.dist(b, i3) * (1 - je), dive, js)))
            x = turns(x3, x4, n3, ya - yb) + foot_
            h1, h3 = k * (x2 - x1) / (1 + math.sqrt(n2 / n1)), k * (x4 - x3) / (1 + math.sqrt((ya - yb) * (1 - k) / (n3 * (1 - ks))))
            h2, h4 = k * (x2 - x1) - h1, k * (x4 - x3) - h3
            k1, k2, k3 = (min(0.9, q) for q in (h1 / (xt - x1), h2 / (x2 - xt), h3 / (x - x3)))
        s1, s2, s3 = (x1, yt - n1), (x2, yt - n2), (x3, yb + n3)
        sides.append([("M", add(a, u, -a[1] / u[1])), ("L", a), ("C", to(a, i1, je), to(s1, i1, js), s1), ("C", (x1, s1[1] + n1 * ks), (xt - h1, yt), (xt, yt)),
                      ("C", (xt + h2, yt), (x2, s2[1] + n2 * ks), s2), ("C", to(s2, i2, js), to(b, i2, je), b), ("C", to(b, i3, je), to(s3, i3, js), s3),
                      ("C", (x3, s3[1] - n3 * ks), (x - h3, yb), (x, yb)), ("C", (x + h4, yb), (x4, ya - (ya - yb) * k), (x4, ya))])
    back = flip(sides[1])
    put("ampersand", "od", 0, w, wind(sides[0] + [("L", back[0][1])] + back[1:]))
