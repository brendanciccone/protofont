"""The studio: python -m forge studio writes build/forge/studio/, a page that makes fonts in the browser.

The page carries the engine itself, as plain text, and Python to run it: Pyodide from npm, numpy's build for it from
PyPI, HarfBuzz and PathKit from npm, fontTools from this environment. Every download is pinned by its checksum and
kept in build/forge/parts/.
Serve the folder (python -m http.server) or publish it as an artifact with the capabilities sample and downloads.
"""
import glob
import hashlib
import io
import json
import os
import re
import shutil
import tarfile
import tomllib
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS = {                                                          # address and SHA-256: each is the file its registry names (checked 22 Dec 2026)
    "pyodide.tgz": ("https://registry.npmjs.org/pyodide/-/pyodide-314.0.8.tgz", "9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb"),
    "harfbuzz.tgz": ("https://registry.npmjs.org/harfbuzzjs/-/harfbuzzjs-1.6.4.tgz", "79451cab97566a87d0d9ed21127bea01e87361f8d8dbf76256cb018b05fdcfd0"),
    "pathkit.tgz": ("https://registry.npmjs.org/pathkit-wasm/-/pathkit-wasm-1.0.0.tgz", "759d47d2dfdaf4ed8f9ec23d6e7ba437f6f2867137589a60d706be1bbecb37d2"),
    "numpy.whl": ("https://files.pythonhosted.org/packages/17/b2/61f2d05541958d904dd53fc991ad5f40211958b96a78fd79ecc5f3b18d3f/numpy-2.6.0rc1-cp314-cp314-pyemscripten_2026_0_wasm32.whl",
                  "e716de8a724cf127b8a0accf200d13cc1f985021dfa99894085ea60c16755da8"),
}
# What nothing here imports: left out of the page, which has to be fetched once by every visitor.
SPARE = re.compile(r"^(test|idlelib|tkinter|turtle|multiprocessing|unittest|sqlite3|xmlrpc|wsgiref|curses|dbm|ensurepip|venv|pydoc|_pyrepl|email/mime|concurrent/interpreters|"
                   r"lib2to3|distutils|http/server|http/cookie|ftplib|imaplib|smtplib|poplib|mailbox|pickletools|pdb|cProfile|profile|doctest|ctypes/macholib|zoneinfo|webbrowser|antigravity|this)\b")
NUMPY = re.compile(r"/(tests?|f2py|distutils|testing|random|fft|polynomial|typing|_pyinstaller|doc)/|\.pyi$|\.(a|h|pxd|pyx|c|txt|ini|toml|lib|pc)$|(_tests|_simd)\.cpython[^/]*\.so$")
FONTTOOLS = re.compile(r"/(tests?|t1Lib|ufoLib|voltLib|mtiLib|merge|qu2cu|svgLib|unicodedata/__pycache__)/|\.(so|pyx|c|pyi)$|__pycache__")


def part(name):
    """A file from the web, fetched once. It has to be the very file named above, fetched now or before."""
    path, (url, want) = os.path.join("build", "forge", "parts", name), PARTS[name]
    if os.path.exists(path):
        with open(path, "rb") as f:
            data = f.read()
    else:
        with urllib.request.urlopen(url) as r:
            data = r.read()
    if hashlib.sha256(data).hexdigest() != want:
        raise ValueError(f"{name} is not the file its checksum names")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


def guide():
    """What Claude is told, and the library to start from. Sections of studio/ask.md, with the engine's own options put in."""
    from forge import dna, near
    with open(os.path.join(HERE, "studio", "ask.md"), encoding="utf-8") as f:
        text = {k.strip().lower(): v.strip() for k, v in re.findall(r"^# (.+?)\n(.*?)(?=^# |\Z)", f.read(), re.S | re.M)}
    forms = "\n".join(f"{k}: {', '.join(v)}" for k, v in dna.FORMS.items())
    numbers = "\n".join(f"{k}: {lo:g} to {hi:g}" for k, (lo, hi) in dna.RANGE.items())
    designs = []
    for p in sorted(glob.glob(os.path.join(HERE, "fonts", "*.toml"))):
        with open(p, "rb") as f:
            designs.append({k: v for k, v in tomllib.load(f).items() if k != "specimen"})      # its page's words are its own: a font started from it needs others
    taken = [f"{d['name']}: {near.proportions(d)}" for d in designs]
    text["guide"] = text["guide"].replace("{forms}", forms).replace("{numbers}", numbers).replace("{taken}", "\n".join(taken))
    return {**text, "designs": designs}


def build(out=None):
    out = out or os.path.join("build", "forge", "studio")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, "py"))

    def write(name, value):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, separators=(",", ":"))
    for name in ("index.html", "app.js", "worker.js"):
        shutil.copy(os.path.join(HERE, "studio", name), out)
    write("ask.json", guide())
    own = {}
    for p in sorted(glob.glob(os.path.join(HERE, "forge", "*.py"))):
        if os.path.basename(p) not in ("studio.py", "__main__.py", "proof.py", "board.py", "specimen.py", "near.py"):
            with open(p, encoding="utf-8") as f:
                own["forge/" + os.path.basename(p)] = f.read()
    write("engine.json", {"files": own})
    with tarfile.open(part("pyodide.tgz")) as t:
        for name in ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "pyodide-lock.json"):
            with open(os.path.join(out, "py", name), "wb") as f:
                f.write(t.extractfile("package/" + name).read())
        std = zipfile.ZipFile(io.BytesIO(t.extractfile("package/python_stdlib.zip").read()))
        write("py/stdlib.json", {i.filename: std.read(i).decode() for i in std.infolist() if i.filename.endswith(".py") and not SPARE.match(i.filename)})
    os.makedirs(os.path.join(out, "hb"))
    with tarfile.open(part("harfbuzz.tgz")) as t:                  # HarfBuzz, for the checks that set text
        for name in ("index.mjs", "harfbuzz.js", "harfbuzz.wasm"):
            with open(os.path.join(out, "hb", name), "wb") as f:
                f.write(t.extractfile("package/dist/" + name).read())
    os.makedirs(os.path.join(out, "pk"))
    with tarfile.open(part("pathkit.tgz")) as t:                   # Skia's path operations, for the checks that merge overlaps
        with open(os.path.join(out, "pk", "pathkit.wasm"), "wb") as f:
            f.write(t.extractfile("package/bin/pathkit.wasm").read())
        with open(os.path.join(out, "pk", "pathkit.mjs"), "wb") as f:
            f.write(t.extractfile("package/bin/pathkit.js").read() + b"\nexport default PathKitInit;\n")
    import fontTools
    root, more = os.path.dirname(fontTools.__file__), {}
    for p in sorted(glob.glob(os.path.join(root, "**", "*.py"), recursive=True)):
        name = "fontTools/" + os.path.relpath(p, root)
        if not FONTTOOLS.search(name):
            with open(p, encoding="utf-8") as f:
                more[name] = f.read()
    num, wasm = zipfile.ZipFile(part("numpy.whl")), {}
    for i in num.infolist():
        if NUMPY.search(i.filename) or i.is_dir():
            continue
        if i.filename.endswith(".so"):                             # a WebAssembly module, and served as one
            name = "py/" + os.path.basename(i.filename)[:-3] + ".wasm"
            with open(os.path.join(out, name), "wb") as f:
                f.write(num.read(i))
            wasm[i.filename] = name
        elif i.filename.endswith(".py"):
            more[i.filename] = num.read(i).decode()
    write("py/packages.json", {"files": more, "wasm": wasm})
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs)
    print(f"  {out}/index.html  ({size / 1e6:.1f} MB in {sum(len(fs) for _, _, fs in os.walk(out))} files)")
    return out


if __name__ == "__main__":
    build()
