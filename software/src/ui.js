{
const $ = id => document.getElementById(id), esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt()};`);
const TESTS = RUN.tests, chips = new Map(), framed = window.self !== window.top;
let A, B, D, sel = { test: 'tune', part: null }, view = 'compare', editing = null, toastT;
let kv = { notes: {}, blind: {}, hideDemos: false };
const toast = m => { $('msg').textContent = m; $('msg').hidden = false; clearTimeout(toastT); toastT = setTimeout(() => $('msg').hidden = true, 5000); };

/* ---------- storage: this browser only ---------- */
let db = null;
const openDb = () => new Promise(ok => { try { const r = indexedDB.open('sid-chip-compare', 1); r.onupgradeneeded = () => { r.result.createObjectStore('chips', { keyPath: 'id' }); r.result.createObjectStore('kv'); }; r.onsuccess = () => ok(r.result); r.onerror = r.onblocked = () => ok(null); } catch { ok(null); } });
const tx = (store, mode, fn) => new Promise((ok, no) => { if (!db) return ok(undefined); const t = db.transaction(store, mode), r = fn(t.objectStore(store)); t.oncomplete = () => ok(r?.result); t.onerror = t.onabort = () => no(t.error); });
const saveFail = () => toast('Could not save in this browser. Save a backup file so nothing is lost.');
const saveKv = () => tx('kv', 'readwrite', s => s.put(kv, 'kv')).catch(saveFail);
const saveChip = c => { const { id, name, model, marking, date, notes, added, pcm } = c; return tx('chips', 'readwrite', s => s.put({ id, name, model, marking, date, notes, added, pcm })).catch(saveFail); };

/* ---------- heavy work runs in the background ---------- */
const jobs = new Map(); let jobN = 0; const pool = [];
const work = { sim: (c, seed) => { const p = simulate(c, seed); return { pcm: to16(p), an: analyse(p) }; }, an: pcm => ({ an: analyse(from16(pcm)) }), imp: x => { const r = alignRecording(x); return r.error ? r : { pcm: to16(r.pcm), clipped: r.clipped, an: analyse(r.pcm) }; } };
function to16(f) { const o = new Int16Array(f.length); for (let i = 0; i < f.length; i++) o[i] = Math.max(-1, Math.min(1, f[i])) * 32767; return o; }
function from16(p) { const o = new Float32Array(p.length); for (let i = 0; i < p.length; i++) o[i] = p[i] / 32767; return o; }
try {
  const src = $('engine').textContent + `;${to16};${from16};const work={sim:${work.sim},an:${work.an},imp:${work.imp}};onmessage=e=>{let r;try{r=work[e.data.f](...e.data.a)}catch(x){r={error:String(x)}}postMessage({n:e.data.n,r})}`;
  const url = URL.createObjectURL(new Blob([src], { type: 'text/javascript' }));
  for (let i = 0; i < Math.max(1, Math.min(3, (navigator.hardwareConcurrency || 2) - 1)); i++) {
    const w = new Worker(url); w.busy = 0; pool.push(w);
    w.onmessage = e => { w.busy--; const j = jobs.get(e.data.n); jobs.delete(e.data.n); j?.ok(e.data.r); };
    w.onerror = () => { const k = pool.indexOf(w); if (k >= 0) pool.splice(k, 1); for (const [n, j] of jobs) if (j.w === w) { jobs.delete(n); j.ok(local(j.f, j.a)); } };
  }
} catch { pool.length = 0; }
const local = (f, a) => new Promise(ok => setTimeout(() => { try { ok(work[f](...a)); } catch (e) { ok({ error: String(e) }); } }, 20));
function run(f, ...a) { if (!pool.length) return local(f, a); const w = pool.reduce((x, y) => y.busy < x.busy ? y : x), n = ++jobN; w.busy++; return new Promise(ok => { jobs.set(n, { ok, f, a, w }); w.postMessage({ n, f, a }); }); }

/* ---------- catalogue ---------- */
const ready = () => [...chips.values()].filter(c => c.an), T = id => TESTS.find(t => t.id === id);
const pairKey = (a, b) => [a, b].sort().join('|'), diffs = new Map();
const pairDiff = (a, b) => { const k = pairKey(a.id, b.id); if (!diffs.has(k)) { const d = difference(a.an, b.an); diffs.set(k, d.overall); } return diffs.get(k); };
const hz = x => x >= 1000 ? (x / 1000).toFixed(1) + ' kHz' : Math.round(x / 10) * 10 + ' Hz';
const dead = c => c.an.M.voices.map((v, i) => Math.max(...c.an.M.voices) - v > 25 ? i + 1 : 0).filter(Boolean);
async function addDemos() {
  DEMOS.forEach(d => chips.set(d.id, { ...d, demo: true, notes: 'Simulated' }));
  await Promise.all(DEMOS.map(async (d, i) => { const r = await run('sim', d.sim, i + 1), c = chips.get(d.id); if (!c || r.error) return; Object.assign(c, r); arrived(); }));
}
function arrived() {
  const r = ready(); let changed = false;
  if (!chips.has(A)) A = null; if (!chips.has(B)) B = null;
  if (!A) { A = (chips.get('demo1') || r[0] || {}).id; changed = true; }
  if (!B) { B = (chips.has('demo2') && A !== 'demo2' ? chips.get('demo2') : [...chips.values()].find(c => c.id !== A) || chips.get(A) || {}).id; changed = true; }
  options(); if (changed || !D) compare(); if (view === 'catalogue') catalogue();
}
function options() { for (const [s, v] of [['selA', A], ['selB', B]]) { $(s).innerHTML = [...chips.values()].map(c => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('') || '<option>No chips yet</option>'; $(s).value = v ?? ''; } }

const chipSvg = c => {
  let pins = ''; for (let i = 0; i < 14; i++) { const x = 25 + i * 26.6; pins += `<path d="M${x} 20v-9q0-4 4-4h6q4 0 4 4v9zM${x} 116v9q0 4 4 4h6q4 0 4-4v-9z" fill="#c9c6bf"/><path d="M${x + 10} 7q4 0 4 4v9h-4zM${x + 10} 129q4 0 4-4v-9h-4z" fill="#918d84"/>`; }
  return `<svg viewBox="0 0 400 136" role="img" aria-label="${esc(c ? c.name : 'No chip')}">${pins}<rect x="8" y="18" width="384" height="100" rx="5" fill="#171614"/><path d="M8 100h384v13q0 5-5 5H13q-5 0-5-5z" fill="#0c0b0a"/><path d="M13 18h374q5 0 5 4H8q0-4 5-4z" fill="#3a3733"/><path d="M8 54a14 14 0 0 1 0 28z" fill="#050504"/><circle cx="30" cy="100" r="5" fill="#050504"/><g fill="#d8d3c7" font-family="Arial Narrow,Helvetica Neue,Arial,sans-serif"><text x="200" y="68" text-anchor="middle" font-size="32" font-weight="700" ${(c?.marking || c?.model || '').length > 14 ? 'textLength="300" lengthAdjust="spacingAndGlyphs"' : ''}>${esc(c ? c.marking || c.model : 'Empty')}</text><text x="200" y="95" text-anchor="middle" font-size="20">${esc(c?.date || '')}</text>${c?.demo ? '<text x="376" y="40" text-anchor="end" font-size="15">simulated</text>' : ''}</g></svg>`;
};

/* ---------- compare view ---------- */
function compare() {
  const a = chips.get(A), b = chips.get(B);
  $('picA').innerHTML = chipSvg(a); $('picB').innerHTML = chipSvg(b); saveLast();
  if (!a?.an || !b?.an) { D = null; stop(); $('vWord').textContent = a && b ? 'Preparing…' : 'Add a chip'; $('vMore').textContent = ''; for (const i of ['hear', 'sounds', 'nums']) $(i).innerHTML = ''; draw(); return; }
  D = difference(a.an, b.an, $('match').checked);
  const top = [...D.tests].sort((x, y) => y.score - x.score)[0], same = A === B;
  $('vWord').textContent = same ? 'Same chip' : { 'Hard to hear': 'Hard to tell apart', Slight: 'Slightly different', Clear: 'Clearly different', Obvious: 'Obviously different' }[word(D.overall)];
  $('vMore').textContent = same ? 'Pick another chip to compare.' : top.score < 1.5 ? 'No test sound stands out.' : `Most on “${T(top.id).name.toLowerCase()}”`;
  const f = same ? [] : findings(a.an, b.an, D, 'A', 'B');
  $('hear').innerHTML = f.map(x => `<li><button data-test="${x.test}" data-part="${x.part ?? ''}" title="Play this"><i class="tri"></i><span>${esc(x.text)}</span></button></li>`).join('') || `<li style="padding:12px 4px">${same ? 'Both sides are the same chip.' : 'Nothing stands out. Try the blind test to be sure.'}</li>`;
  $('sounds').innerHTML = TESTS.map((t, i) => { const s = D.tests[i].score; return `<button data-test="${t.id}" aria-pressed="${t.id === sel.test}" title="${esc(t.hear)}"><span>${t.name}</span><span class="bar"><i style="width:${Math.min(100, s / 16 * 100)}%"></i></span><em>${word(s)}</em></button>`; }).join('');
  const m = [a.an.M, b.an.M], rows = [['Dead voices', ...[a, b].map(c => dead(c).join(', ') || 'None')], ['Filter one quarter up', ...m.map(x => hz(cutAt(x, 512)))], ['Filter half way up', ...m.map(x => hz(cutAt(x, 1024)))], ['Filter fully open', ...m.map(x => hz(cutAt(x, 2047)))], ['Resonance peak', ...m.map(x => x.res.toFixed(1) + ' dB')], ...T('combined').parts.map((p, i) => [p.label, ...m.map(x => x.comb[i].toFixed(1) + ' dB')]), ['Sampled drums', ...m.map(x => x.digi.toFixed(1) + ' dB')], ['Hiss', ...m.map(x => x.hiss.toFixed(1) + ' dB')], ['Recorded level', ...m.map(x => x.saw.toFixed(1) + ' dB')]];
  $('nums').innerHTML = rows.map(r => `<tr><td>${r[0]}</td><td class="n">${r[1]}</td><td class="n">${r[2]}</td></tr>`).join('');
  $('note').value = kv.notes[pairKey(A, B)] || ''; pairLog(); select(sel.test, sel.part, false); if (playing) start(pos());
}
const saveLast = () => { try { localStorage.sidLast = JSON.stringify([A, B]); } catch { } };
function pairLog() { const l = kv.blind[pairKey(A, B)] || []; $('pairLog').textContent = l.length ? 'Blind tests: ' + l.slice(-4).map(x => `${x.right} of ${x.of} on ${(T(x.test)?.name || x.test).toLowerCase()}`).join('; ') + '.' : ''; }
const span = () => { const t = T(sel.test), p = sel.part == null ? t : t.parts[sel.part]; return [p.t0, p.t1]; };
function select(test, part = null, play = true) {
  const change = test !== sel.test || part !== sel.part; sel = { test, part }; const t = T(test);
  document.querySelectorAll('.sounds button').forEach(b => b.setAttribute('aria-pressed', b.dataset.test === test));
  $('part').innerHTML = '<option value="">Whole sound</option>' + t.parts.map((p, i) => `<option value="${i}">${esc(p.label)}</option>`).join(''); $('part').value = part ?? ''; $('part').hidden = t.parts.length < 2;
  $('nowName').textContent = t.name + (part == null ? '' : ', ' + t.parts[part].label.toLowerCase()); $('picTitle').textContent = 'Where they differ: ' + t.name.toLowerCase();
  if (change) offset = 0; draw(); if (play) start(0); else if (playing && change) start(0); tick();
}

/* ---------- player: both chips run together, only one is heard ---------- */
let ctx, nodes = null, playing = false, t0 = 0, offset = 0, ear = 'A', raf;
const segLen = () => { const [a, b] = span(); return b - a; };
const pos = () => playing ? ($('loop').checked ? (ctx.currentTime - t0) % segLen() : Math.min(segLen(), ctx.currentTime - t0)) : offset;
function kill() { if (nodes) { const n = nodes; nodes = null; for (const x of n.src) { x.onended = null; try { x.stop(); } catch { } } } }
function start(at = 0) {
  const a = chips.get(A), b = chips.get(B); if (!D || !a?.pcm || !b?.pcm) return;
  try { ctx ??= new AudioContext(); ctx.resume(); } catch { toast('This browser cannot play audio.'); return; }
  kill(); const [s, e] = span(), i0 = Math.round(s * SR), n = Math.round((e - s) * SR), loop = $('loop').checked;
  // the louder side is turned down, never the quieter one up, so nothing clips
  const g = [Math.min(1, 10 ** (-D.gain / 20)), Math.min(1, 10 ** (D.gain / 20))];
  nodes = { src: [], gain: [] };
  [a, b].forEach((c, k) => {
    const buf = ctx.createBuffer(1, n, SR), d = buf.getChannelData(0); for (let i = 0; i < n; i++) d[i] = c.pcm[i0 + i] / 32767 * g[k] * Math.min(1, i / 200, (n - i) / 200);
    const x = ctx.createBufferSource(), v = ctx.createGain(); x.buffer = buf; x.loop = loop; x.connect(v).connect(ctx.destination); nodes.src.push(x); nodes.gain.push(v);
  });
  const when = ctx.currentTime + .03; at = Math.min(at, n / SR - .01); nodes.src.forEach(x => x.start(when, at)); t0 = when - at; playing = true; hear(ear, true);
  nodes.src[0].onended = () => { if (!$('loop').checked) { stop(); offset = 0; tick(); } };
  $('play').textContent = 'Stop'; cancelAnimationFrame(raf); raf = requestAnimationFrame(tick);
}
function stop() { if (playing) offset = pos(); playing = false; kill(); $('play').textContent = 'Play'; }
let blind = null;
function hear(e, now = false) {
  ear = e; const real = e === 'X' ? blind.x : e;
  if (nodes) ['A', 'B'].forEach((k, i) => { const p = nodes.gain[i].gain; p.cancelScheduledValues(ctx.currentTime); now ? p.setValueAtTime(k === real ? 1 : 0, ctx.currentTime) : p.setTargetAtTime(k === real ? 1 : 0, ctx.currentTime, .006); });
  $('hearA').setAttribute('aria-pressed', e === 'A'); $('hearB').setAttribute('aria-pressed', e === 'B'); $('bX')?.setAttribute('aria-pressed', e === 'X');
}
function tick() {
  const [s, e] = span(), t = T(sel.test), p = Math.max(0, pos()), x = (s + p - t.t0) / (t.t1 - t.t0) * 100;
  document.querySelectorAll('.head').forEach(h => h.style.left = `min(${x}%, 100% - 2px)`);
  $('nowTime').textContent = `${p.toFixed(1)} of ${(e - s).toFixed(1)} s`; if (playing) raf = requestAnimationFrame(tick);
}

/* ---------- blind test ---------- */
const ROUNDS = 10;
function chance(k, n) { let c = 1, s = 0; for (let i = 0; i <= n; i++) { if (i >= k) s += c; c = c * (n - i) / (i + 1); } return s / 2 ** n; }
function blindUi(done) {
  const w = $('blind').firstElementChild; $('blind').hidden = !blind && !done; $('blindBtn').textContent = blind ? 'End blind test' : 'Blind test';
  $('selA').disabled = $('selB').disabled = $('swap').disabled = $('part').disabled = !!blind; document.querySelectorAll('.sounds button,.hear button').forEach(b => b.disabled = !!blind);
  if (blind) { w.innerHTML = `<div class="row"><b>Round ${blind.n + 1} of ${ROUNDS}</b><span>X is secretly A or B. Switch between all three, then choose.</span><button id="bX" aria-pressed="false">Hear X</button><button class="key" id="xA">X is A</button><button class="key" id="xB">X is B</button><span class="soft">${blind.last || ''}</span></div>`; $('bX').onclick = () => { if (!playing) start(0); hear('X'); }; $('xA').onclick = () => guess('A'); $('xB').onclick = () => guess('B'); hear('X'); }
  else if (done) { const p = chance(done.right, done.of); w.innerHTML = `<div class="row"><b>${done.right} of ${done.of} right.</b><span>${p < .06 ? `Guessing would do this well only about 1 time in ${Math.round(1 / p)}, so you can hear the difference.` : 'That could easily be guessing, so this difference may not be audible to you.'}</span><button id="bClose">Close</button></div>`; $('bClose').onclick = () => $('blind').hidden = true; }
}
const flip = () => Math.random() < .5 ? 'A' : 'B';
function guess(g) {
  const ok = g === blind.x; blind.right += ok; blind.n++; blind.last = ok ? 'Last one: right' : `Last one: wrong, it was ${blind.x}`;
  if (blind.n < ROUNDS) { blind.x = flip(); return blindUi(); }
  const r = { right: blind.right, of: ROUNDS, test: sel.test, at: Date.now() }; (kv.blind[pairKey(A, B)] ??= []).push(r); saveKv(); blind = null; hear('A'); blindUi(r); pairLog();
}
$('blindBtn').onclick = () => { if (blind) { blind = null; hear('A'); return blindUi(); } if (!D || A === B) return toast('Pick two different chips first.'); blind = { n: 0, right: 0, x: flip() }; $('loop').checked = true; start(0); blindUi(); };

/* ---------- pictures ---------- */
const isDark = () => matchMedia('(prefers-color-scheme: dark)').matches ? document.documentElement.dataset.theme !== 'light' : document.documentElement.dataset.theme === 'dark';
const cols = () => isDark() ? { a: [57, 135, 229], b: [217, 89, 38], mid: [48, 45, 41] } : { a: [42, 120, 214], b: [235, 104, 52], mid: [241, 238, 231] };
const yOf = f => { const E = x => Math.log10(1 + .00437 * x); return 100 * (1 - (E(f) - E(EDGE[0])) / (E(EDGE[NB]) - E(EDGE[0]))); };
function heat(id, fn) {
  const el = $(id), t = T(sel.test), f0 = frameAt(t.t0), n = frameAt(t.t1) - f0; el.innerHTML = '<canvas></canvas><div class="head"></div>' + (id === 'pD' ? [100, 1000, 8000] : [100, 8000]).map(f => `<span class="y" style="top:${yOf(f)}%">${f < 1000 ? f : f / 1000 + 'k'} Hz</span>`).join('');
  const c = el.firstChild, img = new ImageData(n, NB); c.width = n; c.height = NB; const C = cols();
  for (let x = 0; x < n; x++) for (let b = 0; b < NB; b++) { const [u, col] = fn((f0 + x) * NB + b, C), q = ((NB - 1 - b) * n + x) * 4; for (let k = 0; k < 3; k++) img.data[q + k] = C.mid[k] + (col[k] - C.mid[k]) * u; img.data[q + 3] = 255; }
  c.getContext('2d').putImageData(img, 0, 0);
  const at = e => { const r = el.getBoundingClientRect(), x = Math.max(0, Math.min(.999, (e.clientX - r.left) / r.width)), y = Math.max(0, Math.min(.999, (e.clientY - r.top) / r.height)); return [x, NB - 1 - Math.floor(y * NB)]; };
  el.onpointermove = e => { const [x, b] = at(e), k = (f0 + Math.floor(x * n)) * NB + b, d = D.D[k], tt = t.t0 + x * (t.t1 - t.t0), p = t.parts.find(p => tt < p.t1); tip(e, `${p.label}, near ${hz(MID[b])}\n${Math.abs(d) < 1 ? 'No difference you would hear' : `${d > 0 ? 'B' : 'A'} is ${Math.abs(d).toFixed(0)} dB louder`}`); };
  el.onpointerleave = () => $('tip').hidden = true;
  el.onclick = e => { if (blind) return; const s = at(e)[0] * (t.t1 - t.t0); if (sel.part != null) select(sel.test, null, false); start(s); };
}
function tip(e, text) { const t = $('tip'); t.style.whiteSpace = 'pre-line'; t.textContent = text; t.hidden = false; const w = t.offsetWidth; t.style.left = Math.max(6, Math.min(innerWidth - w - 6, e.clientX + 14)) + 'px'; t.style.top = Math.max(6, e.clientY - t.offsetHeight - 12) + 'px'; }
function draw() {
  if (!D) { for (const i of ['pD', 'pA', 'pB', 'ticks', 'c1', 'c2']) $(i).innerHTML = ''; return; }
  const a = chips.get(A), b = chips.get(B), C = cols(), t = T(sel.test);
  let pk = -200; for (let k = frameAt(t.t0) * NB; k < frameAt(t.t1) * NB; k++) pk = Math.max(pk, a.an.lev[k], b.an.lev[k] + D.gain);
  heat('pD', (k, c) => [Math.min(1, Math.abs(D.D[k]) / 15), D.D[k] > 0 ? c.b : c.a]);
  heat('pA', (k, c) => [Math.max(0, 1 + (a.an.lev[k] - pk) / 50), c.a]); heat('pB', (k, c) => [Math.max(0, Math.min(1, 1 + (b.an.lev[k] + D.gain - pk) / 50)), c.b]);
  const L = t.t1 - t.t0; $('ticks').innerHTML = t.parts.length > 6 ? t.parts.map((p, i) => i % 4 ? '' : `<span style="left:${(p.t0 - t.t0) / L * 100}%">${esc(p.label.replace('Filter at ', 'Set to '))}</span>`).join('') : t.parts.map(p => `<span style="left:${(p.t0 - t.t0) / L * 100}%;width:${(p.t1 - p.t0) / L * 100}%">${esc(p.label)}</span>`).join('');
  $('ramp').style.background = `linear-gradient(90deg,rgb(${C.a}),rgb(${C.mid}),rgb(${C.b}))`;
  $('lg1').innerHTML = $('lg2').innerHTML = `<span style="--c:var(--A)">A: ${esc(a.name)}</span><span style="--c:var(--B)">B: ${esc(b.name)}</span>`;
  const [s, e] = span(), f0 = frameAt(s), f1 = frameAt(e), pick = sel.part ?? 0, P = t.parts[pick];
  if (t.id === 'sweep') { title('Filter opening', 'Highest pitch each filter setting lets through. Higher is brighter.'); const M = [a.an.M.cut, b.an.M.cut]; plot('c1', M.map(m => m.map(p => [p.reg, p.hz])), { x: [0, 2047], xt: [0, 512, 1024, 1536, 2047], xf: String, y: [100, 20000], log: 1, yt: [100, 1000, 10000], yf: hz, xn: 'Setting ' }); }
  else if (['voices', 'waves', 'combined'].includes(t.id) && !(t.id === 'waves' && pick === 3)) {
    title('Wave shape: ' + P.label.toLowerCase(), 'Three cycles from the middle of the note.' + (sel.part == null ? ' Choose a part in the player to see another.' : ''));
    const n = Math.round(3 * SR / 220), i0 = Math.round((P.t0 + P.t1) / 2 * SR), ga = 1 / 32767, gb = 10 ** (D.gain / 20) / 32767; let best = -1e99, o = 0;
    for (let k = -201; k <= 201; k++) { let q = 0; for (let i = 0; i < n; i += 2) q += a.pcm[i0 + i] * b.pcm[i0 + i + k]; if (q > best) { best = q; o = k; } }
    const X = Array.from({ length: n }, (_, i) => [i / SR * 1000, a.pcm[i0 + i] * ga]), Y = X.map((p, i) => [p[0], b.pcm[i0 + i + o] * gb]), m = Math.max(.02, ...X.map(p => Math.abs(p[1])), ...Y.map(p => Math.abs(p[1])));
    plot('c1', [X, Y], { x: [0, n / SR * 1000], xt: [0, 4, 8, 12], xf: v => v + ' ms', y: [-m * 1.1, m * 1.1], yt: [0], yf: v => (v * 100 / m).toFixed(0) + '%', xn: '', xd: 1 });
  } else {
    title('Loudness over time', 'Overall level through the sound.'); const S = (c, g) => { const o = []; for (let f = f0; f < f1; f++) { let q = 0; for (let k = 0; k < NB; k++) q += 10 ** (c.an.lev[f * NB + k] / 10); o.push([(f - f0) * HOP / SR, Math.max(-90, dB(q) + g)]); } return o; }, sa = S(a, 0), sb = S(b, D.gain), all = [...sa, ...sb].map(p => p[1]), lo = Math.floor(Math.min(...all) / 10) * 10, hi = Math.ceil(Math.max(...all) / 10) * 10;
    plot('c1', [sa, sb], { x: [0, e - s], xt: ticksOf(e - s), xf: v => v + ' s', y: [lo, hi], yt: range(lo, hi, hi - lo > 40 ? 20 : 10), yf: v => v.toFixed(0) + ' dB', xn: '', xd: 2 });
  }
  const av = (c, g) => MID.map((f, k) => { let q = 0; for (let i = f0 + 2; i < f1 - 2; i++) q += 10 ** (c.an.lev[i * NB + k] / 10); return [f, dB(q / (f1 - f0 - 4)) + g]; }), sa = av(a, 0), sb = av(b, D.gain), top = Math.ceil(Math.max(...[...sa, ...sb].map(p => p[1])) / 10) * 10, cl = l => l.map(p => [p[0], Math.max(top - 60, p[1])]);
  plot('c2', [cl(sa), cl(sb)], { x: [45, 15000], logx: 1, xt: $('c2').clientWidth < 420 ? [100, 1000, 10000] : [100, 300, 1000, 3000, 10000], xf: v => v < 1000 ? v + ' Hz' : v / 1000 + ' kHz', y: [top - 60, top], yt: range(top - 60, top, 20), yf: v => v.toFixed(0) + ' dB', xn: 'Near ', xh: hz }); tick();
}
const range = (a, b, s) => { const o = []; for (let x = a; x <= b; x += s) o.push(x); return o; }, ticksOf = d => range(0, d, d > 4 ? 2 : d > 1.5 ? .5 : .2).map(x => +x.toFixed(1));
const title = (a, b) => { $('c1T').textContent = a; $('c1S').textContent = b; };
function plot(id, S, o) {
  const el = $(id), W = el.clientWidth || 600, H = 230, l = 62, r = 14, t = 14, b = 28, L = Math.log10;
  const X = v => l + (W - l - r) * (o.logx ? (L(v) - L(o.x[0])) / (L(o.x[1]) - L(o.x[0])) : (v - o.x[0]) / (o.x[1] - o.x[0])), Y = v => t + (H - t - b) * (1 - (o.log ? (L(v) - L(o.y[0])) / (L(o.y[1]) - L(o.y[0])) : (v - o.y[0]) / (o.y[1] - o.y[0])));
  el.setAttribute('viewBox', `0 0 ${W} ${H}`);
  el.innerHTML = o.yt.map(v => `<path class="g" d="M${l} ${Y(v)}H${W - r}"/><text x="${l - 8}" y="${Y(v) + 4}" text-anchor="end">${o.yf(v)}</text>`).join('') + o.xt.map(v => `<text x="${X(v)}" y="${H - 6}" text-anchor="${X(v) > W - 40 ? 'end' : X(v) < l + 10 ? 'start' : 'middle'}">${o.xf(v)}</text>`).join('') + S.map((s, i) => `<path class="l${'ab'[i]}" d="M${s.map(p => X(p[0]).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('L')}"/>`).join('') + '<path class="g x" stroke-width="1" d=""/>';
  el.onpointermove = e => { const px = e.clientX - el.getBoundingClientRect().left; let i = 0, bd = 1e9; S[0].forEach((p, k) => { const d = Math.abs(X(p[0]) - px); if (d < bd) { bd = d; i = k; } }); const p = S[0][i]; el.lastChild.setAttribute('d', `M${X(p[0])} ${t}V${H - b}`); tip(e, `${o.xn}${o.xh ? o.xh(p[0]) : o.xf(o.xd ? +p[0].toFixed(o.xd) : p[0])}\nA ${o.yf(p[1])}\nB ${o.yf(S[1][i][1])}`); };
  el.onpointerleave = () => { $('tip').hidden = true; el.lastChild.setAttribute('d', ''); };
}

/* ---------- catalogue view ---------- */
let catRun = 0;
async function catalogue() {
  const me = ++catRun, all = [...chips.values()], q = $('find').value.trim().toLowerCase(), r = ready();
  for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) if (!diffs.has(pairKey(r[i].id, r[j].id))) { pairDiff(r[i], r[j]); await new Promise(f => setTimeout(f)); if (me !== catRun) return; }
  const a = chips.get(A), s = $('sort').value, val = c => !c.an ? 1e9 : s === 'like' ? (a?.an && c !== a ? pairDiff(a, c) : -1) : s === 'cut' ? cutAt(c.an.M, 1024) : c.an.M.digi;
  const show = all.filter(c => !q || [c.name, c.model, c.marking, c.date, c.notes].join(' ').toLowerCase().includes(q)).sort((x, y) => s === 'name' ? x.name.localeCompare(y.name, undefined, { numeric: true }) : val(x) - val(y));
  $('list').innerHTML = show.map(c => {
    const o = c.an ? r.filter(x => x !== c).map(x => [pairDiff(c, x), x]).sort((x, y) => x[0] - y[0])[0] : null, d = c.an ? dead(c) : [], m = c.an?.M;
    return `<tr data-id="${esc(c.id)}"><td data-l="Chip"><span><b>${esc(c.name)}</b><br><span class="soft small">${esc([c.marking, c.date, c.demo ? 'simulated' : ''].filter(Boolean).join(', '))}</span></span></td><td data-l="Type">${esc(c.model)}</td>` + (m ? `<td data-l="Voices">${d.length ? 'Voice ' + d.join(', ') + ' dead' : 'All work'}</td><td class="n" data-l="Filter half way">${hz(cutAt(m, 1024))}</td><td class="n" data-l="Sampled drums">${m.digi.toFixed(0)} dB</td><td class="n" data-l="Hiss">${m.hiss.toFixed(0)} dB</td><td data-l="Most like">${o ? `${esc(o[1].name)}<br><span class="soft small">${o[0].toFixed(1)} dB apart</span>` : ''}</td>` : '<td colspan="5" data-l="">Preparing…</td>') + `<td data-l=""><span class="row" style="flex-wrap:nowrap;gap:6px"><button data-do="A">Use as A</button><button data-do="B">Use as B</button>${c.demo ? '' : '<button data-do="edit">Edit</button>'}</span></td></tr>`;
  }).join('') || `<tr><td colspan="8">${q ? 'No chip matches that search.' : 'No chips yet. Use Add a chip to bring in a recording.'}</td></tr>`;
  const C = cols(), mix = v => { const u = Math.min(1, v / 12); return `rgb(${C.mid.map((x, i) => Math.round(x + (C.a[i] - x) * u))})`; }, m = show.filter(c => c.an);
  $('matrix').innerHTML = m.length < 2 ? '<p>Add at least two chips to see this.</p>' : `<table class="mat"><thead><tr><th></th>${m.map((c, i) => `<th title="${esc(c.name)}">${i + 1}</th>`).join('')}</tr></thead><tbody>${m.map((x, i) => `<tr><th>${i + 1}. ${esc(x.name)}</th>${m.map((y, j) => j >= i ? '<td></td>' : `<td><button data-a="${esc(x.id)}" data-b="${esc(y.id)}" aria-label="${esc(x.name)} and ${esc(y.name)}: ${pairDiff(x, y).toFixed(1)} dB" style="background:${mix(pairDiff(x, y))};color:${pairDiff(x, y) > 6 || isDark() ? '#fff' : '#1d1a16'}">${pairDiff(x, y).toFixed(1)}</button></td>`).join('')}</tr>`).join('')}</tbody></table>`;
  $('demoBtn').textContent = kv.hideDemos ? 'Show the demo chips' : 'Hide the demo chips';
}
addEventListener('claude:export', e => { if (view === 'catalogue') e.detail.setRows('#list', ready().map(c => ({ Chip: c.name, Type: c.model, Marking: c.marking, Date: c.date, 'Filter half way': hz(cutAt(c.an.M, 1024)), Notes: c.notes }))); });
$('list').onclick = e => { const b = e.target.closest('[data-do]'); if (!b) return; const id = b.closest('tr').dataset.id, w = b.dataset.do; if (w === 'edit') return edit(chips.get(id)); if (blind) { blind = null; blindUi(); } if (w === 'A') A = id; else B = id; options(); compare(); toast(`${chips.get(id).name} is now ${w}.`); };
$('matrix').onclick = e => { const b = e.target.closest('[data-a]'); if (!b) return; if (blind) { blind = null; blindUi(); } A = b.dataset.b; B = b.dataset.a; options(); show('compare'); compare(); };
$('find').oninput = $('sort').onchange = catalogue;
$('demoBtn').onclick = async () => { kv.hideDemos = !kv.hideDemos; saveKv(); if (kv.hideDemos) { DEMOS.forEach(d => chips.delete(d.id)); D = null; stop(); arrived(); } else { catalogue(); await addDemos(); } catalogue(); };

/* ---------- add, edit, delete ---------- */
function edit(c) {
  editing = c; $('dlgT').textContent = c ? 'Edit chip' : 'Add a chip'; $('fileL').hidden = !!c; $('file').value = ''; $('dlgE').textContent = ''; $('del').hidden = !c; $('del').textContent = 'Delete chip'; $('save').disabled = false; $('save').textContent = 'Save';
  for (const k of ['name', 'date', 'marking', 'notes']) $('f-' + k).value = c?.[k] || ''; $('f-model').value = c?.model || '6581'; $('dlg').showModal();
}
$('add').onclick = () => edit(null); $('cancel').onclick = () => $('dlg').close();
$('file').onchange = () => { const f = $('file').files[0]; if (f && !$('f-name').value) $('f-name').value = f.name.replace(/\.[^.]+$/, '').slice(0, 60); };
async function decode(file) {
  const buf = await new OfflineAudioContext(1, 1, SR).decodeAudioData(await file.arrayBuffer()), o = new Float32Array(buf.length);
  for (let c = 0; c < buf.numberOfChannels; c++) { const d = buf.getChannelData(c); for (let i = 0; i < o.length; i++) o[i] += d[i] / buf.numberOfChannels; } return o;
}
$('form').onsubmit = async e => {
  e.preventDefault(); const meta = { name: $('f-name').value.trim(), model: $('f-model').value, date: $('f-date').value.trim(), marking: $('f-marking').value.trim(), notes: $('f-notes').value.trim() }, err = m => { $('dlgE').textContent = m; $('save').disabled = false; $('save').textContent = 'Save'; };
  if (!meta.name) return err('Give the chip a name.');
  let c = editing;
  if (c) Object.assign(c, meta);
  else {
    const f = $('file').files[0]; if (!f) return err('Choose a recording of the test run.');
    $('save').disabled = true; $('save').textContent = 'Checking…'; let x; try { x = await decode(f); } catch { return err('That file could not be read as audio.'); }
    const r = await run('imp', x); if (r.error) return err(r.error);
    c = { id: 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), added: Date.now(), ...meta, pcm: r.pcm, an: r.an }; chips.set(c.id, c); B = c.id === A ? B : c.id; if (r.clipped) toast('Saved, but the recording is clipped. Record it again at a lower level for a fair comparison.');
  }
  await saveChip(c); $('dlg').close(); options(); compare(); if (view === 'catalogue') catalogue();
};
$('del').onclick = async () => {
  if ($('del').textContent !== 'Really delete?') { $('del').textContent = 'Really delete?'; return; }
  const c = editing; chips.delete(c.id); for (const k of [...diffs.keys()]) if (k.split('|').includes(c.id)) diffs.delete(k); await tx('chips', 'readwrite', s => s.delete(c.id)).catch(saveFail); $('dlg').close(); D = null; stop(); arrived(); catalogue();
};

/* ---------- files ---------- */
const save = (name, blob) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9e4); };
if (framed) { document.querySelectorAll('.dl').forEach(b => b.disabled = true); $('noDl').hidden = false; }
$('regs').onclick = () => save('sid-test-run.csv', new Blob(['time_us,register,value\n' + RUN.writes.map(w => `${Math.round(w[0] * 1e6)},${w[1]},${w[2]}`).join('\n') + '\n'], { type: 'text/csv' }));
$('wav').onclick = () => { const c = chips.get(A); if (!c?.pcm) return; const h = new DataView(new ArrayBuffer(44)), s = (o, t) => [...t].forEach((x, i) => h.setUint8(o + i, x.charCodeAt())), n = c.pcm.length * 2; s(0, 'RIFF'); h.setUint32(4, 36 + n, true); s(8, 'WAVEfmt '); h.setUint32(16, 16, true); h.setUint16(20, 1, true); h.setUint16(22, 1, true); h.setUint32(24, SR, true); h.setUint32(28, SR * 2, true); h.setUint16(32, 2, true); h.setUint16(34, 16, true); s(36, 'data'); h.setUint32(40, n, true); save(c.name.replace(/[^\w -]/g, '') + '.wav', new Blob([h.buffer, c.pcm], { type: 'audio/wav' })); };
const b64 = p => { const u = new Uint8Array(p.buffer, p.byteOffset, p.byteLength); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); };
$('backup').onclick = () => { const own = [...chips.values()].filter(c => !c.demo), parts = ['{"app":"sid-chip-compare","version":1,"notes":' + JSON.stringify(kv.notes) + ',"blind":' + JSON.stringify(kv.blind) + ',"chips":[']; own.forEach((c, i) => parts.push((i ? ',' : '') + JSON.stringify({ id: c.id, name: c.name, model: c.model, marking: c.marking, date: c.date, notes: c.notes, added: c.added, pcm: b64(c.pcm) }))); parts.push(']}'); save('sid-chips-backup.json', new Blob(parts, { type: 'application/json' })); };
$('restore').onclick = () => $('restoreFile').click();
$('restoreFile').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return; let j; try { j = JSON.parse(await f.text()); if (j.app !== 'sid-chip-compare' || !Array.isArray(j.chips)) throw 0; } catch { return toast('That is not a backup from this app.'); }
  let n = 0, bad = 0;
  for (const x of j.chips) { try { const u = Uint8Array.from(atob(x.pcm), c => c.charCodeAt(0)), pcm = new Int16Array(u.buffer); if (pcm.length !== RUN_LEN || !/^c\w+$/.test(x.id)) throw 0; const c = { id: x.id, added: +x.added || 0, pcm }; for (const k of ['name', 'model', 'marking', 'date', 'notes']) c[k] = String(x[k] ?? '').slice(0, 2000); c.an = (await run('an', pcm)).an; chips.set(c.id, c); for (const k of [...diffs.keys()]) if (k.split('|').includes(c.id)) diffs.delete(k); await saveChip(c); n++; } catch { bad++; } }
  const obj = x => x && typeof x === 'object' ? x : {}; for (const [k, v] of Object.entries(obj(j.notes))) kv.notes[k] ??= String(v); for (const [k, v] of Object.entries(obj(j.blind))) if (Array.isArray(v)) kv.blind[k] ??= v; saveKv(); options(); arrived(); compare(); catalogue(); toast(`Restored ${n} chip${n === 1 ? '' : 's'}${bad ? `, ${bad} could not be read` : ''}.`);
};

/* ---------- wiring ---------- */
function show(v) { view = v; for (const x of ['compare', 'catalogue', 'sounds']) { $('v-' + x).hidden = x !== v; $('t-' + x).setAttribute('aria-selected', x === v); } if (v !== 'compare') { if (blind) { blind = null; blindUi(); } stop(); } if (v === 'compare') draw(); if (v === 'catalogue') catalogue(); if (location.hash.slice(1) !== v) try { history.replaceState(null, '', '#' + v); } catch { } }
for (const x of ['compare', 'catalogue', 'sounds']) $('t-' + x).onclick = () => show(x);
addEventListener('hashchange', () => { const h = location.hash.slice(1); if (['compare', 'catalogue', 'sounds'].includes(h)) show(h); });
$('selA').onchange = e => { A = e.target.value; compare(); }; $('selB').onchange = e => { B = e.target.value; compare(); };
$('swap').onclick = () => { [A, B] = [B, A]; options(); compare(); };
$('play').onclick = () => { if (playing) { stop(); tick(); } else start(offset); };
$('hearA').onclick = () => hear('A'); $('hearB').onclick = () => hear('B');
$('loop').onchange = () => { if (playing) start(pos()); }; $('match').onchange = () => compare();
$('part').onchange = e => select(sel.test, e.target.value === '' ? null : +e.target.value);
$('hear').onclick = $('sounds').onclick = e => { const b = e.target.closest('[data-test]'); if (b) select(b.dataset.test, b.dataset.part ? +b.dataset.part : null); };
$('note').oninput = e => { const k = pairKey(A, B); if (e.target.value) kv.notes[k] = e.target.value; else delete kv.notes[k]; clearTimeout(saveKv.t); saveKv.t = setTimeout(saveKv, 400); };
addEventListener('keydown', e => { if (view !== 'compare' || $('dlg').open || e.ctrlKey || e.metaKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) && e.target.type !== 'checkbox') return; const k = e.key.toLowerCase(); if (k === ' ' && e.target.tagName !== 'BUTTON') { e.preventDefault(); $('play').click(); } else if (k === 'a') hear('A'); else if (k === 'b') hear('B'); else if (k === 'x' && blind) hear('X'); });
let rz; const ro = new ResizeObserver(() => { clearTimeout(rz); rz = setTimeout(() => view === 'compare' && draw(), 120); }); ro.observe(document.querySelector('main'));
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => show(view)); const mo = new MutationObserver(() => show(view)); mo.observe(document.documentElement, { attributeFilter: ['data-theme'] });
$('runLen').textContent = Math.round(RUN.dur); $('runList').innerHTML = TESTS.map(t => `<tr><td><b>${t.name}</b><br><span class="soft small">${t.hear}</span></td><td class="n">${(t.t1 - t.t0).toFixed(1)} s</td></tr>`).join('');

(async () => {
  try { [A, B] = JSON.parse(localStorage.sidLast); } catch { }
  const h = location.hash.slice(1); show(['compare', 'catalogue', 'sounds'].includes(h) ? h : 'compare');
  db = await openDb(); let own = []; try { kv = { ...kv, ...(await tx('kv', 'readonly', s => s.get('kv'))) }; own = await tx('chips', 'readonly', s => s.getAll()) || []; } catch { }
  own.forEach(c => chips.set(c.id, c)); if (!kv.hideDemos) DEMOS.forEach(d => chips.set(d.id, { ...d, demo: true }));
  arrived(); await Promise.all([...own.map(async c => { c.an = (await run('an', c.pcm)).an; arrived(); }), kv.hideDemos ? 0 : addDemos()]);
  if (!db && !framed) toast('This browser is blocking storage, so added chips will not be kept.');
})();
}
