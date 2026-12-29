"""Designs side by side in one picture, to choose a direction by: python -m forge board fonts/a.toml fonts/b.toml fonts/c.toml.

Every design gets a column with the same words at the same sizes, and beneath are the distances between them (near.py).
"""
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

from PIL import Image, ImageDraw, ImageFont

from forge import dna, near
from forge.specimen import traits

WIDE, PAD, OVER = 1440, 30, 3                                      # pixels, and how much larger it is drawn first
INK, SOFT, RULE = 20, 110, 205
HEAD, SUB, ENDS = "Harbour light", "Quick maps, fair prices", ("Light rain", "Black tea")
TEXT = ("A reader should notice the words first, then the voice, and only much later the letters that carry both. In 1968 three sign painters asked "
        "the same question: how plain can a word be before nobody looks up?")


def build(path):
    """(name, its .ttf, what its skeleton is in words)."""
    from forge import font
    d = dna.load(path)
    a = dna.masters(d)[0]
    return d["name"], font.make(path, woff2=False)["ttf"], f"{traits(d)['name']}; x-height {a.X:g}, o {a.o:g}, O {a.O:g}, curve {a.k:g}"


def say(d):
    return "too alike: change a skeleton" if d < near.CLOSE else "near relations" if d < 0.18 else "clearly different"


class Column:
    """One design's strip of the sheet, drawn downwards."""

    def __init__(s, d, path, x, wide):
        s.d, s.path, s.x, s.wide, s.fonts = d, path, x, wide, {}

    def font(s, size, w):
        if (size, w) not in s.fonts:
            f = ImageFont.truetype(s.path, round(size * OVER), layout_engine=ImageFont.Layout.RAQM)
            f.set_variation_by_axes([w])
            s.fonts[size, w] = f
        return s.fonts[size, w]

    def width(s, text, size, w):
        return s.font(size, w).getlength(text) / OVER

    def text(s, y, text, size, w=400, ink=INK, x=0):
        s.d.text(((s.x + x) * OVER, y * OVER), text, font=s.font(size, w), fill=ink, anchor="ls")

    def block(s, y, text, size, w, lead):
        row = ""
        for word in text.split() + [None]:
            if word is None or s.width(f"{row} {word}".strip(), size, w) > s.wide:
                s.text(y, row, size, w)
                y, row = y + size * lead, word or ""
            else:
                row = f"{row} {word}".strip()
        return y - size * lead


def board(paths, out=None):
    """Draws the board of two to four design files; gives its path."""
    if not 2 <= len(paths) <= 4:
        raise ValueError("board takes two to four design files")
    with ProcessPoolExecutor(len(paths)) as pool:
        made = list(pool.map(build, paths))
    if len({p for _, p, _ in made}) < len(made):
        raise ValueError("two of these designs have one name; give each its own")
    n, gap = len(made), 44
    wide = (WIDE - 2 * PAD - (n - 1) * gap) / n
    im = Image.new("L", (WIDE * OVER, 1600 * OVER), 255)
    d = ImageDraw.Draw(im)
    cols = [Column(d, p, PAD + i * (wide + gap), wide) for i, (_, p, _) in enumerate(made)]
    small = lambda x, y, t, ink=SOFT, size=13: d.text((x * OVER, y * OVER), t, font=cols[0].font(size, 400), fill=ink, anchor="ls")

    def fit(text, *ws, most=400):
        """One size for all, so that the designs' own widths can be compared."""
        return min([most] + [100 * wide / c.width(text, 100, w) for c in cols for w in ws])

    name, head, sub, fig = min(fit(m[0], 700, most=58) for m in made), fit(HEAD, 700), fit(SUB, 400), fit("0123456789", 400, 700)
    huge = fit("agR&", 400) * 0.97
    ends_ = min(100 * wide / (c.width(ENDS[0] + " ", 100, 300) + c.width(ENDS[1], 100, 900)) for c in cols)
    abc = fit("abcdefghijklmnopqrstuvwxyz", 400, 700)
    ends = []
    for c, (title, _, bones) in zip(cols, made):
        y = PAD + name * 0.74
        c.text(y, title, name, 700)
        bones = bones if cols[0].width(bones, 13, 400) <= wide else bones.partition(";")[0]
        small(c.x, y + 30, bones)
        y += 44 + huge * 0.82
        x = 0
        for ch in "agR&":
            c.text(y, ch, huge, x=x)
            x += c.width(ch, huge, 400)
        y += huge * 0.26 + head * 0.86
        c.text(y, HEAD, head, 700)
        y += sub * 1.42
        c.text(y, SUB, sub)
        y += abc * 1.7
        c.text(y, "abcdefghijklmnopqrstuvwxyz", abc)
        c.text(y + abc * 1.36, "abcdefghijklmnopqrstuvwxyz", abc, 700)
        y += abc * 1.36 + fig * 1.2
        c.text(y, "0123456789", fig)
        c.text(y + fig * 1.06, "0123456789", fig, 700)
        y += fig * 1.06 + ends_ * 1.35
        c.text(y, ENDS[0], ends_, 300)                             # the two ends of the weight axis
        c.text(y, ENDS[1], ends_, 900, x=c.width(ENDS[0] + " ", ends_, 300))
        ends.append(y + 44)
    y = max(ends)
    ends = []
    for c in cols:
        e = c.block(y, TEXT, 18, 400, 1.42)
        ends.append(c.block(e + 32, TEXT.split(" In 1968")[0], 14, 400, 1.45))
    y = max(ends) + 30
    for c in cols[1:]:
        d.line([((c.x - gap / 2) * OVER, PAD * OVER), ((c.x - gap / 2) * OVER, (y - 8) * OVER)], fill=RULE, width=OVER)
    d.line([(PAD * OVER, y * OVER), ((WIDE - PAD) * OVER, y * OVER)], fill=RULE, width=OVER)
    ink = [near.shapes(p) for _, p, _ in made]
    y += 28
    small(PAD, y, f"How far apart: 0 is the same font, {near.CLOSE} the least a new font keeps from another", SOFT, 15)
    pairs = [(near.distance(ink[i], ink[j])[0], made[i][0], made[j][0]) for i, j in combinations(range(n), 2)]
    for i, (far, a, b) in enumerate(pairs):
        if i % 3 == 0:
            y += 28
        small(PAD + i % 3 * (WIDE - 2 * PAD + gap) / 3, y, f"{a} and {b}: {far:.3f}, {say(far)}", INK, 16)
    out = out or os.path.join("build", "forge", "board.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.crop((0, 0, WIDE * OVER, round(y + 24) * OVER)).reduce(OVER).save(out, optimize=True)
    return out
