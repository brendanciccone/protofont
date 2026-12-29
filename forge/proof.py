"""One picture to judge a font by (proof), and single glyphs large (zoom). Set with the font's own kerning by raqm."""
from PIL import Image, ImageDraw, ImageFont

WIDE, OVER = 1340, 3                                               # pixels, and how much larger it is drawn first
INK, SOFT, PAPER = 20, 130, 255
TEXT = ("Good type is quiet. A reader should notice the words first, then the voice, and only much later the letters that carry both. "
        "In 1968 three sign painters asked the same question: how plain can a word be before nobody looks up from the street? "
        "The answers sold for \u00a312.80 a letter, and \u201cplain\u201d turned out to have a great many shapes; judge for yourself, quickly & kindly.")


class Sheet:
    def __init__(s, path, tall=2600, wide=WIDE):
        s.path, s.fonts, s.y = path, {}, 0
        s.wide = wide
        s.im = Image.new("L", (wide * OVER, tall * OVER), PAPER)
        s.d = ImageDraw.Draw(s.im)

    def font(s, size, w):
        if (size, w) not in s.fonts:
            f = ImageFont.truetype(s.path, round(size * OVER), layout_engine=ImageFont.Layout.RAQM)
            f.set_variation_by_axes([w])
            s.fonts[size, w] = f
        return s.fonts[size, w]

    def width(s, text, size, w, features=None):
        return s.font(size, w).getlength(text, features=features) / OVER

    def text(s, x, base, text, size, w=400, ink=INK, features=None):
        s.d.text((x * OVER, base * OVER), text, font=s.font(size, w), fill=ink, anchor="ls", features=features)

    def line(s, text, size, w=400, lead=1.3, features=None, x=30, fit=False):
        """One line under the last. fit: the size gives way where the line is too long for the sheet."""
        long = s.width(text, size, w, features)
        if long > s.wide - x - 30:
            size = size * (s.wide - x - 30) / long
        s.y += size * lead
        s.text(x, s.y, text, size, w, features=features)

    def block(s, x, y, wide, text, size, w, lead=1.45):
        row = ""
        for word in text.split() + [None]:
            if word is None or s.width(f"{row} {word}".strip(), size, w) > wide:
                y += size * lead
                s.text(x, y, row, size, w)
                row = word or ""
            else:
                row = f"{row} {word}".strip()
        return y

    def rule(s, gap=16):
        s.y += gap
        s.d.line([(30 * OVER, s.y * OVER), ((s.wide - 30) * OVER, s.y * OVER)], fill=215, width=OVER)

    def save(s, out):
        s.im.crop((0, 0, s.wide * OVER, min(s.im.height, round(s.y + 24) * OVER))).reduce(OVER).save(out, optimize=True)
        return out


FOUR = (300, 400, 700, 900)                                        # the weights that are drawn: what lies between follows from them


def proof(path, out):
    """Light, Regular, Bold and Black under each other all the way down, so that one look compares a letter in the four."""
    s = Sheet(path)
    s.y = 2
    for text, size, lead in ("abcdefghijklmnopqrstuvwxyz", 73, 1.02), ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 60, 1.10):
        for w in FOUR:
            s.line(text, size, w, lead)
        s.y += 8
    s.rule(14)
    for w in FOUR:
        s.line("0123456789 1/2 3/4 $\u20ac\u00a3\u00a5 % & @ # ? ! \u00a7\u00b6 (a) [b] {c} * \u201cQuote\u201d \u2018it\u2019 \u00abno\u00bb +\u2212\u00d7\u00f7=<> \u00a9\u00ae\u2122 \u2192", 33, w, 1.27, ["frac=0"])
    s.rule()
    for w, t in (300, "Harbour to lighthouse by night"), (400, "Judge my six quick brown hives"), (550, "Eleven good axes, quoted fairly"), (700, "Hazy jumbo clouds, very fine"), (900, "Big grey zebras jog past 5836"):
        s.line(t, 66, w, 1.06)
    s.rule(22)
    y, half = s.y + 4, (s.wide - 100) // 2
    first, short = TEXT.split(" The answers")[0], TEXT.split(" In 1968")[0]
    ends = [s.block(30, y, half, TEXT, 19, 400), s.block(70 + half, y, half, short, 19, 300)]
    ends[1] = s.block(70 + half, ends[1] + 7, half, first, 15, 400)
    ends[1] = s.block(70 + half, ends[1] + 7, half, short, 15, 700)
    ends[0] = s.block(30, ends[0] + 7, half, short, 15, 900)
    s.y = max(ends)
    s.rule()
    for w in FOUR:
        s.line("\u00c0\u00c1\u00c2\u00c3\u00c4\u00c5\u00c7\u0116\u011e\u0130\u0141\u0147\u00d8\u0150\u015e\u0218\u016e\u017d\u00c6\u0152\u00d0\u00de\u1e9e \u00e0\u00e1\u00e2\u00e3\u00e4\u00e5\u00e7\u0117\u0119\u011f\u00ed\u00ef\u0142\u0148\u00f8\u0151\u015f\u0219\u0165\u016f\u017e\u00e6\u0153\u00f0\u00fe\u00df\u013e\u010f", 38, w, 1.24)
    s.rule()
    for w in FOUR:
        s.line("AVATAR Type To. Water P, L\u2019T Wyvern LY KO RV Ta rnm fjord affix f\u201d r, y. v, 1174 \u201cA\u201d xylo kick zyx ggy", 31, w, 1.3)
    s.line("1/2 13/16 3 127/512 H\u2082 x\u00b2 1\u00aa 1\u00ba", 31, 400, 1.34, ["frac"])
    s.text(s.wide * 0.55, s.y, "0123456789", 31, 400, features=["tnum", "zero"])
    s.text(s.wide * 0.77, s.y, "0123456789", 31, 700, features=["tnum"])
    mixed = [(text, [on] if on else None) for text, on in (("Yellow & ros\u00e9 ", "smcp"), ("0123456789", "onum"), (" The ", ""), ("signal", "smcp"), (" list of 1974, ", "onum"),
                                                           ("abc", "smcp"), (" at 6.38; stuff left fifty cutters", "onum"))]
    size = min(30, *(30 * (s.wide - 60) / sum(s.width(text, 30, w, on) for text, on in mixed) for w in (400, 700)))
    for w in (400, 700):                                           # small capitals, old-style figures, joined letters
        s.y, x = s.y + size * 1.4, 30
        for text, on in mixed:
            s.text(x, s.y, text, size, w, features=on)
            x += s.width(text, size, w, on)
    return s.save(out)


def zoom(path, names, out, size=190, weights=FOUR, points=False):
    """Named glyphs (or characters) large, each at the weights given, overlaps removed; points: mark the curve's points."""
    from forge.check import Face
    face = Face(path)
    names = [n if n in face.raw else face.cmap.get(ord(n), n) if len(n) == 1 else n for n in names]
    k, tall, room, place, x, y = size * 2 / 1000, round(size * 1.25), size // 8, [], 0, 0
    for n in names:                                                # each as wide as its widest weight, in rows no wider than the sheet
        w = max([face.at(n, w).box()[2] - face.at(n, w).box()[0] for w in weights] if n in face.raw else [400]) * k / 2 + room
        if x and x + w * len(weights) > WIDE:
            x, y = 0, y + tall
        place.append((x * 2, y * 2, w * 2))
        x += w * len(weights) + room
    im = Image.new("L", (round(max(x + w / 2 * len(weights) for x, _, w in ((x / 2, y, w) for x, y, w in place)) * 2), (y + tall) * 2), PAPER)
    d = ImageDraw.Draw(im)
    for n, (X, Y, cell) in zip(names, place):
        d.text((X + 6, Y + 2), n, fill=SOFT, font_size=22)
        if n not in face.raw:
            continue
        for j, w in enumerate(weights):
            o = face.at(n, w)
            x0, _, x1, _ = o.box()
            at = lambda p: (X + (j + 0.5) * cell + (p[0] - (x0 + x1) / 2) * k, Y + size * 1.9 - p[1] * k)
            d.line([(X + j * cell + 8, at((0, 0))[1]), (X + (j + 1) * cell - 8, at((0, 0))[1])], fill=225)
            cons = []
            for con in o.fused():
                P = [p if c is None else tuple((1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * q for u, v, q in zip(p, c, b)) for p, c, b in con for t in ((0,) if c is None else [q / 8 for q in range(8)])]
                cons.append((sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])), P))
            cons.sort(key=lambda c: -abs(c[0]))
            for size_, P in cons:
                d.polygon([at(p) for p in P], fill=60 if size_ * cons[0][0] > 0 else PAPER)
            if points:
                for con in o.fused():
                    for p, _, _ in con:
                        x, y = at(p)
                        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=170)
    im.reduce(2).save(out, optimize=True)
    return out
