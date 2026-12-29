"""Fast tests of the forge: the masters match for very different DNAs, a build works, and the features shape.
Run with .venv/bin/python -m unittest tests.test_forge
"""
import math
import os
import tempfile
import unittest

import numpy as np

from forge import check, dna, features, font, forms, letters, live, sets, signs, space

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Far corners of what a design file may ask for.
DNAS = [
    {"name": "Plain"},
    {"name": "Light Wide", "number": {"X": 470, "V": [72, 132], "H": [62, 100], "o": [520, 560], "O": [740, 780], "k": 0.5523}},
    {"name": "Heavy Square", "form": {"a": "single", "g": "double", "y": "u", "l": "tail", "e": "slant", "dot": "diamond"},
     "number": {"X": 555, "V": [100, 160], "H": [84, 128], "k": 0.70, "flat": 0.35, "ap": 0.2, "spine": 0}},
    {"name": "Pen", "form": {k: v[-1] for k, v in dna.FORMS.items()}, "number": {"cut": 40, "ap": 0.9, "stress": [18, 24], "top": 22}},
    {"name": "Carved", "form": {k: v[1 % len(v)] for k, v in dna.FORMS.items()}, "number": {"flare": 16, "stress": [18, 14], "H": [54, 84], "k": 0.555, "O": [740, 780]}},
    {"name": "Condensed", "form": {k: v[2 % len(v)] for k, v in dna.FORMS.items()}, "number": {"o": [300, 340], "n": [285, 325], "O": [360, 410], "fig": [325, 370], "V": [80, 130], "flat": 0.3}},
    {"name": "Wave", "form": {k: v[3 % len(v)] for k, v in dna.FORMS.items()}, "number": {"flare": 6, "soft": 10, "stress": [12, 12]}},
]
# Five heavy or wide designs whose Bolds and Blacks a panel saw at poster size, 26 Dec 2026: the numbers alone, for the whites inside their letters.
POSTERS = {
    "overstride": {"form": {"R": "upright", "y": "curved", "Q": "below"}, "number": {"X": 510, "C": 642, "A": 660, "T": -186, "o": 600, "n": [530, 560], "O":
     820, "caps": 1.05, "k": 0.67, "ap": 0, "spine": 4, "V": [107, 164], "H": [79, 119], "fit": [0.8, 0.78], "sp": [275, 265]}, "light": {"V": 40, "H": 36},
     "black": {"V": 224, "H": 146, "o": 680, "n": 640, "O": 880, "fit": 0.62, "sp": 306}, "width": {"C": 0.94, "R": 0.96}},
    "docent": {"form": {"R": "upright", "y": "curved", "Q": "below"}, "number": {"X": 574, "C": 720, "A": 722, "T": -206, "o": [440, 486], "n": [402, 452],
     "O": [752, 792], "caps": 1.0, "fig": [530, 580], "k": 0.62, "flat": 0.07, "ap": 0, "spine": 5, "V": [88, 148], "H": [75, 108], "CV": [99, 158], "fit":
     [0.88, 0.88]}, "light": {"V": 44, "H": 40}, "black": {"V": 208, "H": 122, "o": 552, "n": 522, "O": 842, "fig": 636, "fit": 0.9}, "width": {"ampersand":
     1.06}},
    "overdub": {"form": {"spur": "no", "y": "curved", "Q": "level"}, "number": {"X": [540, 544], "C": 640, "A": 664, "T": -192, "o": [600, 600], "n": [502,
     522], "O": [804, 820], "caps": 0.87, "waist": 0.48, "k": 0.5523, "ap": 0, "spine": 2, "V": [68, 100], "H": [84, 124], "D": [76, 115], "CV": [74, 108],
     "CH": [92, 134], "fit": [0.86, 0.79], "sp": [252, 240]}, "light": {"V": 38, "H": 47}, "black": {"V": 108, "H": 131, "D": 135, "CV": 120, "CH": 150, "o":
     680, "n": 580, "O": 880, "fit": 0.75, "sp": 288}, "width": {"S": [1.03, 1.07], "G": [1.0, 1.05], "B": [1.0, 1.04], "M": [0.98, 0.93], "N": [1.0, 0.97],
     "U": [1.0, 0.97], "ampersand": [1.04, 1.12]}},
    "freewheel": {"form": {"a": "single", "y": "curved", "Q": "level", "six": "straight"}, "number": {"X": 440, "C": 644, "A": 662, "T": -174, "o": 600, "n":
     [530, 552], "O": 820, "waist": 0.44, "bar": 0.48, "k": 0.7, "flat": 0.04, "ap": 0, "spine": 3, "V": [68, 126], "H": [64, 103], "fit": [0.83, 0.8]},
     "light": {"V": 34, "H": 34}, "black": {"V": 180, "H": 122, "o": 660, "O": 880, "fit": 0.7, "sp": 290}, "width": {"C": 0.95, "R": 0.95}},
    "deadwax": {"form": {"a": "tailed", "t": "cut", "y": "curved", "dot": "round"}, "number": {"X": 516, "C": 712, "A": 752, "T": -212, "o": [586, 600], "n":
     [402, 474], "O": [804, 820], "caps": 0.78, "waist": 0.43, "k": 0.575, "ap": 0.26, "cut": 40, "spine": 13, "V": [101, 166], "H": [78, 116], "J": [20, 22],
     "D": [96, 148], "stress": 14, "notch": 0.92, "fit": [0.93, 0.92], "sp": [252, 250]}, "black": {"V": 222, "H": 134, "J": 30, "D": 200, "o": 662, "n": 556,
     "O": 856, "sp": 250}, "width": {"s": [0.88, 0.92], "N": [1.0, 1.05], "A": [1.0, 1.04], "W": [1.0, 1.04]}},
}


class Masters(unittest.TestCase):
    def test_same_structure(self):
        for d in DNAS:
            s = font.design(d)
            for g in s.names:
                ops = [[[o[0] for o in c] for c in G[g].cons] for G in s.Gs]
                self.assertEqual(ops, [ops[0]] * 4, f"{d['name']}: {g}")
                four, two = (font.quadratic(*(G[g].cons for G in Gs)) for Gs in (s.Gs, s.Gs[:2]))
                self.assertEqual(len({len(x.coordinates) for x in four if x.numberOfContours}), min(1, len(ops[0])), g)
                for a, b in zip(four, two):                        # the design's own two weights are drawn as if they were alone
                    if len(a.coordinates if a.numberOfContours else ()) == len(b.coordinates if b.numberOfContours else ()):
                        self.assertEqual(a, b, f"{d['name']}: {g}")

    def test_smooth_join_stays_smooth(self):
        """A join whose heading and handle lengths differ between the masters is put back in line."""
        def con(a, b, c, d):
            return [[("M", (0, 0)), ("C", (0, 40), a, b), ("C", c, d, (300, 0)), ("L", (0, 0))]]
        A = con((60, 90), (100, 110), (180, 150), (300, 100))
        B = con((40, 120), (100, 180), (120, 200), (300, 140))
        pts = [list(g.coordinates) for g in font.quadratic(A, B)]
        flags = font.quadratic(A, B)[0].flags
        i = max((i for i, f in enumerate(flags) if f & 1), key=lambda i: pts[0][i][1])
        for t in (0, 0.25, 0.5, 0.75, 1):
            p, q, r = ([(1 - t) * u + t * v for u, v in zip(pts[0][j], pts[1][j])] for j in (i - 1, i, i + 1))
            self.assertLess(font._angle((q[0] - p[0], q[1] - p[1]), (r[0] - q[0], r[1] - q[1])), 2.5)


class Weights(unittest.TestCase):
    def test_outer_weights_follow(self):
        for d in DNAS:
            r, b, light, black = Ms = dna.masters(d)
            self.assertEqual([m.weight for m in Ms], list(dna.WEIGHT))
            self.assertTrue(0.64 < light.V / r.V < 0.74 and light.H / r.H > light.V / r.V, d["name"])
            self.assertTrue(1.24 < black.V / b.V < 1.4 and black.H / b.H < black.V / b.V, d["name"])
            self.assertTrue(light.o <= r.o <= b.o <= black.o and light.n <= r.n <= b.n <= black.n, d["name"])

    def test_a_design_may_set_them(self):
        d = {"name": "x", "light": {"V": 44}, "black": {"V": 190, "o": 610}}
        own, plain = dna.masters(d), dna.masters({"name": "x"})
        self.assertEqual((own[2].V, own[3].V, own[3].o), (44, 190, 610))
        self.assertEqual([vars(m) for m in own[:2]], [vars(m) for m in plain[:2]])
        for bad in ({"light": {"V": 20}}, {"black": {"V": [180, 190]}}, {"black": {"flat": 0.2}}, {"light": {"weight": 1}}):
            with self.assertRaises(ValueError):
                dna.masters({"name": "x", **bad})


class Forms(unittest.TestCase):
    def test_flare_keeps_the_lines(self):
        """Ends widen, but every letter stands on the lines it stood on."""
        Ms = dna.masters({"number": {"flare": 16}})
        Gs = [letters.glyphs(m) for m in Ms]
        ys = lambda G, g: [f(o[-1][1] for c in G[g].cons for o in c) for f in (min, max)]
        foot = lambda G: sorted(o[-1][0] for c in G["l"].cons for o in c if abs(o[-1][1]) < 0.1)
        was = [({g: ys(G, g) for g in "HEFLTAVWXYZKMNIhklmnruvwxyzbdpq"}, foot(G)) for G in Gs]
        forms.flared(Ms, Gs)
        for G, (lines, l) in zip(Gs, was):
            for g, y in lines.items():
                for a, b in zip(y, ys(G, g)):
                    self.assertAlmostEqual(a, b, 3, g)
            wider = foot(G)[-1] - foot(G)[0] - l[-1] + l[0]
            self.assertTrue(24 < wider <= 32.01, wider)

    def test_flare_leaves_level_strokes_parallel(self):
        """A bar has an edge on a line that may not move: widened along the other alone, it looked bent (panel, 26 Dec 2026)."""
        Ms = dna.masters({"number": {"flare": 12}})
        Gs = [letters.glyphs(m) for m in Ms]
        level = lambda G, g: [c for c in G[g].cons if len(c) == 4 and max(o[-1][0] for o in c) - min(o[-1][0] for o in c) > 1.2 * (max(o[-1][1] for o in c) - min(o[-1][1] for o in c))]
        names = [*"tfEFLT", "two", "four", "five", "seven"]
        was, whole = [{g: level(G, g) for g in names} for G in Gs], [{g: list(G[g].cons) for g in "zZ"} for G in Gs]
        forms.flared(Ms, Gs)
        for G, w, z in zip(Gs, was, whole):
            for g in names:
                self.assertTrue(w[g], g)
                self.assertEqual(w[g], level(G, g), g)
            for g in z:                                            # nothing but level ends: they stay as they were
                self.assertEqual(z[g], G[g].cons, g)

    def test_both_legs_of_an_n_widen_alike(self):
        """The right leg's flare is as long as the stem's, and the points of a narrow w do not widen to one side alone."""
        d = {"X": 578, "C": 748, "o": [302, 350], "n": [287, 331], "O": [340, 390], "V": [90, 140], "H": [48, 53], "D": [82, 122], "stress": 14}
        across = lambda con, y: [a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for s in forms._segs(con) for a, b in [[forms._at(s, i / 40) for i in (j, j + 1)] for j in range(40)] if (a[1] <= y) != (b[1] <= y)]
        Ms = dna.masters({"number": {**d, "flare": 10}})
        Gs, plain = ([letters.glyphs(m) for m in Ms] for _ in range(2))
        forms.flared(Ms, Gs)
        for m, G, P in zip(Ms, Gs, plain):
            for share in 0.05, 0.2, 0.3:
                stem, leg = (max(xs) - min(xs) for xs in (across(c, m.X * share) for c in G["n"].cons))
                self.assertAlmostEqual(stem, leg, delta=1, msg=(m.weight, share))
            foot = lambda G: [round(o[-1][0], 3) for c in G["w"].cons for o in c if abs(o[-1][1]) < 0.1]
            self.assertEqual(sorted(set(foot(G))), sorted(set(foot(P))), m.weight)

    def test_a_joined_pair_widens_as_its_letters_do(self):
        """The f of "left" and "office" is joined to its neighbour, and its foot still flares as an f's does alone."""
        Ms = dna.masters({"number": {"flare": 12}})
        Gs = [letters.glyphs(m) for m in Ms]
        for m, G in zip(Ms, Gs):
            sets.joined(m, G)
        foot = lambda G, g: sum(max(xs) - min(xs) for xs in ([o[-1][0] for o in c if abs(o[-1][1]) < 0.1] for c in G[g].cons) if xs)
        pairs = {"f_f": "ff", "f_i": "fi", "f_l": "fl", "f_f_i": "ffi", "f_f_l": "ffl"}
        was = [{g: foot(G, g) for g in [*pairs, *"fil"]} for G in Gs]
        forms.flared(Ms, Gs)
        for G, w in zip(Gs, was):
            wider = {g: foot(G, g) - w[g] for g in w}
            self.assertGreater(wider["f"], 5)
            for g, parts in pairs.items():
                self.assertAlmostEqual(wider[g], sum(wider[p] for p in parts), 3, g)

    def test_the_flag_of_the_1_is_not_clipped(self):
        """It stands out by a fair share of the height in a narrow Black too, where a share of the width left a stub."""
        for name in "tollgate", "detent", "drafts/hoarding", "drafts/penstock":
            for m in dna.masters(dna.load(f"fonts/{name}.toml")):
                xs = sorted({round(o[-1][0], 3) for o in letters.glyphs(m)["one"].cons[0]})
                self.assertGreater(xs[1] - xs[0], 0.184 * m.C, (name, m.weight))

    def test_the_q_s_tail_stands_clear(self):
        """A tail that crosses the bowl has white on both sides and stands well above the counter's floor, in the Black too."""
        for name in "ropewalk", "tollgate", "detent", "ragaz", "causeway", "pitlane":
            d = dna.load(f"fonts/{name}.toml")
            for m in dna.masters({**d, "form": {**d["form"], "Q": "cross"}}):      # asked for by name: Detent's own is level
                _, white, tail = [[o[-1] for o in c] for c in letters.glyphs(m)["Q"].cons]
                left, right, floor = min(x for x, _ in white), max(x for x, _ in white), min(y for _, y in white)
                top = max(y for _, y in tail)
                xs = [x for x, y in tail if top - y < 0.1]
                self.assertLess(max(xs) - min(xs), (right - left) * 0.5, (name, m.weight))
                self.assertTrue(left < min(xs) and max(xs) < right, (name, m.weight))
                self.assertGreater(top - floor, m.C * 0.13, (name, m.weight))

    def test_a_level_tail_runs_along_the_line(self):
        """It stands on the bowl's own foot, leaves the counter alone and goes well past the bowl's side, in the Black too."""
        for name in "ragaz", "causeway", "detent":
            d = dna.load(f"fonts/{name}.toml")
            for m in dna.masters({**d, "form": {**d["form"], "Q": "level"}}):
                bowl, white, tail = [[o[-1] for o in c] for c in letters.glyphs(m)["Q"].cons]
                self.assertAlmostEqual(min(y for _, y in tail), min(y for _, y in bowl), 1, (name, m.weight))
                self.assertLess(max(y for _, y in tail), min(y for _, y in white) + 0.1, (name, m.weight))
                self.assertGreater(max(x for x, _ in tail) - max(x for x, _ in bowl), m.C * 0.03, (name, m.weight))

    def test_nines_and_stops_stand_well(self):
        """A 9's foot is under its head, or it looks about to fall over; a light ! or ? has more white over its dot than a heavy one can."""
        for name in "ropewalk", "tollgate", "detent", "ragaz", "causeway", "pitlane":
            for m in dna.masters(dna.load(f"fonts/{name}.toml")):
                G = live._draw(m, "")
                at = [o[-1] for c in G["nine"].cons for o in c]
                head, foot = (f(at, key=lambda q: q[1])[0] for f in (max, min))
                self.assertLess(abs(head - foot), (max(at)[0] - min(at)[0]) * 0.03, (name, m.weight))
                for g in "exclam", "question":
                    dot, *rest = sorted(([o[-1][1] for o in c] for c in G[g].cons), key=max)
                    self.assertGreater(min(map(min, rest)) - max(dot), m.C * (0.10 if m.weight <= 400 else 0.06), (name, m.weight, g))

    def test_a_six_draws_under_heavy_level_strokes(self):
        """Its bowl makes room for its hook where level strokes are the heavier ones, down to a small sign's size (22 Dec 2026: it did not draw)."""
        heavy = {"X": 580, "C": 660, "A": 668, "o": [548, 584], "O": [650, 686], "k": 0.64, "flat": 0.08, "ap": 0.05, "V": [104, 156], "H": [112, 139]}
        for m in dna.masters({"number": heavy}):
            for n in m, *(signs.small(m, s, 1.0) for s in (0.88, 0.76, 0.64)):
                top = max(o[-1][1] for c in letters.glyphs(n)["six"].cons for o in c)
                self.assertTrue(-0.1 < top - n.C < 16, (m.weight, n.C, top))

    def test_heavy_strokes_leave_whites_and_no_nicks(self):
        """What a panel saw at poster size on 26 Dec 2026: a sliver under a Black G's bar and in a 5, a nick and a thin bridge in an R on
        two posts, an f whose hook lay on its bar, and a light 6 whose bowl came out through its curve's side."""
        def inks(cons, at, up):                                    # where the ink begins and ends along the level (or, up, the upright) line at at
            on = []
            for c in cons:
                last = c[-1][-1]
                for o in c:
                    P = [letters.at_((last, *o[1:]), i / 24) for i in range(25)]
                    for p, q in zip(P, P[1:]):
                        (u, a), (v, b) = ((p if up else p[::-1]), (q if up else q[::-1]))
                        if (u <= at) != (v <= at):
                            on.append((a + (b - a) * (at - u) / (v - u), 1 if u < v else -1))
                    last = o[-1]
            out, deep, start = [], 0, 0
            for y, way in sorted(on):
                start = start if deep else y
                deep += way
                if not deep:
                    out.append((start, y))
            return out
        for name, d in {**{n: dna.load(f"fonts/{n}.toml") for n in ("ragaz", "causeway")}, **{n: {"name": n, **d} for n, d in POSTERS.items()}}.items():
            for m in dna.masters({**d, "form": {**d["form"], "G": "bar", "R": "upright", "six": "curled"}}):
                G, at = letters.glyphs(m), (name, m.weight)
                foot, bar = inks(G["G"].cons, G["G"].x1 * 0.56, True)[:2]
                self.assertGreater(bar[0] - foot[1], m.C * 0.10, at)
                bar, hook = inks(G["f"].cons, max(o[-1][0] for o in G["f"].cons[-1]) - 1, True)
                self.assertGreater(hook[0] - bar[1], m.H * 0.30, at)
                stem = min(o[-1][1] for o in G["five"].cons[0])
                self.assertGreater(inks(G["five"].cons, G["five"].x1 * 0.53, True)[1][0] - stem, m.C * 0.065, at)
                deep = G["R"].x1 - inks(G["R"].cons, m.mid(0.455), False)[-1][1]
                self.assertTrue(m.weight < 700 or m.CV * 0.10 < deep < m.CV * 0.40, (*at, deep / m.CV))
                bowl, _, curve = G["six"].cons
                for y in range(0, round(m.C * 0.46), 6):
                    self.assertGreater(inks([bowl], y, False)[0][0], inks([curve], y, False)[0][0] - 0.01, (*at, y))

    def test_dashes_stand_at_one_height(self):
        """A hyphen stands at the middle of the x-height in every weight, and the guillemets and the centred dot with it: the question
        mark's drawing once changed the number they share."""
        for name in "ragaz", "detent":
            for m in dna.masters(dna.load(f"fonts/{name}.toml")):
                G = live._draw(m, "")
                for g in "hyphen", "endash":
                    y = [o[-1][1] for c in G[g].cons for o in c]
                    self.assertAlmostEqual((min(y) + max(y)) / 2, m.X * m.dash, msg=(name, m.weight, g), delta=0.5)

    def test_hooks_end_square(self):
        """The ends of y, j, f, t and r are cut square to their own stroke, or nearly: a cut that stands nearer upright leaves a beak.
        A j reaches far enough to be a hook and not a stub."""
        def off(con, V, way):                                      # how many degrees its cut, the short side furthest left (-1) or right, is off square
            segs = [s for s in forms._segs(con) if max(math.dist(s[0], p) for p in s) > 1]
            i = max((i for i, s in enumerate(segs) if len(s) == 2 and V * 0.35 < math.dist(*s) < V * 1.7),
                    key=lambda i: way * (segs[i][0][0] + segs[i][1][0]))
            a, b = segs[i]
            u = forms._way(next(p for p in segs[i - 1][::-1] if math.dist(p, a) > 1), a)
            v = forms._way(next(p for p in segs[(i + 1) % len(segs)] if math.dist(p, b) > 1), b)
            c, w = forms._way(a, b), forms._way((0, 0), (u[0] + v[0], u[1] + v[1]))
            return abs(math.degrees(math.asin(c[0] * w[0] + c[1] * w[1])))
        for name in "ropewalk", "tollgate", "detent", "ragaz", "causeway", "pitlane":
            for m in dna.masters(dna.load(f"fonts/{name}.toml")):
                G = live._draw(m, "")
                for g, way in ("y", -1), ("j", -1), ("f", 1), ("t", 1), ("r", 1):
                    if g == "y" and m.form["y"] == "straight":     # no hook to look at
                        continue
                    con = [c for c in G[g].cons if any(o[0] == "C" for o in c) and not (g == "j" and min(o[-1][1] for o in c) > 0)][-1]
                    self.assertLess(off(con, m.V, way), 6, (name, m.weight, g))
                self.assertLess(min(o[-1][0] for c in G["j"].cons for o in c), -0.17 * m.X, (name, m.weight))

    def test_diagonals_follow_the_pen(self):
        """With stress a falling stroke is heavier than a rising one; without, they are the same."""
        def across(stress):
            out = []
            for m in dna.masters({"number": {"stress": stress, "H": [54, 84]}}):
                tops = [sorted(o[-1][0] for o in c if abs(o[-1][1] - m.X) < 0.1) for c in letters.glyphs(m)["v"].cons]
                out.append([t[-1] - t[0] for t in tops])
            return out
        for left, right in across(0):
            self.assertAlmostEqual(left, right, 3)
        for left, right in across(20):
            self.assertGreater(left, right * 1.15)

    def test_the_edges_of_what_is_allowed_are_drawn(self):
        """Numbers at the ends of their ranges, in the small sizes the signs draw letters in: they may come out ugly, for the checks to
        refuse, but the drawing never stops with an error. Each of these stopped it once, in the & or the 5 (28 Dec 2026)."""
        for number in ({"CV": 56, "CH": 180}, {"CH": 180, "C": 620, "fig": 290}, {"V": 56, "CH": 180, "D": 172}, {"D": 50, "V": 172, "stress": 30}):
            for m in dna.masters({"name": "Edge", "number": number}):
                for t in (m, *(signs.small(m, k) for k in (0.52, 0.54, 0.60))):
                    self.assertTrue({"ampersand", "five"} <= set(letters.glyphs(t)), number)
        for m in dna.masters({"name": "Edge", "number": {"V": 172, "C": 760, "fig": 290}}):          # and a question mark narrower than two of its strokes
            G = letters.glyphs(m)
            signs.signs(m, G)
            self.assertIn("question", G)

    def test_a_soft_corner_flush_with_another_stroke_stays(self):
        """The end of a bar that lies on a bowl's lower edge is no corner of the letter: rounded, it leaves a nick under the bar."""
        from forge.core import _corners
        bar, r = [("M", (0, 0)), ("L", (100, 0)), ("L", (100, 30)), ("L", (0, 30))], 40
        for runs_on, stays in ((0.95, True), (0.5, False)):
            x = 100 + r * runs_on
            ink = lambda p: 60 < p[0] < x and 0 < p[1] < 200
            back, shut = _corners(bar, r, ink)
            self.assertGreater(back[0], 0)
            self.assertEqual(0 in shut, stays)

    def test_a_rounded_end_joins_smoothly_between_the_weights(self):
        """The straight a curved end closes with stands in one proportion to the curves beside it: 5 units in a Regular that leans one
        way and 18 in a Bold that leans another gave a kink at Medium."""
        from forge.core import _agree
        def hook(lean, straight, corner):
            d = math.cos(math.radians(lean)), math.sin(math.radians(lean))
            at = lambda x, y: (x * d[0] - y * d[1], x * d[1] + y * d[0])
            return [("M", at(-90, -40)), ("C", at(-70, 0), at(-30, 0), at(0, 0)), ("L", at(straight, 0)),
                    ("C", at(straight + corner, 0), at(straight + 24, 24 - corner), at(straight + 24, 24)), ("L", at(straight + 24, 60)), ("L", at(-90, -40))]
        def kinks(a, b):
            mid = [[tuple((u + v) / 2 for u, v in zip(p, q)) for p, q in zip(o[1:], w[1:])] for o, w in zip(a, b)]
            run = lambda p, q: math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            into, along, out = run(mid[1][1], mid[1][2]), run(mid[1][2], mid[2][0]), run(mid[2][0], mid[3][0])
            return abs(along - into), abs(out - along)
        a, b = hook(-112, 5, 15), hook(-84, 18, 10)
        self.assertGreater(max(kinks(a, b)), 6)
        new = _agree([a, b], [26, 26])
        self.assertLess(max(kinks(*new)), 2.5)
        for old, c in zip((a, b), new):                            # the ends stay where they were
            self.assertEqual([o[-1] for o in old[2:]], [tuple(o[-1]) for o in c[2:]])
        same = hook(-84, 5, 15)
        self.assertEqual([[o[0], *map(tuple, o[1:])] for o in _agree([same, b], [26, 26])[1]], [list(o) for o in b])


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = font.make({**DNAS[0], "info": {"designer": "Somebody", "vendor": "TEST"}}, cls.tmp.name)
        cls.face, cls.shape = check.Face(cls.out["ttf"]), check.Shaper(cls.out["ttf"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def names(self, text, lang=None, **on):
        return [self.face.names[g[0]] for g in self.shape(text, 400, on, lang)]

    def test_tables(self):
        f = self.face.font
        self.assertEqual([(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes], [("wght", 300, 400, 900)])
        self.assertEqual([(f["name"].getDebugName(i.subfamilyNameID), i.coordinates["wght"]) for i in f["fvar"].instances], list(font.WEIGHTS.items()))
        self.assertEqual([(v.Value, getattr(v, "LinkedValue", None)) for v in f["STAT"].table.AxisValueArray.AxisValue], [(w, 700 if w == 400 else None) for w in font.WEIGHTS.values()])
        self.assertEqual((f["hhea"].ascent, -f["hhea"].descent), (f["OS/2"].usWinAscent, f["OS/2"].usWinDescent))
        self.assertEqual(f["name"].getDebugName(9), "Somebody")
        self.assertTrue({"STAT", "HVAR", "gvar", "GSUB", "GPOS", "GDEF", "gasp", "MVAR"} <= set(f.keys()))

    def test_same_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            again = font.make({**DNAS[0], "info": {"designer": "Somebody", "vendor": "TEST"}}, t)
            with open(again["ttf"], "rb") as a, open(self.out["ttf"], "rb") as b:
                self.assertEqual(a.read(), b.read())

    def test_fraction_of_any_length(self):
        n = self.names("3 1234/567", frac=True)
        self.assertEqual(n, ["three", "space", "one.numr", "two.numr", "three.numr", "four.numr", "fraction", "five.dnom", "six.dnom", "seven.dnom"])
        self.assertEqual(self.names("a/b", frac=True), ["a", "slash", "b"])

    def test_language_and_marks(self):
        self.assertEqual(self.names("\u015f\u0163", "ro"), ["uni0219", "uni021B"])
        self.assertEqual(self.names("\u015f\u0163"), ["scedilla", font.cmap(self.face.names)[0x163]])
        self.assertEqual(self.names("j\u0301")[0], "dotlessj")

    def test_figures(self):
        self.assertEqual(self.names("0", zero=True), ["zero.slashed"])
        self.assertEqual(self.names("0", zero=True, tnum=True), ["zero.slashed.tf"])
        self.assertEqual(len({round(g[2], 1) for g in self.shape("0123456789", 550, {"tnum": True})}), 1)

    def test_checks_see_a_fault(self):
        R = check.Report()
        check.strokes(self.face, dna.masters({"name": "x", "number": {"V": [70, 130]}}), R)
        self.assertTrue(any("stem" in x for x in R.done()))


class Kerning(unittest.TestCase):
    def test_pairs_interpolate(self):
        s = font.design(DNAS[0])
        s.kern = {"left": {"A": ["A"], "T": ["T"]}, "right": {"V": ["V", "W"], "o": ["o", "e"]}, "pairs": {("A", "V"): [-40, -60, -30, -90], ("T", "o"): [-70, -50, -70, -50]}}
        vf = font.variable(s)
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "k.ttf")
            vf.save(p)
            shape, face = check.Shaper(p), check.Face(p)
            for w in (300, 350, 400, 550, 700, 800, 900):
                k = shape("AW", w)[0][2] - shape("A", w)[0][2]
                self.assertAlmostEqual(k, face.mix(w, [-40, -60, -30, -90].__getitem__), delta=0.8)
        self.assertIn("lookupflag IgnoreMarks", features.write(s, 2))

    def test_a_hole_is_seen(self):
        for black, seen in (150, True), (0, False):                # a pair kerning has pushed apart in the Black alone
            s = font.design(DNAS[0])
            s.kern = {"left": {"T": ["T"]}, "right": {"y": ["y"]}, "pairs": {("T", "y"): [0, 0, 0, black]}}
            with tempfile.TemporaryDirectory() as t:
                p = os.path.join(t, "k.ttf")
                font.variable(s).save(p)
                R = check.Report()
                check.kerning(check.Face(p), check.Shaper(p), R)
            self.assertEqual(any("hole" in x and "Ty at 900" in x for x in R.done()), seen)

    def test_a_j_s_hook_keeps_clear_of_a_tail(self):
        """It has more white from the tail before it than any two letters must have
        (22 Dec 2026: at first it asked for the kind of a letter alone, and did nothing)."""
        s = font.design(DNAS[0])
        left, right = ({g: k for k, v in s.kern[side].items() for g in v} for side in ("left", "right"))
        pairs = s.kern["pairs"]
        def ink(g, to):
            p = space.lines([g])[0]
            return np.concatenate([p[:, :2] + (p[:, 2:] - p[:, :2]) * u for u in np.linspace(0, 1, 5)]) + [to + g.lsb - g.x0, 0]
        for i in 0, 1:
            def white(a, b, G=s.Gs[i]):
                k = next((pairs[q][i] for q in ((a, b), (a, right.get(b)), (left.get(a), b), (left.get(a), right.get(b))) if q in pairs), 0)
                return np.sqrt(((ink(G[a], 0)[:, None] - ink(G[b], G[a].adv + k)) ** 2).sum(2)).min()
            for a, least in ("y", 0.55), ("g", 0.42), ("j", 0.35), ("q", 0.35):
                self.assertGreater(white(a, "j") / white("n", "n"), least, (a, i))



class Sets(unittest.TestCase):
    """Small capitals, old-style figures, joined letters, and the zero a font starts with."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.fonts = {}
        for zero in ("plain", "slashed"):
            o = font.make({"name": f"Sets {zero}", "form": {"zero": zero}}, cls.tmp.name, woff2=False)
            cls.fonts[zero] = o, check.Face(o["ttf"]), check.Shaper(o["ttf"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def names(self, text, lang=None, zero="plain", **on):
        _, face, shape = self.fonts[zero]
        return [face.names[g[0]] for g in shape(text, 400, on, lang)]

    def test_small_capitals(self):
        self.assertEqual(self.names("a\u00e9\u0142\u00df\u1ec7&?", smcp=True), ["a.sc", "eacute.sc", "lslash.sc", "germandbls.sc", "uni1EC7.sc", "ampersand.sc", "question.sc"])
        self.assertEqual(self.names("A\u00c9\u018f1", c2sc=True), ["a.sc", "eacute.sc", "schwa.sc", "one.sc"])
        self.assertEqual(self.names("Ab", smcp=True), ["A", "b.sc"])
        self.assertEqual(self.names("i\u0131I\u0130", "tr", smcp=True, c2sc=True), ["Idotaccent.sc", "i.sc", "i.sc", "Idotaccent.sc"])
        for lang in None, "tr":
            self.assertEqual(self.names("\ufb01\u0149", lang, smcp=True), [*(["f.sc", "Idotaccent.sc"] if lang else ["f.sc", "i.sc"]), "quoteright", "n.sc"])

    def test_figures_switch_there_and_back(self):
        self.assertEqual(self.names("109", onum=True), ["one.osf", "zero.osf", "nine.osf"])
        self.assertEqual(self.names("109", onum=True, tnum=True), ["one.osf.tf", "zero.osf.tf", "nine.osf.tf"])
        self.assertEqual(self.names("109", onum=True, lnum=True), ["one", "zero", "nine"])

    def test_default_zero(self):
        for zero, other in ("plain", "zero.slashed"), ("slashed", "zero.plain"):
            _, face, shape = self.fonts[zero]
            self.assertEqual(self.names("0", zero=zero), ["zero"])
            for on, end in ({}, ""), ({"tnum": True}, ".tf"), ({"onum": True}, ".osf"), ({"onum": True, "tnum": True}, ".osf.tf"):
                got = [face.names[g[0]] for g in shape("0", 400, {**on, "zero": True})]
                self.assertEqual(got, [other + end])
                self.assertEqual(len({round(face.adv[g][0], 1) for g in ("zero" + end, other + end)}), 1)
        strokes = [len(self.fonts[z][1].at("zero", 400).fused()) for z in ("plain", "slashed")]
        self.assertLess(*strokes)                                  # the slash divides the counter

    def test_joined(self):
        self.assertEqual(self.names("affix trifft Watt left"), ["a", "f_f_i", "x", "space", "t", "r", "i", "f_f_t", "space", "W", "a", "t_t", "space", "l", "e", "f_t"])
        self.assertEqual(self.names("ff", smcp=True), ["f.sc", "f.sc"])
        self.assertEqual(self.names("fi", liga=False), ["f", "i"])
        lig = self.fonts["plain"][1].font["GDEF"].table.LigCaretList
        self.assertEqual({g: len(x.CaretValue) for g, x in zip(lig.Coverage.glyphs, lig.LigGlyph)}["f_f_i"], 2)

    def test_no_pair_is_kerned_twice(self):
        """In a narrow design a small capital kerns like its capital; the text's own pairs must still be kerned once."""
        d = {"name": "Twice", "number": {"k": 0.62, "flat": 0.18, "fit": 0.86, "o": [404, 448], "n": [366, 416], "O": [478, 530]}}
        kern = font.design(d).kern
        of = lambda K, w, c: set(K[w].get(c, [c]))
        text = {g for gs in kern["left"].values() for g in gs}
        for K in kern["more"]:
            for a, b in K["pairs"]:
                self.assertFalse(any("." not in g for g in of(K, "left", a)) and any("." not in g for g in of(K, "right", b)), (a, b))
        self.assertIn("A", text)

    def test_checks_pass(self):
        for o, _, _ in self.fonts.values():
            self.assertEqual(check.check(o["ttf"], o["design"].dna), [])


if __name__ == "__main__":
    unittest.main()
