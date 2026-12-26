/* Reads the words on a photographed box, inside the phone. One network marks where there is
   writing, another turns each strip into letters. The photo is never sent or kept. */
import * as ort from "./ort.wasm.min.mjs";

ort.env.wasm.numThreads = 1;
ort.env.wasm.wasmPaths = new URL("./", import.meta.url).href;
ort.env.logLevel = "error";
const TALL = 48, LEAST = 320, LONGEST = 960, MOST_LINES = 14;
let ready = null;

const bytes = async (name) => {
  const r = await fetch(new URL(name, import.meta.url));
  if (!r.ok) throw new Error(name);
  return new Uint8Array(await r.arrayBuffer());
};
/* The runtime is kept compressed, so that opening the reader costs about 10 MB and not 21. */
async function runtime() {
  const kept = await bytes("ort-wasm-simd-threaded.wasm.gz");
  if (kept[0] !== 0x1f || kept[1] !== 0x8b) return kept; // the browser has already opened it
  return new Uint8Array(await new Response(new Blob([kept]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
}
function open() {
  ready ||= (async () => {
    const [wasm, find, read, letters] = await Promise.all([runtime(), bytes("find.onnx"), bytes("read.onnx"), bytes("letters.txt")]);
    ort.env.wasm.wasmBinary = wasm;
    const as = { executionProviders: ["wasm"] };
    return { find: await ort.InferenceSession.create(find, as), read: await ort.InferenceSession.create(read, as), letters: new TextDecoder().decode(letters) };
  })();
  ready.catch(() => { ready = null; });
  return ready;
}

/* One colour of the photo at a point between pixels; outside it, the nearest edge. */
function look(p, x, y, c) {
  const X = Math.min(Math.max(x, 0), p.width - 1.001), Y = Math.min(Math.max(y, 0), p.height - 1.001);
  const i = X | 0, j = Y | 0, a = X - i, b = Y - j, at = 4 * (j * p.width + i) + c, down = 4 * p.width, d = p.data;
  return (d[at] * (1 - a) + d[at + 4] * a) * (1 - b) + (d[at + down] * (1 - a) + d[at + down + 4] * a) * b;
}

async function strips(net, photo) {
  const s = Math.min(LONGEST / Math.max(photo.width, photo.height), 2);
  const W = Math.max(32, Math.round((photo.width * s) / 32) * 32), H = Math.max(32, Math.round((photo.height * s) / 32) * 32);
  const sx = photo.width / W, sy = photo.height / H, x = new Float32Array(3 * W * H);
  const mean = [0.485, 0.456, 0.406], wide = [0.229, 0.224, 0.225], n = Math.max(1, Math.min(3, Math.round(sx)));
  for (let c = 0; c < 3; c++) for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { // blue first, as it learned
    let v = 0;
    for (let k = 0; k < n; k++) for (let l = 0; l < n; l++) v += look(photo, (i + (k + 0.5) / n) * sx - 0.5, (j + (l + 0.5) / n) * sy - 0.5, 2 - c);
    x[c * W * H + j * W + i] = (v / (n * n * 255) - mean[c]) / wide[c];
  }
  const out = await net.run({ x: new ort.Tensor("float32", x, [1, 3, H, W]) }), map = Object.values(out)[0].data;
  const seen = new Uint8Array(W * H), found = [], stack = [];
  for (let from = 0; from < W * H; from++) {
    if (seen[from] || map[from] < 0.3) continue;
    let total = 0, n = 0;
    const ends = new Map(); // the first and last pixel of every row are enough for the outline
    stack.push(from); seen[from] = 1;
    while (stack.length) {
      const at = stack.pop(), i = at % W, j = (at / W) | 0, e = ends.get(j);
      total += map[at]; n++;
      if (!e) ends.set(j, [i, i]); else { if (i < e[0]) e[0] = i; if (i > e[1]) e[1] = i; }
      for (let dj = -1; dj < 2; dj++) for (let di = -1; di < 2; di++) {
        const a = i + di, b = j + dj, to = b * W + a;
        if (a >= 0 && b >= 0 && a < W && b < H && !seen[to] && map[to] >= 0.3) { seen[to] = 1; stack.push(to); }
      }
    }
    if (n < 12 || total / n < 0.5) continue;
    const points = [];
    for (const [j, [a, b]] of ends) points.push([a, j], [b + 1, j], [a, j + 1], [b + 1, j + 1]);
    const r = tight(points.map(([a, b]) => [a * sx, b * sy]));
    if (Math.min(r.w, r.h) < 3) continue;
    const grow = (r.w * r.h * 1.6) / (2 * (r.w + r.h)); // the network marks the core of each line
    found.push({ ...r, w: r.w + 2 * grow, h: r.h + 2 * grow });
  }
  return found;
}

/* The smallest rectangle around the points, at any angle, its long side along (ux, uy). */
function tight(points) {
  points.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list) => { const h = []; for (const p of list) { while (h.length > 1 && cross(h[h.length - 2], h[h.length - 1], p) <= 0) h.pop(); h.push(p); } h.pop(); return h; };
  const hull = [...half(points), ...half([...points].reverse())];
  let best = null;
  hull.forEach((p, k) => {
    const q = hull[(k + 1) % hull.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (!l) return;
    const ux = (q[0] - p[0]) / l, uy = (q[1] - p[1]) / l;
    let a = 1e9, b = -1e9, c = 1e9, d = -1e9;
    for (const [x, y] of hull) { const s = x * ux + y * uy, t = y * ux - x * uy; a = Math.min(a, s); b = Math.max(b, s); c = Math.min(c, t); d = Math.max(d, t); }
    if (!best || (b - a) * (d - c) < best.w * best.h) {
      const s = (a + b) / 2, t = (c + d) / 2;
      best = { x: s * ux - t * uy, y: s * uy + t * ux, w: b - a, h: d - c, ux, uy };
    }
  });
  return best.w >= best.h ? best : { ...best, w: best.h, h: best.w, ux: -best.uy, uy: best.ux };
}

async function letters(nets, photo, r) {
  const wide = Math.max(8, Math.min(1600, Math.round((r.w / r.h) * TALL))), W = Math.max(LEAST, wide), step = r.h / TALL;
  const x = new Float32Array(3 * TALL * W), n = Math.max(1, Math.min(3, Math.round(step)));
  for (let j = 0; j < TALL; j++) for (let i = 0; i < wide; i++) for (let c = 0; c < 3; c++) {
    let v = 0;
    for (let k = 0; k < n; k++) for (let l = 0; l < n; l++) {
      const s = ((i + (k + 0.5) / n) / wide - 0.5) * r.w, t = (j + (l + 0.5) / n) * step - r.h / 2;
      v += look(photo, r.x + s * r.ux - t * r.uy - 0.5, r.y + s * r.uy + t * r.ux - 0.5, 2 - c);
    }
    x[(c * TALL + j) * W + i] = v / (n * n * 127.5) - 1;
  }
  const out = Object.values(await nets.read.run({ x: new ort.Tensor("float32", x, [1, 3, TALL, W]) }))[0], [, T, C] = out.dims;
  let text = "", sure = 0, last = 0;
  for (let t = 0; t < T; t++) {
    let k = 0, p = 0;
    for (let c = 0; c < C; c++) if (out.data[t * C + c] > p) { p = out.data[t * C + c]; k = c; }
    if (k && k !== last) { text += nets.letters[k - 1]; sure += p; }
    last = k;
  }
  return { text: text.trim(), sure: text ? sure / text.length : 0 };
}

async function read(photo, tell) {
  const nets = await open();
  tell("reading");
  const all = (await strips(nets.find, photo)).sort((a, b) => b.w * b.h * b.h - a.w * a.h * a.h).slice(0, MOST_LINES);
  /* Any side of the box may be up. The three largest lines are read both ways round, and the way
     that makes sense is tried first for the rest. The price and expiry date are often stamped
     upside down, so a line that reads badly is turned and read again. */
  const turned = (r) => ({ ...r, ux: -r.ux, uy: -r.uy }), worth = (t) => t.sure * t.sure * t.text.length;
  const lines = [];
  let sense = 0, ux = 0, uy = 0, judges = 3;
  for (const r of all) {
    let to = r, way = r.ux * ux + r.uy * uy;
    if (sense && r.w < 1.5 * r.h && Math.abs(way) < 0.7) { to = { ...r, w: r.h, h: r.w, ux: -r.uy, uy: r.ux }; way = to.ux * ux + to.uy * uy; }
    if (way < 0) to = turned(to);
    let best = await letters(nets, photo, to);
    const judge = judges > 0 && r.w > 1.8 * r.h;
    if (judge || best.sure < 0.85) {
      const other = await letters(nets, photo, turned(to)), gain = Math.abs(worth(best) - worth(other));
      if (worth(other) > worth(best)) { best = other; to = turned(to); }
      if (judge) { judges--; if (gain > sense) { sense = gain; ux = to.ux; uy = to.uy; } }
    }
    if (best.text.length > 1 && best.sure > 0.4) lines.push({ ...best, tall: to.h });
  }
  return lines;
}

self.onmessage = async ({ data }) => {
  try {
    if (!data.photo) { await open(); self.postMessage({ id: data.id, open: true }); return; }
    self.postMessage({ id: data.id, lines: await read(data.photo, (at) => self.postMessage({ id: data.id, at })) });
  } catch (why) { self.postMessage({ id: data.id, wrong: String(why) }); }
};
