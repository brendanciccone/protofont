"""A font's DNA: a short TOML file. Every number may be one value or a pair, [Regular, Bold].

The font has four masters. A design states two, the Regular and the Bold; the Light and the Black are worked out from
them (LIGHT and BLACK below), and a design may set any of their numbers itself in a table [light] or [black]."""
import tomllib

# The forms a letter can take. The first is the default.
FORMS = {
    "a": ("double", "single", "tailed"), "g": ("single", "double"), "t": ("hook", "cut", "cross"), "y": ("straight", "u", "curved"),
    "l": ("plain", "tail"), "j": ("hook", "straight"), "e": ("level", "slant"), "dot": ("square", "round", "diamond"),
    "G": ("bar", "hook", "open"), "Q": ("cross", "upright", "below", "level", "wave"), "R": ("straight", "upright", "curved"), "M": ("upright", "splayed"),
    "J": ("hook", "flat"), "one": ("plain", "foot"), "two": ("diagonal", "turn"), "three": ("round", "flat"), "four": ("closed", "open"),
    "six": ("curled", "straight"), "seven": ("plain", "bar", "curved"), "I": ("plain", "serif"), "amp": ("loop", "et", "open"),
    "spur": ("yes", "no"),                                                       # no: n m r u b d p q g a without the stem poking past the curve
    "tail": ("curled", "shelf"),                                                 # how g j y f t l and a flat J turn: round, ending as a c does, or level and cut upright, for squared designs
    "w": ("full", "low", "cross"), "W": ("full", "low", "cross"), "A": ("flat", "round"), "K": ("arms", "branch"),   # K is the k's too
    "zero": ("plain", "slashed", "dotted"),                                      # the zero a text starts with; the feature zero turns to the other
}
# Every number a DNA may set, with what it takes when it does not, and the range it must keep to (sensible values lie
# well inside it). A callable is worked out from the others. All are units of a 1000 em unless said. A design that sets
# nothing is the plain grotesk: calm, closed and cut level.
NUMBERS = {
    "X": 530, "C": 720, "A": 740, "T": -212, "ov": 11,                                # x-height, caps, ascender, descender, overshoot
    "V": (90, 150),                                                              # upright strokes; bowls gain what they need
    "H": (76, 120),                                                              # level strokes; kept under 0.236 of X. More than V, up to 1.25 times, turns the contrast round (then under 0.242 of X)
    "J": lambda m: m.V * min(0.62, max(0.36, 0.84 - 0.0028 * m.V)),              # a branch where it leaves its stem: the heavier, the thinner
    "D": lambda m: m.V * 0.985,                                                  # diagonals
    "CV": lambda m: m.V * 1.045, "CH": lambda m: m.H * 1.09,                     # the capitals' strokes
    "k": 0.575, "ki": lambda m: m.k,                                             # curve fullness, outside and inside: 0.55 an ellipse, 0.72 near square
    "flat": 0.0,                                                                 # share of a bowl's side that runs straight, 0 to 0.5; from 0.3 the 6 is always curled
    "ease": 1.0,                                                                 # how gently curves run into straights: 1 bowed sides with no kick, 0 flat sides and round corners
    "stress": 0,                                                                 # slides the counters' tops left and bottoms right, 0 to 30
    "ap": 0.2,                                                                   # aperture, 0 closed to 1 open; a heavy end opens only as far as its stroke allows
    "cut": 0,                                                                    # most degrees a curved end turns from level towards square, 0 to 45; more where it would leave a blade
    "top": 0,                                                                    # units a stem's top slants, 0 to 40
    "spine": 10,                                                                 # degrees the s's middle falls, 0 to 28
    "shoulder": 0.5,                                                             # where along an arch its top sits, 0.4 to 0.6
    "bar": 0.51,                                                                 # height of the e's bar, share of x-height
    "o": (502, 538), "n": lambda m: m.o * (0.875 + 0.0008 * (m.V - 90)),         # a heavy n is wider against its o
    "O": lambda m: m.o * (1.32 - 0.0004 * (m.V - 90)),                           # widths, outside to outside; never too narrow for their stems, and the Bold's never so near the Regular's that it sets shorter
    "waist": 0.5,                                                                # the capitals' middle, all together: 0.36 low to 0.64 high
    "caps": 1.0,                                                                 # the straight capitals' width against O
    "fig": lambda m: m.o * (1.026 + 0.0005 * (m.V - 90)),                                               # a figure's width
    "fit": 1.0,                                                                  # letterspacing, a factor
    "sp": lambda m: m.n * (0.76 - 0.00184 * m.V) * (0.5 + 0.5 * m.fit),          # the word space: 0.45 of an n and its bearings, in the Bold 0.39
    # Signatures: one trait through the whole alphabet, off at 0.
    "notch": 0,                                                                  # 0 to 1: branches and diagonals thin where they meet, deep cuts like ink traps
    "flare": 0,                                                                  # units the free end of an upright or slanting stroke widens to each side, its sides hollow (a level one stays parallel): 5 to 8 a carved hint, 16 a chisel; held to a fifth of the stroke, and a fifth less in a Bold
    "soft": 0,                                                                   # radius every outer corner is rounded to: 8 a hint, 26 a soft face, half of V round ends; kept under 0.44 of V and of H
}
RANGE = {
    "X": (440, 580), "C": (620, 760), "A": (660, 840), "T": (-280, -140), "ov": (0, 20), "V": (56, 172), "H": (48, 172), "J": (20, 140), "D": (50, 172),
    "CV": (56, 190), "CH": (48, 180), "k": (0.55, 0.76), "ki": (0.55, 0.8), "flat": (0, 0.5), "ease": (0, 1), "stress": (0, 30), "ap": (0, 1), "cut": (0, 45), "top": (0, 40),
    "spine": (0, 28), "shoulder": (0.4, 0.6), "bar": (0.46, 0.56), "o": (300, 600), "n": (250, 560), "O": (330, 820), "waist": (0.36, 0.64), "caps": (0.78, 1.15), "fig": (290, 620),
    "fit": (0.6, 1.6), "sp": (90, 340), "notch": (0, 1), "flare": (0, 16), "soft": (0, 72),
}
ONE = "cut", "flat", "notch", "flare"                                            # shapes hang on these: the same at every weight
WEIGHT = (400, 700, 300, 900)                                                    # the masters as masters() gives them: the two a design states come first
# What the two outer masters may be set to beyond RANGE: hairlines, and strokes the Bold would drown in.
OUTER = {
    "light": {"V": (34, 120), "H": (30, 120), "J": (14, 120), "D": (30, 120), "CV": (34, 130), "CH": (30, 130)},
    "black": {"V": (100, 224), "H": (60, 190), "J": (30, 170), "D": (90, 220), "CV": (100, 236), "CH": (60, 200), "o": (400, 680), "n": (340, 640), "O": (460, 880), "fig": (380, 680)},
}


def grown(k, r, b, m, least, most):
    """A width that goes on growing past the Bold, or shrinking under the Regular, as the design's own does from one to the
    other: units of width for each unit of stroke, kept from least to most."""
    a = b if m.V > b.V else r
    rate = (getattr(b, k) - getattr(r, k)) / max(b.V - r.V, 1)
    return getattr(a, k) + (m.V - a.V) * min(max(rate, least), most)


def like(k, r, b, m, share):
    """A stroke that keeps the share of V it has at the nearer weight, or moves on towards share, a factor of that."""
    a = b if m.V > b.V else r
    return getattr(a, k) * m.V / a.V * share


# How the outer masters follow from the Regular (r) and the Bold (b); m is the master itself, its earlier numbers set. What is
# not here is the nearer weight's. Set 22 Dec 2026, Light a step further out than Black, for the axis ends there.
LIGHT = {
    "X": lambda r, b, m: r.X - (b.X - r.X) * 0.35,
    "V": lambda r, b, m: r.V * min(max(0.69 - 0.0015 * (r.V - 86), 0.66), 0.72),        # a heavy Regular has more to lose
    "H": lambda r, b, m: like("H", r, b, m, 1.07),                                       # level strokes are thinner already: they lose less
    "J": lambda r, b, m: like("J", r, b, m, 1.10),                                       # joins need no relief
    "D": lambda r, b, m: like("D", r, b, m, 1.01), "CV": lambda r, b, m: like("CV", r, b, m, 1), "CH": lambda r, b, m: like("CH", r, b, m, 1.07),
    "o": lambda r, b, m: grown("o", r, b, m, 0.4, 0.65), "n": lambda r, b, m: grown("n", r, b, m, 0.4, 0.65),
    "O": lambda r, b, m: grown("O", r, b, m, 0.4, 0.65), "fig": lambda r, b, m: grown("fig", r, b, m, 0.4, 0.65),
}
BLACK = {
    "X": lambda r, b, m: b.X + max((b.X - r.X) * 0.6, 5),                                # a little more room for three strokes
    "T": lambda r, b, m: b.T + min((b.T - r.T) * 0.6, -4), "ov": lambda r, b, m: b.ov * 1.1,
    "V": lambda r, b, m: b.V * min(max(1.34 - 0.0025 * (b.V - 146), 1.28), 1.38),        # a heavy Bold has less room to grow
    "H": lambda r, b, m: b.H + (m.V - b.V) * 0.62 * min(b.H / b.V, 0.9),                 # half of what V gains and less
    "J": lambda r, b, m: like("J", r, b, m, 0.94),
    "D": lambda r, b, m: like("D", r, b, m, 0.96), "CV": lambda r, b, m: m.V * (b.CV / b.V * 0.5 + 0.5),
    "CH": lambda r, b, m: m.H * b.CH / b.H,
    "o": lambda r, b, m: grown("o", r, b, m, 0.6, 0.85),
    "n": lambda r, b, m: 2 * m.V + (m.o - 2.07 * m.V) * min(max((b.n - 2 * b.V) / (b.o - 2.07 * b.V) * 1.12, 0.8), 0.98),       # its white against the o's
    "O": lambda r, b, m: max(grown("O", r, b, m, 0.55, 0.75), min(m.V * 3.3, 880)),      # at least 3.3 stems wide, or a condensed face's O stays narrow while its B and M have to widen (22 Dec 2026)
    "fig": lambda r, b, m: grown("fig", r, b, m, 0.6, 0.85),
    "sp": lambda r, b, m: b.sp * 0.93, "stress": lambda r, b, m: b.stress * 0.8,
}


def check(number, table="number"):
    """Refuse a number the drawing cannot carry, in plain words. table: number, or light or black, one value each."""
    odd = set(number) - set(NUMBERS)
    if odd:
        raise ValueError(f"[{table}] does not know {sorted(odd)}; it knows {sorted(NUMBERS)}")
    for k, v in number.items():
        lo, hi = OUTER.get(table, {}).get(k, RANGE[k])
        vs = v if isinstance(v, (list, tuple)) else [v]
        if table != "number" and (k in ONE or len(vs) != 1):
            raise ValueError(f"[{table}] {k} = {v!r}: " + ("this one must be the same at every weight" if k in ONE else "give one number"))
        if len(vs) > 2 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in vs) or not vs:
            raise ValueError(f"[number] {k} = {v!r}: give one number, or two, [Regular, Bold]")
        if k in ONE and len(set(vs)) > 1:
            raise ValueError(f"[number] {k} = {v}: this one must be the same at both weights")
        if not all(lo <= x <= hi for x in vs):
            raise ValueError(f"[{table}] {k} = {v}: must lie from {lo} to {hi}")
    c, a = number.get("C", 700), number.get("X", 520)
    if table == "number" and (min(c) if isinstance(c, list) else c) - (max(a) if isinstance(a, list) else a) < 80:
        raise ValueError("[number] X must be at least 80 under C")


class Master:
    """One weight's numbers and the font's forms, as attributes. weight: 300 to 900. bold: which of a design's pair it takes,
    0 the Regular's (the Light too) or 1 the Bold's (the Black too). heavy: 1 in the Black, 0 in the others: what only the
    Black needs is multiplied by it, so the others are drawn as if it were not there."""


def tidy(m, k, v, light=None):
    """What the other numbers leave room for: a glyph is never asked for more ink than it can hold. The Bold is given
    enough width over the Regular (light) that a line of it never sets shorter."""
    if light and k in ("o", "n", "O"):
        more = m.V - light.V
        v = max(v, getattr(light, k) + (0.60 * (2 * more - m.n + light.n) if k == "O" else more * {"o": 0.70, "n": 0.62}[k]))
    if k == "H":
        return min(v, m.X * ((0.236 if v <= m.V else 0.242) + 0.022 * m.heavy), m.V * 1.25)   # three level strokes and two counters in an e; the Black's e, a and s thin theirs
    slim = m.narrow < 400 or m.heavy and m.slender
    if k == "V" and slim:                                          # a condensed face: the width is what was asked for, the stroke gives way
        return min(v, m.narrow * (0.355 + 0.02 * m.heavy), (m.narrow - 84) / 2)
    tight = 0.82 if slim else 1                                    # and its counters may be tighter
    if k == "o":
        return max(v, 2 * m.V + 100 * tight)
    if k == "n":
        return max(v, 2 * m.V + 88 * tight)
    if k == "O":
        return max(v, 2 * m.CV + 130 * tight)
    if k == "fig" and m.heavy:
        return max(v, 2 * m.V + 108)                               # a Black 4, 6 and 8 keep their counters
    if k == "J":
        return max(v * (1 - 0.6 * m.notch) + m.V * 0.16 * m.notch * (1 - m.notch), 16)      # a heavy branch is thin already: a middling notch takes less of it
    if k == "soft":
        return min(v, min(m.V, m.H) * 0.44)
    return v


def load(path):
    with open(path, "rb") as f:
        return tomllib.load(f)


def masters(dna):
    """The four masters of a DNA, in the order of WEIGHT: the Regular and the Bold it states, then the Light and the Black."""
    form = {k: v[0] for k, v in FORMS.items()}
    for k, v in dna.get("form", {}).items():
        if v not in FORMS.get(k, ()):
            raise ValueError(f"[form] {k} = {v!r}: choose from {FORMS.get(k) or sorted(FORMS)}")
        form[k] = v
    set_ = dna.get("number", {})
    check(set_)
    for k, v in dna.get("width", {}).items():
        if not all(isinstance(x, (int, float)) and 0.5 <= x <= 1.6 for x in (v if isinstance(v, list) else [v])):
            raise ValueError(f"[width] {k} = {v}: a share of the letter's usual width, 0.5 to 1.6. The widths of o, n, O and the figures in units go under [number]")
    out = []
    for i, w in enumerate(WEIGHT):
        m, name = Master(), {300: "light", 900: "black"}.get(w)
        m.weight, m.bold, m.heavy, m.form = w, int(w >= 700), int(w == 900), form
        m.notch = set_.get("notch", 0)
        o = set_.get("o", NUMBERS["o"])
        o = o if isinstance(o, (list, tuple)) else [o]
        m.narrow = o[m.bold % len(o)]                              # the o's width as asked for
        m.slender = dna.get("slender", min(o) < 400)               # a condensed face, the same in every master; an italic's upright decides it
        if name:
            outer(m, name, dna.get(name, {}), *out[:2])
            if m.heavy:
                vars(m).update(dna.get("kept", {}))                # an italic's Black has its upright's round letters' widths
        else:
            for k, v in NUMBERS.items():
                v = set_.get(k, v)
                v = v(m) if callable(v) else v
                setattr(m, k, tidy(m, k, v[i % len(v)] if isinstance(v, (list, tuple)) else v, out[0] if i else None))
        m.scale = {k: (v[m.bold] if isinstance(v, list) else v) for k, v in dna.get("width", {}).items()}
        m.line = 0.92 * m.H                                        # underline and strikeout, a little lighter than a level stroke
        out.append(m)
    if any(m.soft for m in out):                                   # the masters need the same points: where one weight is soft, a sharp one
        for m in out:                                              # gets a round corner's points on corners that stay corners
            m.soft = max(m.soft, 0.0001)                           # (22 Dec 2026: soft = [0, 8] could not be built, and with 1 unit left blades)
    return out


def outer(m, name, own, r, b):
    """The Light's or the Black's numbers: its own table's, else what follows from the Regular r and the Bold b."""
    check(own, name)
    rules, near = (LIGHT, r) if name == "light" else (BLACK, b)
    if m.heavy and m.slender:                                      # a condensed Black sets wider, or its stems could hardly pass the Bold's (22 Dec 2026)
        m.narrow *= 1.2
    for k in NUMBERS:
        v = own[k] if k in own else rules[k](r, b, m) if k in rules else getattr(near, k)
        setattr(m, k, v if k == "J" and k not in own else tidy(m, k, v))      # a join's notch is in the nearer weight's already
    if m.C - m.X < 70:
        raise ValueError(f"[{name}] X must be at least 70 under C")


BOLD = 0.6                                                         # where the Bold stands on the axis from Regular (0) to Black (1): where software that skips avar looks for it


def steps(d_or_ms):
    """Where each weight stands on the axis: Light -1, Regular 0, Bold BOLD, Black 1. Between them stems grow by equal
    shares, not equal units."""
    r, b, l, k = (m.V for m in (d_or_ms if isinstance(d_or_ms, list) else masters(d_or_ms)))
    f = lambda a, b, t: round((a * (b / a) ** t - a) / (b - a) if abs(b - a) > 1 else t, 3)
    return {300: -1.0, 350: -f(r, l, 1 / 2), 400: 0.0, 500: f(r, b, 1 / 3) * BOLD, 600: f(r, b, 2 / 3) * BOLD, 700: BOLD, 800: BOLD + f(b, k, 1 / 2) * (1 - BOLD), 900: 1.0}
