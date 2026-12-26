"use strict";
/* From the lines read on a box to the products they may be. The brand must be on the box, nearly
   letter for letter. The ingredient, strength, count and form then choose between its products. */
window.makeMatcher = function (M) {
  const plain = (s) => String(s).toUpperCase().replace(/[^A-Z0-9]/g, "");
  const LIKE = { O: "0", 0: "0", I: "1", L: "1", 1: "1", S: "5", 5: "5", B: "8", 8: "8", Z: "2", 2: "2", G: "6", 6: "6" };
  const pairs = (s) => { const p = []; for (let i = 0; i < s.length - 1; i++) p.push((LIKE[s[i]] || s[i]) + (LIKE[s[i + 1]] || s[i + 1])); return p; };
  const SURE = 0.7; // below this the name is probably of something not on the list, so say nothing
  const slips = (n) => (n < 5 ? 0.35 : n < 8 ? 1.3 : n < 12 ? 2 : 3);
  const FORMS = [[/TAB|CAPLET/, ["tablet", "effervescent"]], [/CAPS/, ["capsule"]], [/SACHET/, ["sachet", "effervescent", "skin sachet"]], [/SYRUP|SUSPENSION|ELIXIR/, ["oral liquid"]],
    [/EYE|OPHTH/, ["eye drops", "eye ointment"]], [/DROPS/, ["oral drops", "eye drops", "ear drops", "nasal"]], [/NASAL/, ["nasal"]], [/CREAM/, ["cream"]], [/OINTMENT/, ["ointment", "eye ointment"]], [/GEL/, ["gel", "mouth gel"]],
    [/SUPPOSITOR/, ["suppository"]], [/VAGINAL/, ["vaginal"]], [/AMPOULE|VIAL|INJECT/, ["injection"]], [/INFUSION/, ["infusion", "injection"]], [/INHAL/, ["inhaler"]], [/PATCH/, ["patch"]], [/LOZENGE/, ["lozenge"]]];
  const KIND = ["XR", "SR", "MR", "CR", "ER", "XL", "LA", "RETARD", "CHRONO", "PLUS", "EXTRA", "FORTE", "DUO", "COMP"]; // a different medicine under the same brand
  const ready = (list) => list.map((n, k) => ({ k, s: plain(n), p: [...new Set(pairs(plain(n)))] }));
  const brands = ready(M.brands).filter((b) => b.s.length > 2 && /[A-Z]/.test(b.s));
  const alsoActive = new Set(M.actives.flatMap((a) => [plain(a), plain(a.split(" ")[0])]));
  const actives = ready(M.actives.map((a) => a.split(" ")[0])).filter((a) => a.s.length > 5 && !/\d/.test(a.s));

  /* A line as bare letters, with the places where a word may begin or end. */
  function line(l) {
    const marks = new Set([0]);
    let s = "", last = "";
    for (const c of l.text) {
      if (!/[A-Za-z0-9]/.test(c)) { marks.add(s.length); last = ""; continue; }
      if (last && /\d/.test(c) !== /\d/.test(last)) marks.add(s.length);
      else if (last && /[A-Z]/.test(c) && /[a-z]/.test(last)) marks.add(s.length);
      s += c.toUpperCase(); last = c;
    }
    marks.add(s.length);
    return { s, marks, tall: l.tall, sure: l.sure, p: new Set(pairs(s)) };
  }
  /* The least it takes to turn some part of the line into the name, and where that part is. */
  function within(name, s) {
    let cost = Array.from({ length: s.length + 1 }, () => 0), from = cost.map((_, j) => j);
    for (let i = 0; i < name.length; i++) {
      const next = [i + 1], start = [0];
      for (let j = 0; j < s.length; j++) {
        const a = name[i], b = s[j], swap = cost[j] + (a === b ? 0 : LIKE[a] && LIKE[a] === LIKE[b] ? 0.3 : 1), drop = cost[j + 1] + 1, more = next[j] + 1;
        const least = Math.min(swap, drop, more);
        next.push(least); start.push(least === swap ? from[j] : least === drop ? from[j + 1] : start[j]);
      }
      cost = next; from = start;
    }
    let end = 0;
    for (let j = 1; j <= s.length; j++) if (cost[j] < cost[end]) end = j;
    return { cost: cost[end], a: from[end], z: end };
  }
  const shares = (x, l) => { let n = 0; for (const p of x.p) if (l.p.has(p)) n++; return n * 3 >= x.p.length; };

  return function (lines, most = 3) {
    const all = lines.map(line).filter((l) => l.s.length > 1);
    if (!all.length) return [];
    const top = Math.max(...all.map((l) => l.tall)), whole = all.map((l) => l.s).join(" "), text = lines.map((l) => l.text).join(" ").toUpperCase();
    const numbers = new Set((text.match(/\d+(?:[.,]\d+)?/g) || []).map((n) => +n.replace(",", ".")));
    if (/\b1 ?G(M|\b)/.test(text)) numbers.add(1000);
    const written = new Set(actives.filter((a) => all.some((l) => shares(a, l) && within(a.s, l.s).cost <= slips(a.s.length))).map((a) => a.k));
    const forms = new Set(FORMS.filter(([w]) => w.test(whole)).flatMap(([, f]) => f));
    const words = new Set(text.split(/[^A-Z]+/)), found = [];
    for (const b of brands) {
      let best = 0;
      for (const l of all) {
        if (l.s.length > 4 && l.s.length < b.s.length && l.s.length >= 0.7 * b.s.length && l.tall > 0.6 * top && b.s.startsWith(l.s)) best = Math.max(best, l.s.length / b.s.length); // a crease hides the end
        if (!shares(b, l)) continue;
        const { cost, a, z } = within(b.s, l.s), n = b.s.length;
        if (cost > slips(n)) continue;
        const edges = l.marks.has(a) + l.marks.has(z), near = 1 - cost / n;
        if (edges < 2 && n < 6) continue; // a short name inside a longer word is an accident
        const small = alsoActive.has(b.s) && l.tall < top * 0.8 ? 0.7 : 1; // the ingredient's own name in small print is not the brand
        best = Math.max(best, small * near * near * [0.45, 0.7, 1][edges] * (0.35 + 0.65 * Math.sqrt(l.tall / top)) * Math.min(1, n / 7) ** 0.35);
      }
      if (best < SURE) continue;
      for (const i of M.byBrand[b.k]) {
        const g = M.group[i] >= 0 ? M.groups[M.group[i]] : null, has = g ? g[0] : M.alone[i] || [];
        const known = has.filter((k) => written.has(k)).length / Math.max(1, has.length);
        const own = (M.name[i].slice(M.brands[b.k].length).match(/\d+(?:[.,]\d+)?/g) || []).map((n) => +n.replace(",", ".")).filter((n) => n !== M.count[i]);
        const given = g ? g[1].map((s) => s[0]) : [], hit = (list) => (list.length ? list.filter((n) => numbers.has(n)).length / list.length : 0);
        const strong = Math.max(hit(given), hit(own.slice(0, Math.max(1, given.length))));
        const named = new Set(M.name[i].split(/[^A-Z]+/)), off = KIND.reduce((n, w) => n + (named.has(w) === words.has(w) ? 0 : named.has(w) ? 0.25 : 0.1), 0);
        const kind = g ? M.families[g[2]] : null;
        found.push({ i, b: b.k, brand: best, known, strong, score: best + 0.5 * known + 0.3 * strong + (M.count[i] && numbers.has(M.count[i]) ? 0.12 : 0) + (kind && forms.has(kind) ? 0.08 : 0) - off - (M.status[i] ? 0.02 : 0) });
      }
    }
    found.sort((a, b) => b.score - a.score || a.i - b.i);
    return found.filter((f) => f.score > found[0].score - 0.45).slice(0, most);
  };
};
