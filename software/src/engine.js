// Test run, SID simulator and listening analysis. No DOM in this file, so it also runs in Node.
const SR = 44100, CLOCK = 985248;

/* ---------- The test run: one fixed list of SID register writes ---------- */
// Every chip plays exactly this list. The tester firmware should play it too (see "Test sounds" in the app).
function buildRun() {
  const w = [], tests = [];
  let t = 0.2;
  const put = (at, reg, val) => w.push([at, reg, val & 255]);
  const freq = (at, v, hz) => { const f = Math.min(65535, Math.round(hz * 16777216 / CLOCK)); put(at, v * 7, f); put(at, v * 7 + 1, f >> 8); };
  const pw = (at, v, x) => { put(at, v * 7 + 2, x); put(at, v * 7 + 3, x >> 8); };
  const ctl = (at, v, x) => put(at, v * 7 + 4, x);
  const adsr = (at, v, ad, sr) => { put(at, v * 7 + 5, ad); put(at, v * 7 + 6, sr); };
  const cut = (at, c) => { c = Math.max(0, Math.min(2047, Math.round(c))); put(at, 21, c & 7); put(at, 22, c >> 3); };
  const res = (at, r, route) => put(at, 23, r << 4 | route);
  const mode = (at, m, vol = 15) => put(at, 24, m | vol);
  const reset = at => { for (let r = 0; r < 24; r++) put(at, r, 0); mode(at, 0); };
  const TRI = 16, SAW = 32, PUL = 64, NOI = 128;
  const test = (id, name, hear, fn) => {
    reset(t); t += 0.06;
    const T = { id, name, hear, t0: t, parts: [] };
    const part = (label, dur, f) => { T.parts.push({ label, t0: t, t1: t + dur }); f(t, dur); t += dur; };
    fn(part); T.t1 = t; tests.push(T);
  };
  const tone = (at, dur, v, wave, hz, width = 2048) => { freq(at, v, hz); pw(at, v, width); adsr(at, v, 0, 0xf0); ctl(at, v, wave | 1); ctl(at + dur - 0.02, v, wave); };

  // Start marker: 1 kHz on all three voices, so one dead voice cannot hide it.
  reset(0);
  const marker = t;
  for (const [a, d] of [[0, .1], [.2, .1], [.4, .3]]) for (let v = 0; v < 3; v++) {
    freq(marker, v, 1000); pw(marker, v, 2048); adsr(marker, v, 0, 0xf0); ctl(marker + a, v, PUL | 1); ctl(marker + a + d, v, PUL);
  }
  t += 0.9;

  test('voices', 'Each voice alone', 'Dead or weak voices', p => {
    for (let v = 0; v < 3; v++) p('Voice ' + (v + 1), .6, (a, d) => tone(a, d, v, SAW, 220));
  });
  test('waves', 'Basic waveforms', 'Tone of the plain sounds', p => {
    for (const [n, x] of [['Triangle', TRI], ['Sawtooth', SAW], ['Pulse', PUL], ['Noise', NOI]]) p(n, .6, (a, d) => tone(a, d, 0, x, x === NOI ? 1500 : 220));
  });
  test('combined', 'Combined waveforms', 'Two waveforms switched on together, where chips vary a lot', p => {
    for (const [n, x] of [['Triangle + sawtooth', TRI | SAW], ['Triangle + pulse', TRI | PUL], ['Sawtooth + pulse', SAW | PUL], ['All three', TRI | SAW | PUL]]) p(n, .6, (a, d) => tone(a, d, 0, x, 220));
  });
  test('envelope', 'Notes starting and fading', 'Plucks, swells and fade-outs', p => {
    p('Pluck', .8, a => { freq(a, 0, 330); adsr(a, 0, 0x08, 0x00); ctl(a, 0, TRI | 1); });
    p('Swell', .9, a => { ctl(a, 0, TRI); freq(a, 0, 220); adsr(a, 0, 0x90, 0xf6); ctl(a + .02, 0, SAW | 1); ctl(a + .6, 0, SAW); });
    p('Long fade', 1.1, a => { freq(a, 0, 440); adsr(a, 0, 0x00, 0xf9); ctl(a, 0, TRI | 1); ctl(a + .15, 0, TRI); });
  });
  test('sweep', 'Filter opening on noise', 'How dull or bright each filter setting is', p => {
    const on = a => { freq(a, 0, 3995); adsr(a, 0, 0, 0xf0); ctl(a, 0, NOI | 1); };
    p('Filter off', .4, a => on(a));
    for (let i = 1; i <= 12; i++) p('Filter at ' + Math.round(i * 2047 / 12), .3, a => { cut(a, i * 2047 / 12); res(a, 0, 1); mode(a, 16); });
    p('Full resonance at 1024', .5, a => { cut(a, 1024); res(a, 15, 1); });
  });
  test('squelch', 'Resonant bass sweep', 'The classic SID squelch', p => {
    p('Up and down', 3, (a, d) => {
      for (let v = 0; v < 2; v++) { freq(a, v, v ? 110.6 : 55); adsr(a, v, 0, 0xf0); ctl(a, v, SAW | 1); }
      res(a, 15, 3); mode(a, 16);
      for (let x = 0; x < d - .02; x += .02) cut(a + x, 200 + 1700 * (1 - Math.abs(2 * x / d - 1)));
    });
  });
  test('modes', 'Band-pass and high-pass', 'Thin, nasal filter sounds', p => {
    for (const [n, m] of [['Band-pass', 32], ['High-pass', 64]]) p(n, 1.2, (a, d) => {
      freq(a, 0, 110); adsr(a, 0, 0, 0xf0); ctl(a, 0, SAW | 1); res(a, 8, 1); mode(a, m);
      for (let x = 0; x < d - .02; x += .02) cut(a + x, 300 + 1500 * x / d);
    });
  });
  test('drive', 'Loud chord through the filter', 'Growl and distortion', p => {
    p('Chord', 1.8, (a, d) => {
      [110, 164.8, 220].forEach((hz, v) => { freq(a, v, hz); pw(a, v, 1500 + 300 * v); adsr(a, v, 0, 0xf0); ctl(a, v, (v === 1 ? SAW : PUL) | 1); });
      res(a, 10, 7); mode(a, 16);
      for (let x = 0; x < d - .02; x += .02) cut(a + x, 1100 + 500 * Math.sin(x * 7));
    });
  });
  test('digi', 'Sampled drums', 'Samples played through the volume register', p => {
    p('Drums', 1.2, (a, d) => {
      let s = 7, last = -1;
      for (let i = 0; i < d * 6000 - 60; i++) {
        const x = i / 6000, hit = x % .3, n = Math.floor(x / .3) % 2;
        s = (s * 1103515245 + 12345) & 0x7fffffff;
        const y = n ? (s / 0x7fffffff * 2 - 1) * Math.exp(-hit * 18) : Math.sin(2 * Math.PI * (60 * hit + 6 * (1 - Math.exp(-hit * 30)))) * Math.exp(-hit * 9);
        const q = Math.max(0, Math.min(15, Math.round(7.5 + 7.4 * y)));
        if (q !== last) mode(a + x, 0, last = q);
      }
      mode(a + d - .005, 0);
    });
  });
  test('silence', 'Silence', 'Hiss and leakage', p => {
    p('Nothing playing', 1, a => { for (let v = 0; v < 3; v++) { freq(a, v, 440 * (v + 1)); ctl(a, v, SAW); } });
  });
  test('tune', 'Short tune', 'Everything working together', p => {
    p('Tune', 8, (a, d) => {
      const hz = n => 440 * 2 ** ((n - 69) / 12), roots = [45, 41, 36, 43], chords = [[69, 72, 76], [69, 72, 77], [67, 72, 76], [67, 71, 74]];
      adsr(a, 0, 0x08, 0x26); adsr(a, 1, 0x09, 0xa6); res(a, 11, 3); mode(a, 16);
      for (let f = 0; f < d * 50 - 2; f++) {
        const at = a + f / 50, bar = Math.floor(f / 50) % 4, step = Math.floor(f / 6), in6 = f % 6;
        const arp = chords[bar][f % 3] + (step % 4 === 3 ? 12 : 0);
        freq(at, 0, hz(arp)); pw(at, 0, 2048 + 1500 * Math.sin(f / 22));
        if (f % 12 === 0) ctl(at, 0, PUL | 1); if (f % 12 === 9) ctl(at, 0, PUL);
        if (in6 === 0) { freq(at, 1, hz(roots[bar] + (step % 2 ? 12 : 0))); ctl(at, 1, SAW | 1); } if (in6 === 4) ctl(at, 1, SAW);
        cut(at, 700 + 700 * (1 - Math.cos(f / 64)) / 2 + (5 - in6) * 90);
        const beat = f % 25;
        if (beat === 0) { adsr(at, 2, 0x06, 0); ctl(at, 2, PUL | 1); pw(at, 2, 2048); freq(at, 2, 180); }
        else if (beat < 5) freq(at, 2, 180 - beat * 30);
        else if (beat === 5) ctl(at, 2, PUL);
        else if (beat === 12) { adsr(at, 2, 0x07, 0); ctl(at, 2, NOI | 1); freq(at, 2, 2600); }
        else if (beat === 17) ctl(at, 2, NOI);
      }
    });
  });
  reset(t); t += 0.2;
  w.forEach((x, i) => x.push(i)); w.sort((a, b) => a[0] - b[0] || a[3] - b[3]); w.forEach(x => x.pop());
  return { writes: w, tests, marker, dur: t };
}
const RUN = buildRun(), RUN_LEN = Math.ceil(RUN.dur * SR);

/* ---------- Simulated SID: simplified, for demonstration only ---------- */
const RATE = [9, 32, 63, 95, 149, 220, 267, 313, 392, 977, 1954, 3126, 3907, 11720, 19532, 31251];
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function cutoffOf(c, reg) {
  if (c.type === '8580') return 30 + reg / 2047 * c.fHi;
  const s = x => 1 / (1 + Math.exp(-(x - c.fMid) / c.fWid));
  return c.fLo * (c.fHi / c.fLo) ** ((s(reg) - s(0)) / (s(2047) - s(0)));
}
let FIR;
function simulate(c, seed = 1) {
  const OS = 4, FS = SR * OS, cyc = CLOCK / FS, N = RUN_LEN * OS, raw = new Float32Array(N), R = new Uint8Array(32), rnd = rng(seed);
  const V = [0, 1, 2].map(() => ({ ph: 0, f: 0, pw: 0, ctl: 0, env: 0, st: 2, cnt: 0, ex: 0, lf: (0x7ffff8 ^ seed * 7919) & 0x7fffff | 1, nz: 0 }));
  let s1 = 0, s2 = 0, hx = 0, hy = 0, lp = 0, e = 0, g0 = 0, k = 1.4, first = true;
  const W = RUN.writes, hpA = Math.exp(-2 * Math.PI * 16 / FS), lpA = 1 - Math.exp(-2 * Math.PI * c.top / FS);
  for (let i = 0; i < N; i++) {
    while (e < W.length && W[e][0] * FS <= i) {
      const r = W[e][1], x = W[e][2]; e++; R[r] = x;
      if (r < 21) {
        const v = V[r / 7 | 0], q = r % 7, b = r - q;
        if (q < 2) v.f = R[b] | R[b + 1] << 8; else if (q < 4) v.pw = (R[b + 2] | R[b + 3] << 8) & 4095;
        else if (q === 4) { if ((x & 1) && !(v.ctl & 1)) { v.st = 0; } if (!(x & 1) && (v.ctl & 1)) v.st = 2; v.ctl = x; }
      } else if (r < 24) { g0 = Math.PI * Math.min(20000, cutoffOf(c, R[21] & 7 | R[22] << 3)) / FS; k = 1 / (0.707 + (R[23] >> 4) / 15 * c.res); }
    }
    let fin = 0, dir = 0;
    for (let n = 0; n < 3; n++) {
      const v = V[n], b = n * 7, old = v.ph;
      v.ph = old + v.f * cyc; if (v.ph >= 16777216) v.ph -= 16777216;
      const p = v.ph | 0;
      // envelope
      const atk = R[b + 5] >> 4, dec = R[b + 5] & 15, sus = (R[b + 6] >> 4) * 17, rel = R[b + 6] & 15;
      v.cnt += cyc; const per = RATE[v.st === 0 ? atk : v.st === 1 ? dec : rel];
      if (v.cnt >= per) {
        v.cnt -= per; if (v.cnt >= per) v.cnt = 0;
        if (v.st === 0) { if (++v.env >= 255) { v.env = 255; v.st = 1; } }
        else { const E = v.env, d = E > 93 ? 1 : E > 54 ? 2 : E > 26 ? 4 : E > 14 ? 8 : E > 6 ? 16 : 30; if (++v.ex >= d) { v.ex = 0; if (E > (v.st === 1 ? sus : 0)) v.env--; } }
      }
      const wv = v.ctl >> 4;
      if (wv & 8) { // noise register is clocked when oscillator bit 19 rises
        let steps = Math.floor((old + v.f * cyc + 524288) / 1048576) - Math.floor((old + 524288) / 1048576);
        while (steps-- > 0) v.lf = (v.lf << 1 | (v.lf >> 22 ^ v.lf >> 17) & 1) & 0x7fffff;
        const L = v.lf; v.nz = (L >> 20 & 1) << 11 | (L >> 18 & 1) << 10 | (L >> 14 & 1) << 9 | (L >> 11 & 1) << 8 | (L >> 9 & 1) << 7 | (L >> 5 & 1) << 6 | (L >> 2 & 1) << 5 | (L & 1) << 4;
      }
      if (!v.env && !c.leak) continue;
      let o = 4095, cnt = 0;
      if (wv & 1) { o &= (p & 0x800000 ? ~p : p) >> 11 & 4095; cnt++; }
      if (wv & 2) { o &= p >> 12; cnt++; }
      if (wv & 4) { o &= (p >> 12) >= v.pw ? 4095 : 0; cnt++; }
      if (wv & 8) { o = v.nz; cnt = 1; }
      if (!cnt) continue;
      if (cnt > 1) o = 4095 * c.combGain * (o / 4095) ** c.comb;
      const y = (o - 2048 + c.wdc) / 2048 * (v.env / 255 + c.leak) * c.vg[n];
      if (R[23] >> n & 1) fin += y; else dir += y;
    }
    const m = R[24];
    let out = dir;
    if (m & 0x70 || R[23] & 7) {
      const g = g0 * (1 + c.fdist * Math.max(-.8, Math.min(1.5, s1))), a1 = 1 / (1 + g * (g + k)), v3 = Math.tanh(fin * c.drive) / c.drive - s2;
      const v1 = a1 * s1 + a1 * g * v3, v2 = s2 + g * v1, hp = fin - k * v1 - v2;
      s1 = 2 * v1 - s1; s2 = 2 * v2 - s2;
      s1 = Math.max(-c.clip, Math.min(c.clip, s1));
      if (m & 16) out += v2; if (m & 32) out += v1; if (m & 64) out += hp;
    }
    out = (out + c.dc) * (m & 15) / 15 * .2;
    if (first) { hx = out; first = false; }
    hy = hpA * (hy + out - hx); hx = out;
    lp += lpA * (hy - lp);
    raw[i] = lp + (rnd() - .5) * 1.4 * c.hiss;
  }
  // decimate 4:1
  const T = 48;
  if (!FIR) { FIR = new Float32Array(T); let s = 0; for (let i = 0; i < T; i++) { const x = i - (T - 1) / 2, a = Math.PI * x * .225; FIR[i] = Math.sin(a) / a * (.54 - .46 * Math.cos(2 * Math.PI * i / (T - 1))); s += FIR[i]; } for (let i = 0; i < T; i++) FIR[i] /= s; }
  const outp = new Float32Array(RUN_LEN);
  for (let i = 0; i < RUN_LEN; i++) { let s = 0; const b = i * OS - T / 2; if (b >= 0 && b + T < N) for (let j = 0; j < T; j++) s += raw[b + j] * FIR[j]; outp[i] = s; }
  return outp;
}
const S6581 = { type: '6581', fLo: 210, fHi: 13000, fMid: 1150, fWid: 190, res: 1.0, fdist: .35, drive: .5, clip: 1.6, comb: 2.6, combGain: .55, wdc: 220, dc: 1.6, hiss: .0022, leak: .0012, top: 15000, vg: [1, 1, 1] };
const S8580 = { type: '8580', fLo: 30, fHi: 12500, fMid: 0, fWid: 1, res: 2.2, fdist: 0, drive: .08, clip: 4, comb: 1.15, combGain: .95, wdc: 0, dc: .08, hiss: .0006, leak: .0001, top: 19000, vg: [1, 1, 1] };
const DEMOS = [
  { id: 'demo1', name: 'Demo 1, typical 6581', model: '6581', marking: '6581R4AR', date: '2286', sim: S6581 },
  { id: 'demo2', name: 'Demo 2, dark filter', model: '6581', marking: '6581R3', date: '4884', sim: { ...S6581, fMid: 1480, fWid: 170, fHi: 9000, combGain: .4, comb: 3.2, dc: 1.9, hiss: .003 } },
  { id: 'demo3', name: 'Demo 3, bright filter', model: '6581', marking: '6581R4', date: '1186', sim: { ...S6581, fMid: 880, fWid: 200, fHi: 16500, combGain: .65, dc: 1.35 } },
  { id: 'demo4', name: 'Demo 4, typical 8580', model: '8580', marking: '8580R5', date: '3390', sim: S8580 },
  { id: 'demo5', name: 'Demo 5, near twin of demo 4', model: '8580', marking: '8580R5', date: '1892', sim: { ...S8580, fHi: 12000, combGain: .93, hiss: .0007 } },
  { id: 'demo6', name: 'Demo 6, voice 3 dead', model: '6581', marking: '6581', date: '0983', sim: { ...S6581, fMid: 1240, dc: 1.75, vg: [1, .97, 0] } },
];

/* ---------- Analysis ---------- */
const TW = new Map();
function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
  for (let len = 2; len <= n; len <<= 1) {
    const h = len >> 1, a = -2 * Math.PI / len;
    let tw = TW.get(len); if (!tw) { TW.set(len, tw = new Float64Array(len)); for (let k = 0; k < h; k++) { tw[2 * k] = Math.cos(a * k); tw[2 * k + 1] = Math.sin(a * k); } }
    for (let i = 0; i < n; i += len) for (let k = 0; k < h; k++) { const p = i + k, q = p + h, c = tw[2 * k], s = tw[2 * k + 1], xr = re[q] * c - im[q] * s, xi = re[q] * s + im[q] * c; re[q] = re[p] - xr; im[q] = im[p] - xi; re[p] += xr; im[p] += xi; }
  }
}
// B-weighting: how the ear weighs pitch at normal music level
const earWeight = f => 20 * Math.log10(148693636 * f ** 3 / ((f * f + 424.36) * Math.sqrt(f * f + 25122.25) * (f * f + 148693636))) + .17;
// 36 bands evenly spaced on the ear's own frequency scale (ERB), 45 Hz to 15 kHz
const NB = 36, FFTN = 2048, HOP = 512;
const EDGE = (() => { const E = f => 21.4 * Math.log10(1 + .00437 * f), a = E(45), b = E(15000); return Array.from({ length: NB + 1 }, (_, i) => (10 ** ((a + (b - a) * i / NB) / 21.4) - 1) / .00437); })();
const MID = Array.from({ length: NB }, (_, i) => Math.sqrt(EDGE[i] * EDGE[i + 1]));
const HANN = Float64Array.from({ length: FFTN }, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / FFTN));
function powerSpec(x, at) {
  const re = new Float64Array(FFTN), im = new Float64Array(FFTN), P = new Float64Array(FFTN / 2);
  for (let i = 0; i < FFTN; i++) re[i] = (x[at + i] || 0) * HANN[i];
  fft(re, im); for (let i = 0; i < P.length; i++) P[i] = (re[i] ** 2 + im[i] ** 2) * 16 / (3 * FFTN * FFTN); // sum of P = mean square
  return P;
}
// each band gets its share of every FFT bin, so narrow low bands are never empty
const BINS = MID.map((f, b) => { const hz = SR / FFTN, l = []; for (let k = 1; k < FFTN / 2; k++) { const o = Math.min(EDGE[b + 1], (k + .5) * hz) - Math.max(EDGE[b], (k - .5) * hz); if (o > 0) l.push(k, o / hz * 10 ** (earWeight(k * hz) / 10)); } return l; });
const bandPow = P => { const o = new Float64Array(NB); for (let b = 0; b < NB; b++) { const l = BINS[b]; let s = 0; for (let i = 0; i < l.length; i += 2) s += P[l[i]] * l[i + 1]; o[b] = s; } return o; };
const dB = p => 10 * Math.log10(p + 1e-12);
const frameAt = t => Math.round(t * SR / HOP);

function analyse(pcm) {
  const F = Math.ceil(pcm.length / HOP), pow = new Float32Array(F * NB), lev = new Float32Array(F * NB);
  for (let f = 0; f < F; f++) pow.set(bandPow(powerSpec(pcm, f * HOP - FFTN / 2)), f * NB);
  // average over about 80 ms, roughly how the ear blurs time
  for (let f = 0; f < F; f++) for (let b = 0; b < NB; b++) { let s = 0, n = 0; for (let d = -3; d <= 3; d++) if (f + d >= 0 && f + d < F) { s += pow[(f + d) * NB + b]; n++; } lev[f * NB + b] = dB(s / n); }
  // noise is random, so two takes of one chip never match moment by moment: use each steady noise part's average
  for (const t of RUN.tests) t.parts.forEach((p, i) => {
    if (!(t.id === 'sweep' || t.id === 'silence' || (t.id === 'waves' && i === 3))) return;
    const a = frameAt(p.t0) + 3, z = frameAt(p.t1) - 3;
    for (let b = 0; b < NB; b++) { let s = 0; for (let f = a; f < z; f++) s += pow[f * NB + b]; s = dB(s / (z - a)); for (let f = a - 3; f < z + 3; f++) lev[f * NB + b] = s; }
  });
  const T = Object.fromEntries(RUN.tests.map(t => [t.id, t]));
  const mean = p => { const o = new Float64Array(NB), a = frameAt(p.t0 + .06), z = Math.max(a + 1, frameAt(p.t1 - .06)); for (let f = a; f < z; f++) for (let b = 0; b < NB; b++) o[b] += pow[f * NB + b] / (z - a); return o; };
  const lvl = p => dB(mean(p).reduce((a, b) => a + b, 0));
  const saw = lvl(T.waves.parts[1]), M = { saw };
  M.voices = T.voices.parts.map(lvl);
  M.comb = T.combined.parts.map(p => lvl(p) - saw);
  M.digi = lvl(T.digi.parts[0]) - saw;
  M.hiss = lvl(T.silence.parts[0]) - saw;
  // filter: fit a two-pole low-pass to (filtered noise / unfiltered noise)
  const sp = T.sweep.parts, open = mean(sp[0]);
  M.cut = sp.slice(1, 13).map((p, i) => {
    const m = mean(p), r = Array.from(m, (x, b) => dB(x) - dB(open[b]));
    let best = 1e9, fc = 0, bestG = 0;
    for (let f = 80; f < 20000; f *= 1.03) {
      const h = MID.map(x => -dB(1 + (x / f) ** 4)); let g = 0, wt = 0, er = 0;
      for (let b = 3; b < NB; b++) if (r[b] > -30) { const w = h[b] > -25 ? 1 : .15; g += (r[b] - h[b]) * w; wt += w; } g /= wt || 1;
      for (let b = 3; b < NB; b++) if (r[b] > -30) er += Math.min(100, (r[b] - g - h[b]) ** 2);
      if (er < best) { best = er; fc = f; bestG = g; }
    }
    return { reg: Math.round((i + 1) * 2047 / 12), hz: fc };
  });
  // resonance: how far it lifts the sound above the same filter setting without resonance
  { const on = mean(sp[13]), off = mean(sp[6]), r = Array.from(on, (x, b) => dB(x) - dB(off[b])); M.res = -99; for (let b = 3; b < NB - 1; b++) if (dB(open[b]) - dB(off[b]) < 20) M.res = Math.max(M.res, (r[b - 1] + r[b] + r[b + 1]) / 3); }
  return { F, lev, M };
}
const cutAt = (M, reg) => { const c = M.cut; let i = c.findIndex(x => x.reg >= reg); if (i < 1) i = 1; const a = c[i - 1], b = c[i], u = (reg - a.reg) / (b.reg - a.reg); return a.hz * (b.hz / a.hz) ** u; };

const FLOOR = -84, MASK = 45;
// Loudness match: the gain that puts the two chips at the same typical level.
function matchGain(a, b) {
  const d = []; for (const t of RUN.tests) { if (t.id === 'silence' || t.id === 'digi') continue; for (let f = frameAt(t.t0 + .05); f < frameAt(t.t1 - .05); f += 4) { let x = 0, y = 0; for (let k = 0; k < NB; k++) { x += 10 ** (a.lev[f * NB + k] / 10); y += 10 ** (b.lev[f * NB + k] / 10); } if (dB(x) > -45 && dB(y) > -45) d.push(dB(x) - dB(y)); } }
  d.sort((p, q) => p - q); return d.length ? d[d.length >> 1] : 0;
}
// Difference B minus A in dB per moment and band, ignoring what is too quiet or masked to hear.
function difference(a, b, match = true) {
  const gain = match ? matchGain(a, b) : 0, F = Math.min(a.F, b.F), D = new Float32Array(F * NB), W = new Float32Array(F * NB);
  for (let f = 0; f < F; f++) {
    let pk = -200; for (let k = f * NB; k < (f + 1) * NB; k++) pk = Math.max(pk, a.lev[k], b.lev[k] + gain);
    const fl = Math.max(FLOOR, pk - MASK);
    for (let k = f * NB; k < (f + 1) * NB; k++) { const x = Math.max(fl, a.lev[k]), y = Math.max(fl, b.lev[k] + gain); D[k] = y - x; W[k] = 2 ** ((Math.max(x, y) - pk) / 10) * 2 ** ((pk + 20) / 20); }
  }
  const score = (t0, t1) => { let s = 0, w = 0; for (let k = frameAt(t0) * NB; k < Math.min(F, frameAt(t1)) * NB; k++) { s += W[k] * Math.min(24, Math.abs(D[k])) ** 2; w += W[k]; } return w ? Math.sqrt(s / w) : 0; };
  const tests = RUN.tests.map(t => ({ id: t.id, score: score(t.t0, t.t1), parts: t.parts.map(p => score(p.t0 + .04, p.t1)) }));
  const overall = Math.sqrt(tests.reduce((s, t) => s + t.score ** 2, 0) / tests.length);
  const region = (t0, t1, lo, hi) => { let s = 0, w = 0; for (let f = frameAt(t0); f < Math.min(F, frameAt(t1)); f++) for (let k = 0; k < NB; k++) if (MID[k] >= lo && MID[k] < hi) { const q = f * NB + k; s += W[q] * D[q]; w += W[q]; } return w ? s / w : 0; };
  return { gain, F, D, tests, overall, region };
}
const WORDS = [[1.5, 'Hard to hear'], [3, 'Slight'], [6, 'Clear'], [1e9, 'Obvious']];
const word = s => WORDS.find(x => s < x[0])[1];

/* Plain-language findings, biggest first */
function findings(A, B, d, nA, nB) {
  const a = A.M, b = B.M, out = [], T = id => RUN.tests.find(t => t.id === id), add = (size, text, test, part) => out.push({ size, text, test, part });
  const n = x => Math.abs(x).toFixed(0), hz = x => x >= 1000 ? (x / 1000).toFixed(1) + ' kHz' : Math.round(x / 10) * 10 + ' Hz';
  a.voices.forEach((_, i) => {
    const top = m => Math.max(...m.voices), da = top(a) - a.voices[i] > 25, db = top(b) - b.voices[i] > 25;
    if (da !== db) add(50, `Voice ${i + 1} is dead on ${da ? nA : nB}, so any part it plays goes missing.`, 'voices', i);
    else if (!da) { const x = (b.voices[i] - top(b)) - (a.voices[i] - top(a)); if (Math.abs(x) > 1.5) add(Math.abs(x), `Voice ${i + 1} is ${n(x)} dB ${x > 0 ? 'stronger' : 'weaker'} on ${nB}, compared with its other voices.`, 'voices', i); }
  });
  const ca = cutAt(a, 1024), cb = cutAt(b, 1024), oct = Math.log2(cb / ca);
  if (Math.abs(oct) > .15) add(Math.abs(oct) * 6, `Filtered sounds are ${oct < 0 ? 'duller' : 'brighter'} on ${nB}. Half way up, its filter lets through up to ${hz(cb)}, against ${hz(ca)} on ${nA}.`, 'sweep', 6);
  const r = b.res - a.res; if (Math.abs(r) > 2.5) add(Math.abs(r), `Resonance is ${r > 0 ? 'sharper' : 'softer'} on ${nB}, so sweeps squelch ${r > 0 ? 'more' : 'less'}.`, 'squelch');
  const g = b.digi - a.digi; if (Math.abs(g) > 1.5) add(Math.abs(g), `Sampled drums are ${n(g)} dB ${g > 0 ? 'louder' : 'quieter'} on ${nB}.`, 'digi');
  let ci = 0, cd = 0; a.comb.forEach((x, i) => { const q = Math.max(-45, b.comb[i]) - Math.max(-45, x); if (Math.abs(q) > Math.abs(cd)) { cd = q; ci = i; } });
  if (Math.abs(cd) > 1.5) add(Math.min(20, Math.abs(cd)), `${ci === 3 ? 'Triangle, sawtooth and pulse' : T('combined').parts[ci].label} played together is ${n(cd)} dB ${cd > 0 ? 'louder' : 'quieter'} on ${nB}.`, 'combined', ci);
  const h = b.hiss - a.hiss; if (Math.abs(h) > 3 && Math.max(a.hiss, b.hiss) > -58) add(Math.abs(h) * .5, `Background hiss is ${n(h)} dB ${h > 0 ? 'higher' : 'lower'} on ${nB}.`, 'silence');
  const w = T('waves').parts[1], tr = d.region(w.t0 + .05, w.t1 - .05, 4000, 2e4) - d.region(w.t0 + .05, w.t1 - .05, 200, 2000);
  if (Math.abs(tr) > 1) add(Math.abs(tr) * 1.5, `Plain waveforms have ${n(Math.max(1, Math.abs(tr)))} dB ${tr > 0 ? 'more' : 'less'} treble on ${nB}, before the filter is used.`, 'waves', 1);
  const cv = d.tests.find(x => x.id === 'drive'); if (cv.score > 2.5 && !out.some(x => x.test === 'voices' && x.size === 50)) add(cv.score * .8, `The loud filtered chord has a ${cv.score > 5 ? 'very' : 'noticeably'} different growl.`, 'drive');
  return out.sort((x, y) => y.size - x.size);
}

/* Find the start marker in a recording and cut out the test run */
function alignRecording(x) {
  const hop = 220, n = Math.floor(x.length / hop) - 2, on = new Float32Array(Math.max(0, n)), en = new Float32Array(Math.max(0, n));
  for (let i = 0; i < n; i++) { let s1 = 0, s2 = 0, e = 0; const c = 2 * Math.cos(2 * Math.PI * 1000 / SR); for (let j = 0; j < 441; j++) { const v = x[i * hop + j], s = v + c * s1 - s2; s2 = s1; s1 = s; e += v * v; } const p = (s1 * s1 + s2 * s2 - c * s1 * s2) * 2 / 441; on[i] = e > 1e-4 ? Math.min(1, p / e) : 0; en[i] = e; }
  const s = sec => Math.round(sec * SR / hop), tpl = []; for (let i = 0; i < s(.85); i++) { const t = i * hop / SR; tpl.push(t < .095 || (t > .2 && t < .295) || (t > .4 && t < .695) ? 1 : (t > .11 && t < .19) || (t > .31 && t < .39) || t > .72 ? -1 : 0); }
  const pos = tpl.filter(v => v > 0).length, neg = tpl.filter(v => v < 0).length; let best = -9, at = 0;
  for (let i = 0; i + tpl.length < n; i++) {
    // chips leak a little tone in the gaps, so only count tone near the loudest level of the three beeps
    let a = 0, b = 0, m = 0; for (let j = 0; j < tpl.length; j++) m = Math.max(m, en[i + j]);
    for (let j = 0; j < tpl.length; j++) if (tpl[j] && en[i + j] > .05 * m) { if (tpl[j] > 0) a += on[i + j]; else b += on[i + j]; }
    const q = a / pos - b / neg; if (q > best) { best = q; at = i; } }
  if (best < .5) return { error: 'The three start beeps were not found. The recording must be of the whole test run, including the beeps at the start.' };
  // refine to the sample: first strong sample near the coarse start
  let pk = 0; for (let i = at * hop; i < at * hop + 4000; i++) pk = Math.max(pk, Math.abs(x[i] || 0));
  let i0 = Math.max(0, at * hop - 700); while (Math.abs(x[i0]) < pk * .25) i0++;
  const start = i0 - Math.round(RUN.marker * SR), need = Math.round((RUN.dur - .25) * SR);
  if (x.length - start < need) return { error: `The recording stops ${((need - x.length + start) / SR).toFixed(1)} seconds before the test run ends.` };
  const out = new Float32Array(RUN_LEN); for (let i = 0; i < RUN_LEN; i++) out[i] = x[start + i] || 0;
  let clip = 0; for (const v of out) if (Math.abs(v) > .995) clip++;
  return { pcm: out, clipped: clip > 50 };
}
if (typeof module !== 'undefined') module.exports = { SR, RUN, RUN_LEN, simulate, DEMOS, S8580, S6581, analyse, difference, findings, word, alignRecording, cutoffOf, cutAt };
