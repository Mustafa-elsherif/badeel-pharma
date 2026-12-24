"use strict";
/* The sound-alike search: the same small network as src/badeel/search.py, with the same weights. */
window.makeSearch = function (saved, names, places) {
  const LETTERS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ابتثجحخدذرزسشصضطظعغفقكلمنهويء";
  const LONGEST = 26;
  const w = {};
  for (const [k, { shape, scale, hex }] of Object.entries(saved)) {
    const a = new Float32Array(hex.length / 2);
    for (let i = 0; i < a.length; i++) {
      const byte = parseInt(hex.substr(2 * i, 2), 16);
      a[i] = (byte > 127 ? byte - 256 : byte) * scale;
    }
    w[k] = { a, shape };
  }
  const SAME = { "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي" };
  function simple(text) {
    return String(text).replace(/[ً-ْـٰء]/g, "").replace(/[أإآٱىةؤئ]/g, (c) => SAME[c]).toUpperCase()
      .replace(/[^A-Z0-9ء-ي ]/g, " ").replace(/\s+/g, " ").trim();
  }
  function layer(h, n, from, name, bias) { // three letters at a time
    const to = w[name].shape[0], a = w[name].a, b = w[bias].a, out = new Float32Array(LONGEST * to);
    for (let t = 0; t < n; t++) {
      for (let o = 0; o < to; o++) {
        let s = b[o];
        for (let k = 0; k < 3; k++) {
          const at = t + k - 1;
          if (at < 0 || at >= n) continue;
          for (let i = 0; i < from; i++) s += h[at * from + i] * a[(o * from + i) * 3 + k];
        }
        out[t * to + o] = s > 0 ? s : 0;
      }
    }
    return out;
  }
  function place(text) {
    const s = simple(text).slice(0, LONGEST), n = s.length;
    if (!n) return null;
    const E = w.letters.shape[1], W = w.look.shape[0];
    let h = new Float32Array(LONGEST * E);
    for (let t = 0; t < n; t++) {
      const id = LETTERS.indexOf(s[t]) + 1;
      if (id) for (let i = 0; i < E; i++) h[t * E + i] = w.letters.a[id * E + i] + w.places.a[t * E + i];
    }
    h = layer(h, n, E, "conv1", "bias1");
    for (const i of [2, 3]) {
      const more = layer(h, n, W, `conv${i}`, `bias${i}`);
      h = h.map((v, j) => v + more[j]);
    }
    const score = [];
    for (let t = 0; t < n; t++) {
      let v = 0;
      for (let i = 0; i < W; i++) v += h[t * W + i] * w.look.a[i];
      score.push(v);
    }
    const top = Math.max(...score), share = score.map((v) => Math.exp(v - top)), all = share.reduce((a, b) => a + b);
    const seen = new Float32Array(2 * W);
    for (let i = 0; i < W; i++) {
      let mean = 0, most = -1e9;
      for (let t = 0; t < n; t++) { const v = h[t * W + i]; mean += (v * share[t]) / all; most = Math.max(most, v); }
      seen[i] = mean; seen[W + i] = n < LONGEST ? Math.max(most, 0) : most;
    }
    const D = w.bias.shape[0], out = new Float32Array(D);
    let size = 0;
    for (let d = 0; d < D; d++) {
      let v = w.bias.a[d];
      for (let i = 0; i < 2 * W; i++) v += w.out.a[d * 2 * W + i] * seen[i];
      out[d] = v; size += v * v;
    }
    return out.map((v) => v / Math.sqrt(size));
  }
  const D = w.bias.shape[0];
  /* Names that begin as typed come first, then names that sound alike. */
  function find(text, count = 12) {
    const q = simple(text), v = place(text);
    if (!v) return [];
    const found = [];
    let best = -1;
    for (let i = 0; i < names.length; i++) {
      let near = 0;
      for (let d = 0; d < D; d++) near += v[d] * places[i * D + d];
      near /= 127;
      best = Math.max(best, near);
      const name = names[i];
      const begins = name === q ? 3 : name.startsWith(q + " ") ? 2.5 - name.length / 100
        : q.length > 2 && name.startsWith(q) ? 1.5 - name.length / 100 : 0;
      found.push([near + begins, i, begins, near]);
    }
    found.sort((a, b) => b[0] - a[0] || a[1] - b[1]);
    return found.slice(0, count).filter(([, , begins, near]) => begins || near > best - 0.3);
  }
  return { find, place, simple };
};
