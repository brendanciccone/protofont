"""Fast tests of the italic: what it asks for, that the masters match, that a slanted round keeps its weight, and its names.
Run with .venv/bin/python -m unittest tests.test_italic
"""
import math
import os
import tempfile
import unittest

import numpy as np
from fontTools.ttLib import TTFont

from forge import core, dna, italic

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROUND = os.path.join(ROOT, "fonts", "drafts", "gasholder.toml")


def across(cons, deg):
    """The ink's thickness on the ray at deg from the middle of a ring."""
    P = [np.concatenate([italic._curve(s, 60) for s in italic._segs(c)]) for c in cons]
    mid = (P[0].min(0) + P[0].max(0)) / 2
    h = np.array(core.unit(deg))
    r = []
    for p in P:
        d = p - mid
        on = np.argmin(np.abs(d @ np.array([-h[1], h[0]])) + 1e4 * (d @ h < 0))
        r.append(d[on] @ h)
    return abs(r[0] - r[1])


class Settings(unittest.TestCase):
    def test_follows_and_overrides(self):
        d = {"name": "x", "number": {"o": 500}, "italic": {"italic_angle": 10, "a": "double", "k": 0.6}}
        e, angle, _ = italic.settings(d)
        self.assertEqual((angle, e["form"]["a"], e["form"]["g"], e["number"]["k"], e["number"]["o"][0]), (10, "double", "single", 0.6, 480))
        self.assertEqual(d["number"], {"o": 500})
        self.assertNotIn("italic", e)

    def test_refuses(self):
        for bad in ({"italic_angle": 20}, {"nonsense": 1}, {"long_f": "yes"}, {"narrow": "a"}):
            with self.assertRaises(ValueError):
                italic.settings({"name": "x", "italic": bad})


class Drawing(unittest.TestCase):
    def test_round_keeps_its_weight(self):
        """Slanted, a plain ring gains and loses some tenth of its stroke on the diagonals; balanced it does not."""
        t = math.radians(9.5)
        ring = [core.oval(0, 0, 500, 500), core.oval(90, 90, 410, 410, way=-1)]
        m = dna.masters({"name": "x"})[0]
        lean = lambda cons: [core.slanted(c, 9.5) for c in cons]
        spread = lambda cons: across(cons, 45) / across(cons, 135) - 1
        self.assertGreater(spread(lean(ring)), 0.12)
        self.assertLess(abs(spread(lean(italic.Balance(m, math.tan(t)).glyph(ring)))), 0.05)

    def test_side_points_sit_on_the_extremes(self):
        a = core.slanted(core.oval(0, 0, 500, 500), 9.5)
        b = core.slanted(core.oval(0, 0, 560, 510, 0.6), 9.5)
        for before, after in zip((a, b), italic.extremes(a, b)):
            xs = np.concatenate([italic._curve(s, 200) for s in italic._segs(before)])[:, 0]
            on = [o[-1][0] for o in after]
            self.assertAlmostEqual(max(on), xs.max(), delta=1)
            self.assertAlmostEqual(min(on), xs.min(), delta=1)
            self.assertEqual(len(before), len(after))


class Font(unittest.TestCase):
    def test_font(self):
        s, _, _, angle = italic.design(dna.load(ROUND))
        for g in s.names:
            ops = [[[o[0] for o in c] for c in G[g].cons] for G in s.Gs]
            self.assertEqual(ops, [ops[0]] * 4, g)
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "x.ttf")
            italic.variable(s, angle).save(p)
            f = TTFont(p)
        name = f["name"].getDebugName
        self.assertEqual([name(i) for i in (1, 2, 4, 6)], ["Gasholder", "Italic", "Gasholder Italic", "Gasholder-Italic"])
        self.assertEqual([(name(x.subfamilyNameID), x.coordinates["wght"]) for x in f["fvar"].instances], list(italic.STYLES.items()))
        self.assertEqual((f["OS/2"].fsSelection & 0b1100001, f["head"].macStyle, f["post"].italicAngle), (1, 2, -9.5))
        self.assertAlmostEqual(math.degrees(math.atan2(f["hhea"].caretSlopeRun, f["hhea"].caretSlopeRise)), 9.5, 1)
        self.assertEqual([a.AxisTag for a in f["STAT"].table.DesignAxisRecord.Axis], ["wght", "ital"])

    def test_one_underline(self):
        """A line under upright and italic words together is one line, at every weight."""
        d = dna.load(ROUND)
        pairs = list(zip(dna.masters(d), italic.design(d)[0].Ms))
        self.assertTrue(any(a.H != b.H for a, b in pairs), "nothing is tested: the italic's strokes are the upright's")
        self.assertEqual([a.line for a, _ in pairs], [b.line for _, b in pairs])

    def test_black_keeps_its_counters(self):
        """Narrower by a share of the width, a Black loses it all from its white: its round letters stay as wide as the upright's."""
        for d in dna.load(ROUND), {"name": "Slim", "number": {"o": [340, 370], "n": [300, 330], "O": [400, 430]}}:
            up, it = dna.masters(d), dna.masters(italic.settings(d)[0])
            self.assertEqual((it[3].o, it[3].n), (up[3].o, up[3].n))
            self.assertLess(it[0].o, up[0].o)


if __name__ == "__main__":
    unittest.main()
