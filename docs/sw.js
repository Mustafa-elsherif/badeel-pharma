"use strict";
/* Keeps the whole page in the phone. It answers from what is kept, then quietly fetches a newer
   copy for next time, so it works in a lift, a village, or with no credit left. */
const NAME = "badeel";
const FILES = [
  "./", "style.css", "search.js", "app.js", "manifest.webmanifest", "results.json", "search.json", "reader.json",
  "reader/match.js", "reader/worker.js",
  "data/market.json", "data/names.bin", "data/search.json",
  "fonts/reem-kufi.woff2", "fonts/alexandria.woff2", "fonts/rokkitt.woff2",
  "photos/anwar.webp", "photos/anwar-small.webp", "photos/druggist.webp", "icons/icon.svg", "icons/icon-192.png",
];
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(NAME).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  e.respondWith((async () => {
    const box = await caches.open(NAME);
    const kept = await box.match(e.request, { ignoreSearch: true });
    // the parts that read a photo are large and are fetched once, the first time a box is photographed
    if (kept && /\.(onnx|wasm)$/.test(url.pathname)) return kept;
    const fresh = fetch(e.request).then((r) => { if (r.ok) box.put(e.request, r.clone()); return r; });
    if (!kept) return fresh;
    e.waitUntil(fresh.catch(() => {}));
    return kept;
  })());
});
