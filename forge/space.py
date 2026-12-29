"""Bearings and kerning, worked out from the outlines: space(Ms, Gs), then kern(Ms, Gs).

The white between two glyphs is one number: the gap at each level, meaned so that the narrow levels count most.
A pair stands right when its white is the rhythm, which is the n's counter times a share. Every distance in the
font (n to n, T to o, a hyphen to a V) is solved from that one rule; bearings are what a glyph needs on average
beside n and o or H and O, kerning is what is left over.

The constants were set on 21 and 22 Dec 2026 and mended by eye since: very round letters (EVEN), hollow sides (EASE), and
the least distances of an r, of the bars of t and f, and of what follows an f.
"""
import unicodedata
from functools import lru_cache

import numpy as np
from fontTools.agl import toUnicode

STEP, LOW, HIGH = 4, -360, 1240                                    # the levels an edge is read at
LEVELS = np.arange(LOW, HIGH, STEP) + STEP / 2
Y = LEVELS.reshape(-1, 2).mean(1)                                  # the model's own levels, twice as coarse

SLOPE = 0.44         # an edge is felt above and below itself, this much further off for each unit
POWER = (2.5, 1.2)   # how much more the narrow levels count than the wide ones, and the least a very round o may lower it to
EVEN = 1.13          # the plain white of two o's over two n's: past it an o looks loose, so the power comes down. For small letters only:
                     # brought down with the o's, round capitals crowded (panel, 22 Dec 2026)
EVEN_CAPS = 1.13     # two O's over two H's as the check measures them, each side at most 60 deep. The check stops
                     # at 1.18, which very tight designs passed (22 Dec 2026)
DEPTH = 132          # the deepest a side counts, from its furthest point
OPEN = 330           # the widest a gap counts, from its narrowest
OUTSIDE = 0.37       # weight of the levels only one of the two reaches
REACH = 32           # units past its ink a glyph still counts as reaching, so nothing hangs on a hair

SHARE = {400: 0.585, 700: 0.61, 300: 0.57, 900: 0.625}             # n to n, share of the n's counter. 22 Dec 2026:
                                                                   # up from 0.56, 0.59, 0.545 and 0.61, which set text too tight
RHYTHM = {"ll": 1, "uu": 1.135, "ul": 1.06, "ff": 1.18}            # each kind of pair's white beside the lowercase's
CLEAR = 0.24                                                       # the nearest two shapes may come, share of the rhythm
LEAST = 6                                                          # kerning smaller than this is dropped
MOST = (-0.68, 0.15)                                               # and this is the most, share of the Regular's rhythm
TUCK = {"T": (-0.16, -0.38)}                                       # what lowercase tucks further under a capital than the model says, and v w y

# Two capitals that lean or hang over each other the depth limit sets too loose, so these are set by the plain white
# between them: its area over the length of the channel, in capital rhythms (22 Dec 2026). Ay the same way, over the
# x-height: a curved tail hides it from the model.
CHANNEL = {"AV": 1.28, "AW": 1.25, "AY": 1.60, "AT": 1.62, "LT": 2.15, "LV": 2.10, "LY": 2.25, "LW": 2.25, "Ay": 1.12}
ARCH = 0.045                                                       # what an arched A gives an overhanging arm beside it, share of the rhythm: about 7 units
CHANNEL |= {k[::-1]: v for k, v in CHANNEL.items() if k[0] == "A" and k.isupper()}
SIGN = 0.24                                                        # the least bearing of a sign: a quote must not eat the word space beside it

# What the model misses, in thousandths of the rhythm (left, right): bars that reach out are let nearer, flat and slanted
# letters stand a little further off.
NUDGE = {"t": (-80, -100), "f": (-90, -30), "j": (-60, 0), "k": (0, -80), "r": (0, -35), "e": (0, -35), "v": (35, 35), "w": (15, 15),
         "y": (35, 35), "z": (45, 40), "A": (0, 45), "E": (0, -40), "L": (0, 50), "T": (20, 45), "V": (35, 45), "Y": (40, 70), "X": (15, 30),
         "two": (60, 40), "seven": (70, 50), "six": (0, -30), "nine": (-30, -30)}
# Sides with one thin part far out before a deep hollow: the model sees the part and not the hollow. Each side's plain
# white (the mean gap over the letter's height, beside a flat and a round letter) may be this much, over that of n with o
# (H with O); half of what is past it comes off the bearing, at most the last number of the rhythm. [Regular, Bold].
EASE = {("r", 1): (1.46, 1.44, 0.22), ("C", 1): (1.25, 1.33, 0.2), ("G", 1): (1.12, 1.17, 0.2), ("J", 0): (1.32, 1.48, 0.2),
        ("g", 1): (1.14, 1.14, 0.15), ("one", 0): (1.30, 1.36, 0.05), ("one", 1): (1.05, 1.05, 0.12)}
# The least bearing of a letter that leans or reaches out, shares of an n's (a capital's of an H's): the model lets it in as far
# as the letter beside it allows, but beside a word space, a quote or a figure nothing kerns it back out, and the space closes up.
# Set 22 Dec 2026.
OUT = {"v": (0.29, 0.29), "w": (0.29, 0.29), "y": (0.29, 0.29), "x": (0.29, 0.29), "f": (0.14, 0.12), "t": (0.11, 0.18), "r": (0, 0.25), "k": (0, 0.13),
       "A": (0.24, 0.24), "V": (0.24, 0.24), "W": (0.24, 0.24), "X": (0.26, 0.26), "Y": (0.24, 0.24), "T": (0.40, 0.40), "K": (0, 0.27), "L": (0, 0.42)}
FORM = {"g": "double", "one": "foot"}                              # the form that has the hollow, where a letter has more than one
# The nearest two lowercase letters come, share of the white between two n's: first letters, second letters, how near. A first
# letter in STEM counts only where its right side runs straight up (an l with a tail does not). The model lets these shrink
# as the weight grows, and they hardly should (22 Dec 2026).
STEM = "adghijlmnqu"
NEAREST = [(STEM, "vwy", 0.65), (STEM, "x", 0.62), (STEM, "t", 0.60), (STEM, "f", 0.56), ("vwy", "bhiklmnpru", 0.62), ("z", "vwy", 0.54), ("vwy", "z", 0.54), ("bopes", "vwy", 0.74), ("vwy", "acdegoqs", 0.72),
           ("bope", "t", 0.60), ("bope", "f", 0.58), ("cs", "tf", 0.50), ("r", "bhiklmnpru", 0.60), ("r", "vwyxz", 0.36), ("ft", "vwyx", 0.42), ("ft", "z", 0.50),
           ("vwyxk", "ft", 0.34), ("vwyxk", "vwyx", 0.30)]         # an r closer to a stem and rn is an m
EAR = ("g", "abcdefghijklmnopqrstuvwxyz", 0.34)                    # what follows the ear of a two-storey g: at 0.16 it all but touched an s (22 Dec 2026)
BARS = ("frt", "ft", 0.40)                                         # the bars of t and f, and an r's arm, stand just so far apart: a clear gap, never a sliver nor a hole
UNSEEN = "jy"                                                      # letters whose tails the model does not see: they pass under the letter before, and only must not touch it
AFTER_F = {q: 0.62 for q in "'\"\u2018\u2019\u201c\u201d"} | {q: 0.46 for q in "?!)]}*"}     # and what stands under or before its hook
# Extra room beside a sign, in hundredths of the rhythm (left, right). Before a stop it is
# little: with more, in a headline, our commas stood apart from their words (panel, 22 Dec 2026).
ROOM = {".": (21, 28), ",": (24, 36), ":": (14, 18), ";": (19, 25), "-": (10, 10), "\u2013": (-8, -8), "\u2014": (-8, -8), "/": (22, 30),
        "(": (27, 46), ")": (46, 27), "[": (22, 42), "]": (42, 22), "{": (27, 46), "}": (46, 27), "\u201c": (10, 14), "\u201d": (24, 10),
        "\u2018": (10, 14), "\u2019": (24, 10), "'": (45, 45), '"': (45, 45), "!": (15, 15), "?": (28, 25), "@": (6, 6), "&": (9, 4),
        "\u00ab": (9, 6), "\u00bb": (6, 9), "\u2039": (9, 6), "\u203a": (6, 9), "*": (25, 25), "\u2026": (28, 28), "\u00b7": (28, 28),
        "\u2022": (20, 20), "\u201a": (33, 36), "\u201e": (33, 36), "\u00a1": (15, 15), "\u00bf": (25, 28), "\\": (30, 22), "_": (-60, -60),
        "|": (45, 45), "\u00a6": (45, 45)}
ROOM_ELSE = (12, 12)


def lines(glyphs):
    """The outlines of some glyphs as straight pieces (x0, y0, x1, y1), each curve in twelve, and the glyph each belongs to.
    Two masters' pieces come in the same order: what lies between them is their mean."""
    straight, curved, of, bent = [], [], [], []
    for i, g in enumerate(glyphs):
        for con in g.cons:
            last = con[0][1]
            for o in con[1:]:
                if o[0] == "C":
                    curved.append((last, *o[1:]))
                    bent.append(i)
                else:
                    straight.append((*last, *o[1]))
                    of.append(i)
                last = o[-1]
            straight.append((*last, *con[0][1]))
            of.append(i)
    t = np.linspace(0, 1, 13)[:, None]
    u, (a, b, c, d) = 1 - t, np.array(curved, float).reshape(-1, 4, 2).transpose(1, 0, 2)[:, :, None]
    q = a * u ** 3 + 3 * b * u * u * t + 3 * c * u * t * t + d * t ** 3
    return (np.concatenate([np.array(straight, float).reshape(-1, 4), np.concatenate([q[:, :-1], q[:, 1:]], 2).reshape(-1, 4)]),
            np.concatenate([np.array(of, int), np.repeat(np.array(bent, int), 12)]))


def edges(pieces, of, n):
    """The left and the right edge of each of n glyphs' ink at every level (inf and -inf where a level has none)."""
    x0, y0, x1, y1 = pieces.T
    first, past = np.searchsorted(LEVELS, np.minimum(y0, y1)), np.searchsorted(LEVELS, np.maximum(y0, y1))
    many = past - first                                            # the levels each piece crosses
    at = np.repeat(np.arange(len(pieces)), many)
    level = np.arange(len(at)) - np.repeat(np.cumsum(many) - many - first, many)
    x = x0[at] + (LEVELS[level] - y0[at]) / (y1 - y0)[at] * (x1 - x0)[at]
    lo, hi = np.full(n * len(LEVELS), np.inf), np.full(n * len(LEVELS), -np.inf)
    np.minimum.at(lo, of[at] * len(LEVELS) + level, x)
    np.maximum.at(hi, of[at] * len(LEVELS) + level, x)
    return lo.reshape(n, -1), hi.reshape(n, -1)


@lru_cache(None)
def char(name):
    return toUnicode(name.split(".")[0])[:1]


@lru_cache(None)
def kind(name):
    """l a lowercase letter, u a capital, f a figure, s any other sign."""
    c = char(name)
    return {"Ll": "l", "Lu": "u", "Lt": "u", "Nd": "f"}.get(unicodedata.category(c), "s") if c else "s"


def cone(d):
    """An edge as it is felt at every level: near its ink too, fainter with distance."""
    d = np.minimum(d, 5000)
    out = d.copy()
    s = SLOPE * (Y[1] - Y[0])
    for i in range(1, len(Y)):
        out[:, i] = np.minimum(out[:, i], out[:, i - 1] + s)
    for i in range(len(Y) - 2, -1, -1):
        out[:, i] = np.minimum(out[:, i], out[:, i + 1] + s)
    return np.minimum(out, out.min(1, keepdims=True) + DEPTH)


def reach(d):
    on, n = np.isfinite(d), round(REACH / (Y[1] - Y[0]))
    out = on.copy()
    for i in range(1, n + 1):
        out[:, i:] |= on[:, :-i]
        out[:, :-i] |= on[:, i:]
    return out


def distance(R, L, target, power, on=None, turns=9):
    """How far apart to set each of R (right sides as they are felt and as they reach, see cone and reach) and each of L
    (left sides), so that their white is the target. Rows R, columns L. on: the only pairs that are asked for."""
    (A, ra), (B, rb) = R, L
    target = np.broadcast_to(np.asarray(target, float), (len(A), len(B)))
    out = np.zeros(target.shape)
    for i in range(len(A)):
        js = np.arange(len(B)) if on is None else np.nonzero(on[i])[0]
        if not len(js):
            continue
        z = ra[i] | rb[js].any(0)                                  # levels neither reaches say nothing
        a, b, want = ra[i, z], rb[js][:, z], target[i, js]
        w = np.where(a & b, 1.0, np.where(a | b, OUTSIDE, 0.0))
        w /= w.sum(1, keepdims=True)
        g = A[i, z] + B[js][:, z]
        near = g.min(1, keepdims=True)
        g = np.minimum(g, near + OPEN)
        p = power * np.clip(want / 105, 0.4, 1)                    # a tight face's round letters are judged more by their whole white
        d = np.maximum(want - near[:, 0], 4 - near[:, 0])
        for _ in range(turns):
            white = (w * np.maximum(g + d[:, None], 4) ** -p[:, None]).sum(1) ** (-1 / p)
            d = np.maximum(d + want - white, 4 - near[:, 0])
        out[i, js] = d
    return out


def apart(R, L, room):
    """The least distance that keeps every point of one from every point of the other by room (all levels)."""
    n = int(room // STEP)
    far = np.where(np.isfinite(R), R, 9999.0)
    fat = far - room
    for i in range(1, n + 1):
        s = np.sqrt(room ** 2 - (i * STEP) ** 2)
        fat[:, i:] = np.minimum(fat[:, i:], far[:, :-i] - s)
        fat[:, :-i] = np.minimum(fat[:, :-i], far[:, i:] - s)
    fat, L = fat.astype("f4"), np.where(np.isfinite(L), L, 9999.0).astype("f4")
    return np.stack([-(f + L).min(1) for f in fat])


class Sides:
    """Every glyph's two sides in one master: depths from x0 and from x1, fine and coarse."""

    def __init__(s, G, names):
        s.at = {g: i for i, g in enumerate(names)}
        s.x0, s.x1 = (np.array([getattr(G[g], z) for g in names], float)[:, None] for z in ("x0", "x1"))
        s.pieces, s.of = lines([G[g] for g in names])
        lo, hi = edges(s.pieces, s.of, len(names))
        s.L, s.R = lo - s.x0, s.x1 - hi
        under = np.array([char(g) in tuple(UNSEEN) and kind(g) == "l" for g in names])[:, None] & (LEVELS < 0)
        s.l, s.r = ((cone(d), reach(d)) for d in (np.where(under, np.inf, x).reshape(len(names), -1, 2).min(2) for x in (s.L, s.R)))      # as felt, and where they reach
        s.power = POWER[0]

    def set(s, a, b, target, on=None):
        i, j = [s.at[g] for g in a], [s.at[g] for g in b]
        return distance([x[i] for x in s.r], [x[j] for x in s.l], target, s.power, on)

    def towards(s, o, u):
        """Both sides of every glyph between this master and another, u of the way."""
        mix = lambda a, b: a + (b - a) * u
        lo, hi = edges(mix(s.pieces, o.pieces), s.of, len(s.at))
        return lo - mix(s.x0, o.x0), mix(s.x1, o.x1) - hi


def root(G, g, side=None):
    """The glyph whose bearings g takes, or, given a side, the one it kerns like there."""
    for _ in range(8):
        x = G[g]
        to = (getattr(x, side) if side else None) or x.base
        if not to or to == g or to not in G:
            break
        g = to
    return g


def rhythm(m, G):
    n = G["n"]
    return SHARE[m.weight] * (0.85 * (n.x1 - n.x0 - 2 * m.V) + 0.15 * 210) * m.fit      # a very narrow or wide n pulls a little less


def nudge(m, g, side, t):
    return NUDGE.get(g.split(".")[0], (0, 0))[side] * t / 1000 + m.eased.get((g, side), 0)


def plain(S, a, b, d, top, deep=300):
    """The mean gap between two glyphs set d apart, over the height they share."""
    on = (LEVELS > top * 0.03) & (LEVELS < top * 0.97)
    return np.minimum(np.minimum(S.R[S.at[a]], deep) + np.minimum(S.L[S.at[b]], deep) + d, 300)[on].mean()


def powered(S, a, b, gaps, top, most, deep=300):
    """The power at which two of b look no further apart than so many times two of a, as near as it may go. gaps: the distances of the two pairs at a power."""
    lo, hi = POWER[::-1]
    for i in range(8):
        S.power = hi if i == 0 else (lo + hi) / 2
        daa, dbb = gaps()
        loose = plain(S, b, b, dbb, top, deep) > most * plain(S, a, a, daa, top, deep)
        if i == 0 and not loose:
            break
        if i:
            lo, hi = (lo, S.power) if loose else (S.power, hi)
    return S.power


def eased(S, m, t, B, own):
    """What comes off the sides in EASE: {(glyph, side): units}, never more than nothing."""
    out = {}
    for (name, side), most in EASE.items():
        for g in own:
            if g.split(".")[0] != name or m.form.get(name) != FORM.get(name, m.form.get(name)):
                continue
            top = m.X if kind(g) == "l" else m.C
            if np.isinf(S.L[S.at[g]][np.searchsorted(LEVELS, [top * 0.1, top * 0.9])]).any():
                continue                                           # a small raised or lowered form
            flat, rnd = {"l": ("n", "o"), "u": ("H", "O"), "f": ("zero", "eight")}[kind(g)]
            ref = ("n", "o") if kind(g) == "l" else ("H", "O")
            even = plain(S, *ref, B[ref[0]][1] + B[ref[1]][0], top)
            whites = [plain(S, *((g, q) if side else (q, g)), B[g][side] + B[q][1 - side], top) for q in (flat, rnd)]
            out[g, side] = -float(np.clip((np.mean(whites) - most[m.bold] * even) / 2, 0, most[2] * t))
    return out


LOWER, UPPER, TEN = "abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "zero one two three four five six seven eight nine".split()


def space(Ms, Gs):
    """Sets lsb and adv on every glyph of every master."""
    wide = {k: [] for k in "luf"}
    for m, G in zip(Ms, Gs):
        for g in G.values():
            if g.fixed is not None:
                g.lsb, g.adv = g.x0, g.fixed
        own = [g for g in G if G[g].fixed is None and root(G, g) == g]
        for g in own:
            if not G[g].cons:
                G[g].lsb, G[g].adv = 0, G[g].adv or m.sp
        own = [g for g in own if G[g].cons]
        S = Sides(G, own)
        d = rhythm(m, G)
        m.power, m.eased = powered(S, "n", "o", lambda: (d, S.set(["o"], ["o"], white(S, "n", d))[0, 0]), m.X, EVEN), {}
        t = white(S, "n", d)

        def beside(a, b, T):
            """The bearings of a and b standing evenly beside each other: a's halves its distance to itself."""
            daa, dab, dba, dbb = (S.set([p], [q], T)[0, 0] for p, q in ((a, a), (a, b), (b, a), (b, b)))
            ha = daa / 2
            return [ha, ha], [(2 * (dab - ha) + dbb / 2) / 3, (2 * (dba - ha) + dbb / 2) / 3]
        m.power_caps = powered(S, "H", "O", lambda: [sum(v) for v in beside("H", "O", t * RHYTHM["uu"])], m.C, EVEN_CAPS, 60)
        S.power = m.power
        B = {}

        def context(names, pair, a, b):
            """Bearings from standing evenly beside a and b, whose own come first."""
            T = t * RHYTHM[pair]
            B[a], B[b] = beside(a, b, T)
            if m.weight not in (400, 700):                         # an outer weight's round letters stand clear of each other without kerning
                B[b] = [max(v, CLEAR * t / 2, 11) for v in B[b]]
            rest = [g for g in names if g not in (a, b)]
            if rest:
                lefts, rights = S.set([a, b], rest, T), S.set(rest, [a, b], T)
                for i, g in enumerate(rest):
                    B[g] = [(lefts[0, i] - B[a][1] + lefts[1, i] - B[b][1]) / 2 + nudge(m, g, 0, t),
                            (rights[i, 0] - B[a][0] + rights[i, 1] - B[b][0]) / 2 + nudge(m, g, 1, t)]
        by = {k: [g for g in own if kind(g) == k] for k in "lufs"}
        context(by["l"], "ll", "n", "o")
        S.power = m.power_caps
        context(by["u"], "uu", "H", "O")
        S.power = m.power
        # Figures: the bearings that leave the least to kern among the ten.
        ten = [g for g in TEN if g in own]
        if ten:
            D = S.set(ten, ten, t * RHYTHM["ff"])
            r = l = np.full(len(ten), D[0, 0] / 2)
            for _ in range(8):
                r = (D - l).mean(1)
                l = (D - r[:, None]).mean(0)
            off = (l[0] - r[0]) / 2
            for i, g in enumerate(ten):
                B[g] = [l[i] - off + nudge(m, g, 0, t), r[i] + off + nudge(m, g, 1, t)]
            ctx, more = [g for g in ("zero", "eight") if g in ten], [g for g in by["f"] if g not in ten]
            for g in more:
                B[g] = [np.mean([S.set([c], [g], t * RHYTHM["ff"])[0, 0] - B[c][1] for c in ctx]),
                        np.mean([S.set([g], [c], t * RHYTHM["ff"])[0, 0] - B[c][0] for c in ctx])]
        # Signs: beside n, o, H and O, with room of their own.
        ctx = ["n", "o", "H", "O"]
        if by["s"]:
            lefts, rights = S.set(ctx, by["s"], t), S.set(by["s"], ctx, t)
            for i, g in enumerate(by["s"]):
                room = ROOM.get(char(g), ROOM_ELSE)
                B[g] = [max(np.mean([lefts[j, i] - B[c][1] for j, c in enumerate(ctx)]) + room[0] * t / 100, SIGN * t),
                        max(np.mean([rights[i, j] - B[c][0] for j, c in enumerate(ctx)]) + room[1] * t / 100, SIGN * t)]
        m.eased = eased(S, m, t, B, own)
        for (g, side), v in m.eased.items():
            B[g][side] += v
        for g in by["l"] + by["u"]:
            like = B["n" if kind(g) == "l" else "H"][0]
            B[g] = [max(v, k * like) if k else v for v, k in zip(B[g], OUT.get(g.split(".")[0], (0, 0)))]
        for k, chars in (("l", LOWER), ("u", UPPER), ("f", TEN)):      # a line of the Bold never sets shorter than the Regular's, nor one of any weight than a lighter one's
            few = [g for g in chars if g in B]
            wide[k].append(sum(G[g].x1 - G[g].x0 + sum(B[g]) for g in few) / max(len(few), 1))
            more = 0 if m is Ms[0] else wide[k][int(m.heavy)] + (-2.5 if m.weight == 300 else 2.5) - wide[k][-1]
            more = (min if m.weight == 300 else max)(more, 0) / 2
            wide[k][-1] += 2 * more
            for g in by[k] if more else ():
                for side in (0, 1):
                    B[g][side] += more
                    m.eased[g, side] = m.eased.get((g, side), 0) + more
        for g, (l, r) in B.items():
            G[g].lsb, G[g].adv = float(l), float(l + G[g].x1 - G[g].x0 + r)
        for g in G:
            if G[g].lsb is None:
                b, x = G[root(G, g)], G[g]
                x.lsb = b.lsb
                x.adv = b.adv if b.fixed is not None else b.adv + (x.x1 - x.x0) - (b.x1 - b.x0)


def white(S, g, d):
    """The white between a glyph and itself when set d apart."""
    lo, hi = 1.0, 900.0
    for _ in range(18):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if S.set([g], [g], mid)[0, 0] < d else (lo, mid)
    return lo


def wanted(a, b):
    """Which rhythm a pair follows if it is one that occurs, else None."""
    ka, kb = kind(a), kind(b)
    if ka + kb in ("ll", "uu", "ul", "ff"):
        return RHYTHM[ka + kb]
    if "s" not in (ka, kb):
        return None
    ca, cb = char(a), char(b)
    if ka == kb:                                                   # a stop with a quote, a slash with a slash
        both = {ca, cb}
        if both <= QUOTES:
            return None
        return 1 if both == {"/"} or (both & set(".,\u2026") and both & QUOTES) else None
    for c in (ca if ka == "s" else "") + (cb if kb == "s" else ""):
        if c not in KERNED:
            return None
    return 1 if "f" not in (ka, kb) or {ca, cb} & set(".,:/-\u2013") else None


QUOTES = set("'\"\u2018\u2019\u201c\u201d")
KERNED = set(".,:;\u2026-\u2013\u2014/()[]{}'\"\u2018\u2019\u201a\u201c\u201d\u201e\u00ab\u00bb\u2039\u203a?!&@*")


def kern(Ms, Gs):
    """{"left": {class: [glyphs]}, "right": {class: [glyphs]}, "pairs": {(left key, right key): [Regular, Bold]}}.

    left holds the classes of first glyphs, right of second ones. A key is a class (it starts with "@") or, in an
    exception, a glyph: a glyph pair goes before the class pairs. Needs space() to have run.
    """
    G0 = Gs[0]
    live = [g for g in G0 if G0[g].fixed is None and G0[g].cons]
    # Each glyph's like on either side, and the likes themselves.
    first, second = ({g: root(G0, g, s) for g in live} for s in ("right", "left"))
    heads = sorted({*first.values(), *second.values()} & set(live), key=live.index)
    first, second = ({g: (h if h in heads else g) for g, h in d.items()} for d in (first, second))
    heads = sorted({*first.values(), *second.values()}, key=live.index)
    share = table(heads, lambda a, b: wanted(a, b) or 0)
    # A squared face's o has the straight side of an n, and a v stands as near to it: at a round o's distance v w y looked loose (panel, 22 Dec 2026).
    squared = lambda a, b: 1 - 0.12 * min(1, Ms[0].flat / 0.3) if "vwy" in (a, b) and "o" in a + b else 1
    on = share > 0
    point = np.array([char(g) in tuple("vwy") for g in heads])
    loose = table(heads, lambda a, b: bool(not wanted(a, b) and (kind(a) + kind(b) in ("lu", "lf", "uf", "fl", "fu") or char(a) in QUOTES and char(b) in QUOTES)))
    small = np.array([kind(g) == "l" for g in heads])
    caps = np.array([kind(g) == "u" for g in heads])
    caps = np.outer(caps, caps)
    one = np.array([char(g) == "1" for g in heads])
    special = [([i for i, g in enumerate(heads) if kind(g) == "l" and char(g) in a and (a != STEM or upright(Ms[0], G0[g]))], [j for j, g in enumerate(heads) if kind(g) == "l" and char(g) in b], v * squared(a, b)) for a, b, v in [BARS, *NEAREST, *([EAR] if Ms[0].form["g"] == "double" else [])]]
    special += [([i for i, g in enumerate(heads) if char(g) == "f"], [j for j, g in enumerate(heads) if char(g) == b], v) for b, v in AFTER_F.items()]
    values, S, room = [], [], []
    for m, G in zip(Ms, Gs):
        s = Sides(G, live)
        s.power = m.power
        t = white(s, "n", rhythm(m, G))
        S.append(s)
        room.append(max(CLEAR * t, 22))
        at = [s.at[g] for g in heads]
        D = s.set(heads, heads, share * t, on)
        s.power = m.power_caps
        D = np.where(caps, s.set(heads, heads, share * t, on & caps), D)
        s.power = m.power
        rsb = np.array([G[g].adv - G[g].lsb - (G[g].x1 - G[g].x0) for g in heads])
        lsb = np.array([G[g].lsb for g in heads])
        for i, g in enumerate(heads):                              # what a glyph keeps for itself is not kerned away
            if kind(g) == "s":
                r = ROOM.get(char(g), ROOM_ELSE)
                D[i] += r[1] * t / 100
                D[:, i] += r[0] * t / 100
            else:
                D[i] += nudge(m, g, 1, t)
                D[:, i] += nudge(m, g, 0, t)
                if char(g) in TUCK:
                    D[i, small] += np.where(point, *TUCK[char(g)][::-1])[small] * t
        if m.form["A"] == "round":                                 # an arch opens its shoulders to the arms that overhang it
            arch, over = (np.array([char(g) in tuple(c) for g in heads]) for c in ("A", "TVWY"))
            D[np.outer(arch, over) | np.outer(over, arch)] -= ARCH * t
        for i, a in enumerate(heads):
            for j, b in enumerate(heads):
                want = CHANNEL.get(char(a) + char(b))
                if want:
                    top = m.C if kind(b) == "u" else m.X
                    cap = (LEVELS > top * 0.03) & (LEVELS < top * 0.97)
                    u, v = s.R[at[i]][cap], s.L[at[j]][cap]
                    if np.isfinite(u).all() and np.isfinite(v).all():
                        long = np.hypot(np.diff(v - u) / 2, STEP).sum()
                        D[i, j] = min(D[i, j], want * RHYTHM["uu" if kind(b) == "u" else "ul"] * t * long / (STEP * len(u)) - (u + v).mean())
        K = np.where(on, D - rsb[:, None] - lsb, 0)
        if m is Ms[0]:
            low, high = MOST[0] * t, MOST[1] * t
        K = np.clip(K, low, np.where(one[:, None] | one, 0, high))
        if m.weight == 300:                                        # open pairs close as far as the Regular's
            K = np.where(values[0] < 0, np.minimum(K, values[0]), K)
        least = apart(s.R[at], s.L[at], room[-1]) - rsb[:, None] - lsb
        for a, b, near in special:
            if a and b:
                least[np.ix_(a, b)] = apart(s.R[at][a], s.L[at][b], near * t) - rsb[a][:, None] - lsb[b]
        a, b, _ = special[0]                                       # BARS
        K[np.ix_(a, b)] = least[np.ix_(a, b)]
        values.append(np.where(on, np.maximum(K, least), np.where(loose, np.maximum(least, 0), 0)))     # camelCase is only kept from touching
    # Between the masters an arm and a tail that pass each other may come nearer than in either.
    bears = [np.array([G[g].adv - G[g].lsb - (G[g].x1 - G[g].x0) for g in heads])[:, None] + np.array([G[g].lsb for g in heads]) for G in Gs]
    mids = {(i, j, u): S[i].towards(S[j], u) for i, j, u in spans(Ms)}
    for (i, j, u), (L, R) in mids.items():
        mix = lambda a, b: a + (b - a) * u
        least = apart(R[at], L[at], min(room[i], room[j], NEAR if i > 1 else 1e9)) - mix(bears[i], bears[j])
        lend(values, i, j, u, np.where(on | loose, np.maximum(least - mix(values[i], values[j]), 0), 0))
    V = np.stack(values)
    few = (np.abs(V[:2]) < LEAST).all(0)
    V[:2, few] = 0
    V[2:][(np.abs(V[2:]) < LEAST) & few] = 0
    # The classes are the two design weights' own; where the Light or the Black need finer ones, these are split.
    (lc, lo), (rc, ro) = ((classes(heads, x[:2], t)) for x, t in ((V, "L"), (V.transpose(0, 2, 1), "R")))
    (lf, lo2), (rf, ro2) = ((classes(heads, x, t, w)) for x, t, w in ((V, "L", lo), (V.transpose(0, 2, 1), "R", ro)))
    # One value for each two classes: the mean of its members'.
    pairs, own = {}, {}
    for a, ia in lf.items():
        ca = lo[heads[ia[0]]]
        for b, ib in rf.items():
            c = ca, ro[heads[ib[0]]]
            if c not in own:
                ja, jb = lc[c[0]], rc[c[1]]
                plain = any(heads[i] + heads[j] in PLAIN for i in ja for j in jb)      # the bearings are made for these
                own[c] = held(V[:2, ja][:, :, jb].mean((1, 2)), plain), plain
            v = own[c][0] + held(V[2:, ia][:, :, ib].mean((1, 2)), own[c][1])
            if any(v):
                pairs[a, b] = v
    left, right = {k: [] for k in lf}, {k: [] for k in rf}
    for g in live:
        left[lo2[first[g]]].append(g)
        right[ro2[second[g]]].append(g)
    exceptions = close(live, mids, Gs, S, room, pairs, {g: lo2[first[g]] for g in live}, {g: ro2[second[g]] for g in live})
    left, right = ({k: v for k, v in d.items() if any(k == p[i] for p in pairs)} for i, d in enumerate((left, right)))
    return {"left": left, "right": right, "pairs": {**exceptions, **pairs}}


def held(v, plain):
    """Two masters' kerning for two classes, or none where it is too small to matter in both."""
    return [round(float(x)) for x in v] if (np.abs(v) >= (14 if plain else LEAST)).any() else [0] * len(v)


def spans(Ms):
    """Between which masters to look, and how far from the first to the second: the design's own two, then each outer one and its neighbour, halfway too."""
    return [(i, j, u) for i, j in ((0, 1), (2, 0), (3, 1)) if max(i, j) < len(Ms) for u in ((0.33, 0.5, 0.67) if i > 1 else (0.33, 0.67))]


NEAR = 16                                                          # units: the nearest two shapes may come between an outer weight and the design's own: the check's 13 and what the LEVELS may miss. All the room asked for at the weights themselves would push the outer one's pairs open


def lend(values, i, j, u, short):
    """Makes up what kerning is short of between two masters: in both the design's own, or in the outer one alone."""
    if (i, j) == (0, 1):
        values[0], values[1] = values[0] + short, values[1] + short
    else:
        values[i] = values[i] + short / (1 - u)


def upright(m, g):
    """Whether a letter's right side runs straight up, but for its two ends."""
    d = g.x1 - edges(*lines([g]), 1)[1][0][(LEVELS > m.X * 0.12) & (LEVELS < m.X * 0.85)]
    return bool(np.ptp(d) < 3)


def table(names, f):
    """f(a, b) for every two names. f may ask what kind a glyph is, and what sign, but not which letter."""
    key = [(kind(g), char(g) if kind(g) == "s" else "") for g in names]
    like = dict(zip(key, names))
    at = {k: i for i, k in enumerate(like)}
    at = [at[k] for k in key]
    return np.array([[f(a, b) for b in like.values()] for a in like.values()])[np.ix_(at, at)]


PLAIN = {"nn", "no", "on", "oo", "HH", "HO", "OH", "OO"}


def classes(heads, V, tag, within=None):
    """Glyphs whose rows of kerning come out alike in every master, and are of one kind (and within one class of those given)."""
    out, of = {}, {}
    for i, g in enumerate(heads):
        for k, v in out.items():
            d = np.abs(V[:, i] - V[:, v[0]])
            if kind(heads[v[0]]) == kind(g) and (within is None or within[heads[v[0]]] == within[g]) and d.max() <= SAME[0] and np.sqrt((d ** 2).mean()) <= SAME[1]:
                v.append(i)
                of[g] = k
                break
        else:
            of[g] = f"@{tag}.{g}"
            out[of[g]] = [i]
    return out, of


HOOKED = {"y": 2.5, "g": 1.9, "j": 1.6, "q": 1.6}                    # how many times the least white a j's hook keeps from another tail: it was about 0.25 of its n n (panel, all three, 22 Dec 2026)
WIDE = sorted({1, *HOOKED.values()})
SAME = (12, 4)       # units: the most, and the mean, two rows of one class may differ by


def close(live, mids, Gs, S, room, pairs, lo, ro):
    """The glyph pairs that would touch, or nearly, at their classes' value (accents under a T, a caron by an l).
    mids: the sides between the masters, {(one, the other, how far): (left, right)}."""
    marked = np.array([G_is_marked(Gs[0], g) for g in live])
    known = table(live, lambda a, b: wanted(a, b) is not None)
    ok = (known | table(live, lambda a, b: kind(a) + kind(b) in ("lu", "uf", "fu", "lf", "fl"))) & (known | ~(marked[:, None] | marked))
    slack = np.where(marked[:, None] | marked, 3, 0.15 * min(room[:2]))
    ls, rs = ({c: i for i, c in enumerate(dict.fromkeys(d.values()))} for d in (lo, ro))
    K = np.zeros((len(Gs), len(ls), len(rs)))
    for (a, b), v in pairs.items():
        if a in ls and b in rs:
            K[:, ls[a], rs[b]] = v
    K = K[:, [ls[lo[g]] for g in live]][:, :, [rs[ro[g]] for g in live]]
    bears = [np.array([G[g].adv - G[g].lsb - (G[g].x1 - G[g].x0) for g in live])[:, None] + np.array([G[g].lsb for g in live]) for G in Gs]
    own = ["" if g.endswith(".sc") else unicodedata.normalize("NFD", char(g))[:1] for g in live]      # table() does not tell one letter from another
    wide = np.where([c == "j" for c in own], np.array([HOOKED.get(c, 1) for c in own])[:, None], 1)
    clear = lambda R, L, r, most=1e9: np.choose(np.searchsorted(WIDE, wide), [apart(R, L, min(r * f, most)) for f in WIDE])
    need = np.stack([clear(s.R, s.L, r) - b for s, r, b in zip(S, room, bears)])
    bad = ok & (need > K + slack)
    hit = bad[:2].any(0)                                           # the design's own two weights move together, an outer one also by itself
    V = np.where(hit, np.maximum(K, need), K)
    V[2:] = np.where(bad[2:], np.maximum(K, need)[2:], V[2:])
    V, hit = list(V), hit | bad.any(0)
    for (i, j, u), (L, R) in mids.items():                         # and between the masters, as in kern
        mix = lambda a, b: a + (b - a) * u
        short = clear(R, L, min(room[i], room[j]), NEAR if i > 1 else 1e9) - mix(bears[i], bears[j]) - mix(V[i], V[j])
        more = ok & (short > np.minimum(slack, NEAR / 4))
        lend(V, i, j, u, np.where(more, short, 0))
        hit |= more
    V = np.stack(V, 2)
    return {(live[i], live[j]): [round(float(x)) for x in V[i, j]] for i, j in zip(*np.nonzero(hit))}


def G_is_marked(G, g):
    x = G[g]
    return any(v and v != g for v in (x.base, x.left, x.right))
