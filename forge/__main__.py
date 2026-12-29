"""python -m forge make fonts/x.toml [--static] [--bakery]   build, check and proof (exit 1 when a check fails)
python -m forge proof fonts/x.toml [glyph ...]              the proof alone; with glyph names, those glyphs large
python -m forge italic fonts/x.toml [--bakery]              its italic beside it, checked, with a proof of the two
python -m forge specimen fonts/x.toml                       a web page that presents the font, in one file
python -m forge board fonts/a.toml fonts/b.toml ...         one picture of several designs side by side, to choose from
python -m forge studio                                      the page that makes fonts in the browser
python -m forge new NAME                                    start a design file
python -m forge forms                                       every form and number a design file may set"""
import inspect
import os
import re
import sys
import time

from forge import dna


def notes():
    """The comment beside each number in dna.py: {name: what it is}. A line's numbers share its comment."""
    out, inside = {}, False
    for row in inspect.getsource(dna).splitlines():
        inside = inside or row.startswith("NUMBERS")
        if inside and row.startswith("}"):
            break
        if inside and "#" in row:
            head, _, note = row.partition("#")
            for k in re.findall(r'"(\w+)":', head):
                out[k] = note.strip()
    return out


def span(k):
    r = getattr(dna, "RANGE", {}).get(k)
    return f"{r[0]} to {r[1]}" if r else ""


def forms():
    print("[form]  the first is the default")
    for k, v in dna.FORMS.items():
        print(f"  {k:6} {' | '.join(v)}")
    print("[number]  one value, or [Regular, Bold]; the default, the range it must keep to, what it is")
    a, b, light, black = dna.masters({"name": "x"})
    note, last = notes(), None
    for k, v in dna.NUMBERS.items():
        d = [round(getattr(m, k), 3) for m in (a, b)]
        d = str(d[0]) if d[0] == d[1] else str(d)
        n = note.get(k, "")
        print(f"  {k:9} {d + (' (follows)' if callable(v) else ''):24} {span(k):13} {'' if n == last else n}".rstrip())
        last = n
    print("[light], [black]  Light 300 and Black 900 are worked out from the two above; any of these numbers may be set there, one value each.")
    row = lambda m: ", ".join(f"{k} {getattr(m, k):.0f}" for k in ("V", "H", "o", "n", "O", "X"))
    print(f"  the default's: Light {row(light)}; Black {row(black)}")
    wider = lambda t: ", ".join(f"{k} {lo} to {hi}" for k, (lo, hi) in dna.OUTER[t].items() if (lo, hi) != dna.RANGE[k])
    print(f"  ranges that differ there: Light {wider('light')}; Black {wider('black')}")
    print("[width]  a factor for one letter, such as t = 1.05; also figures")
    print("name, and optional [info]: designer, vendor, version, copyright, license, license_url, description, url")


def new(name):
    path = os.path.join("fonts", re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + ".toml")
    if os.path.exists(path):
        sys.exit(f"{path} is already there")
    os.makedirs("fonts", exist_ok=True)
    with open(path, "x") as f:
        f.write(f'name = "{name}"\n[form]\n' + "".join(f'# {k} = "{v[0]}"  # {" ".join(v)}\n' for k, v in dna.FORMS.items())
                + "[number]\n" + "".join(f"# {k} = {list(v) if isinstance(v, tuple) else v}  # {span(k)}".rstrip(" #") + "\n" for k, v in dna.NUMBERS.items() if not callable(v)))
    print(f"wrote {path}: take the # off what you change, then python -m forge make {path}")


def make(path, static=False, bakery=False):
    from forge import check, font, proof
    t = time.time()
    try:
        o = font.make(path, static=static)
    except (ValueError, KeyError) as e:
        sys.exit(f"{path}: {e}")
    t1 = time.time()
    bad = check.check(o["ttf"], path) + (check.bakery(o["ttf"]) if bakery else [])
    t2 = time.time()
    where = os.path.dirname(o["ttf"])
    img = proof.proof(o["ttf"], os.path.join(where, "proof.png"))
    s = o["design"]
    print(f"{s.dna['name']}: {len(s.names)} glyphs, {len((s.kern or {}).get('pairs', ()))} kerning pairs, {os.path.getsize(o['woff2']) / 1024:.0f} KB woff2"
          f" (made in {t1 - t:.1f} s, checked in {t2 - t1:.1f}, proof in {time.time() - t2:.1f})")
    print(f"  {o['ttf']}  {img}" + (f"  and {len(o['static'])} statics" if static else ""))
    if s.missing:
        print("  parts not there yet: " + ", ".join(s.missing))
    lacks = [k for k in ("designer", "copyright", "license", "vendor") if not font._info(s.dna, k)]
    if lacks:
        print("  note: [info] has no " + ", ".join(lacks) + ". Fill it in before the font leaves the house")
    for x in bad:
        print("  - " + x)
    print("  every check passes" if not bad else f"  {len(bad)} kinds of problem")
    return 1 if bad else 0


def main(argv):
    flags = {a for a in argv if a.startswith("--")}
    args = [a for a in argv if not a.startswith("--")]
    odd = flags - {"--static", "--bakery"}
    if not args or odd or args[0] not in ("make", "proof", "new", "forms", "italic", "specimen", "board", "studio") or args[0] not in ("forms", "studio") and len(args) < 2:
        sys.exit(__doc__)
    if args[0] == "forms":
        forms()
    elif args[0] == "studio":
        from forge import studio
        studio.build()
    elif args[0] == "new":
        new(" ".join(args[1:]))
    elif args[0] == "italic":
        from forge import italic
        return italic.command(args[1:], "--bakery" in flags)
    elif args[0] in ("specimen", "board"):
        from forge import board, specimen
        try:
            print("\n".join(map(specimen.specimen, args[1:])) if args[0] == "specimen" else board.board(args[1:]))
        except ValueError as e:
            sys.exit(str(e))
    elif args[0] == "proof":
        from forge import font, proof
        o = font.make(args[1], woff2=False)
        where = os.path.dirname(o["ttf"])
        print(proof.zoom(o["ttf"], args[2:], os.path.join(where, "zoom.png")) if args[2:] else proof.proof(o["ttf"], os.path.join(where, "proof.png")))
    else:
        return max(make(p, "--static" in flags, "--bakery" in flags) for p in args[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
