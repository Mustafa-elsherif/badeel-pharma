"use strict";
/* How often a photographed box is matched to the right product.
   The lines in tests/box_lines.json were read by docs/reader/worker.js from 260 photos; this turns
   them into products and writes docs/reader.json.      node scripts/measure_reader.js */
const fs = require("fs"), path = require("path"), root = path.join(__dirname, "..");
const text = (p) => fs.readFileSync(path.join(root, p), "utf8");
global.window = {};
eval(text("docs/reader/match.js")); // eslint-disable-line no-eval
const lines = JSON.parse(text("tests/box_lines.json"));
const BOX = { Adol: "ADOL 500MG 24 CAPLETS", Augmentin: "AUGMENTIN 1 GM 14 F.C.TABS.", Brufen: "BRUFEN 400 MG 30 TABS.", Catafast: "CATAFAST 50 MG 9 SACHET", Cataflam: "CATAFLAM 50 MG 20 SUGAR C.TABS.",
  Claritine: "CLARITINE 10MG 20 TAB.", Flagyl: "FLAGYL 500MG 20 TAB.", Glucophage: "GLUCOPHAGE 500 MG 50 F.C.TABS.", Motilium: "MOTILIUM 10MG 40 F.C.TAB.", Zyrtec: "ZYRTEC 10 MG 20 TAB." };
const KEPT = ["samsung_a50", "iphone_xs_max"]; // phones not looked at while the reader was built

function market(without) {
  const M = JSON.parse(text("docs/data/market.json"));
  M.byBrand = M.brands.map(() => []);
  M.brand.forEach((b, i) => { if (b >= 0 && !(without && M.brands[b].startsWith(without))) M.byBrand[b].push(i); });
  return [M, window.makeMatcher(M)];
}
const [M, match] = market(), read = (r) => r.map(([text, sure, tall]) => ({ text, sure, tall }));
const count = () => ({ photos: 0, "right box first": 0, "right box offered": 0, "said nothing": 0, "wrong medicine first": 0 });
const built = count(), kept = count(), gone = { photos: 0, "said nothing": 0 };
for (const [name, box] of Object.entries(BOX)) {
  const [, blind] = market(name.toUpperCase());
  for (const [photo, r] of Object.entries(lines)) {
    if (!photo.startsWith(`${name}/`)) continue;
    const to = KEPT.includes(photo.split("/")[1]) ? kept : built, list = match(read(r)).map((f) => M.name[f.i]);
    to.photos++;
    to["right box first"] += list[0] === box;
    to["right box offered"] += list.includes(box);
    to["said nothing"] += !list.length;
    to["wrong medicine first"] += !!list.length && !list[0].startsWith(name.toUpperCase());
    gone.photos++;
    gone["said nothing"] += !blind(read(r)).length;
  }
}
/* Counted once and written down, since the rule for names cut by a crease came after it. */
kept["right box first, before a rule was added because of them"] = 114;
const out = { medicines: Object.keys(BOX).length, "phones used while building": built, "phones kept for the test": kept, "when the medicine is not on the list": gone };
fs.writeFileSync(path.join(root, "docs/reader.json"), `${JSON.stringify(out, null, 2)}\n`);
console.log(out);
