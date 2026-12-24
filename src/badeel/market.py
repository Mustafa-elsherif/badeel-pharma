"""The market as groups of interchangeable products: same ingredients, strength and form.

Two products are put together only when everything needed to compare them was read from their
labels. A missing strength, a loose description or an amount that could belong to either of two
ingredients keeps a product on its own.
"""

from __future__ import annotations

import csv
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .ingredients import comparable, split
from .names import Read, read

FAMILY = {  # forms that a pharmacist would treat as the same kind of thing
    "eye drops": "eye drops",
    "syringe": "injection",
    "vial": "injection",
    "ampoule": "injection",
    "injection": "injection",
    "infusion": "infusion",
    "suspension": "oral liquid",
    "syrup": "oral liquid",
    "oral solution": "oral liquid",
}
UNKNOWN = {"", "powder", "spray", "shampoo", "lotion", "mouth wash"}
BY_VOLUME = {"oral liquid", "oral drops", "eye drops", "ear drops", "nasal", "infusion"}
TOPICAL = {"cream", "ointment", "gel", "eye ointment"}
OLD = 0.3  # a price under this share of the group's middle price is probably out of date


@dataclass
class Product:
    row: int
    name: str
    arabic: str
    maker: str
    seller: str
    price: float
    drug_class: str
    ingredients: tuple[str, ...]
    label: Read
    strength: tuple | None = None  # comparable strength, or None when it cannot be known
    why_not: str = ""  # the reason it is on its own
    group: int = -1

    @property
    def family(self) -> str:
        return FAMILY.get(self.label.form, self.label.form)

    @property
    def sold(self) -> bool:
        return self.label.status == "sold"

    @property
    def unit_price(self) -> float | None:
        """Price of one tablet, sachet or ampoule, or of 1 ml or 1 g."""
        if self.price <= 0:
            return None
        size = self.label.size
        if self.family in BY_VOLUME | TOPICAL and size:
            total = size[0] / (1000 if size[1] == "mg" else 1) * (self.label.count or 1)
            return self.price / total if total else None
        if self.label.count:
            return self.price / self.label.count
        return self.price if self.family == "injection" else None


@dataclass
class Group:
    ingredients: tuple[str, ...]
    strength: tuple
    family: str
    release: str
    products: list[Product] = field(default_factory=list)

    @property
    def sold(self) -> list[Product]:
        return [p for p in self.products if p.sold]

    @property
    def makers(self) -> set[str]:
        return {p.maker for p in self.sold}

    @property
    def old_prices(self) -> set[int]:
        """Rows priced so far below the rest that the price has probably not been updated."""
        priced = [p for p in self.sold if p.unit_price]
        if len(priced) < 4:
            return set()
        middle = statistics.median(p.unit_price for p in priced)
        return {p.row for p in priced if p.unit_price < OLD * middle}


def _maker(text: str) -> tuple[str, str]:
    """Who makes it and who sells it: "ISIS PHARMA > BIOTECH EGYPT"."""
    parts = [p.strip(" .") for p in str(text).upper().split(">")]
    parts = [p for p in parts if p]
    return (parts[0], parts[-1]) if parts else ("", "")


def load(path: Path) -> list[Product]:
    out = []
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f)):
            maker, seller = _maker(r["manufacturer"])
            out.append(
                Product(
                    i,
                    " ".join(r["commercial_name_en"].split()),
                    " ".join(r["commercial_name_ar"].split()),
                    maker,
                    seller,
                    float(r["price_egp"] or 0),
                    r["drug_class"].strip(" ."),
                    split(r["scientific_name"]) if r["scientific_name"].strip() else (),
                    read(r["commercial_name_en"]),
                )
            )
    return out


def _amounts(p: Product) -> tuple | None:
    """The strength in one shape: per tablet or container, or per ml for liquids."""
    label = p.label
    if not label.strength:
        return None
    parts = label.strength
    if p.family == "injection" and label.per and label.per[1] == "ml":
        # what is in one vial matters, not only how concentrated it is
        volume = label.per[0] if label.per[0] != 1 else label.size and label.size[0]
        if volume:
            return tuple(
                (round(v * volume / label.per[0], 4), k, f"in {volume:g} ml") for v, k in parts
            )
    if label.per:
        amount, unit = label.per
        if unit == "ml":
            return tuple((round(v / amount, 4), k, "ml") for v, k in parts)
        return tuple((round(v, 4), k, unit) for v, k in parts) if amount == 1 else None
    return tuple((round(v, 4), k, "") for v, k in parts)


def _totals(products: list[Product]) -> dict:
    """For each combination, the split behind each total: 1 g of amoxicillin with clavulanic
    acid is 875 + 125, because no other listed pair adds up to it."""
    seen = defaultdict(Counter)
    for p in products:
        s = _amounts(p)
        whole = s and len(p.ingredients) > 1 and len(s) == len(p.ingredients)
        if whole and len({(k, per) for _, k, per in s}) == 1:
            total = sum(v for v, _, _ in s)
            seen[p.ingredients, p.family, s[0][1:]][round(total, 3), s] += 1
    return seen


def _from_total(p: Product, s: tuple, totals: dict) -> tuple | None:
    known = totals.get((p.ingredients, p.family, s[0][1:]))
    if not known:
        return None
    close = Counter()
    for (total, parts), n in known.items():
        if abs(total - s[0][0]) <= 0.02 * total:
            close[tuple(sorted(parts))] += n
    if len(close) != 1:
        return None
    best = next(iter(close))
    return next(parts for (_, parts) in known if tuple(sorted(parts)) == best)


def compare(products: list[Product]) -> list[Group]:
    """Decide each product's comparable strength, then gather those that match in everything."""
    medicines = [p for p in products if comparable(p.ingredients)]
    for p in products:
        if not p.ingredients:
            p.why_not = "no composition listed"
        elif not comparable(p.ingredients):
            p.why_not = "not a medicine with a few named ingredients"
        elif p.family in UNKNOWN:
            p.why_not = "form not known"
    totals = _totals(medicines)
    orders = defaultdict(Counter)
    for p in medicines:
        if p.why_not:
            continue
        s = _amounts(p)
        n = len(p.ingredients)
        if s is None:
            p.why_not = "no strength on the label"
        elif len(s) == n:
            p.strength = s
            if n > 1:
                orders[p.ingredients, p.family, tuple(sorted(s))][s] += 1
        elif len(s) == 1 and n > 1:
            p.strength = _from_total(p, s, totals)
            if p.strength is None:
                p.why_not = "one amount for several ingredients"
        else:
            p.why_not = "amounts do not match the ingredients"
    # 5/10 and 10/5 of the same pair cannot both be right in alphabetical order
    for p in medicines:
        if p.strength and len(p.ingredients) > 1:
            seen = orders[p.ingredients, p.family, tuple(sorted(p.strength))]
            if len(seen) > 1:
                p.strength, p.why_not = None, "amounts listed in different orders"
    found: dict[tuple, Group] = {}
    for p in medicines:
        if p.strength and not p.why_not:
            key = (p.ingredients, p.strength, p.family, p.label.release)
            found.setdefault(key, Group(*key)).products.append(p)
    groups = sorted(found.values(), key=lambda g: (g.ingredients, g.family, str(g.strength)))
    for i, g in enumerate(groups):
        for p in g.products:
            p.group = i
    return groups
