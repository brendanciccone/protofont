"""How near a font's letters are to other fonts': python -m forge.near fonts/x.toml. With no file it lists the proportions
of the fonts in fonts/, yours and the ones that come with the engine, to choose others before a design is written.

Each letter is drawn at one x-height (capitals at one cap height), centred, and laid over the other font's. A letter's
distance is the ink that does not agree as a share of all the ink of both: 0 the same shape, 1 nothing in common.
It compares the Regular with every design in the same folder and in those two, drawn straight from their files, and with
every installed font that has the letters, where the computer has fc-list to name them. When it passes it says how many
of each it compared. Only distances are printed; nothing of another font is kept.
"""
import glob
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

LETTERS = "abcdefghijklmnopqrstuvwxyzACEGJKMQRSWY1234679&"
SHIPPED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")   # the designs that come with the engine
BOX, BASE = 260, 185                                               # pixels a side, and down to the baseline
# The least a new font keeps from every other (22 Dec 2026).
CLOSE = 0.13


def proportions(d):
    """What a design is told apart by, its Regular's, in one line."""
    from forge import dna
    m = dna.masters(d)[0]
    return f"o {m.o / m.X:.2f} of X, O {m.O / m.C:.2f} of C, caps {m.caps:.2f}, k {m.k:.2f}, V {m.V / m.X:.2f} of X, H {m.H / m.V:.2f} of V"


def _ink(cons, x0, x1, scale):
    """Contours as ink in the box: anticlockwise ones add, clockwise ones take away, so overlaps stay solid."""
    fine = 3                                                       # drawn this much larger, then averaged down
    size, k = BOX * fine, scale * fine
    mid, base = size / 2 - (x0 + x1) / 2 * k, BASE * fine
    total = np.zeros((size, size), np.int8)
    for con in cons:
        pts, turn = [], 0
        for o in con:
            if o[0] == "C":
                a, (b, c, d) = pts[-1], o[1:]
                for i in range(1, 13):
                    t, u = i / 12, 1 - i / 12
                    pts.append(tuple(a[n] * u ** 3 + 3 * b[n] * u * u * t + 3 * c[n] * u * t * t + d[n] * t ** 3 for n in (0, 1)))
            else:
                pts.append(o[1])
        for p, q in zip(pts, pts[1:] + pts[:1]):
            turn += p[0] * q[1] - q[0] * p[1]
        im = Image.new("L", (size, size))
        ImageDraw.Draw(im).polygon([(mid + x * k, base - y * k) for x, y in pts], fill=1)
        total += np.asarray(im, np.int8) * (1 if turn > 0 else -1)
    return (total > 0).reshape(BOX, fine, BOX, fine).mean((1, 3))


def drawn(path):
    """{letter: its ink} from a design file, without building the font."""
    from fontTools.agl import UV2AGL

    from forge import core, dna, forms, letters
    m = next(m for m in dna.masters(dna.load(path)) if getattr(m, "weight", 400) == 400)
    G, out = letters.glyphs(m), {}
    for x in G.values():
        x.cons = core.ease(x.cons, m.ease)
    forms.flared([m], [G])
    for c in LETTERS:
        cons = G[UV2AGL[ord(c)]].cons
        xs = [p[0] for con in cons for o in con for p in o[1:]]
        out[c] = _ink(cons, min(xs), max(xs), 100 / (m.X if c.islower() else m.C))
    return out


def shapes(path):
    """{letter: its ink} from a font file, at an x-height (or cap height) of 100 pixels."""
    f = ImageFont.truetype(path, 1000)
    try:
        if any(a["name"] in (b"Weight", "Weight") for a in f.get_variation_axes()):
            f.set_variation_by_axes([400 if a["name"] in (b"Weight", "Weight") else a["default"] for a in f.get_variation_axes()])
    except OSError:
        pass                                                       # a static font
    tall = lambda c: -f.getbbox(c, anchor="ls")[1]
    small, big = f.font_variant(size=1000 * 100 / tall("x")), f.font_variant(size=1000 * 100 / tall("H"))
    for g in (small, big):
        try:
            g.set_variation_by_axes([400 if a["name"] in (b"Weight", "Weight") else a["default"] for a in f.get_variation_axes()])
        except OSError:
            pass
    out = {}
    for c in LETTERS:
        g = small if c.islower() else big
        im = Image.new("L", (BOX, BOX))
        x0, _, x1, _ = g.getbbox(c, anchor="ls")
        ImageDraw.Draw(im).text((BOX / 2 - (x0 + x1) / 2, BASE), c, font=g, fill=255, anchor="ls")
        out[c] = np.asarray(im, float) / 255
    return out


def distance(a, b):
    """(mean distance, the letters most alike)."""
    d = {c: float(np.abs(a[c] - b[c]).sum() / (a[c].sum() + b[c].sum())) for c in LETTERS}
    return sum(d.values()) / len(d), sorted(d, key=d.get)[:8]


def designs(own=None):
    """{name: its file}: every design in fonts/ here, among the engine's own and beside this one, each file once and without this one."""
    from forge import dna
    out, seen = {}, {os.path.realpath(own)} if own else set()
    for folder in ("fonts", SHIPPED, *([os.path.dirname(own) or "."] if own else [])):
        for p in sorted(glob.glob(os.path.join(glob.escape(folder), "*.toml"))):
            if os.path.realpath(p) in seen:
                continue
            seen.add(os.path.realpath(p))
            try:
                d = dna.load(p)
                if "name" not in d:                                # not a design file
                    continue
                dna.masters(d)
            except (AttributeError, KeyError, OSError, TypeError, ValueError) as e:
                print(f"  not compared: {p}: {e}")
                continue
            name = d["name"]
            out[name if name not in out else f"{name} ({'shipped' if folder == SHIPPED else p})"] = p
    return out


def others(own, known=None):
    """{name: what draws it}: every other design (known, from designs), and every installed family, where there is fc-list."""
    from forge import dna
    out, mine = {name: lambda p=p: drawn(p) for name, p in (designs(own) if known is None else known).items()}, dna.load(own)["name"]
    try:
        rows = subprocess.run(["fc-list", ":lang=en", "file", "family", "style"], capture_output=True, text=True).stdout.splitlines()
    except OSError:                                                # no fontconfig here
        rows = []
    for row in rows:
        path, _, rest = row.partition(": ")
        fam = rest.split(":")[0].split(",")[0].strip()
        if fam != mine and ("style=Regular" in rest or "Book" in rest) and path.endswith((".ttf", ".otf")):
            out.setdefault(fam, lambda path=path: shapes(path))
    return out


def near(own, known=None):
    """[(distance, name, letters most alike)], nearest first, for a design file."""
    mine, rows = drawn(own), []
    for name, draw in others(own, known).items():
        try:
            d, same = distance(mine, draw())
        except (OSError, ValueError, ZeroDivisionError):            # a font of signs, without these letters
            continue
        rows.append((d, name, "".join(same)))
    return sorted(rows)


def main(args):
    from forge import dna
    if not args:
        for name, p in designs().items():
            print(f"  {name + ':':11} {proportions(dna.load(p))}")
        return 0
    known = designs(args[0])
    rows = near(args[0], known)
    for d, name, same in rows[:5]:
        print(f"  {d:.3f} {name:18} most alike: {' '.join(same)}")
    if not rows or rows[0][0] >= CLOSE:
        ours = sum(name in known for _, name, _ in rows)
        count = lambda n, what: f"{n} {what}{'' if n == 1 else 's'}"
        print(f"  original: compared with {count(ours, 'Protofont design')} and {count(len(rows) - ours, 'installed font')}")
        return 0
    print(f"  TOO NEAR {rows[0][1]}: at least {CLOSE} is wanted. Change its proportions (o, n, O, caps, X), not one letter")
    d = dna.load(args[0])
    print(f"  {d['name'] + ':':11} {proportions(d)}")
    if rows[0][1] in known:
        print(f"  {rows[0][1] + ':':11} {proportions(dna.load(known[rows[0][1]]))}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
