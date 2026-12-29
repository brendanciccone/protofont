// The studio page: holds one design, draws it as the engine gives it, and asks Claude for designs and changes.
const $ = i => document.getElementById(i), el = (t, o = {}, ...kids) => { const e = Object.assign(document.createElement(t), o); e.append(...kids); return e; };
const KEEP = 'protofont-studio', ASK = await (await fetch('ask.json')).json();                     // the library's designs and what Claude is told
const copy = d => structuredClone(d), clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi), near = (v, s) => +(Math.round(v / s) * s).toFixed(3);

// ---------------------------------------------------------------- the engine, in its worker
const worker = new Worker('worker.js', { type: 'module' }), waiting = {};
let calls = 0, MENU = null;
const engine = (op, q) => new Promise((yes, no) => { waiting[++calls] = [yes, no]; worker.postMessage({ id: calls, op, q }); });
const started = new Promise((yes, no) => {
  worker.onmessage = ({ data: m }) => {
    if (m.what === 'step') note(m.v + '. This takes a few seconds the first time.');
    else if (m.what === 'ready') { MENU = m.v; yes(); }
    else if (m.what === 'broken') { note('The engine could not start here: ' + m.v); no(new Error(m.v)); }
    else { const [yes, no] = waiting[m.id]; delete waiting[m.id]; m.error ? no(new Error(m.error)) : yes({ ...m.v, value: m.v, files: m.files }); }
  };
  worker.onerror = e => { note('The engine could not start here: ' + (e.message || 'the browser refused it')); no(new Error(e.message)); };
});
const note = t => { $('note').textContent = t; };

// ---------------------------------------------------------------- drawing: outlines between masters, set in lines
class Face {
  constructor(r) { this.r = r; this.d = {}; }
  spot(w) {                                                                                          // the two masters a weight lies between, and how far along: by the font's own steps
    const s = this.r.steps; let k = 0; while (k < s.length - 2 && w > s[k + 1][0]) k++;
    const [a, p] = s[k], [b, q] = s[k + 1], at = p + (q - p) * clamp((w - a) / (b - a), 0, 1), i = Math.min(Math.floor(at), this.r.at.length - 2);
    return [i, at - i];
  }
  mix(v, w) { const [i, t] = this.spot(w); return v[i] + ((v[i + 1] ?? v[i]) - v[i]) * t; }
  adv(c, w) { const g = this.r.glyphs[c]; return g ? this.mix(g[3], w) : this.mix(this.r.glyphs.n[3], w) * .5; }
  kern(a, b, w) { const k = this.r.kern?.[a + b]; return k ? this.mix(k, w) : 0; }
  path(c, w) {
    const key = c + w; if (key in this.d) return this.d[key];
    const g = this.r.glyphs[c]; if (!g) return this.d[key] = '';
    const [i, t] = this.spot(w), a = g[1][i], b = g[1][i + 1] ?? a, dx = g[2][i] + ((g[2][i + 1] ?? g[2][i]) - g[2][i]) * t;
    let s = '', n = 0; const at = () => { const x = a[n] + (b[n] - a[n]) * t + dx, y = -(a[n + 1] + (b[n + 1] - a[n + 1]) * t); n += 2; return x.toFixed(1) + ' ' + y.toFixed(1); };
    for (const o of g[0]) s += o === 'M' ? (s ? 'Z' : '') + 'M' + at() : o === 'L' ? 'L' + at() : 'C' + at() + ' ' + at() + ' ' + at();
    return this.d[key] = s && s + 'Z';
  }
  wide(t, w) { let x = 0, last = ''; for (const c of t) { x += this.kern(last, c, w) + this.adv(c, w); last = c; } return x; }
  // {d, wide}: a line's outline from 0, in units of the font
  line(t, w) { let x = 0, last = '', out = []; for (const c of t) { x += this.kern(last, c, w); const d = this.path(c, w); if (d) out.push([x, d]); x += this.adv(c, w); last = c; } return { out, wide: x }; }
  metrics(w) { const m = this.r.metrics; return k => this.mix(m.map(x => x[k]), w); }
}
const NS = 'http://www.w3.org/2000/svg', svg = (t, a, ...kids) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); e.append(...kids); return e; };
// rows: [[text, weight], ...]; size in pixels, or 0 to fill the width. Each row is one picture of the text, read out as the text.
function set(box, face, rows, size, lead = 1.25) {
  const W = box.clientWidth || 600, most = Math.max(...rows.map(([t, w]) => face.wide(t, w)), 1), px = size ? Math.min(size, W / most * 1000) : Math.min(W / most * 1000, 230);
  const s = px / 1000, m = face.metrics(rows[0][1]), up = Math.max(m('A'), m('C')) + 30, h = (up - m('T')) * s + (rows.length - 1) * px * lead;
  box.replaceChildren(svg('svg', { height: h.toFixed(1), role: 'img', 'aria-label': rows.map(r => r[0]).join(' ') }, ...rows.map(([t, w], i) =>
    svg('g', { transform: `translate(0 ${(up * s + i * px * lead).toFixed(1)}) scale(${s.toFixed(5)})` }, ...face.line(t, w).out.map(([x, d]) => svg('path', { d, transform: `translate(${x.toFixed(1)} 0)` }))))));
}
function wrap(face, text, w, room) { const rows = []; let row = ''; for (const word of text.split(' ')) { const t = row ? row + ' ' + word : word; if (row && face.wide(t, w) > room) { rows.push(row); row = word; } else row = t; } rows.push(row); return rows; }
const para = (box, face, text, w, px, lead = 1.45) => set(box, face, wrap(face, text, w, (box.clientWidth || 500) / px * 1000).map(t => [t, w]), px, lead);

// ---------------------------------------------------------------- the design and its controls
let D = null, face = null, numbers = null, past = [], want = 0;
const LONG = 'The last bus is never empty. A nurse, two bakers and a student with a cello share the back seats, and at 02:10 the driver turns the radio down so everyone can hear the rain. Tickets are 2.40 before midnight and half that after it.';
const texts = () => $('words').value + LONG + (D?.name || '');
// Each dial: [key, label, low end, high end, least, most, step, how it is read and set]. "both" moves the Regular and the Bold together.
const one = k => ({ get: () => numbers[k][0], put(v) { const p = D.number[k] ?? numbers[k], [lo, hi] = MENU.range[k]; const q = Array.isArray(p) && p[0] !== p[1] ? p.map(x => near(clamp(x + v - p[0], lo, hi), .001)) : v; D.number[k] = q; } });
const scaled = (k, ...more) => ({ get: () => numbers[k][0], put(v) { const f = v / numbers[k][0]; for (const x of [k, ...more]) if (x === k || x in D.number) D.number[x] = numbers[x].map(y => near(clamp(y * f, ...MENU.range[x]), 1)); } });
const share = (k, of) => ({ get: () => numbers[k][0] / numbers[of][0], put(v) { const f = v / (numbers[k][0] / numbers[of][0]); D.number[k] = numbers[k].map((y, i) => near(clamp(y * (i ? 1 + (f - 1) * .8 : f), ...MENU.range[k]), 1)); } });
const end = (k, i) => ({ get: () => numbers[k][i], put(v) { const p = [...numbers[k].slice(0, 2)]; p[i] = v; D.number[k] = p; } });
const DIALS = [
  ['Skeleton', [['o', 'Width', 'narrow', 'wide', 400, 600, 2, scaled('o', 'n', 'O', 'fig')], ['k', 'Curve', 'oval', 'squared', .55, .74, .005, one('k')], ['flat', 'Straight sides', 'none', 'long', 0, .45, .01, one('flat')],
    ['X', 'Small letters', 'low', 'tall', 445, 570, 1, end2('X')], ['O', 'Round capitals', 'narrow', 'wide', 1.15, 1.6, .01, share('O', 'o')], ['caps', 'Straight capitals', 'narrow', 'wide', .78, 1.12, .01, one('caps')], ['n', 'Arches', 'narrow', 'wide', .8, 1, .005, share('n', 'o')]]],
  ['Endings', [['ap', 'Openness', 'closed', 'open', 0, 1, .02, one('ap')], ['cut', 'Angle of the ends', 'level', 'square', 0, 45, 1, one('cut')]]],
  ['Colour', [['V', 'Stroke, Regular', 'light', 'dark', 64, 112, 1, end('V', 0)], ['V1', 'Stroke, Bold', 'light', 'dark', 128, 168, 1, end('V', 1)], ['H', 'Level strokes', 'thin', 'even', .62, 1.1, .01, share('H', 'V')], ['stress', 'Pen angle', 'upright', 'tilted', 0, 26, 1, one('stress')], ['fit', 'Spacing', 'tight', 'loose', .8, 1.2, .01, one('fit')]]],
  ['Signature', [['notch', 'Ink traps', 'none', 'deep', 0, 1, .05, one('notch')], ['soft', 'Soft corners', 'sharp', 'round', 0, 30, 1, one('soft')], ['top', 'Slanted tops', 'flat', 'raked', 0, 38, 1, one('top')], ['flare', 'Flared ends', 'none', 'wide', 0, 16, 1, one('flare')], ['waist', 'Waist of capitals', 'low', 'high', .38, .62, .01, one('waist')], ['ease', 'Bowed sides', 'flat', 'bowed', 0, 1, .05, one('ease')]]]];
function end2(k) { return { get: () => numbers[k][0], put(v) { const g = numbers[k][1] - numbers[k][0]; D.number[k] = [v, near(clamp(v + g, ...MENU.range[k]), 1)]; } }; }
const FORM = { a: 'a', g: 'g', e: 'e', t: 't', y: 'y', l: 'l', j: 'j', dot: 'Dots', G: 'G', Q: 'Q', R: 'R', K: 'K and k', M: 'M', J: 'J', I: 'I', A: 'A', W: 'W', w: 'w', amp: '&', zero: '0', one: '1', two: '2', three: '3', four: '4', six: '6 and 9', seven: '7', spur: 'Spurs', tail: 'Tails' };

function controls() {
  const box = $('dials'); box.replaceChildren();
  for (const [title, dials] of DIALS) {
    box.append(el('h3', { textContent: title }));
    for (const [id, label, a, b, lo, hi, step, how] of dials) {
      if (!(id === 'V1' ? 'V' : id) in MENU.range || !MENU.range[id === 'V1' ? 'V' : id]) continue;
      const out = el('output', { id: 'o-' + id }), r = el('input', { type: 'range', id: 'd-' + id, min: lo, max: hi, step });
      r.how = how;
      r.addEventListener('pointerdown', () => { r.was = copy(D); }); r.addEventListener('keydown', () => { r.was ??= copy(D); });
      r.addEventListener('input', () => { how.put(+r.value); out.textContent = r.value; draw(true); });
      r.addEventListener('change', () => { push(r.was); r.was = null; draw(); });
      box.append(el('label', { htmlFor: r.id }, label, out, r, el('span', { className: 'ends', ariaHidden: 'true' }, el('span', { textContent: a }), el('span', { textContent: b }))));
    }
  }
  const forms = el('div', { className: 'forms' });
  for (const [k, options] of Object.entries(MENU.forms)) {
    const s = el('select', { id: 'f-' + k }, ...options.map(o => el('option', { value: o, textContent: o })));
    s.addEventListener('change', () => { past.push(copy(D)); D.form[k] = s.value; draw(); });
    forms.append(el('label', { htmlFor: s.id }, FORM[k] || k, s));
  }
  box.append(el('h3', { textContent: 'Letter forms' }), forms);
}
function show() {                                                                                   // the controls say what the design is
  $('name').textContent = D.name;
  for (const [, dials] of DIALS) for (const d of dials) { const r = $('d-' + d[0]); if (r && !r.matches(':active')) { r.value = r.how.get(); $('o-' + d[0]).textContent = near(r.how.get(), d[6]); } }
  for (const [k, options] of Object.entries(MENU.forms)) $('f-' + k).value = D.form[k] ?? options[0];
  $('toml').textContent = toml(D); $('undo').disabled = !past.length;
}
const push = was => { if (was && JSON.stringify(was) !== JSON.stringify(D)) { past.push(was); if (past.length > 60) past.shift(); } $('undo').disabled = !past.length; };
const toml = d => { const v = x => Array.isArray(x) ? '[' + x.map(v).join(', ') + ']' : typeof x === 'string' ? JSON.stringify(x) : String(x), t = (n, o) => o && Object.keys(o).length ? `\n[${n}]\n` + Object.entries(o).map(([k, x]) => `${k} = ${v(x)}`).join('\n') + '\n' : ''; return `name = ${v(d.name)}\n` + ['info', 'form', 'number', 'width', 'light', 'black', 'italic', 'specimen'].map(n => t(n, d[n])).join(''); };

let busy = false, again = null, timer = 0, idle = 0;
async function draw(quick) {                                                                        // quick: while a slider moves, the letters alone
  clearTimeout(timer);
  if (quick) timer = setTimeout(() => draw(), 350);
  if (busy) { again = again === false ? false : !!quick; return; }
  busy = true;
  try {
    const q = { design: D, weight: +$('wght').value, text: [...new Set(texts())].join('') }, r = await engine(quick ? 'quick' : 'full', q);
    numbers = r.now; face = new Face(quick && face ? blend(r) : r.value); paint(); if (!quick) { show(); save(); clearTimeout(idle); idle = setTimeout(original, 900); }
  } catch (e) { console.error(e); note('That cannot be drawn: ' + e.message); }
  busy = false;
  if (again !== null) { const a = again; again = null; draw(a); }
}
function blend(r) {                                                                                 // new letters in the last full drawing, with its bearings
  const old = face.r, glyphs = { ...old.glyphs }, at = r.value.at, j = at.map(a => old.at.indexOf(a));
  if (j.includes(-1)) return old;
  for (const [c, g] of Object.entries(r.value.glyphs)) {
    const o = old.glyphs[c]; if (!o) continue;
    const n = [g[0], [], [], [], [], []];
    old.at.forEach((_, i) => { const m = Math.min(clamp(i - j[0], 0, 1), g[1].length - 1), l = o[2][i] + o[4][i], rb = o[3][i] - l - (o[5][i] - o[4][i]); n[1][i] = g[1][m]; n[4][i] = g[4][m]; n[5][i] = g[5][m]; n[2][i] = l - g[4][m]; n[3][i] = l + g[5][m] - g[4][m] + rb; });
    glyphs[c] = n;
  }
  return { ...old, glyphs, steps: r.value.steps };
}
function paint() {
  if (!face) return;
  const w = +$('wght').value, words = $('words').value || D.name;
  set($('big'), face, [[words, w]], 0);
  set($('abc'), face, [['abcdefghijklmnopqrstuvwxyz', w], ['ABCDEFGHIJKLMNOPQRSTUVWXYZ', w], ['0123456789 &?! (:;)', w]], 58, 1.3);
  para($('read'), face, LONG, w, 21); para($('small'), face, LONG, w, 16);
  const all = [[300, 'Light'], [400, 'Regular'], [700, 'Bold'], [900, 'Black']].filter(([x]) => x >= face.r.at[0] && x <= face.r.at.at(-1));
  set($('wts'), face, all.map(([x, n]) => [n + ' ' + D.name.toLowerCase(), x]), 44, 1.25);
}
function take(d, said) { if (D) past.push(copy(D)); const { idea, cost, words, ...own } = copy(d); D = { ...own, form: own.form || {}, number: own.number || {} }; if (said) tell(said); return draw(); }
const tell = t => $('log').prepend(el('li', { textContent: t }));
const save = () => { try { localStorage.setItem(KEEP, JSON.stringify(state())); } catch { } };
const state = () => ({ D, ask: $('ask').value, words: $('words').value, wght: $('wght').value });

// ---------------------------------------------------------------- originality, as forge/near.py measures it: the ink that two letters do not share
const BOX = 130, LETTERS = [...'abcdefghijklmnopqrstuvwxyzACEGJKMQRSWY1234679&'], inks = {};
function ink(f) {                                                                                   // every letter at one height, centred, as grey pixels
  const c = el('canvas', { width: BOX, height: BOX }), g = c.getContext('2d', { willReadFrequently: true }), m = f.metrics(400);
  return LETTERS.map(l => {
    const a = f.r.glyphs[l]; if (!a) return null;
    const i = f.r.at.indexOf(400), k = 50 / m(/[a-z]/.test(l) ? 'X' : 'C'), d = f.path(l, 400);
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, BOX, BOX); g.setTransform(k, 0, 0, k, BOX / 2 - ((a[4][i] + a[5][i]) / 2 + a[2][i]) * k, 92); g.fill(new Path2D(d));
    const p = g.getImageData(0, 0, BOX, BOX).data, out = new Uint8Array(BOX * BOX); for (let n = 0; n < out.length; n++) out[n] = p[n * 4 + 3]; return out;
  });
}
function apart(a, b) {
  const each = a.map((x, i) => { const y = b[i]; if (!x || !y) return null; let off = 0, all = 0; for (let n = 0; n < x.length; n++) { off += Math.abs(x[n] - y[n]); all += x[n] + y[n]; } return off / all; }).filter(v => v !== null);
  return each.reduce((s, v) => s + v, 0) / each.length;
}
const CLOSE = .13;                                                                                  // the least a font keeps from the others
async function inkOf(design) {
  const v = (await engine('quick', { design, weight: 400 })).value; for (const g of Object.values(v.glyphs)) { g[2] = [0]; g[3] = [0]; }
  const f = new Face(v); f.spot = () => [0, 0]; return ink(f);
}
async function nearest(mine, name) {                                                                // [how far, which]: the font in the library that is most like it
  const rows = []; for (const d of ASK.designs) if (d.name !== name) rows.push([apart(mine, inks[d.name] ??= await inkOf(d)), d.name]);
  return rows.sort((a, b) => a[0] - b[0])[0] || [1, ''];
}
let own = 0, close = '';                                                                            // close: the design is too near this font
async function original() {
  const turn = ++own, [far, name] = await nearest(ink(face), D.name); if (turn !== own || !name) return;
  close = far < CLOSE ? `${D.name} is ${far.toFixed(2)} from ${name}` : '';
  $('apart').textContent = close ? `Too near ${name}, a font already in the library (${far.toFixed(2)}). Change its width, or let Claude look.` : `Its own typeface: the nearest in the library is ${name}, ${far.toFixed(2)} away. The least it may be is ${CLOSE}.`;
}

// ---------------------------------------------------------------- Claude
let claude;
const sampler = async () => claude ??= await window.claude?.use?.('sample') ?? null;
const TROUBLE = {                                                                                   // what went wrong, by its code, in words for the person
  cancelled: 'Stopped.', not_granted: 'Claude was not allowed. Allow it to get designs, or use the controls.', session_expired: 'Sign in to Claude again, then try once more.',
  rate_limited: 'Claude is busy, or you have reached your limit. Wait a little, then try again.', refused: 'Claude would not answer that. Say it another way.', invalid_json: 'The answer could not be read. Try again.',
};
async function think(prompt, opts = {}) {                                                           // asked the same thing twice, it is to think twice: nothing is kept
  const s = await sampler();
  if (!s) throw new Error('Claude cannot be reached from this view. Start from a font and use the controls.');
  try { return await s.json(ASK.guide + '\n\n' + prompt, { modelTier: 'complex', cache: false, ...opts }); }
  catch (e) { throw new Error(TROUBLE[e.code] || 'Claude could not answer just now. Try again, or use the controls.'); }
}
const three = r => { if (!r?.directions?.length) throw new Error(TROUBLE.invalid_json); return r.directions.slice(0, 3); };
const refusal = async d => (await engine('refuse', { design: d })).value;
async function faults(list) {                                                                       // [what to tell Claude, the designs with nothing wrong]: what the engine refuses, then what stands too near a font that exists or another of the three
  const bad = [], near = [], drawn = [];
  for (const d of list) {
    const why = await refusal(d); if (why) { bad.push(d.name + ': ' + why); continue; }
    const mine = await inkOf(d), [far, name] = await nearest(mine, d.name), by = drawn.map(([o, x]) => [apart(mine, x), o.name]).find(([v]) => v < .1);
    if (far < CLOSE) near.push(`${d.name} is ${far.toFixed(2)} from ${name}`); else if (by) near.push(`${d.name} is ${by[0].toFixed(2)} from ${by[1]}, another of your three`); else drawn.push([d, mine]);
  }
  const good = drawn.map(([d]) => d);
  if (bad.length) { note('Mending what the engine cannot draw.'); return ['The engine refused:\n' + bad.join('\n') + '\n\nAnswer again in full, with only that mended.', good]; }
  if (near.length) note('Too near a font that exists. Claude is moving ' + (near.length > 1 ? 'them' : 'it') + '.');
  return [near.length && ASK.near.replace('{rows}', near.join('\n')), good];
}
let stop;                                                                                           // ends the question that is being asked
async function directions() {
  if (stop) return stop.abort();
  const brief = $('ask').value.trim(); if (!brief) return $('ask').focus();
  stop = new AbortController(); const opts = { signal: stop.signal }, was = $('draw3').textContent; $('draw3').textContent = 'Stop'; note('Claude is designing three directions. This can take a minute or two.');
  try {
    const ask = ASK.three.replace('{brief}', brief); let list = three(await think(ask, opts));
    for (let round = 0; ; round++) {
      const [wrong, good] = await faults(list); if (!wrong) break;
      if (round === 3) { list = good; break; }                                                       // asked enough: only what the engine draws, and what is new, is shown
      list = three(await think(ask + '\n\nYou answered:\n' + JSON.stringify({ directions: list }) + '\n\n' + wrong, opts));
    }
    if (!list.length) throw new Error('None of the designs came out right. Try again, or say more about what the font is for.');
    const cards = list.map(d => { const box = el('div'), line = el('div'), b = el('button', { type: 'button', className: 'go', textContent: 'Take this one' }); b.addEventListener('click', () => { $('words').value = d.words?.[0] || $('words').value; take(d, d.idea); $('work').scrollIntoView({ behavior: 'smooth' }); }); return { d, box, line, art: el('article', {}, box, line, el('p', { textContent: d.idea }), el('p', { className: 'dim', textContent: d.cost }), b) }; });
    $('three').replaceChildren(...cards.map(c => c.art));
    note('Drawing them.');
    for (const c of cards) { const words = c.d.words?.length ? c.d.words : [$('words').value]; const f = new Face((await engine('full', { design: c.d, text: c.d.name + words.join('') })).value); c.show = () => { set(c.box, f, [[c.d.name, 700]], 0); set(c.line, f, words.slice(0, 3).map(t => [t, 400]), 34, 1.3); }; c.show(); }
    shown = cards; note(['One direction came out right. Take it, or ask again.', 'Two directions came out right. Take the one you like better; you can change everything after.', 'Three directions for one brief. Take the one that feels right; you can change everything after.'][cards.length - 1]);
  } catch (e) { note(e.message); }
  stop = null; $('draw3').textContent = was;
}
let shown = [];
async function change(words) {                                                                      // words: what the person wants, or nothing: Claude looks and decides
  for (const b of ['send', 'look']) $(b).disabled = true;
  const asked = JSON.stringify(D), li = el('li', { textContent: words ? 'Claude is changing it.' : 'Claude is looking at the letters.' }); $('log').prepend(li);
  try {
    const s = await sampler(), sees = s && (await s.limits?.())?.images, prompt = (words ? ASK.change.replace('{words}', words) : ASK.look).replace('{design}', asked) + (close && !words ? `\n\nMeasured, it stands too near a font that exists: ${close}, and ${CLOSE} is the least. Move its proportions until it stands clear, o with n first, and keep its idea.` : '');
    let r = await think(prompt, sees ? { images: [await proof()] } : {});
    for (let round = 0; ; round++) {                                                                 // every answer is checked, the last one too
      const next = merged(r.changes, asked), why = await refusal(next);
      if (JSON.stringify(D) !== asked) { li.textContent = 'You changed the font meanwhile, so this answer was left out. Ask again.'; return; }
      if (!why) { li.textContent = r.said; await take(next); li.textContent = r.said; return; }
      if (round === 2) break;
      r = await think(prompt + '\n\nYou answered:\n' + JSON.stringify(r) + '\n\nThe engine refused: ' + why + '\n\nAnswer again, mended.');
    }
    li.textContent = 'The engine could not draw that change. Try saying it another way.';
  } catch (e) { li.textContent = e.message; } finally { for (const b of ['send', 'look']) $(b).disabled = false; }
}
const merged = (c, asked) => { const d = JSON.parse(asked); if (c?.name) d.name = c.name; for (const t of ['form', 'number']) for (const [k, v] of Object.entries(c?.[t] || {})) v === null ? delete d[t][k] : d[t][k] = v; return d; };
async function proof() {                                                                            // what Claude looks at: the letters large, then text
  const W = 1200, c = el('canvas', { width: W, height: 1500 }), g = c.getContext('2d'); let y = 20;
  g.fillStyle = '#fff'; g.fillRect(0, 0, W, 1500); g.fillStyle = '#111';
  const row = (t, w, px) => { const k = Math.min(px, (W - 50) / face.wide(t, w) * 1000) / 1000; y += px * 1.16; for (const [x, d] of face.line(t, w).out) { g.setTransform(k, 0, 0, k, 25 + x * k, y); g.fill(new Path2D(d)); } g.setTransform(1, 0, 0, 1, 0, 0); };
  for (const t of ['aegsrtfyjklc', 'bdpqnmuhovwxz', 'RSGQKBJCMAWO', '1234567890&?']) for (const w of [400, 700]) row(t, w, 104);
  y += 22; for (const t of wrap(face, LONG, 400, (W - 50) / 30 * 1000)) row(t, 400, 30);
  const cut = el('canvas', { width: W, height: Math.min(Math.ceil(y + 24), 1500) }); cut.getContext('2d').drawImage(c, 0, 0);
  return new Promise(y => cut.toBlob(y, 'image/png'));
}

// ---------------------------------------------------------------- the finished font
async function build() {
  $('build').disabled = true; $('bar').hidden = false; $('files').replaceChildren(); $('made').textContent = 'Drawing, spacing, kerning and checking. The page stays usable.';
  try {
    const d = copy(D), text = toml(d), r = await engine('make', { design: d, toml: text }), name = 'Made ' + d.name;      // what is saved is what was made, whatever is changed meanwhile
    const f = new FontFace(name, r.files[0].data, { weight: '300 900' }); await f.load(); document.fonts.add(f);
    $('try').hidden = false; $('try').style.fontFamily = `"${name}"`; $('try').style.fontWeight = 700; $('try').value = $('words').value;
    $('made').textContent = r.value.failed.length ? 'Made, but the checks found: ' + r.value.failed.join('; ') : `Every check passes: ${r.value.glyphs} glyphs in one variable font.`;
    const down = await window.claude?.use?.('downloads');                                            // it saves .ttf and .txt, and refuses .toml
    for (const x of [...r.files, { name: d.name + ' design.txt', data: new TextEncoder().encode(text) }]) if (down) $('files').append(el('button', { type: 'button', textContent: 'Save ' + x.name, onclick: () => down.save({ filename: x.name, data: new Blob([x.data]) }).catch(e => { $('made').textContent = e.code === 'declined' ? 'Not saved.' : 'This view could not save the file. Open the page in a browser on a computer.'; }) }));
    if (!down) $('made').textContent += ' Files cannot be saved from this view; copy the design file below instead.';
  } catch (e) { $('made').textContent = 'The font could not be made: ' + e.message; }
  $('build').disabled = false; $('bar').hidden = true;
}

// ---------------------------------------------------------------- start
const chance = (lo, hi) => lo + Math.random() * (hi - lo), pick = a => a[Math.floor(Math.random() * a.length)];
async function dice() {
  for (let i = 0; i < 8; i++) {
    const o = Math.round(chance(430, 570)), round = Math.random() < .5, d = { name: 'Chance ' + Math.floor(chance(10, 99)), form: Object.fromEntries(Object.entries(MENU.forms).map(([k, v]) => [k, Math.random() < .6 ? v[0] : pick(v)])),
      number: { o: [o, Math.round(o * 1.09)], k: near(round ? chance(.55, .6) : chance(.6, .72), .01), flat: round ? 0 : near(chance(0, .35), .01), X: [Math.round(chance(470, 548)), 0], ap: near(chance(.2, .95), .05), cut: Math.round(chance(0, 38)), V: [Math.round(chance(76, 94)), Math.round(chance(138, 154))], caps: near(chance(.86, 1.02), .01), ...pick([{}, { notch: .5 }, { soft: 14 }, { top: 24 }, MENU.range.flare ? { flare: 10 } : {}]) } };
    d.number.X[1] = d.number.X[0] + 8;
    if (!await refusal(d)) return take(d, 'A design by chance.');
  }
}
$('draw3').onclick = directions; $('dice').onclick = dice; $('build').onclick = build; $('look').onclick = () => change('');
$('talk').onsubmit = e => { e.preventDefault(); const t = $('say').value.trim(); if (t) { change(t); $('say').value = ''; } };
$('from').append(...ASK.designs.map((d, i) => el('option', { value: i, textContent: d.name }))); $('from').onchange = () => take(ASK.designs[$('from').value], ASK.designs[$('from').value].info?.description);
$('wght').oninput = () => { $('wght-o').textContent = $('wght').value; paint(); }; $('wght').onchange = save;
$('words').oninput = () => { paint(); clearTimeout(want); want = setTimeout(() => draw(), 500); }; $('ask').oninput = save;
$('undo').onclick = () => { if (past.length) { D = past.pop(); draw(); } };
$('copy').onclick = async () => { try { await navigator.clipboard.writeText(toml(D)); $('copy').textContent = 'Copied'; } catch { getSelection().selectAllChildren($('toml')); } };
const seen = new ResizeObserver(() => { paint(); for (const c of shown) c.show?.(); }); seen.observe($('stage')); seen.observe($('three'));
const hot = window.claude?.hot; hot?.snapshot?.(state);
const start = async s => {
  let kept = {}; try { kept = JSON.parse(localStorage.getItem(KEEP) || '{}'); } catch { }
  s = { ...kept, ...s }; for (const k of ['ask', 'words', 'wght']) if (s[k]) $(k).value = s[k]; $('wght-o').textContent = $('wght').value;
  await started; controls(); D = s.D || copy(ASK.designs[0]); D.form ??= {}; D.number ??= {}; await draw(); note('Describe the font you want, or shape the one below.');
};
hot?.ready ? hot.ready(start) : start(hot?.data ?? {});
