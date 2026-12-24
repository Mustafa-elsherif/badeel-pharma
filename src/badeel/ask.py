"""Questions about the list: which medicine is meant, what matches it, and how safe a change is."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import numpy as np

from . import data
from .care import NONE, REASONS, SPECIALIST, care
from .ingredients import comparable
from .market import Group, Product, compare, load
from .search import Encoder
from .spell import simple
from .supply import medicines, prescribed

LEVEL = ["a pharmacist can offer it", "ask the doctor first", "only the treating doctor decides"]


def amount(strength: tuple) -> str:
    """(5, mg, ml) as "5 mg/ml", and small amounts in micrograms as boxes print them."""
    out = []
    for v, unit, per in strength:
        if unit == "%":
            text = f"{v:g}%"
        elif unit == "mg" and v < 0.1:
            text = f"{round(v * 1000, 4):g} mcg"
        else:
            text = f"{v:,.10g} {'IU' if unit == 'iu' else unit}"
        out.append(f"{text} {per}" if per.startswith("in ") else f"{text}/{per}" if per else text)
    return " + ".join(out)


class Market:
    """The whole list, read once."""

    def __init__(self, folder: Path = Path("data")):
        self.products = load(data.fetch(folder))
        self.groups = compare(self.products)
        self.by_brand: dict[str, list[Product]] = defaultdict(list)
        for p in self.products:
            name = simple(p.label.brand)
            if len(name) >= 2 and (p.group >= 0 or comparable(p.ingredients)):
                self.by_brand[name].append(p)
        self.brands = sorted(self.by_brand)
        self.encoder = Encoder()
        self.index = np.round(self.encoder(self.brands) * 127) / 127

    def find(self, text: str, count: int = 8) -> list[str]:
        """Brand names for what was typed: those that begin that way, then those that sound so."""
        asked = simple(text)
        if not asked:
            return []
        score = (self.encoder([asked]) @ self.index.T)[0]
        for i, name in enumerate(self.brands):
            if name == asked:
                score[i] += 3
            elif name.startswith(asked + " "):
                score[i] += 2.5 - len(name) / 100
            elif len(asked) > 2 and name.startswith(asked):
                score[i] += 1.5 - len(name) / 100
        best = np.argsort(-score, kind="stable")[:count]
        top = score[best[0]]
        keep = [i for k, i in enumerate(best) if k < 3 or score[i] > min(top - 0.45, 0.62)]
        return [self.brands[i] for i in keep]

    def packs(self, brand: str) -> list[Product]:
        return self.by_brand.get(simple(brand), [])

    def product(self, name: str) -> Product | None:
        """One product, by the exact name in the list."""
        wanted = " ".join(name.upper().split())
        return next((p for p in self.products if p.name.upper() == wanted), None)

    def care(self, group: Group) -> tuple[int, str]:
        return care(group.ingredients, group.family, group.release, group.products[0].drug_class)

    def alternatives(self, p: Product) -> dict:
        """Everything that matches a product, cheapest first, or why nothing is offered."""
        base = {"product": p.name, "status": p.label.status, "pack_price_egp": p.price}
        if p.group < 0:
            return base | {"alternatives": [], "why_none": p.why_not}
        g = self.groups[p.group]
        level, why = self.care(g)
        out = base | {
            "active_ingredients": list(g.ingredients),
            "strength": amount(g.strength),
            "form": f"{g.family}{', slow release' if g.release == 'modified' else ''}"
            + (", enteric coated" if g.release == "enteric" else ""),
            "care": LEVEL[level],
        }
        if why:
            out |= {"why_care": REASONS[why][1], "why_care_ar": REASONS[why][0]}
        if level == SPECIALIST:
            return out | {
                "alternatives": [],
                "why_none": "not offered for this kind of medicine",
                "companies_selling_it": sorted(g.makers),
            }
        same = sorted(
            (q for q in g.sold if q is not p), key=lambda q: (q.unit_price or 1e9, q.name)
        )
        mine = p.unit_price
        out["alternatives"] = [
            {
                "name": q.name,
                "arabic_name": q.arabic,
                "company": q.maker,
                "pack_price_egp": q.price,
                "price_of_one_egp": round(q.unit_price, 3) if q.unit_price else None,
                "against_yours": round(q.unit_price / mine, 2) if mine and q.unit_price else None,
            }
            for q in same
        ]
        if not same:
            out["why_none"] = "nothing else on the list matches it and is sold"
        return out

    def makers(self) -> dict[str, set[str]]:
        """Each medicine that can be bought now, in any strength, and who makes it."""
        return medicines(prescribed(self.groups))


__all__ = ["LEVEL", "NONE", "Market", "amount"]
