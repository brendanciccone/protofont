"""A web page that presents a font: python -m forge specimen fonts/x.toml writes build/forge/x/specimen.html.

One file with the font inside it, no network. How the page is laid out follows the font: traits() reads its character
from the design's numbers, and specimen.html has one layout for each. An optional [specimen] table in the design file:
  words = ["Relay room", ...]   headlines, short: two to four words each
  text = "..."                  the paragraph the text sizes are set in
  accent = "#0b5fd0"            the one colour
  idea = "..."                  one line under the name
"""
import base64
import colorsys
import html
import os
import re
import tempfile
import unicodedata
import zlib

import numpy as np
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from PIL import ImageFont

from forge import dna

# ---------------- what the page says when the design file does not
WORDS = {
    "squared": ["Platform 9, 06:42", "Sm\u00f8rbr\u00f8d, 3 kinds", "Relay room", "1,500 volts DC", "All signals clear"],
    "round": ["Low tide, 5:17", "Eight small moons", "Slow orbit", "Noon & after", "Harbour lights"],
    "humanist": ["Quince & pear", "Letters home", "Rye bread, day 3", "The orchard gate", "Fifty jars of honey"],
    "plain": ["Reading room", "Open until 10", "Maps & plans", "Gate 47, caf\u00e9", "Every other Tuesday"],
}
TEXTS = {
    "squared": "The night train leaves at 23:05 with eleven carriages, two of them empty. Nobody on the platform asks why. The guard checks a list, "
               "folds it twice and signals to the driver, who has already let off the brake. By 02:40 they are past the last town with a name on "
               "the timetable; after that the stops are only numbers. \u201cForty-one\u201d is a shed, a lamp and a telephone. Someone gets off there every Friday, "
               "always with the same grey case, and is gone before the doors have closed.",
    "round": "Twice a day the harbour empties, and for an hour or so the boats lean on their sides in the mud. The tables pinned up by the slipway give the "
             "times to the minute: 5:17, 17:42, a little later every day. The moon takes 24 hours and 50 minutes to come round again, and the "
             "water keeps to its clock, not ours. Children learn this before they learn to swim. \u201cBack by four,\u201d they are told, and they look at the "
             "sea, not at a watch.",
    "humanist": "The quinces are ready when the down rubs off under a thumb, usually in the third week of October. Pick them dry. They bruise more easily than "
                "you would think for something so hard, and 6 kilos is as much as one person should carry down the hill. My aunt lined hers up "
                "on the windowsill, not touching, and the whole house smelled of them until December. \u201cLeave the ugly ones,\u201d she would say; those "
                "were for jelly, and the jelly was the point.",
    "plain": "The library keeps its maps on the third floor, in 214 shallow drawers that nobody has counted since 1968. You may ask for any of them. A "
             "form is filled in, a bell is rung, and after a while a sheet arrives on a trolley, larger than the table it is meant for. Most visitors look "
             "for the street where they grew up. \u201cIt used to go through,\u201d they say, and put a finger on the place, although a small sign asks them "
             "very politely not to.",
}
ACCENTS = {"squared": ("#c33a08", "#0b5fd0", "#00705a", "#b01246"), "round": ("#2142d9", "#c2271d", "#0a7549", "#7231a8"),
           "humanist": ("#8c1d40", "#1f5c3c", "#254c8a", "#7c4700"), "plain": ("#cf1322", "#1539c4", "#146356", "#a33b00")}
# Language, the letters it needs beyond a to z, and the days of its week.
LANGUAGES = [row.split("|") for row in """Afrikaans|áéèêëíîïóôúû|Maandag, Dinsdag, Woensdag, Donderdag, Vrydag, Saterdag, Sondag
Albanian|çë|e hënë, e martë, e mërkurë, e enjte, e premte, e shtunë, e diel
Basque|ñç|astelehena, asteartea, asteazkena, osteguna, ostirala, larunbata, igandea
Catalan|àçèéíïòóúü·|dilluns, dimarts, dimecres, dijous, divendres, dissabte, diumenge
Croatian|čćđšž|ponedjeljak, utorak, srijeda, četvrtak, petak, subota, nedjelja
Czech|áčďéěíňóřšťúůýž|pondělí, úterý, středa, čtvrtek, pátek, sobota, neděle
Danish|æøå|mandag, tirsdag, onsdag, torsdag, fredag, lørdag, søndag
Dutch|ëïéóö|maandag, dinsdag, woensdag, donderdag, vrijdag, zaterdag, zondag
English||Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday
Estonian|äõöüšž|esmaspäev, teisipäev, kolmapäev, neljapäev, reede, laupäev, pühapäev
Faroese|áðíóúýæø|mánadagur, týsdagur, mikudagur, hósdagur, fríggjadagur, leygardagur, sunnudagur
Finnish|äöåšž|maanantai, tiistai, keskiviikko, torstai, perjantai, lauantai, sunnuntai
French|àâæçéèêëîïôœùûüÿ|lundi, mardi, mercredi, jeudi, vendredi, samedi, dimanche
Galician|áéíóúüñ|luns, martes, mércores, xoves, venres, sábado, domingo
German|äöüßẞ|Montag, Dienstag, Mittwoch, Donnerstag, Freitag, Samstag, Sonntag
Hungarian|áéíóöőúüű|hétfő, kedd, szerda, csütörtök, péntek, szombat, vasárnap
Icelandic|áðéíóúýþæö|mánudagur, þriðjudagur, miðvikudagur, fimmtudagur, föstudagur, laugardagur, sunnudagur
Indonesian||Senin, Selasa, Rabu, Kamis, Jumat, Sabtu, Minggu
Irish|áéíóú|Dé Luain, Dé Máirt, Dé Céadaoin, Déardaoin, Dé hAoine, Dé Sathairn, Dé Domhnaigh
Italian|àèéìòù|lunedì, martedì, mercoledì, giovedì, venerdì, sabato, domenica
Latvian|āčēģīķļņšūž|Pirmdiena, Otrdiena, Trešdiena, Ceturtdiena, Piektdiena, Sestdiena, Svētdiena
Lithuanian|ąčęėįšųūž|pirmadienis, antradienis, trečiadienis, ketvirtadienis, penktadienis, šeštadienis, sekmadienis
Malay||Isnin, Selasa, Rabu, Khamis, Jumaat, Sabtu, Ahad
Maltese|ċġħż|It-Tnejn, It-Tlieta, L-Erbgħa, Il-Ħamis, Il-Ġimgħa, Is-Sibt, Il-Ħadd
Norwegian|æøåéòô|mandag, tirsdag, onsdag, torsdag, fredag, lørdag, søndag
Polish|ąćęłńóśźż|poniedziałek, wtorek, środa, czwartek, piątek, sobota, niedziela
Portuguese|àáâãçéêíóôõú|segunda-feira, terça-feira, quarta-feira, quinta-feira, sexta-feira, sábado, domingo
Romanian|ăâîșț|luni, marți, miercuri, joi, vineri, sâmbătă, duminică
Slovak|áäčďéíĺľňóôŕšťúýž|pondelok, utorok, streda, štvrtok, piatok, sobota, nedeľa
Slovenian|čšž|ponedeljek, torek, sreda, četrtek, petek, sobota, nedelja
Spanish|áéíñóúü¿¡|lunes, martes, miércoles, jueves, viernes, sábado, domingo
Swahili||Jumatatu, Jumanne, Jumatano, Alhamisi, Ijumaa, Jumamosi, Jumapili
Swedish|åäöé|måndag, tisdag, onsdag, torsdag, fredag, lördag, söndag
Turkish|çğıİöşü|Pazartesi, Salı, Çarşamba, Perşembe, Cuma, Cumartesi, Pazar
Welsh|âêîôûŵŷ|Dydd Llun, Dydd Mawrth, Dydd Mercher, Dydd Iau, Dydd Gwener, Dydd Sadwrn, Dydd Sul""".replace("'", "\u2019").splitlines()]
# Feature: what a person calls it, and words that show it. Words may hold a line break. One the font lacks, or that
# changes nothing, is left out; a stylistic set or variant not named here takes its name and its letters from the font.
FEATURES = {
    "tnum": ("Tabular figures", "1,174.10\n9,811.71"), "pnum": ("Proportional figures", "1,174.10\n9,811.71"), "onum": ("Text figures", "1968, 2047"),
    "lnum": ("Lining figures", "1968, 2047"), "zero": ("Slashed zero", "O-0208"), "frac": ("Fractions", "1/2 5 13/16"), "sups": ("Superscript", "m2, km3"),
    "subs": ("Subscript", "H2O, CO2"), "ordn": ("Ordinals", "1a 2o"), "case": ("Capital forms", "(A-B) \u00abH\u00bb \u00a1OH!"), "liga": ("Ligatures", "fi fl ffi"),
    "dlig": ("Discretionary ligatures", "ct st fj"), "smcp": ("Small capitals", "Room 47"), "c2sc": ("Capitals to small capitals", "GATE 47"),
    "salt": ("Alternates", ""), "calt": ("Contextual alternates", "10:45 3x4 ->"), "kern": ("Kerning", "AVA. To. Ty"),
}
GROUPS = ("Capitals", "Lowercase", "Figures", "Punctuation", "Currency and mathematics", "Accented capitals", "Accented lowercase", "Other signs")


# ---------------- the font's character
def traits(d):
    """{"shape": squared, round, humanist or plain, which the page's order and words follow; "wide": narrow, normal or wide;
    "said": what a type designer would call it; "name": the same in short}."""
    a = dna.masters(d)[0]
    if a.k >= 0.64 or a.flat >= 0.18:
        shape = "squared"
    elif a.stress >= 8 or a.H < 0.70 * a.V or a.top >= 10 and a.cut >= 20:
        shape = "humanist"
    else:
        shape = "round" if a.k <= 0.566 else "plain"
    w = (a.o / a.X + a.O / a.C) / 2                                # 0.79 to 0.94 for text
    wide = "narrow" if w < 0.80 else "wide" if w > 1.03 else "normal"
    # In words it is stricter: contrast alone does not make a grotesque humanist, its ends have to open too, and straight sides between
    # round corners are not squared (22 Dec 2026: a gothic and an early grotesque were presented as humanist).
    kind = "flared" if a.flare >= 5 else "straight-sided" if shape == "squared" and a.k < 0.64 else "" if shape == "plain" or shape == "humanist" and a.ap < 0.6 else shape
    size = "" if wide == "normal" else "condensed" if w < 0.70 else wide
    return {"shape": shape, "wide": wide, "said": " ".join(x for x in (size, kind, "sans serif") if x), "name": ", ".join(x for x in (kind or "plain", size) if x)}


# ---------------- colour
def rgb(c):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(c)):
        raise ValueError(f"[specimen] accent = {c!r}: give a colour as #rrggbb")
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def contrast(a, b):
    def light(c):
        v = [x / 255 for x in rgb(c)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    a, b = sorted((light(a), light(b)))
    return (b + 0.05) / (a + 0.05)


def mix(a, b, t):
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(rgb(a), rgb(b)))


def readable(c, paper, towards, least=4.6):
    """The colour, its hue kept, made lighter or darker only as far as words set in it need against the paper."""
    h, light, s = colorsys.rgb_to_hls(*(x / 255 for x in rgb(c)))
    end = colorsys.rgb_to_hls(*(x / 255 for x in rgb(towards)))[1]
    for i in range(41):
        out = "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hls_to_rgb(h, light + (end - light) * i / 40, s))
        if contrast(out, paper) >= least:
            return out
    return towards


def colours(accent):
    """The page's custom properties, light and dark. The greys lean a little towards the accent."""
    on = max("#ffffff", "#101010", key=lambda c: contrast(c, accent) * (1.6 if c == "#ffffff" else 1))
    out = []
    for paper, ink in (("#fcfcfc", "#121212"), ("#121212", "#f1f1f1")):
        paper, ink = mix(paper, accent, 0.018), mix(ink, accent, 0.05)
        out.append(f"--paper:{paper};--ink:{ink};--dim:{readable(mix(ink, paper, 0.45), paper, ink)};--line:{mix(paper, ink, 0.18)};--wash:{mix(paper, ink, 0.05)};"
                   f"--accent:{accent};--on:{on};--word:{readable(accent, paper, ink)}")
    return out


# ---------------- what the font can do
class Font:
    """The finished font, asked questions."""

    def __init__(s, path):
        s.tt, s.path = TTFont(path), path
        s.cmap = s.tt.getBestCmap()
        ax = next(a for a in s.tt["fvar"].axes if a.axisTag == "wght")
        s.lo, s.hi = int(ax.minValue), int(ax.maxValue)
        s.styles = [(s.tt["name"].getDebugName(i.subfamilyNameID), int(i.coordinates["wght"])) for i in s.tt["fvar"].instances]
        s.pil, s.sets = {}, {}

    def has(s, text):
        return all(ord(c) in s.cmap for c in text if c not in "\n\r\t")

    def ink(s, text, w):
        """(where the ink starts, where it ends), in ems from the origin."""
        if w not in s.pil:
            s.pil[w] = ImageFont.truetype(s.path, 1000, layout_engine=ImageFont.Layout.RAQM)
            s.pil[w].set_variation_by_axes([w])
        first, last = s.box(text.strip()[0], w), s.box(text.strip()[-1], w)
        return first[0], s.pil[w].getlength(text) / 1000 - last[4] + last[2]

    def box(s, c, w):
        """One sign's ink and its width, in ems: left, bottom, right, top, width."""
        if w not in s.sets:
            s.sets[w] = s.tt.getGlyphSet(location={"wght": w})
        g, up = s.sets[w][s.cmap[ord(c)]], s.tt["head"].unitsPerEm
        pen = BoundsPen(s.sets[w])
        g.draw(pen)
        return [v / up for v in (*(pen.bounds or (0, 0, g.width, 0)), g.width)]

    def shaper(s):
        import uharfbuzz as hb
        f = hb.Font(hb.Face(hb.Blob.from_file_path(s.path)))

        def shape(text, **feats):
            b = hb.Buffer()
            b.add_str(text)
            b.guess_segment_properties()
            hb.shape(f, b, feats)
            return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(b.glyph_infos, b.glyph_positions)]
        return shape

    def features(s):
        """[(tag, name, words)] of the features a reader can turn on and see."""
        shape, tags = s.shaper(), {}
        for t in ("GSUB", "GPOS"):
            if t in s.tt:
                for r in s.tt[t].table.FeatureList.FeatureRecord:
                    tags.setdefault(r.FeatureTag, r.Feature)
        out = []
        for tag in sorted(tags, key=lambda t: (list(FEATURES).index(t) if t in FEATURES else 50, t)):
            if tag in FEATURES:
                name, words = FEATURES[tag]
            elif re.fullmatch(r"ss\d\d|cv\d\d", tag):
                p = tags[tag].FeatureParams
                label = getattr(p, "UINameID", None) or getattr(p, "FeatUILabelNameID", None)
                name, words = s.tt["name"].getDebugName(label) if label else f"Alternate {int(tag[2:])}", ""
            else:
                continue
            on, off = (0, 1) if tag == "kern" else (1, 0)
            moves = lambda text: shape(text, **{tag: on}) != shape(text, **{tag: off})
            if not words or not (s.has(words) and moves(words)):
                words = "O-0208" if s.has("O-0208") and moves("0") else " ".join([chr(c) for c in sorted(s.cmap) if c > 32 and not unicodedata.combining(chr(c)) and moves(chr(c))][:7])
            if words:
                out.append((tag, name, words))
        return out

    def languages(s):
        return [(n, t) for n, need, t in LANGUAGES if s.has(need + need.upper().replace("SS", "") + t)]

    def groups(s):
        out = {g: [] for g in GROUPS}
        for c in sorted(s.cmap):
            u, cat = chr(c), unicodedata.category(chr(c))
            if cat[0] in "ZMC" or c == 0xAD:
                continue
            greek = "GREEK" in unicodedata.name(u, "") or c == 0xB5     # here only as mathematical signs
            k = ("Currency and mathematics" if greek else ("Capitals" if c < 128 else "Accented capitals") if cat == "Lu" else ("Lowercase" if c < 128 else "Accented lowercase") if cat == "Ll"
                 else "Figures" if cat[0] == "N" else "Punctuation" if cat[0] == "P" else "Currency and mathematics" if cat in ("Sc", "Sm") else "Other signs")
            out[k].append(u)
        kind = lambda u: ["", "<super>", "<sub>"].index(k) if (k := unicodedata.decomposition(u).split(" ")[0]) in ("", "<super>", "<sub>") else 3
        out["Figures"].sort(key=lambda u: (kind(u), unicodedata.numeric(u)))
        return {k: v for k, v in out.items() if v}


# ---------------- the page
def settings(d, shape):
    """The [specimen] table, checked, with its defaults."""
    t = d.get("specimen", {})
    odd = set(t) - {"words", "text", "accent", "idea"}
    if odd:
        raise ValueError(f"[specimen] does not know {sorted(odd)}; it knows words, text, accent and idea")
    words = t.get("words") or WORDS[shape]
    if not isinstance(words, list) or not all(isinstance(w, str) and w.strip() for w in words):
        raise ValueError("[specimen] words: give a list of short headlines")
    accent = t.get("accent") or ACCENTS[shape][zlib.crc32(d["name"].encode()) % 4]
    rgb(accent)
    return {"words": words, "text": t.get("text") or TEXTS[shape], "accent": accent, "idea": t.get("idea")}


def lines(f, name, w):
    """The name in as many lines as let it be largest on a wide page."""
    words, best = name.split(), None
    for n in range(1, len(words) + 1):
        rows, size = [], -(-len(words) // n)
        for i in range(0, len(words), size):
            rows.append(" ".join(words[i:i + size]))
        r = max(b - a for a, b in (f.ink(x, w) for x in rows))
        score = min(1 / r, 0.42 / len(rows))
        if best is None or score > best[0]:
            best = score, rows, r
    return best[1], best[2]


def page(d, ttf, woff2):
    """The HTML of a finished font."""
    f, t = Font(ttf), traits(d)
    shape, name, S = t["shape"], d["name"], settings(d, t["shape"])
    missing = sorted({c for c in name + "".join(S["words"]) + S["text"] + (S["idea"] or "") if not f.has(c)})
    if missing:
        raise ValueError(f"[specimen] uses signs the font does not have: {' '.join(missing)}")
    e, up = html.escape, f.tt["head"].unitsPerEm
    Ms = sorted(dna.masters(d), key=lambda m: m.weight)
    a = next(m for m in Ms if m.weight == 400)
    asc, desc = f.tt["hhea"].ascent / up, f.tt["hhea"].descent / up
    tall = {"cap": [m.C for m in Ms], "x": [m.X for m in Ms], "base": [0] * len(Ms), "desc": [m.T for m in Ms]}        # at each weight drawn
    at = lambda k, w: float(np.interp(w, [m.weight for m in Ms], tall[k]))
    sign = lambda v: f"{v:.0f}".replace("-", "\u2212" if f.has("\u2212") else "-")
    low, bold = 400, 700                                           # what text and its headings are set in; f.lo and f.hi are the ends
    mid = min(f.styles, key=lambda s: abs(s[1] - 500))[1]
    feats, langs, groups = f.features(), f.languages(), f.groups()

    def set_(text, w, tag="p", cls="", extra=""):
        """Words with their ink measured: --r is its width and --l the space before it, in ems, so CSS can fit and align it."""
        x0, x1 = f.ink(text, w)
        return f'<{tag} class="set {cls}" style="--r:{x1 - x0:.4f};--l:{x0:.4f};font-weight:{w}{extra}">{e(text)}</{tag}>'

    # The name
    heavy = low if shape == "humanist" else f.hi
    rows, r = lines(f, name, heavy)
    guide = "".join(f'<i class="at-{k}" style="--h:{at(k, heavy) / 1000:.4f}"><b>{sign(at(k, heavy))}</b></i>' for k in tall) if shape == "squared" and len(rows) == 1 else ""
    hero = f'<h1 aria-label="{e(name)}" style="--R:{r:.4f};--rows:{len(rows)};--top:{max(f.box(c, heavy)[3] for c in rows[0] if c != " "):.4f};--foot:{-min(f.box(c, heavy)[1] for c in rows[-1] if c != " "):.4f};font-weight:{heavy}">' + "".join(
        f'<span style="--l:{f.ink(x, heavy)[0]:.4f}">{e(x)}</span>' for x in rows) + guide + "</h1>"
    said = t["said"]
    idea = S["idea"] or f"{'An' if said[0] in 'aeiou' else 'A'} {said} in one variable file, {f.styles[0][0]} to {f.styles[-1][0]}."
    info = d.get("info", {})
    facts = [("Weights", f"{f.lo} to {f.hi}"), ("Glyphs", str(len(f.tt.getGlyphOrder()))), ("Languages", str(len(langs))), ("Features", str(len(feats)))]
    facts += [(k, str(info[v])) for k, v in (("Designer", "designer"), ("Version", "version")) if info.get(v) and f.has(str(info[v]))]
    facts = "".join(f"<div><dt>{k}</dt><dd>{e(v)}</dd></div>" for k, v in facts)

    # Its parts
    P = {}
    size = 0.92 / max(0.3, f.ink(S["words"][0], low)[1])           # the tester opens with one full line
    toggles = "".join(f'<button type="button" data-f="{g}" aria-pressed="{str(g == "kern").lower()}">{e(n)}</button>' for g, n, _ in feats)
    P["tester"] = ("Try it", f"""<div class="controls">
<label>Size <output id="o-size"></output><input id="size" type="range" min="12" max="280" value="96"></label>
<label>Weight <output id="o-wght"></output><input id="wght" type="range" min="{f.lo}" max="{f.hi}" value="{mid}"></label>
<label>Letterspacing <output id="o-ls"></output><input id="ls" type="range" min="-50" max="200" value="0"></label>
<div class="group" role="group" aria-label="Alignment">{"".join(f'<button type="button" data-a="{x}" aria-pressed="{str(x == ("center" if shape == "round" else "left")).lower()}">{y}</button>' for x, y in (("left", "Left"), ("center", "Centre"), ("right", "Right")))}</div>
</div>
<div id="try" contenteditable="true" role="textbox" aria-multiline="true" aria-label="Type here to try the font" spellcheck="false" data-fit="{size:.4f}">{e(S["words"][0])}</div>
<div class="group feats" role="group" aria-label="OpenType features">{toggles}</div>""")
    ws = [f.hi, f.lo, mid, bold, low]
    P["headlines"] = ("Headlines", "".join(set_(w, ws[i % 5], cls=f"h{i % 5}") for i, w in enumerate(S["words"])))
    first, _, rest = S["text"].partition(". ")
    body = f"<b>{e(first)}.</b> {e(rest)}" if rest else e(S["text"])
    P["text"] = ("Text", f'<p class="lead">{e(S["text"])}</p><div class="cols">' + "".join(
        f'<div class="t{px}"><h3>{px} pixels</h3><p>{body}</p></div>' for px in (20, 16, 13)) + "</div>")
    word = min(S["words"], key=len) if shape != "squared" else name
    x1 = max(f.ink(word, w)[1] for _, w in f.styles)
    P["weights"] = ("Weights", f'<div class="styles" style="--w:{x1:.4f}">' + "".join(f"<div><h3>{e(n)} {w}</h3>{set_(word, w)}</div>" for n, w in f.styles) + "</div>")
    lit = lambda g, x, v: f'<span style="font-feature-settings:&quot;{g}&quot; {v}">{e(x).replace(chr(10), "<br>")}</span>'
    P["figures"] = ("Figures and features", set_("0123456789", low, cls="figs") + '<div class="feat"><div class="head"><span></span><span>Off</span><span>On</span></div>'
                    + "".join(f"<div><h3>{e(n)}</h3>{lit(g, x, 0)}{lit(g, x, 1)}</div>" for g, n, x in feats) + "</div>")
    P["languages"] = ("Languages", f'<p class="names">{", ".join(n for n, _ in langs)}.</p><div class="langs">' + "".join(
        f"<div><h3>{n}</h3><p>{e(x)}</p></div>" for n, x in langs if n in ("Czech", "French", "German", "Icelandic", "Polish", "Romanian", "Spanish", "Turkish", "Welsh")) + "</div>")
    cells = "".join(f'<h3>{k}</h3><div class="cells">' + "".join(
        f'<button type="button" tabindex="-1" title="{e(unicodedata.name(c, "").capitalize())}">{e(c)}</button>' for c in v) + "</div>" for k, v in groups.items())
    P["glyphs"] = ("Glyphs", f"""<div class="big"><div class="stage" aria-live="polite"><span id="big">a</span>{"".join(f'<i class="at-{k}" data-h="{",".join(f"{v:g}" for v in tall[k])}"><b>{n} <span></span></b></i>' for k, n in (("cap", "Caps"), ("x", "x"), ("base", "Baseline"), ("desc", "Descender")))}</div>
<div class="about"><p id="g-name"></p><p id="g-code"></p><p id="g-size"></p><label>Weight <output id="o-gw"></output><input id="gw" type="range" min="{f.lo}" max="{f.hi}" value="{low}"></label></div></div>
<div class="grid">{cells}</div>""")

    order = {"squared": "tester weights headlines figures text languages glyphs", "round": "headlines tester weights text figures glyphs languages",
             "humanist": "text headlines tester weights languages figures glyphs", "plain": "tester headlines text weights figures languages glyphs"}[shape].split()
    parts = "\n".join(f'<section id="{k}"><h2>{P[k][0]}</h2><div class="body">{P[k][1]}</div></section>' for k in order)
    nav = "".join(f'<a href="#{k}">{P[k][0].split(" and ")[0]}</a>' for k in order)

    x = "abcdefghijklmnopqrstuvwxyz aeinot dhlrsu aeinot "
    em = f.ink(x + ".", low)[1] / len(x)                           # a usual character, so that a line of text holds as many as it should
    lead = min(1.62, max(1.36, 1.44 + (a.X - 500) / 500 + (em - 0.5) * 0.6))
    light, dark = colours(S["accent"])
    var = (f"--em:{em:.4f};--lead:{lead:.3f};--mid:{(asc + desc) / 2:.4f};"
           f"--lo:{low};--med:{mid};--hi:{bold};--soft:{round(a.soft / 3)}px;")
    with open(woff2, "rb") as w:
        data = base64.b64encode(w.read()).decode()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "specimen.html"), encoding="utf-8") as g:
        out = g.read()
    put = {"NAME": e(name), "SHAPE": shape, "WIDE": t["wide"], "LIGHT": var + light, "DARK": dark, "RANGE": f"{f.lo} {f.hi}", "FONT": data, "HERO": hero, "IDEA": e(idea),
           "FACTS": facts, "NAV": nav, "PARTS": parts}
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda m: put[m[1]], out)


def specimen(path, out_dir=None):
    from forge import font
    d = dna.load(path)
    settings(d, traits(d)["shape"])                                # a slip in the table is told before the font is built
    out_dir = out_dir or os.path.join("build", "forge", font.slug(d))
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "specimen.html")
    with tempfile.TemporaryDirectory() as t:                       # a font of its own: the one beside the page may be paired with its italic, and a new build would undo that
        o = font.make(path, t)
        text = page(d, o["ttf"], o["woff2"])
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    return out
