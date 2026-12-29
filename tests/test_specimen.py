"""Fast tests of the specimen page and the board. Run with .venv/bin/python -m unittest tests.test_specimen"""
import os
import re
import shutil
import tempfile
import unittest
from unittest import mock

from PIL import Image

from forge import board, dna, font, specimen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DNA = {"name": "Test <One>", "number": {"k": 0.7, "flat": 0.3, "o": [440, 500], "O": [520, 590]}, "specimen": {"words": ["Salt & rope", "Pier 9"], "accent": "#ffd400"}}


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.o = font.make(DNA, cls.dir)
        cls.html = specimen.page(DNA, cls.o["ttf"], cls.o["woff2"])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def test_stands_alone(self):
        self.assertNotRegex(self.html, r"https?://|\{\{[A-Z]+\}\}")
        self.assertTrue(all(u.startswith("data:") for u in re.findall(r"url\(([^)]*)", self.html)))

    def test_follows_the_design(self):
        self.assertIn('<body class="squared narrow">', self.html)
        self.assertIn("Salt &amp; rope", self.html)
        self.assertNotIn("Test <One>", self.html)

    def test_says_what_a_type_designer_would(self):
        """Contrast does not make a gothic humanist, nor straight sides a face squared."""
        said = {"tollgate": "sans serif", "ropewalk": "sans serif", "pitlane": "wide squared sans serif", "detent": "squared sans serif",
                "drafts/clerestory": "flared sans serif", "drafts/hoarding": "condensed sans serif", "drafts/penstock": "narrow straight-sided sans serif"}
        for name, words in said.items():
            self.assertEqual(specimen.traits(dna.load(os.path.join(ROOT, "fonts", name + ".toml")))["said"], words, name)

    def test_only_features_that_do_something(self):
        got = {t for t, _, _ in specimen.Font(self.o["ttf"]).features()}
        self.assertTrue({"tnum", "frac", "kern", "smcp", "c2sc", "onum", "liga"} <= got, got)
        self.assertFalse({"dlig", "lnum", "ccmp", "mark"} & got)      # not in the font, or idle until another is on

    def test_leaves_the_fonts_alone(self):
        """The upright beside the page may be paired with its italic: the page is made from a build of its own."""
        path, out, places = os.path.join(self.dir, "one.toml"), os.path.join(self.dir, "out"), []
        with open(path, "w", encoding="utf-8") as f:
            f.write('name = "One"\n')

        def make(_, d):
            places.append(d)
            return {k: shutil.copy(self.o[k], d) for k in ("ttf", "woff2")}
        with mock.patch.object(font, "make", make):
            specimen.specimen(path, out)
        self.assertEqual(os.listdir(out), ["specimen.html"])
        self.assertEqual(len(places), 1)

    def test_board(self):
        copy = os.path.join(self.dir, "Two.ttf")
        shutil.copy(self.o["ttf"], copy)
        made = {"a": ("One", self.o["ttf"], "squared"), "b": ("Two", copy, "squared")}

        class Pool:                                                # the same work without processes
            def __init__(self, n): pass
            def __enter__(self): return self
            def __exit__(self, *_): pass
            map = staticmethod(lambda f, xs: [made[x] for x in xs])
        with mock.patch.object(board, "ProcessPoolExecutor", Pool):
            out = board.board(["a", "b"], os.path.join(self.dir, "board.png"))
        with Image.open(out) as im:
            self.assertLessEqual(im.width, 1500)


class Words(unittest.TestCase):
    def test_slips_are_told(self):
        for t in ({"colour": "#fff"}, {"accent": "red"}, {"words": "Pier"}):
            with self.assertRaises(ValueError):
                specimen.settings({"name": "x", "specimen": t}, "plain")

    def test_colours_can_be_read(self):
        for c in ("#ffd400", "#000080", "#ffffff", "#cf1322"):
            for css in specimen.colours(c):
                v = dict(x.split(":") for x in css.split(";"))
                for k in ("--ink", "--dim", "--word"):
                    self.assertGreaterEqual(specimen.contrast(v[k], v["--paper"]), 4.5, (c, k))
                self.assertGreaterEqual(specimen.contrast(v["--on"], v["--accent"]), 4.5, c)


if __name__ == "__main__":
    unittest.main()
