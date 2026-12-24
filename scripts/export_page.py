"""Write what the page carries in the phone: medicines, groups, makers and the name index.

docs/data/market.json   products and groups, as columns
docs/data/names.bin     where each brand name sits for the search model, a byte a number
docs/data/search.json   the model's weights
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np

from badeel import data
from badeel.care import REASONS, care
from badeel.ingredients import comparable
from badeel.market import compare, load
from badeel.search import Encoder
from badeel.spell import simple

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data"
STATUS = ["sold", "not available", "cancelled", "not yet sold", "smuggled", "hospitals only"]
HOW = ["", "melts", "chewed", "in water"]
ROUTES = ["muscle", "vein", "under the skin", "joint", "eye"]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    products = load(data.fetch(ROOT / "data"))
    groups = compare(products)
    kept = [p for p in products if comparable(p.ingredients) or p.group >= 0]
    makers = sorted({p.maker for p in kept})
    actives = sorted({i for p in kept for i in p.ingredients})
    families = sorted({p.family for p in kept})
    whys = sorted({p.why_not for p in kept})
    reasons = list(REASONS)
    brands = sorted({simple(p.label.brand) for p in kept if len(simple(p.label.brand)) >= 2})
    at = {b: i for i, b in enumerate(brands)}
    where = {m: i for i, m in enumerate(makers)}
    active = {a: i for i, a in enumerate(actives)}

    def number(v, digits):
        return None if v is None else round(v, digits)

    level = []
    for g in groups:
        how, why = care(g.ingredients, g.family, g.release, g.products[0].drug_class)
        level.append(
            [
                [active[i] for i in g.ingredients],
                [[round(v, 4), unit, per] for v, unit, per in g.strength],
                families.index(g.family),
                g.release,
                how,
                reasons.index(why) if why else -1,
                int(g.micro),
            ]
        )
    market = {
        "makers": makers,
        "actives": actives,
        "families": families,
        "whys": whys,
        "reasons": [REASONS[r] for r in reasons],
        "brands": brands,
        "groups": level,
        "name": [p.name for p in kept],
        "arabic": [p.arabic for p in kept],
        "brand": [at.get(simple(p.label.brand), -1) for p in kept],
        "maker": [where[p.maker] for p in kept],
        "price": [number(p.price, 2) for p in kept],
        "unit": [number(p.unit_price, 3) for p in kept],
        "count": [number(p.label.count, 0) for p in kept],
        "status": [STATUS.index(p.label.status) for p in kept],
        "group": [p.group for p in kept],
        "how": [HOW.index(p.label.how) for p in kept],
        "routes": [sum(1 << ROUTES.index(r) for r in p.label.routes) for p in kept],
        "why": [whys.index(p.why_not) for p in kept],
        "alone": [[active[i] for i in p.ingredients] if p.group < 0 else 0 for p in kept],
    }
    text = json.dumps(market, ensure_ascii=False, separators=(",", ":"))
    (OUT / "market.json").write_text(text, encoding="utf-8")
    vectors = Encoder()(brands)
    np.round(vectors * 127).astype(np.int8).tofile(OUT / "names.bin")
    shutil.copy(ROOT / "src" / "badeel" / "search.json", OUT / "search.json")
    print(len(kept), "products,", len(brands), "brand names,", len(groups), "groups")
    for f in sorted(OUT.iterdir()):
        print(f"{f.name}: {f.stat().st_size / 1000:.0f} kB")


if __name__ == "__main__":
    main()
