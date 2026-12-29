"""From a DNA file to a font: make(path, out_dir) writes the variable TTF and WOFF2.

The four masters (dna.WEIGHT) are drawn by the same code, joined with varLib, then given their features (forge.features).
The drawing is in thousandths of the em; the font has 2000 units, so rounding stays out of sight.
"""
import math
import os
import re
import unicodedata

from fontTools.agl import AGL2UV, toUnicode
from fontTools.cu2qu import curves_to_quadratic
from fontTools.designspaceLib import DesignSpaceDocument, InstanceDescriptor
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables._g_l_y_f import flagOnCurve, flagOverlapSimple
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib import build as join

from forge import dna, features, forms, letters
from forge.core import ease, moved, rect, soften, wind
from forge.dna import BOLD, steps

SCALE = 2                                                          # font units to a unit of the drawing
EM = 1000 * SCALE
WEIGHTS = {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700, "ExtraBold": 800, "Black": 900}
EPOCH = 3849984000                                                 # a fixed date (1 Jan 2026 in the font's 1904 count): same DNA, same bytes
UV = {"dotlessj": 0x237, "commaaccentcomb": 0x326, "Delta": 0x2206, "Omega": 0x2126, "mu": 0xB5, "Tcommaaccent": 0x162, "tcommaaccent": 0x163}
ALSO = {"space": [0xA0], "hyphen": [0xAD, 0x2010, 0x2011], "Omega": [0x3A9], "Delta": [0x394], "mu": [0x3BC], "periodcentered": [0x2219], "fraction": [0x2215]}


def code(name):
    """A glyph name's code point, or None."""
    if name in UV:
        return UV[name]
    if name in AGL2UV:
        return AGL2UV[name]
    m = re.fullmatch(r"uni([0-9A-F]{4})|u([0-9A-F]{5})", name)
    if m:
        return int(m[1] or m[2], 16)
    c = toUnicode(name) if "." not in name else ""
    return ord(c) if len(c) == 1 and not 0xE000 <= ord(c) < 0xF900 else None


def cmap(names):
    out = {code(g): g for g in names if code(g)}
    for g, more in ALSO.items():
        if g in names:
            for u in more:
                out.setdefault(u, g)
    return out


def combining(name):
    u = code(name)
    return bool(u) and unicodedata.combining(chr(u)) > 0


# ---------------------------------------------------------------- outlines
def _angle(u, v):
    if math.hypot(*u) < 0.3 or math.hypot(*v) < 0.3:
        return None
    return abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))


def _snug(a, b, r):
    """The whole-unit point nearest the line from a to b, close to the share r of the way along."""
    d = (b[0] - a[0], b[1] - a[1])
    n = math.hypot(*d) or 1
    x, y = a[0] + d[0] * r, a[1] + d[1] * r
    near = [(i, j) for i in range(math.floor(x) - 1, math.floor(x) + 3) for j in range(math.floor(y) - 1, math.floor(y) + 3)]
    return min(near, key=lambda p: (abs((p[0] - a[0]) * d[1] - (p[1] - a[1]) * d[0]) / n * 4 + math.dist(p, (x, y)) * 0.25, p))


def _runs(cons):
    """The masters' contour as a closed list of runs, each (its points in every master), and which runs have a length only past
    the first two masters, the design's own weights: there these stand still. Runs with no length anywhere are left out."""
    short = lambda s: all(math.dist(q, s[0]) < 0.4 * SCALE for q in s)
    runs, still, at = [], [], [c[0][1] for c in cons]
    first = list(at)
    for ops in zip(*(c[1:] for c in cons), strict=True):
        if len({o[0] for o in ops}) > 1:
            raise ValueError("the masters' operations differ")
        r = [(p, *o[1:]) for p, o in zip(at, ops)]
        alone = all(map(short, r[:2]))
        if alone:
            if all(map(short, r[2:])):
                continue
            r[:2] = [(s[0],) * len(s) for s in r[:2]]
        runs.append(r)
        still.append(alone)
        at = [s[-1] for s in r]
    if all(still):
        return [], []
    gap = [not short(z) for z in zip(at, first)]
    if any(gap[:2]):
        return runs + [list(zip(at, first))], still + [False]
    last = max(i for i, x in enumerate(still) if not x)            # the design's own two close by themselves
    for k in range(len(cons)):
        i = last if k < 2 else len(runs) - 1
        if k < 2 or not gap[k]:
            runs[i][k] = (*runs[i][k][:-1], first[k])
        for r in runs[i + 1:]:
            r[k] = (first[k],) * len(r[k])
    if any(gap):
        runs.append([(f if k < 2 else p, f) for k, (p, f) in enumerate(zip((r[-1] for r in runs[-1]), first))])
        still.append(True)
    return runs, still


def _pieces(r):
    """A curve in every master as quadratic pieces: as many as the design's own two weights need."""
    own = len(curves_to_quadratic(r[:2], [0.45 * SCALE] * 2)[0])
    for off in (0.55, 0.75, 1, 1.5, 2.5, 5):                       # units the others may be off by, the least that will do
        out = curves_to_quadratic(r, [0.45 * SCALE] * 2 + [off * SCALE] * (len(r) - 2))
        if len(out[0]) == own:
            break
    return out


def _level(u, p, v):
    return min(abs(v[0] - u[0]), abs(v[1] - u[1])) < 0.05 * SCALE


def _in_line(before, after, r, level, ends):
    """Puts the point where two runs meet in line with its neighbours, the share r of the way between them."""
    u, v = before[-2], after[1]
    if level:                                                      # along an axis nothing can bend: only keep it exact
        p = list(after[0])
        ax = 0 if abs(ends[2][0] - ends[0][0]) < abs(ends[2][1] - ends[0][1]) else 1
        p[ax] = u[ax]
        if len(after) > 2:
            w = list(v)
            w[ax] = u[ax]
            after[1] = tuple(w)
        p = tuple(p)
    else:
        p = _snug(u, v, r)
    before[-1] = after[0] = p


def quadratic(*masters):
    """The masters' contours as TrueType glyphs that match point for point.

    A smooth join stays smooth at every weight between: there the point sits the same share of the way between its
    neighbours in all masters, so the three stay in line while they move. The first two masters, the design's own weights,
    are settled as if they were alone; the others follow them, the Light the Regular and the Black the Bold."""
    pens = [TTGlyphPen(None) for _ in masters]
    if len({len(c) for c in masters}) > 1:
        raise ValueError("the masters' contours differ")
    rd = lambda p: (math.floor(p[0] + 0.5 + 1e-5), math.floor(p[1] + 0.5 + 1e-5))
    share = lambda u, p, v: math.dist(u, p) / ((math.dist(u, p) + math.dist(p, v)) or 1)
    bent = lambda u, p, v: _angle((p[0] - u[0], p[1] - u[1]), (v[0] - p[0], v[1] - p[1]))
    for cons in zip(*masters):
        runs, still = _runs(cons)
        real = [i for i, x in enumerate(still) if not x]
        if len(real) < 2:
            continue
        exact = [[list(s) for s in (_pieces(r) if len(r[0]) == 4 else r)] for r in runs]
        runs = [[[rd(p) for p in s] for s in r] for r in exact]
        ends = lambda h, i, k, of: (of[h][k][-2], of[i][k][0], of[i][k][1])
        smooth = {}
        for h, i in zip(real[-1:] + real, real):                   # the join between run h and the next that has a length
            es = [ends(h, i, k, exact) for k in (0, 1)]
            turn = [bent(*e) for e in es]
            if None in turn or max(turn) > 6 or len(runs[h][0]) == len(runs[i][0]) == 2:
                continue
            level = all(_level(*e) for e in es)
            for k in (0, 1):
                _in_line(runs[h][k], runs[i][k], sum(share(*e) for e in es) / 2, level, es[k])
            smooth[i] = level
        for i, x in enumerate(still):
            if x:
                for k in (0, 1):
                    runs[i][k] = [runs[i - 1][k][-1]] * len(runs[i][k])
            elif i in smooth and not still[i - 1]:
                for k in range(2, len(masters)):
                    e = ends(i - 1, i, k, exact)
                    turn = bent(*e)
                    if turn is not None and turn <= 6:
                        _in_line(runs[i - 1][k], runs[i][k], share(*ends(i - 1, i, k - 2, runs)), smooth[i] and _level(*e), e)
        for k, pen in enumerate(pens):                             # written point by point: a pen drops points that coincide in one master
            for r in runs:
                pen.points += r[k][:-1]
                pen.types += [flagOnCurve] + [0] * (len(r[k]) - 2)
            pen.endPts.append(len(pen.points) - 1)
    return [p.glyph(dropImpliedOnCurves=False) for p in pens]


def notdef(m):
    from forge.letters import Glyph
    w, h, t = m.o * 0.95, m.C, m.H * 0.7
    return Glyph("ss", 60, 60 + w, [rect(60, 0, 60 + w, h), wind(rect(60 + t, t, 60 + w - t, h - t), -1)], fixed=w + 120)


# ---------------------------------------------------------------- the design: its masters, spaced and kerned
class Design:
    """What a DNA draws: Ms and Gs (each master's numbers and glyphs, in the order of dna.WEIGHT), kern, anchors, missing
    (parts not there yet)."""


def _space(Ms, Gs):
    """First bearings, for when forge.space is not there."""
    f = {"s": 1, "o": 0.72, "d": 0.12, "x": 0.38, "p": 0.7}
    for m, G in zip(Ms, Gs):
        sb = (m.n - 2 * m.V) * (0.29 if m.bold else 0.26) * m.fit
        for x in G.values():
            if x.adv is None:
                b = G.get(x.base, x)
                x.lsb = f[b.sides[0]] * sb
                x.adv = b.x1 - b.x0 + x.lsb + f[b.sides[1]] * sb


def same(Gs):
    odd = sorted(set().union(*Gs) - set(Gs[0]).intersection(*Gs))
    if odd:
        raise ValueError(f"the masters' glyphs differ: {odd}")


def design(d):
    s = Design()
    s.dna, s.missing, s.kern = d, [], None
    s.Ms = dna.masters(d)
    s.anchors = [{} for _ in s.Ms]
    s.Gs = [letters.glyphs(m) for m in s.Ms]

    def part(mod, fn, go):
        try:
            f = getattr(__import__(f"forge.{mod}", fromlist=[fn]), fn)
        except (ImportError, AttributeError) as e:
            if getattr(e, "name", None) not in (f"forge.{mod}", fn):
                raise
            s.missing.append(f"{mod}.{fn}")
            return None
        return go(f)
    both = lambda f: [f(m, G) for m, G in zip(s.Ms, s.Gs)]
    part("signs", "signs", both)
    part("latin", "accented", both)
    part("sets", "sets", both)
    for m, G in zip(s.Ms, s.Gs):                                   # once, over every finished drawing
        for x in G.values():
            x.cons = ease(x.cons, m.ease)
    forms.flared(s.Ms, s.Gs)
    soften(s.Ms, s.Gs)
    part("space", "space", lambda f: f(s.Ms, s.Gs))
    s.kern = part("space", "kern", lambda f: f(s.Ms, s.Gs))
    for G in s.Gs:                                                 # the same drawing under two names: the encoded one stays
        for ext, long in (("sups", "superior"), ("subs", "inferior")):
            for g in [g for g in G if g.endswith("." + ext) and g[:-5] + long in G]:
                del G[g]
    if "space.space" in s.missing:
        _space(s.Ms, s.Gs)
    s.anchors = part("latin", "anchors", both) or s.anchors
    part("sets", "fit", lambda f: f(s))
    for m, G in zip(s.Ms, s.Gs):
        G[".notdef"] = notdef(m)
    same(s.Gs)
    s.names = [".notdef", "space"] + [g for g in s.Gs[0] if g not in (".notdef", "space")]
    s.shift = [{g: 0 if x.lsb is None else x.lsb - x.x0 for g, x in G.items()} for G in s.Gs]
    return s


# ---------------------------------------------------------------- tables
def _info(d, key, default=None):
    return d.get("info", {}).get(key, d.get(key, default))


def _names(d, style):
    fam = d["name"].strip()
    ps = re.sub(r"[^A-Za-z0-9]", "", unicodedata.normalize("NFKD", fam))
    v = float(_info(d, "version", 1.0))
    who = _info(d, "designer")
    out = {"familyName": fam, "styleName": style, "uniqueFontIdentifier": f"{v:.3f};{_info(d, 'vendor', 'NONE')};{ps}-{style}", "fullName": f"{fam} {style}",
           "version": f"Version {v:.3f}", "psName": f"{ps}-{style}", "copyright": _info(d, "copyright"), "designer": who, "manufacturer": _info(d, "manufacturer", who),
           "description": _info(d, "description"), "vendorURL": _info(d, "url"), "designerURL": _info(d, "designer_url"),
           "licenseDescription": _info(d, "license"), "licenseInfoURL": _info(d, "license_url")}
    return {k: v for k, v in out.items() if v}


def _master(s, i, glyf, up, down):
    m, G, S = s.Ms[i], s.Gs[i], SCALE
    r = lambda v: math.floor(v * S + 0.5)
    fb = FontBuilder(EM, isTTF=True)
    fb.setupGlyphOrder(s.names)
    fb.setupCharacterMap(cmap(s.names))
    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics({g: (max(0, r(G[g].adv)), getattr(glyf[g], "xMin", 0) or 0) for g in s.names})
    fb.setupHorizontalHeader(ascent=up, descent=-down, lineGap=0)
    w = m.weight
    style = {v: k for k, v in WEIGHTS.items()}[w]
    fb.setupNameTable(_names(s.dna, style), mac=False)
    small = 0.65
    fb.setupOS2(version=4, sTypoAscender=up, sTypoDescender=-down, sTypoLineGap=0, usWinAscent=up, usWinDescent=down, usWeightClass=w,
                fsSelection=1 << 7 | {400: 1 << 6, 700: 1 << 5}.get(w, 0), fsType=0, achVendID=_info(s.dna, "vendor", "NONE"), sxHeight=r(m.X), sCapHeight=r(m.C),
                ySubscriptXSize=r(1000 * small), ySubscriptYSize=r(1000 * small), ySubscriptXOffset=0, ySubscriptYOffset=r(m.C * 0.2),
                ySuperscriptXSize=r(1000 * small), ySuperscriptYSize=r(1000 * small), ySuperscriptXOffset=0, ySuperscriptYOffset=r(m.C * 0.48),
                yStrikeoutSize=r(m.line), yStrikeoutPosition=r(m.X * 0.6 + m.line / 2), usDefaultChar=0, usBreakChar=32, usMaxContext=3)
    p = fb.font["OS/2"].panose
    p.bFamilyType, p.bSerifStyle, p.bWeight, p.bProportion = 2, 11, {300: 3, 400: 5, 700: 8}.get(w, 10), 0
    fb.setupPost(underlinePosition=r(-m.line - 58), underlineThickness=r(m.line), keepGlyphNames=True)
    fb.font["head"].created = fb.font["head"].modified = EPOCH
    fb.font["head"].fontRevision = float(_info(s.dna, "version", 1.0))
    fb.font["head"].macStyle = int(w == 700)
    fb.font["head"].flags = 0b1011
    fb.font["head"].lowestRecPPEM = 6
    fb.font.recalcTimestamp = False
    return fb.font


def variable(s):
    """The variable font of a design."""
    every = range(len(s.Ms))
    glyf = [{} for _ in every]
    for g in s.names:
        try:
            made = quadratic(*([moved(c, s.shift[i][g] * SCALE, 0, SCALE, SCALE) for c in s.Gs[i][g].cons] for i in every))
        except ValueError as e:
            raise ValueError(f"{g}: {e}") from e
        for i, x in enumerate(made):
            glyf[i][g] = x
            if x.numberOfContours > 0 and max(max(map(abs, p)) for p in x.coordinates) > 5 * EM:
                raise ValueError(f"{g}: this design leaves it no room")
            if x.numberOfContours > 0:
                x.flags[0] |= flagOverlapSimple
    ys = [y for i in every for x in glyf[i].values() if x.numberOfContours > 0 for _, y in x.coordinates]
    up, down = (math.ceil(max(v, least) / 20) * 20 for v, least in ((max(ys), 960 * SCALE), (-min(ys), 240 * SCALE)))
    ds, at = DesignSpaceDocument(), steps(s.Ms)
    ds.addAxisDescriptor(tag="wght", name="Weight", minimum=300, default=400, maximum=900, map=[(w, t * 1000) for w, t in at.items()])
    for i, m in enumerate(s.Ms):
        ds.addSourceDescriptor(font=_master(s, i, glyf[i], up, down), location={"Weight": at[m.weight] * 1000})
    ps = _names(s.dna, "Regular")["psName"][:-8]
    for style, w in WEIGHTS.items():
        ds.addInstance(InstanceDescriptor(familyName=s.dna["name"], styleName=style, postScriptFontName=f"{ps}-{style}", location={"Weight": at[w] * 1000}))
    vf, _, _ = join(ds)
    vf.recalcTimestamp = False
    vf["name"].setName(ps, 25, 3, 1, 0x409)
    buildStatTable(vf, [dict(tag="wght", name="Weight", ordering=0, values=[
        dict(value=w, name=n, flags=2 if w == 400 else 0, **({"linkedValue": 700} if w == 400 else {})) for n, w in WEIGHTS.items()])], elidedFallbackName=2, macNames=False)
    g = vf["gasp"] = newTable("gasp")
    g.version, g.gaspRange = 1, {0xFFFF: 15}
    p = vf["prep"] = newTable("prep")                              # no hints: only drop-out control, on at every size
    p.program = Program()
    p.program.fromBytecode(b"\xb8\x01\xff\x85\xb0\x04\x8d")
    t = vf["meta"] = newTable("meta")
    t.data = {"dlng": "Latn", "slng": "Latn"}
    s.fea = features.write(s, SCALE)
    features.add(vf, s.fea)
    vf["OS/2"].recalcAvgCharWidth(vf)
    vf["OS/2"].recalcUnicodeRanges(vf)
    vf["OS/2"].recalcCodePageRanges(vf)
    return vf


def slug(d):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", d["name"]).encode("ascii", "ignore").decode().lower()).strip("-") or "font"


def make(path, out_dir=None, static=False, woff2=True):
    """Builds a DNA file into out_dir (default build/forge/<name>). Gives {"ttf", "woff2", "static", "design"}."""
    d = path if isinstance(path, dict) else dna.load(path)
    if not str(d.get("name", "")).strip():
        raise ValueError("the DNA needs a name")
    out_dir = out_dir or os.path.join("build", "forge", slug(d))
    os.makedirs(out_dir, exist_ok=True)
    s = design(d)
    vf = variable(s)
    base = os.path.join(out_dir, re.sub(r"[^A-Za-z0-9]", "", d["name"]) or "Font")
    out = {"ttf": f"{base}[wght].ttf", "design": s, "static": []}
    vf.save(out["ttf"])
    if static:
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont
        for style, w in WEIGHTS.items():
            f = instantiateVariableFont(TTFont(out["ttf"], recalcTimestamp=False), {"wght": w}, overlap=OverlapMode.REMOVE, updateFontNames=True)
            f["name"].setName(f"{_names(d, style)['psName']}", 6, 3, 1, 0x409)
            f["name"].removeNames(nameID=25)
            p = f"{base}-{style}.ttf"
            f.save(p)
            out["static"].append(p)
    if woff2:
        from fontTools.ttLib import TTFont
        f = TTFont(out["ttf"], recalcTimestamp=False)
        f.flavor = "woff2"
        out["woff2"] = f"{base}[wght].woff2"
        f.save(out["woff2"])
    return out
