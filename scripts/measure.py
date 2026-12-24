"""Measure the market: prices, what has gone, and how many makers stand behind each medicine.

Writes docs/results.json. Takes about a minute.
"""

from __future__ import annotations

import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from badeel import data
from badeel.care import SPECIALIST, care
from badeel.ingredients import comparable
from badeel.market import Group, compare, load
from badeel.supply import SOFT, medicines, prescribed, shield, worst

ROOT = Path(__file__).resolve().parent.parent
STEPS = (0, 5, 10, 20, 40, 80, 160, 400, 1e9)


def spreads(groups: list[Group]) -> dict:
    """How many times the cheapest the dearest costs, a tablet, in groups anyone can compare."""
    all_prices, likely = [], []
    for g in groups:
        level, _ = care(g.ingredients, g.family, g.release, g.products[0].drug_class)
        priced = [p for p in g.sold if p.unit_price]
        if level == SPECIALIST or len(g.makers) < 3 or len(priced) < 3:
            continue
        old = g.old_prices
        now = [p.unit_price for p in priced if p.row not in old]
        likely.append((max(now) / min(now), statistics.median(now) / min(now)))
        all_prices.append(max(p.unit_price for p in priced) / min(p.unit_price for p in priced))
    top = sorted(a for a, _ in likely)
    return {
        "groups with three makers or more": len(likely),
        "dearest over cheapest, half the groups above": round(statistics.median(top), 2),
        "one group in ten above": round(top[int(0.9 * len(top))], 1),
        "middle price over cheapest, half the groups above": round(
            statistics.median(b for _, b in likely), 2
        ),
        "dearest over cheapest, with prices that may be old": round(
            statistics.median(all_prices), 2
        ),
        "prices that may be old": sum(len(g.old_prices) for g in groups),
    }


def gone(groups: list[Group]) -> list[dict]:
    """The share marked not available or cancelled, by the price of a pack."""
    seen, lost = Counter(), Counter()
    for g in groups:
        for p in g.products:
            if p.label.status in ("sold", "not available", "cancelled") and p.price > 0:
                step = next(i for i in range(len(STEPS) - 1) if p.price <= STEPS[i + 1])
                seen[step] += 1
                lost[step] += not p.sold
    return [
        {
            "above": STEPS[i],
            "to": STEPS[i + 1],
            "products": seen[i],
            "gone": round(lost[i] / seen[i], 4),
        }
        for i in range(len(STEPS) - 1)
    ]


def listed(products) -> dict:
    """The Drug Authority's list of products whose equivalents it supports, beside this one."""
    makers, known, medicine = defaultdict(set), set(), set()
    for p in products:
        key = "+".join(p.ingredients), {"infusion": "injection"}.get(p.family, p.family)
        known.add(key)
        if comparable(p.ingredients) and p.drug_class and not SOFT.search(p.drug_class):
            medicine.add(key)
        if p.sold:
            makers[key].add(p.maker)
    with (ROOT / "reference" / "eda_support_2026q3.csv").open(encoding="utf-8") as f:
        asked = [
            (r["generic"], {"infusion": "injection"}.get(r["form"], r["form"]))
            for r in csv.DictReader(f)
        ]
    here = [len(makers.get(k, ())) for k in asked if k in known]
    rest = [len(makers.get(k, ())) for k in medicine - set(asked)]
    return {
        "on the list": len(asked),
        "found here in the same form": len(here),
        "with three makers or fewer": sum(n <= 3 for n in here),
        "with one maker or none": sum(n <= 1 for n in here),
        "share of those": round(sum(n <= 1 for n in here) / len(here), 3),
        "the same share of other medicines": round(sum(n <= 1 for n in rest) / len(rest), 3),
    }


def main() -> None:
    products = load(data.fetch(ROOT / "data"))
    groups = compare(products)
    kinds = [care(g.ingredients, g.family, g.release, g.products[0].drug_class) for g in groups]
    made_by = medicines(prescribed(groups))
    out = {
        "products": len(products),
        "compared": sum(len(g.products) for g in groups),
        "why not": dict(Counter(p.why_not for p in products if p.why_not).most_common()),
        "groups": len(groups),
        "groups with a choice": sum(len({p.label.brand for p in g.sold}) > 1 for g in groups),
        "care": {str(k): n for k, n in Counter(level for level, _ in kinds).items()},
        "reasons": dict(Counter(why for _, why in kinds if why).most_common()),
        "prices": spreads(groups),
        "gone by price": gone(groups),
        "medicines": len(made_by),
        "by number of makers": {
            str(n): sum(len(b) == n for b in made_by.values()) for n in range(1, 6)
        }
        | {"6 or more": sum(len(b) >= 6 for b in made_by.values())},
        "failures": [],
        "authority list": listed(products),
    }
    for k in (1, 3, 5, 10):
        w = worst(made_by, k)
        out["failures"].append(
            {"makers": k, "lost": len(w.lost), "proved": w.proved, "which": w.makers}
        )
        print(k, "makers:", len(w.lost), "medicines", flush=True)
    single = [m for m in sorted(made_by) if len(made_by[m]) == 1]
    size = Counter(next(iter(made_by[m])) for m in single)
    simple = sorted(single, key=lambda m: -size[next(iter(made_by[m]))])
    out["second makers"] = []
    for k in (3, 5):
        for n in (25, 50):
            s = shield(made_by, n, k)
            rest = {m: b for m, b in made_by.items() if m not in simple[:n]}
            out["second makers"].append(
                {
                    "failing": k,
                    "given another maker": n,
                    "worst before": len(worst(made_by, k).lost),
                    "worst after": len(s.worst.lost),
                    "no choice beats": s.at_least,
                    "by a simple rule": len(worst(rest, k).lost),
                    "which": s.medicines,
                }
            )
            print(out["second makers"][-1] | {"which": len(s.medicines)}, flush=True)
    text = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    (ROOT / "docs" / "results.json").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
