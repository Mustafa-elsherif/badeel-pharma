"""Questions about the list: which medicine is meant, what matches it, and how safe a change is."""

from __future__ import annotations

import re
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

NEAR = 0.3  # how much less alike than the best match a suggestion may be
RELEASED = {
    "modified": "slow release",
    "enteric": "enteric coated",
    "under the tongue": "kept under the tongue",
    "in the cheek": "kept in the cheek",
}
TAKEN = {"melts": "melts in the mouth", "chewed": "chewed", "in water": "put in water first"}
ORDER = "the strengths are as printed on the box, not in the order of the ingredients here"
LEVEL = ["a pharmacist can offer it", "ask the doctor first", "only the treating doctor decides"]


def amount(strength: tuple, micro: bool = False) -> str:
    """(5, mg, ml) as "5 mg/ml", and in micrograms where that is what the boxes print."""
    out = []
    for v, unit, per in strength:
        if unit == "%":
            text = f"{v:g}%"
        elif unit == "mg" and (micro and v < 10 or v < 0.1):
            text = f"{round(v * 1000, 4):g} mcg"
        else:
            text = f"{v:,.10g} {'IU' if unit == 'iu' else unit}"
        out.append(f"{text} {per}" if per.startswith("in ") else f"{text}/{per}" if per else text)
    return " + ".join(out)


def _tight(name: str) -> str:
    return re.sub(r"\s|\.(?!\d)", "", name.upper())


class Market:
    """A list of products, read once and ready to answer."""

    def __init__(self, products: list[Product]):
        self.products = products
        self.groups = compare(self.products)
        self.by_brand: dict[str, list[Product]] = defaultdict(list)
        for p in self.products:
            name = simple(p.label.brand)
            if len(name) >= 2 and (p.group >= 0 or comparable(p.ingredients)):
                self.by_brand[name].append(p)
        self.by_name = {_tight(p.name): p for p in reversed(self.products)}
        self.brands = sorted(self.by_brand)
        self.encoder = Encoder()
        self.index = np.round(self.encoder(self.brands) * 127) / 127

    @classmethod
    def open(cls, folder: Path = Path("data")) -> Market:
        """The real list, downloaded the first time."""
        return cls(load(data.fetch(folder)))

    def find(self, text: str, count: int = 8) -> list[str]:
        """Brand names for what was typed: those that begin that way, then those that sound so."""
        asked = simple(text)
        if not asked:
            return []
        near = (self.encoder([asked]) @ self.index.T)[0]
        begins = np.zeros(len(near))
        for i, name in enumerate(self.brands):
            if name == asked:
                begins[i] = 3
            elif name.startswith(asked + " "):
                begins[i] = 2.5 - len(name) / 100
            elif len(asked) > 2 and name.startswith(asked):
                begins[i] = 1.5 - len(name) / 100
        best = np.argsort(-(near + begins), kind="stable")[:count]
        good = near.max() - NEAR
        return [self.brands[i] for i in best if begins[i] or near[i] > good]

    def packs(self, brand: str) -> list[Product]:
        return self.by_brand.get(simple(brand), [])

    def product(self, name: str) -> Product | None:
        """One product, by its whole name in the list; spaces and loose dots do not count."""
        return self.by_name.get(_tight(name))

    def care(self, group: Group) -> tuple[int, str]:
        return care(group.ingredients, group.family, group.release, group.products[0].drug_class)

    def alternatives(self, p: Product) -> dict:
        """Everything that matches a product, or why nothing is offered. Cheapest first, with
        prices that are probably out of date at the end."""
        base = {"product": p.name, "status": p.label.status, "pack_price_egp": p.price}
        if p.group < 0:
            return base | {"alternatives": [], "why_none": p.why_not}
        g = self.groups[p.group]
        level, why = self.care(g)
        out = base | {
            "active_ingredients": list(g.ingredients),
            "strength": amount(g.strength, g.micro),
            "form": g.family + (f", {RELEASED[g.release]}" if g.release else ""),
            "care": LEVEL[level],
        }
        if len(set(g.strength)) > 1:
            out["strength_order"] = ORDER
        if why:
            out |= {"why_care": REASONS[why][1], "why_care_ar": REASONS[why][0]}
        if level == SPECIALIST:
            return out | {
                "alternatives": [],
                "why_none": "not offered for this kind of medicine",
                "companies_selling_it": sorted(g.makers),
            }
        old = g.old_prices
        same = sorted(
            (q for q in g.sold if q is not p and q.fits(p)),
            key=lambda q: (q.row in old, q.unit_price or 1e9, q.name),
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
                "price_may_be_old": q.row in old,
            }
            | ({"taken": TAKEN[q.label.how]} if q.label.how else {})
            for q in same
        ]
        if not same:
            out["why_none"] = "nothing else on the list matches it and is sold"
        return out

    def makers(self) -> dict[str, set[str]]:
        """Each medicine that can be bought now, in any strength, and who makes it."""
        return medicines(prescribed(self.groups))


__all__ = ["LEVEL", "NONE", "Market", "amount"]
