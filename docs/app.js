"use strict";
(function () {
  const $ = (id) => document.getElementById(id);
  const root = document.documentElement;
  const ar = () => root.lang === "ar";
  const both = (a, e) => (ar() ? a : e);
  const number = (v, d = 0) => new Intl.NumberFormat(ar() ? "ar-EG" : "en", { minimumFractionDigits: 0, maximumFractionDigits: d }).format(v);
  const percent = (v) => new Intl.NumberFormat(ar() ? "ar-EG" : "en", { style: "percent", maximumFractionDigits: 0 }).format(v);
  function make(tag, about = {}, ...inside) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(about)) {
      if (k === "class") e.className = v; else if (k === "on") e.addEventListener("click", v); else e.setAttribute(k, v);
    }
    e.append(...inside.filter((i) => i !== null && i !== undefined));
    return e;
  }
  const NS = "http://www.w3.org/2000/svg";
  const shape = (tag, about, text) => {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(about)) e.setAttribute(k, v);
    if (text !== undefined) e.textContent = text;
    return e;
  };

  /* form: what one of it is called, in Arabic and English, and the form's name */
  const FORMS = {
    tablet: ["قرص", "tablet", "أقراص", "tablets"], capsule: ["كبسولة", "capsule", "كبسولات", "capsules"],
    sachet: ["كيس", "sachet", "أكياس", "sachets"], effervescent: ["قرص", "tablet", "فوّار", "effervescent"],
    injection: ["حقنة", "vial", "حقن", "injection"], infusion: ["مل", "ml", "محلول وريدي", "infusion"],
    "oral liquid": ["مل", "ml", "شراب", "oral liquid"], "oral drops": ["مل", "ml", "نقط بالفم", "oral drops"],
    "eye drops": ["مل", "ml", "قطرة عين", "eye drops"], "ear drops": ["مل", "ml", "قطرة أذن", "ear drops"],
    nasal: ["مل", "ml", "للأنف", "nasal"], cream: ["جرام", "g", "كريم", "cream"], ointment: ["جرام", "g", "مرهم", "ointment"],
    gel: ["جرام", "g", "جل", "gel"], "eye ointment": ["جرام", "g", "مرهم عين", "eye ointment"],
    suppository: ["لبوسة", "suppository", "لبوس", "suppositories"], vaginal: ["وحدة", "piece", "مهبلي", "vaginal"],
    patch: ["لصقة", "patch", "لصقات", "patches"], inhaler: ["وحدة", "unit", "للاستنشاق", "inhaler"],
    pen: ["قلم", "pen", "أقلام", "pens"], lozenge: ["قرص", "lozenge", "استحلاب", "lozenges"], gummy: ["قطعة", "piece", "حلوى", "gummies"],
    nebulizer: ["أمبول", "ampoule", "لجهاز البخار", "for the nebulizer"], "skin solution": ["مل", "ml", "محلول للجلد", "skin solution"],
    "mouth gel": ["جرام", "g", "جل للفم", "mouth gel"], "skin sachet": ["كيس", "sachet", "أكياس جل للجلد", "sachets of skin gel"],
    irrigation: ["مل", "ml", "محلول غسيل", "irrigation"],
  };
  const RELEASED = { modified: ["ممتد المفعول", "slow release"], enteric: ["مغلّف ضد حمض المعدة", "enteric coated"],
    "under the tongue": ["تحت اللسان", "under the tongue"], "in the cheek": ["بين الخد واللثة", "in the cheek"] };
  const TAKEN = [null, ["يدوب في البق", "melts in the mouth"], ["للمضغ", "chewed"], ["يدوب في المية الأول", "put in water first"]];
  const form = (f, i) => (FORMS[f] ? FORMS[f][ar() ? i : i + 1] : f);
  const WHY = {
    "no strength on the label": ["التركيز مش مكتوب في اسمه، فمش هنقدر نقارنه.", "Its name does not give a strength, so it cannot be compared."],
    "form not known": ["شكل الدواء مش واضح من اسمه.", "Its name does not make the form clear."],
    "one amount for several ingredients": ["فيه أكتر من مادة وتركيز واحد مكتوب، ومش واضح نصيب كل مادة.", "It has several ingredients and one amount, so each one’s share is not clear."],
    "amounts listed in different orders": ["الشركات بتكتب تركيزات المادتين بترتيب مختلف، وممكن نخلط بينهم.", "Makers write the two strengths in different orders, and they could be mixed up."],
    "no volume beside the strength": ["التركيز مكتوب من غير ما يقول في كام مل.", "It gives a strength without saying in how many ml."],
    "the amount may be of the mineral or of its salt": ["الرقم ممكن يكون وزن المعدن نفسه أو وزن الملح بتاعه، والفرق كبير.", "The amount could be of the mineral or of its salt, and the difference is large."],
    "more than one could swallow, so probably a slip": ["الرقم المكتوب مستحيل، وغالبًا غلطة في القائمة.", "The amount written is impossible, so it is probably a slip in the list."],
    "amounts do not match the ingredients": ["عدد التركيزات المكتوبة مش زي عدد المواد.", "It lists a different number of strengths and ingredients."],
  };
  const COLOURS = ["#1f6d4c", "#b8431d", "#24528a", "#86306a", "#8d6200", "#2f6a78", "#74422a", "#53641f"];
  let M = null, search = null, facts = null, shown = [], at = -1, open = -1, all = false;

  const actives = (list) => list.map((i) => M.actives[i]).join(" + ");
  function strength(g) {
    const unit = { mg: "mg", iu: "IU", "%": "%", meq: "mEq", mmol: "mmol" };
    const amount = ([v, u, per]) => {
      const small = u === "mg" && (v < 0.1 || (g[6] && v < 10)), tidy = (x) => String(+x.toFixed(4)).replace(/\B(?=(\d{3})+(?!\d|\.))/g, (m, _, at, s) => (s.includes(".") && at > s.indexOf(".") ? "" : ","));
      const base = u === "%" ? `${tidy(v)}%` : small ? `${tidy(v * 1000)} mcg` : `${tidy(v)} ${unit[u] || u}`;
      return per ? (per.startsWith("in ") ? `${base} ${per}` : `${base}/${per}`) : base;
    };
    return g[1].map(amount).join(" / ");
  }

  /* Suggestions */
  function suggest() {
    const text = $("q").value;
    shown = text.trim() && search ? search.find(text, 9).map(([, i]) => i) : [];
    at = -1;
    $("found").replaceChildren(...shown.map((b, k) => {
      const i = M.byBrand[b][0], g = M.groups[M.group[i]];
      return make("li", { role: "option", id: `o${k}`, "aria-selected": "false", on: () => pick(b) },
        make("b", { dir: "ltr" }, M.brands[b]), make("small", { dir: "ltr" }, actives(g ? g[0] : M.alone[i]).slice(0, 60).toLowerCase()));
    }));
    $("found").hidden = !shown.length;
    $("q").setAttribute("aria-expanded", String(!!shown.length));
  }
  function mark(k) {
    at = (k + shown.length) % shown.length;
    [...$("found").children].forEach((li, i) => { li.setAttribute("aria-selected", String(i === at)); if (i === at) li.scrollIntoView({ block: "nearest" }); });
    $("q").setAttribute("aria-activedescendant", `o${at}`);
  }
  $("q").addEventListener("input", suggest);
  $("q").addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" && shown.length) mark(at + 1);
    else if (e.key === "ArrowUp" && shown.length) mark(at - 1);
    else if (e.key === "Enter" && shown.length) pick(shown[Math.max(0, at)]);
    else if (e.key === "Escape") { $("found").hidden = true; return; }
    else return;
    e.preventDefault();
  });
  document.addEventListener("click", (e) => { if (!e.target.closest(".counter")) $("found").hidden = true; });

  function pick(b) {
    $("q").value = M.brands[b];
    $("found").hidden = true;
    $("q").setAttribute("aria-expanded", "false");
    const list = M.byBrand[b];
    all = false;
    open = list.length === 1 ? list[0] : -1;
    M.now = b; snapped = null; turn++;
    show();
    $("glass").scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }

  /* A photo of the box. It is read by a worker in the phone, and the person says which one it is. */
  let reader = null, turn = 0, match = null, snapped = null;
  function ask(photo, tell) {
    reader ||= new Worker("reader/worker.js", { type: "module" });
    const id = ++turn;
    return new Promise((ok, no) => {
      reader.onerror = () => { reader = null; no(new Error("the reader did not open")); };
      reader.onmessage = ({ data }) => { if (data.id !== id) return; if (data.at) tell(data.at); else if (data.wrong) no(new Error(data.wrong)); else ok(data.lines); };
      reader.postMessage({ id, photo }, [photo.data.buffer]);
    });
  }
  async function snap(file) {
    if (!file || !M) return;
    const mine = turn + 1, say = (a, e) => { snapped.say = [a, e]; $("lamp").textContent = ""; seen(); };
    M.now = undefined; $("q").value = ""; suggest();
    const c = make("canvas", { role: "img", "aria-label": both("الصورة اللي اخترتها", "The photo you chose") });
    snapped = { c, say: null, lines: [], list: null };
    say("بنفتح الصورة…", "Opening the photo…");
    try {
      const b = await createImageBitmap(file, { imageOrientation: "from-image" }), s = Math.min(1, 1600 / Math.max(b.width, b.height));
      c.width = Math.round(b.width * s); c.height = Math.round(b.height * s);
      const g = c.getContext("2d", { willReadFrequently: true });
      g.drawImage(b, 0, 0, c.width, c.height); b.close();
      const d = g.getImageData(0, 0, c.width, c.height);
      say("بنجهّز القراية. أول مرة بس بتنزّل حوالي ١٠ ميجا، وبعد كده من غير نت…", "Getting ready to read. The first time takes about 10 MB, and after that no connection…");
      const lines = await ask({ width: d.width, height: d.height, data: d.data }, () => say("بنقرا المكتوب على العلبة…", "Reading what is on the box…"));
      if (turn !== mine) return;
      match ||= window.makeMatcher(M);
      snapped.lines = lines; snapped.list = match(lines); snapped.say = null;
    } catch (why) {
      if (turn > mine) return;
      console.warn(why);
      snapped.say = null; snapped.failed = true;
    }
    seen();
  }
  function seen() {
    if (!snapped) return;
    const { c, say, lines, list, failed } = snapped, again = make("label", { class: "again", for: "camera" }, both("صوّر تاني", "Take another photo"));
    const read = [...lines].sort((a, b) => b.tall - a.tall).slice(0, 4).map((l) => l.text).join(" · ");
    const words = say ? [make("p", { class: "wait" }, both(...say))]
      : failed ? [make("h3", {}, both("القراية ما اشتغلتش", "The reader did not start")), make("p", {}, both("أول مرة محتاجة نت. جرّب تاني وانت متصل، أو اكتب الاسم فوق.", "The first time needs a connection. Try again with one, or write the name above.")), again]
      : !list.length ? [make("h3", {}, both("الاسم مش واضح، أو مش في القائمة", "The name is not clear, or is not on the list")), make("p", {}, both("قرّب من وش العلبة اللي عليه الاسم الإنجليزي، في نور كويس. أو اكتب الاسم فوق.", "Come closer to the side with the English name, in good light. Or write the name above.")), again]
      : [make("h3", {}, both("هي دي علبتك؟ راجع الاسم والتركيز.", "Is this your box? Check the name and strength.")),
        make("ul", {}, ...list.map(({ i, b }) => make("li", {}, make("button", { type: "button", on: () => { snapped = null; $("q").value = M.brands[b]; M.now = b; open = i; all = false; show(); } }, make("span", { dir: "ltr" }, M.name[i]), make("small", {}, M.status[i] ? both("غير متوفر", "not available") : pounds(M.price[i])))))),
        make("p", { class: "read" }, both("اللي قريناه: ", "What was read: "), make("bdi", {}, read)), make("p", {}, both("مش هي؟ اكتب الاسم فوق، أو ", "Not this one? Write the name above, or "), again)];
    $("glass").replaceChildren(make("div", { class: "which seen" }, c, make("div", {}, ...words)));
  }
  for (const id of ["camera", "album"]) $(id).addEventListener("change", (e) => { const [file] = e.target.files; snap(file); e.target.value = ""; });

  const pounds = (v) => both(`${number(v, v < 10 ? 2 : v < 100 ? 1 : 0)} ج`, `EGP ${number(v, v < 10 ? 2 : v < 100 ? 1 : 0)}`);
  function old(k) { // priced so far below the rest that the price has probably not been updated
    const list = M.byGroup[k].filter((j) => !M.status[j] && M.unit[j]).map((j) => M.unit[j]).sort((a, b) => a - b), n = list.length;
    const middle = n % 2 ? list[(n - 1) / 2] : (list[n / 2 - 1] + list[n / 2]) / 2;
    return (j) => n > 3 && !M.status[j] && M.unit[j] !== null && M.unit[j] < 0.3 * middle;
  }
  function pack(i, mine, stale, level) {
    const g = M.groups[M.group[i]], f = M.families[g[2]], unit = M.unit[i], brand = M.brand[i] >= 0 ? M.brands[M.brand[i]] : M.name[i];
    const maker = M.makers[M.maker[i]], tint = [...maker].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
    const box = make("div", { class: `box k${(tint >>> 7) % 6}` }, make("b", /\S{11}/.test(brand) ? { class: "long" } : {}, brand), make("small", {}, strength(g) + (M.count[i] ? ` · ${M.count[i]} ${FORMS[f] ? (M.count[i] > 1 ? FORMS[f][3] : FORMS[f][1]) : ""}` : "")), make("small", { class: "by" }, maker));
    box.style.setProperty("--c", COLOURS[(tint >>> 4) % COLOURS.length]);
    let versus = null;
    if (i !== mine && stale(i)) versus = make("span", { class: "more" }, both("أقل بكتير من الباقي، غالبًا سعر قديم", "far below the rest, probably an old price"));
    else if (i !== mine && !level && unit && M.unit[mine]) {
      const r = unit / M.unit[mine];
      versus = r < 0.97 ? make("span", { class: "less" }, both(`أوفر ${percent(1 - r)}`, `${percent(1 - r)} less`))
        : r > 1.03 ? make("span", { class: "more" }, r >= 2 ? both(`أغلى ${number(r, 1)} مرة`, `${number(r, 1)} times dearer`) : both(`أغلى ${percent(r - 1)}`, `${percent(r - 1)} more`))
        : make("span", { class: "more" }, both("نفس السعر تقريبًا", "about the same"));
    } else if (i === mine) versus = make("span", {}, both("اللي معاك", "yours"));
    const state = M.status[i];
    const price = make("div", { class: "price" },
      state ? make("span", {}, [null, both("غير متوفر", "Not available"), both("ملغي", "Cancelled"), both("لم يُطرح بعد", "Not sold yet"), both("مهرّب، لا تشتريه", "Smuggled: do not buy"), both("للمستشفيات فقط", "Hospitals only")][state])
        : make("span", {}, make("b", {}, unit ? pounds(unit) : pounds(M.price[i])), unit ? both(` / ${form(f, 0)}`, ` a ${form(f, 0)}`) : both(" / العلبة", " a pack")),
      TAKEN[M.how[i]] ? make("small", { class: "taken" }, both(...TAKEN[M.how[i]])) : null, state ? null : versus, state || !unit || unit === M.price[i] ? null : make("small", {}, both(`العلبة ${pounds(M.price[i])}`, `Pack ${pounds(M.price[i])}`)));
    return make("div", { class: `pack${i === mine ? " yours" : ""}${state ? " gone" : ""}` }, box, price);
  }

  function show() {
    const glass = $("glass"), list = M.byBrand[M.now];
    if (list === undefined && snapped) { seen(); return; }
    if (list === undefined) { glass.replaceChildren(); return; }
    const parts = [];
    if (list.length > 1 && open >= 0) {
      parts.push(make("div", { class: "which chosen" }, make("span", { dir: "ltr" }, M.name[open]),
        make("button", { type: "button", on: () => { open = -1; show(); } }, both("علبة تانية", "Another box"))));
    } else if (list.length > 1) {
      parts.push(make("div", { class: "which" }, make("h3", {}, both("أنهي علبة بالظبط؟ التركيز والشكل مهمين.", "Which box exactly? Strength and form matter.")),
        make("ul", {}, ...list.map((i) => make("li", {}, make("button", { type: "button", on: () => { open = i; all = false; show(); } },
          make("span", { dir: "ltr" }, M.name[i]), make("small", {}, M.status[i] ? both("غير متوفر", "not available") : pounds(M.price[i]))))))));
    }
    if (open >= 0) parts.push(...result(open));
    glass.replaceChildren(...parts);
  }

  function result(i) {
    const k = M.group[i];
    if (k < 0) {
      return [make("div", { class: "alone" }, make("h3", {}, both("مش متأكدين من بديل", "No sure alternative")),
        make("p", {}, both(...(WHY[M.whys[M.why[i]]] || ["مكوناته مش محددة بما يكفي للمقارنة.", "Its ingredients are not described well enough to compare."]))),
        M.alone[i] && M.alone[i].length ? make("p", { dir: "ltr" }, actives(M.alone[i])) : null,
        make("p", {}, both("خد العلبة معاك واسأل الصيدلي.", "Take the box with you and ask the pharmacist.")))];
    }
    const g = M.groups[k], f = M.families[g[2]], level = g[4];
    const fits = (j) => !M.routes[i] || !M.routes[j] || (M.routes[i] & M.routes[j]) > 0; // not a vein-only vial for a muscle-only one
    const same = M.byGroup[k].filter((j) => j !== i && fits(j));
    const stale = old(k), sold = same.filter((j) => !M.status[j]).sort((a, b) => stale(a) - stale(b) || (M.unit[a] ?? 1e9) - (M.unit[b] ?? 1e9));
    const gone = same.filter((j) => M.status[j]);
    const makers = new Set(M.byGroup[k].filter((j) => !M.status[j] || M.status[j] === 5).map((j) => M.maker[j])).size;
    const reason = g[5] >= 0 ? M.reasons[g[5]] : null;
    const about = `${form(f, 2)}${g[3] ? both("، ", ", ") + both(...RELEASED[g[3]]) : ""}`;
    const best = sold.find((j) => M.unit[j] && !stale(j)), save = best !== undefined && M.unit[i] ? 1 - M.unit[best] / M.unit[i] : 0;
    const count = both(makers === 1 ? "شركة واحدة بتبيعه" : makers === 2 ? "شركتين بيبيعوه" : `${number(makers)} ${makers <= 10 ? "شركات" : "شركة"} بتبيعه`, `${makers} ${makers === 1 ? "company sells" : "companies sell"} it`);
    const slip = make("div", { class: `slip${level === 2 ? " stop" : level ? " care" : ""}` },
      make("div", {}, make("div", { class: "rx" }, `${actives(g[0])} — ${strength(g)}`), make("p", {}, `${about}. ${makers ? count : both("مفيش منه حاجة متوفرة دلوقتي", "None is available now")}.`),
        mixed(g) ? make("p", {}, both(...ORDER)) : null,
        reason ? make("p", {}, make("strong", {}, both("خد بالك: ", "Take care: ")), both(reason[0], reason[1])) : null),
      !level && save > 0.03 ? make("div", { class: "mine" }, make("b", {}, percent(save)), both("أقصى توفير", "most you could save")) : null);
    if (level === 2) return [slip];
    if (!same.length) return [slip, make("div", { class: "alone" }, make("p", {}, both("مفيش منتج تاني بنفس المادة والتركيز والشكل في القائمة. اسأل طبيبك عن دواء بيعمل نفس المفعول.", "No other product has the same ingredient, strength and form. Ask your doctor about a medicine that does the same job.")))];
    const few = innerWidth < 576 ? 7 : 11, view = all ? [...sold, ...gone] : sold.slice(0, few);
    return [slip, make("div", { class: "shelves" }, pack(i, i, stale, level), ...view.map((j) => pack(j, i, stale, level))),
      make("div", { class: "under" },
        !all && sold.length + gone.length > view.length ? make("button", { type: "button", on: () => { all = true; show(); } }, both(`كل الـ${number(same.length)}، ومعاهم غير المتوفر`, `All ${same.length}, with those not available`)) : null,
        make("button", { type: "button", on: () => paper(g, f) }, both("ورقة للصيدلي", "A note for the pharmacist")),
        make("span", {}, both("الأرخص الأول. العلب هنا مرسومة، شكلها الحقيقي مختلف، فدوّر بالاسم.", "Cheapest first. The boxes are drawings and the real ones look different, so go by the name.")))];
  }

  const ORDER = ["التركيزات بترتيب المكتوب على العلبة، مش بترتيب أسماء المواد هنا.", "The strengths are as printed on the box, not in the order of the ingredients here."];
  const mixed = (g) => new Set(g[1].map(String)).size > 1;
  function paper(g, f) {
    const d = make("dialog", { class: "paper" }, make("p", {}, both("عايز بديل فيه نفس ده بالظبط:", "I need an alternative with exactly this:")),
      make("div", { class: "rx", dir: "ltr" }, actives(g[0])), make("div", { class: "rx", dir: "ltr" }, strength(g)),
      mixed(g) ? make("p", {}, both(...ORDER)) : null, make("p", {}, `${form(f, 2)} · ${FORMS[f] ? FORMS[f][3] : f}`), make("button", { type: "button", on: () => d.close() }, both("تمام", "Close")));
    d.addEventListener("close", () => d.remove());
    document.body.append(d);
    d.showModal();
  }

  /* The ledger */
  const canvas = (id, H) => { const W = Math.max(280, Math.min($(id).clientWidth || 480, 560)); return [shape("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" }), W, (x) => (ar() ? W - x : x)]; };
  const table = (head, rows) => make("details", {}, make("summary", {}, both("الأرقام", "The figures")), make("table", {}, make("tr", {}, ...head.map((h) => make("th", { scope: "col" }, h))), ...rows.map((r) => make("tr", {}, ...r.map((c) => make("td", {}, c))))));
  function bars(id, rows, tall = 34, left = 132) {
    const H = rows.length * tall + 4, [svg, W, flip] = canvas(id, H), most = Math.max(...rows.map((r) => r[1])), s = (W - left - 64) / most;
    rows.forEach(([name, v, text, strong], k) => {
      const y = k * tall, w = Math.max(2, v * s);
      svg.append(shape("text", { x: flip(left - 10), y: y + 20, "text-anchor": "end", "font-size": 13.5, fill: "#3a2d24" }, name),
        shape("rect", { x: ar() ? flip(left + w) : left, y: y + 4, width: w, height: tall - 11, rx: 3, fill: strong || "#8a6d4b" }),
        shape("text", { x: flip(left + w + 8), y: y + 21, "font-size": 14.5, "font-weight": 700, fill: "#3a2d24" }, text));
    });
    $(id).replaceChildren(svg, table([both("", ""), both("القيمة", "Value")], rows.map((r) => [r[0], r[2]])));
  }
  const SHOWN = [["ROSUVASTATIN", 10], ["ESOMEPRAZOLE", 40], ["AZITHROMYCIN", 500], ["AMLODIPINE", 5], ["CLOPIDOGREL", 75], ["MONTELUKAST", 10]];
  function spread() {
    const rows = [];
    for (const [name, mg] of SHOWN) {
      const k = M.groups.findIndex((g, i) => g[0].length === 1 && M.actives[g[0][0]] === name && g[1][0][0] === mg && !g[3] && M.byGroup[i].filter((j) => !M.status[j]).length > 7);
      if (k < 0) continue;
      const stale = old(k), p = M.byGroup[k].filter((j) => !M.status[j] && M.unit[j] && !stale(j)).map((j) => [M.unit[j], j]).sort((a, b) => a[0] - b[0]);
      rows.push([`${name[0]}${name.slice(1).toLowerCase()} ${mg}`, p]);
    }
    const H = rows.length * 46 + 26, [svg, W, flip] = canvas("price-chart", H), flat = rows.flatMap((r) => r[1].map((p) => p[0]));
    const lo = Math.log(Math.min(...flat) * 0.9), hi = Math.log(Math.max(...flat) * 1.15), x = (v) => 14 + ((Math.log(v) - lo) / (hi - lo)) * (W - 60);
    rows.forEach(([name, p], k) => {
      const y = k * 46 + 34;
      svg.append(shape("text", { x: flip(12), y: y - 13, "font-size": 13.5, "font-weight": 700, fill: "#3a2d24" }, name));
      svg.append(shape("line", { x1: flip(x(p[0][0])), x2: flip(x(p[p.length - 1][0])), y1: y, y2: y, stroke: "#c4a87c", "stroke-width": 2 }));
      p.forEach(([v, j], n) => {
        const dot = shape("circle", { cx: flip(x(v)), cy: y, r: n ? 4.5 : 6, fill: n ? "#8a6d4b" : "#0f9d4f", stroke: "#fbf6ea", "stroke-width": 1.5 });
        dot.append(shape("title", {}, `${M.name[j]}: ${pounds(v)}`)); svg.append(dot);
      });
      const last = p[p.length - 1][0];
      svg.append(shape("text", { x: flip(x(last) + 9), y: y + 5, "font-size": 12.5, fill: "#3a2d24" }, both(`×${number(last / p[0][0], 1)}`, `×${number(last / p[0][0], 1)}`)));
    });
    $("price-chart").replaceChildren(svg, make("p", {}, make("small", {}, both("كل نقطة منتج، ومكانها سعر القرص. الأخضر هو الأرخص.", "Each dot is a product, placed by the price of one tablet. Green is the cheapest."))));
  }
  function ledger() {
    const p = facts.prices, times = p["dearest over cheapest, half the groups above"], g = facts["gone by price"], by = facts["by number of makers"];
    $("price-title").textContent = both(`نفس القرص، و${number(times, 1)} أضعاف السعر`, `The same tablet at ${number(times, 1)} times the price`);
    $("price-text").textContent = both(`في نص المجموعات اللي فيها تلات شركات أو أكتر، أغلى منتج بـ${number(times, 1)} أضعاف أرخص منتج أو أكتر، للقرص الواحد. نفس المادة ونفس التركيز ونفس الشكل، ومن غير الأسعار القليلة أوي اللي غالبًا قديمة.`, `In half of the groups with three companies or more, the dearest costs at least ${number(times, 1)} times the cheapest, tablet for tablet. Same ingredient, same strength, same form, leaving out prices so low that they are probably old.`);
    spread();
    $("gone-title").textContent = both("الرخيص أكتره ناقص", "Cheap medicines are missing more often");
    $("gone-text").textContent = both(`${percent(g[0].gone)} من الأدوية اللي علبتها بخمسة جنيه أو أقل مش متوفرة أو اتلغت، قصاد ${percent(g[6].gone)} من اللي بين ١٦٠ و٤٠٠. بس خد بالك: الدواء اللي خرج من السوق بيفضل مكتوب بآخر سعر ليه، فجزء من الفرق نتيجة مش سبب.`, `${percent(g[0].gone)} of medicines at five pounds a pack or less are unavailable or cancelled, against ${percent(g[6].gone)} of those between 160 and 400. Part of this runs the other way: a product that leaves the market keeps its last price.`);
    bars("gone-chart", g.map((r) => [r.to > 1e6 ? both(`أكتر من ${number(r.above)} ج`, `over EGP ${number(r.above)}`) : r.above ? both(`${number(r.above)}–${number(r.to)} ج`, `EGP ${r.above}–${r.to}`) : both(`لحد ${number(r.to)} ج`, `up to EGP ${r.to}`), r.gone, percent(r.gone)]));
    $("maker-title").textContent = both(`${number(by["1"])} دواء وراهم شركة واحدة`, `${number(by["1"])} medicines with one company behind them`);
    $("maker-text").textContent = both(`من ${number(facts.medicines)} دواء، ${percent(by["1"] / facts.medicines)} بتبيعه شركة واحدة بس. لو وقفت، مفيش بديل بنفس المادة. بعضهم لسه عليه براءة اختراع.`, `Of ${number(facts.medicines)} medicines, ${percent(by["1"] / facts.medicines)} are sold by a single company. If it stops, nothing else has the same ingredient. Some are still under patent.`);
    bars("maker-chart", Object.entries(by).map(([n, v]) => [n === "1" ? both("شركة واحدة", "one company") : n === "2" ? both("شركتين", "two") : n.startsWith("6") ? both("٦ أو أكتر", "six or more") : both(`${number(+n)} شركات`, `${n}`), v, number(v), n === "1" && "#b2321f"]));
    const s = facts["second makers"].find((r) => r.failing === 5 && r["given another maker"] === 50);
    $("shield-title").textContent = both("مين محتاج مصنع تاني؟", "Which medicines need a second maker?");
    $("shield-text").textContent = both(`لو أهم خمس شركات وقفوا مع بعض، ${number(s["worst before"])} دواء هيختفوا. لو ٥٠ دواء بس اتعمل لهم مصنع تاني، ومختارين صح، الرقم ينزل لـ${number(s["worst after"])}. ومفيش أي اختيار تاني لـ٥٠ دواء يقدر يعمل أحسن من كده، وده متأكدين منه حسابيًا.`, `If the five most critical companies stopped together, ${s["worst before"]} medicines would vanish. Give just 50 well-chosen medicines a second maker and that falls to ${s["worst after"]}. No other choice of 50 can do better, and that is proved, not guessed.`);
    bars("shield-chart", [[both("دلوقتي", "today"), s["worst before"], number(s["worst before"])], [both("٥٠ بقاعدة بسيطة", "50 by a simple rule"), s["by a simple rule"], number(s["by a simple rule"])], [both("٥٠ مختارين", "50 well chosen"), s["worst after"], number(s["worst after"]), "#0f9d4f"]], 40, 150);
    const t = facts.search.tests, day = t["Everyday Arabic spellings, by hand"];
    $("how-search").textContent = both(`الناس بتكتب الدواء زي ما بتسمعه. شبكة عصبية صغيرة جوه الصفحة بتقرأ الحروف، عربي أو إنجليزي، وبتلاقي الاسم اللي صوته قريب. اتجرّبت على ${number(day.model.asked)} اسم مكتوبين بالإيد عمرها ما شافتهم: الاسم الصح طلع في أول خمسة في ${percent(day.model["in first 5"])} من المرات. البحث العادي في الأسماء العربي المسجلة بيجيبه ${percent(day["nearest spelling on the list"]["in first 5"])}.`, `People write medicines as they hear them. A small neural network inside the page reads the letters, Arabic or Latin, and finds the name that sounds closest. On ${day.model.asked} everyday spellings written by hand, of names it had never seen, the right one was in its first five ${percent(day.model["in first 5"])} of the time. Ordinary matching on the recorded Arabic names manages ${percent(day["nearest spelling on the list"]["in first 5"])}.`);
    const f = facts.photos["phones kept for the test"], away = facts.photos["when the medicine is not on the list"];
    $("how-photo").textContent = both(`صوّر وش العلبة من أي ناحية، حتى لو مقلوبة. شبكتين صغيرين جوه التليفون بيلاقوا الكلام ويقروه، والصورة مش بتخرج منه. على ${number(f.photos)} صورة بتليفونين سبناهم للاختبار، طلع الدواء الصح بتركيزه الأول في ${number(f["right box first, before a rule was added because of them"])}، وبقوا ${number(f["right box first"])} بعد ما صلحنا غلطة ظهرت فيهم. دول ${number(facts.photos.medicines)} أدوية بس، فراجع الاسم بعينك. ولما شيلنا الدواء من القائمة، سكت في ${number(away["said nothing"])} من ${number(away.photos)} صورة بدل ما يخمّن.`, `Photograph the front of the box from any side, even upside down. Two small networks inside the phone find the writing and read it, and the photo never leaves. On ${f.photos} photos from two phones kept for the test, the right medicine and strength came first in ${f["right box first, before a rule was added because of them"]}, and in ${f["right box first"]} once a mistake they showed was fixed. That is ${facts.photos.medicines} medicines only, so check the name yourself. With the medicine taken off the list, it said nothing in ${away["said nothing"]} of ${away.photos} photos instead of guessing.`);
    $("how-care").textContent = both(`${number(facts.care["2"])} مجموعة مش بنعرض ليها بديل خالص: أدوية الأورام وزراعة الأعضاء والأدوية الحيوية. و${number(facts.care["1"])} مجموعة بنعرضها مع تحذير وسببه، زي أدوية الصرع والسيولة والغدة والمفعول الممتد.`, `${number(facts.care["2"])} groups get no alternative at all: cancer, transplant and biological medicines. Another ${number(facts.care["1"])} are shown with a warning and its reason, such as those for epilepsy, blood thinning, thyroid, or slow release.`);
  }

  function tries() {
    const words = ar() ? ["اوجمنتين", "بنادول", "كونكور", "جلوكوفاج", "نيكسيوم"] : ["augmenten", "كتافلام", "glucofage", "nexium", "zithromax"];
    $("tries").replaceChildren(both("جرّب:", "Try:"), ...words.map((w) => make("button", { type: "button", on: () => { $("q").value = w; $("q").focus(); suggest(); } }, w)));
  }
  function speak(lang) {
    root.lang = lang; root.dir = lang === "ar" ? "rtl" : "ltr";
    $("lang").textContent = lang === "ar" ? "English" : "العربية";
    document.title = both("بديل: نفس المادة الفعالة، بسعر تاني", "Badeel: the same active ingredient, another price");
    tries();
    if (M) { ledger(); show(); suggest(); $("found").hidden = true; }
  }
  $("lang").addEventListener("click", () => { const next = ar() ? "en" : "ar"; try { localStorage.setItem("badeel-lang", next); } catch { /* private window */ } speak(next); });
  let kept = null;
  try { kept = localStorage.getItem("badeel-lang"); } catch { /* private window */ }
  speak(kept === "en" ? "en" : "ar");

  let width = innerWidth;
  addEventListener("resize", () => { if (M && innerWidth !== width) { width = innerWidth; ledger(); } });
  (async function () {
    const get = async (p) => { const r = await fetch(p); if (!r.ok) throw new Error(p); return r; };
    try {
      const [m, names, weights, results, tests, photos] = await Promise.all([
        get("data/market.json").then((r) => r.json()), get("data/names.bin").then((r) => r.arrayBuffer()),
        get("data/search.json").then((r) => r.json()), get("results.json").then((r) => r.json()), get("search.json").then((r) => r.json()), get("reader.json").then((r) => r.json())]);
      M = m; facts = results; facts.search = tests; facts.photos = photos;
      M.byBrand = M.brands.map(() => []); M.byGroup = M.groups.map(() => []);
      M.brand.forEach((b, i) => { if (b >= 0) M.byBrand[b].push(i); });
      M.group.forEach((g, i) => { if (g >= 0) M.byGroup[g].push(i); });
      search = window.makeSearch(weights, M.brands, new Int8Array(names));
      $("lamp").textContent = ""; $("q").disabled = false; $("snap").hidden = !(window.Worker && window.createImageBitmap);
      ledger(); suggest();
    } catch (why) {
      console.error(why);
      $("lamp").replaceChildren(both("القائمة ما اتحملتش. افتح الصفحة تاني وانت متصل.", "The list did not load. Open the page again with a connection."));
    }
  })();

  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) navigator.serviceWorker.register("sw.js");
  let offer = null;
  addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); offer = e; $("install").hidden = false; });
  $("install-button").addEventListener("click", async () => { if (offer) { offer.prompt(); await offer.userChoice; $("install").hidden = true; } });
})();
