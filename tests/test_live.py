"""What the studio page asks of the engine: that it draws the same letters as the finished font's masters, that a slider's
quick answer agrees with the full one, and that a design it cannot carry is refused in words.
Run with .venv/bin/python -m unittest tests.test_live
"""
import contextlib
import io
import json
import os
import shutil
import tempfile
import tomllib
import unittest
from unittest import mock

from forge import dna, font, italic, live, near, studio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def design(name):
    with open(os.path.join(ROOT, "fonts", name + ".toml"), "rb") as f:
        return tomllib.load(f)


class Live(unittest.TestCase):
    def test_menu(self):
        m = json.loads(live.menu())
        self.assertEqual({k: tuple(v) for k, v in m["forms"].items()}, dna.FORMS)
        for k, (lo, hi) in m["range"].items():
            self.assertTrue(all(lo <= v <= hi for v in m["now"][k]), f"the default {k} is outside its own range")

    def test_full(self):
        d = design("ragaz")
        a = json.loads(live.full(json.dumps({"design": d, "text": "Zügig"})))
        self.assertEqual(a["at"], [300, 400, 700, 900])
        self.assertIn("ü", a["glyphs"], "an accent the text needs is missing")
        for c in live.BASIC:
            ops, pts, lsb, adv = a["glyphs"][c][:4]
            self.assertEqual({len(p) for p in pts}, {2 * sum({"M": 1, "L": 1, "C": 3}[o] for o in ops)}, c)
            self.assertTrue(all(v > 0 for v in adv), c)
        self.assertTrue(all(v < 0 for v in a["kern"]["AV"]), "A and V are not kerned")
        x = next(m for m in dna.masters(d) if m.weight == 400)
        self.assertEqual(a["metrics"][1]["X"], x.X)

    def test_quick_is_full(self):
        """A slider's quick answer shows the letters the full one goes on to space."""
        d = design("ragaz")
        slow = json.loads(live.full(json.dumps({"design": d})))
        fast = json.loads(live.quick(json.dumps({"design": d, "weight": 400})))
        self.assertEqual(fast["at"], [400])
        for c in "aegnsRG25":
            self.assertEqual(fast["glyphs"][c][0], slow["glyphs"][c][0], c)
            self.assertEqual(fast["glyphs"][c][1][0], slow["glyphs"][c][1][1], c)
        self.assertEqual(json.loads(live.quick(json.dumps({"design": d, "weight": 550})))["at"], [400, 700])

    def test_preview_is_the_font(self):
        """What the page shows has everything the finished font will have: the zero that was asked for, flared ends, soft
        corners, and between the masters the font's own steps."""
        d = {"name": "Seen", "form": {"zero": "slashed"}, "number": {"flare": 10, "soft": 8, "V": [79, 124], "H": [82, 145]}}
        s = font.design(d)
        shown = json.loads(live.full(json.dumps({"design": d})))
        quick = json.loads(live.quick(json.dumps({"design": d, "weight": 400})))
        G = next(G for m, G in zip(s.Ms, s.Gs) if m.weight == 400)
        for c, g in ("0", "zero"), ("n", "n"), ("T", "T"), ("s", "s"), ("5", "five"):
            want = [round(v, 1) for con in G[g].cons for o in con for p in o[1:] for v in p]
            self.assertEqual(shown["glyphs"][c][1][1], want, g)
            self.assertEqual(quick["glyphs"][c][1][0], want, g)
        at = [font.steps(s.Ms)[w] for w in (300, 400, 700, 900)]
        for w, place in shown["steps"]:
            i = min(int(place), 2)
            self.assertAlmostEqual(at[i] + (at[i + 1] - at[i]) * (place - i), font.steps(s.Ms)[w], 3)
        self.assertEqual(quick["steps"], shown["steps"])
        # and in a design whose level strokes are the heavy ones a small five keeps the lower half of its bowl
        for m, G in zip(s.Ms, s.Gs):
            x = G["five.numr"]
            pts = [p for con in x.cons for o in con for p in o[1:]]
            low, high = min(p[1] for p in pts), max(p[1] for p in pts)
            left = min(p[0] for p in pts if p[1] < low + (high - low) * 0.3)
            self.assertLess(left, x.x0 + (x.x1 - x.x0) * 0.3, f"five.numr at {m.weight}")

    def test_soft_in_the_bold_alone(self):
        """soft = [0, 8]: the masters still have the same points, upright, italic and in the previews."""
        d = {"name": "Half soft", "number": {"soft": [0, 8]}}
        for s in font.design(d), italic.design(d)[0]:
            for g in s.names:
                ops = [[[o[0] for o in c] for c in G[g].cons] for G in s.Gs]
                self.assertEqual(ops, [ops[0]] * len(ops), g)
        shown = json.loads(live.full(json.dumps({"design": d})))
        quick = json.loads(live.quick(json.dumps({"design": d, "weight": 400})))          # the sharp weight alone
        self.assertTrue(all(ops == shown["glyphs"][c][0] for c, (ops, *_) in quick["glyphs"].items()))
        self.assertEqual(shown["now"]["soft"], [0, 8])

    def test_a_soft_preview_has_the_fonts_corners(self):
        """What moves under the slider is what stands there when it stops, at a master and between two."""
        d = {"name": "Soft", "number": {"soft": 26}}
        shown = json.loads(live.full(json.dumps({"design": d})))
        for w in 400, 550:
            quick = json.loads(live.quick(json.dumps({"design": d, "weight": w})))
            for c, (_, pts, *_) in quick["glyphs"].items():
                self.assertEqual(pts, [shown["glyphs"][c][1][shown["at"].index(at)] for at in quick["at"]], f"{c} at {w}")

    def test_what_is_taken(self):
        """The list a new design is placed by names every finished font."""
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(near.main([]), 0)
        for name in "Causeway", "Detent", "Pitlane", "Ragaz", "Ropewalk", "Tollgate":
            self.assertRegex(out.getvalue(), rf"{name}: +o \d\.\d\d of X, O ")

    def test_near_from_another_folder(self):
        """A plugin runs in the person's own folder: the shipped designs are found there, theirs too, and each once."""
        shipped = {"Causeway", "Detent", "Pitlane", "Ragaz", "Ropewalk", "Tollgate"}
        with tempfile.TemporaryDirectory() as t, contextlib.chdir(t):
            self.assertEqual(set(near.designs()), shipped)
            os.mkdir("fonts")
            for file, name in ("mine", "Mine"), ("other", "Other"), ("ragaz", "Ragaz"):
                with open(f"fonts/{file}.toml", "w") as f:
                    f.write(f'name = "{name}"\n')
            found = near.designs("fonts/mine.toml")
            self.assertEqual({os.path.realpath(p) for p in found.values()},
                             {os.path.realpath(f"fonts/{n}.toml") for n in ("other", "ragaz")} | {os.path.join(os.path.realpath(ROOT), "fonts", n.lower() + ".toml") for n in shipped})
            self.assertIn("Ragaz (shipped)", found)               # a design with a shipped one's name hides neither
            for file, text in ("notes", "weight = 3"), ("slip", 'name = "Slip"\n[form]\na = "fancy"'):
                with open(f"fonts/{file}.toml", "w") as f:
                    f.write(text)
            os.mkdir("fonts/folder.toml")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(near.designs("fonts/mine.toml"), found)
            self.assertIn("not compared: fonts/slip.toml", out.getvalue())
            self.assertIn("not compared: fonts/folder.toml", out.getvalue())
            self.assertNotIn("notes", out.getvalue())
            shutil.copy(os.path.join(ROOT, "fonts", "detent.toml"), "fonts/mine.toml")
            with contextlib.redirect_stdout(io.StringIO()) as out, mock.patch.object(near.subprocess, "run", side_effect=OSError):
                self.assertEqual(near.main(["fonts/mine.toml"]), 1)
            self.assertIn("TOO NEAR Detent", out.getvalue())
            self.assertEqual(out.getvalue().count("Detent:  "), 2)
        with contextlib.chdir(ROOT):
            self.assertEqual(set(near.designs()), shipped)

    def test_near_says_what_it_compared(self):
        """A pass counts the designs and the installed fonts that were compared, and not a font that could not be drawn."""
        gone = mock.Mock(stdout="/none/Gone.ttf: Gone:style=Regular\n")
        for listed in {"side_effect": OSError}, {"return_value": gone}:
            with contextlib.chdir(ROOT), contextlib.redirect_stdout(io.StringIO()) as out, mock.patch.object(near.subprocess, "run", **listed):
                self.assertEqual(near.main(["fonts/ragaz.toml"]), 0)
            self.assertEqual(out.getvalue().splitlines()[-1], "  original: compared with 5 Protofont designs and 0 installed fonts")
        with contextlib.chdir(ROOT), contextlib.redirect_stdout(io.StringIO()) as out, mock.patch.object(near, "near", return_value=[(0.2, "Detent", ""), (0.3, "Some", "")]):
            self.assertEqual(near.main(["fonts/ragaz.toml"]), 0)
        self.assertIn("original: compared with 1 Protofont design and 1 installed font\n", out.getvalue())

    def test_a_start_brings_no_words(self):
        """A font started from a finished one does not take over the words that one is presented with."""
        self.assertFalse([d["name"] for d in studio.guide()["designs"] if "specimen" in d])

    def test_refuse(self):
        no = lambda **d: json.loads(live.refuse(json.dumps({"design": {"name": "x", **d}})))
        self.assertIsNone(no(form={"a": "tailed"}, number={"o": [500, 540]}))
        self.assertIn("choose one of", no(form={"a": "fancy"}))
        self.assertIn("no such form", no(form={"zz": "x"}))
        self.assertTrue(no(number={"o": 5000}))
        self.assertTrue(no(number={"zz": 1}))


if __name__ == "__main__":
    unittest.main()
