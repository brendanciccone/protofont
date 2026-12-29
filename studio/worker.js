// The engine in the browser: the same Python that makes the fonts, run by Pyodide beside the page.
import { loadPyodide } from './py/pyodide.mjs';
import * as hb from './hb/index.mjs';
import PathKitInit from './pk/pathkit.mjs';
const here = p => new URL(p, import.meta.url).href;
const say = (what, v) => postMessage({ what, v });
const text = async p => { const r = await fetch(here(p)); if (!r.ok) throw new Error(p + ' did not load (' + r.status + ')'); return r.json(); };
let live, py;

// HarfBuzz for the engine's own checks, which set text in the finished font (forge/live.py, Shaper).
self.shaper = bytes => {
  const font = new hb.Font(new hb.Face(new hb.Blob(bytes)));
  return (words, weight, features, language) => {
    const b = new hb.Buffer();
    font.setVariations([new hb.Variation('wght', weight)]);
    b.addText(words); b.guessSegmentProperties(); if (language) b.setLanguage(language);
    hb.shape(font, b, features.map(([tag, value]) => new hb.Feature(tag, value)));
    const at = b.getGlyphPositions();
    return b.getGlyphInfos().map((g, i) => [g.codepoint, g.cluster, at[i].xAdvance, at[i].xOffset, at[i].yOffset]);
  };
};

// Skia's own overlap remover, for the checks that look at the letters as they print: [[0, x, y], [1, x, y], [2, cx, cy, x, y], [5], ...].
let paths;
self.fuse = steps => { const p = paths.FromCmds(steps); p.simplify(); const out = p.toCmds(); p.delete(); return out; };

// Python wants its library as one zip file, which a page may not carry: it is put together here, uncompressed, from plain text.
const CRC = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n; });
function zip(files) {
  const code = new TextEncoder(), out = [], list = [];
  let at = 0, count = 0, long = 0;
  const head = (size, sign, fill) => { const v = new DataView(new ArrayBuffer(size)); v.setUint32(0, sign, true); fill((o, x) => v.setUint16(o, x, true), (o, x) => v.setUint32(o, x, true)); return new Uint8Array(v.buffer); };
  for (const [name, body] of Object.entries(files)) {
    const n = code.encode(name), d = code.encode(body); let c = -1;
    for (const x of d) c = CRC[(c ^ x) & 255] ^ (c >>> 8);
    const same = (o, s, l) => { s(o, 20); s(o + 2, 2048); s(o + 8, 0x5C21); l(o + 10, ~c >>> 0); l(o + 14, d.length); l(o + 18, d.length); s(o + 22, n.length); };
    out.push(head(30, 0x04034B50, (s, l) => same(4, s, l)), n, d);
    const row = head(46, 0x02014B50, (s, l) => { s(4, 20); same(6, s, l); l(42, at); });
    list.push(row, n); long += 46 + n.length; at += 30 + n.length + d.length; count++;
  }
  return new Blob([...out, ...list, head(22, 0x06054B50, (s, l) => { s(8, count); s(10, count); l(12, long); l(16, at); })]);
}

const ready = (async () => {
  say('step', 'Fetching the engine');
  const [engine, library, packages] = await Promise.all([text('engine.json'), text('py/stdlib.json'), text('py/packages.json')]);
  const wasm = Promise.all(Object.entries(packages.wasm).map(async ([to, from]) => [to, new Uint8Array(await (await fetch(here(from))).arrayBuffer())]));
  py = await loadPyodide({ indexURL: here('py/'), stdLibURL: URL.createObjectURL(zip(library)) });
  paths = await PathKitInit({ locateFile: f => here('pk/' + f) });
  say('step', 'Unpacking the engine');
  const put = (name, data) => { const path = '/engine/' + name; py.FS.mkdirTree(path.slice(0, path.lastIndexOf('/'))); py.FS.writeFile(path, data); };
  for (const files of [packages.files, engine.files]) for (const name in files) put(name, files[name]);
  for (const [name, data] of await wasm) put(name, data);
  py.runPython("import sys; sys.path.insert(0, '/engine')");
  live = py.pyimport('forge.live');
  say('ready', JSON.parse(live.menu()));
})();
ready.catch(e => say('broken', String(e.message || e).slice(-600)));
onmessage = async ({ data: { id, op, q } }) => {
  try {
    await ready;
    const v = JSON.parse(live[op](JSON.stringify(q)));
    const files = (v && v.files || []).map(p => ({ name: p.split('/').pop(), data: py.FS.readFile(p) }));
    postMessage({ id, v, files }, files.map(f => f.data.buffer));
  } catch (e) {
    postMessage({ id, error: String(e.message || e).trim().split('\n').pop() });
  }
};
