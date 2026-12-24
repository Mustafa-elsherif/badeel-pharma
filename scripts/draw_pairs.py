"""Draw random pairs of matched products for a person to read.

    python scripts/draw_pairs.py 200 7 > pairs.txt

A group is drawn at random among those with more than one brand, then two brands inside it, so
that small groups are read as often as large ones. The results of the last reading are in
docs/evaluation.md.
"""

from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

from badeel.ask import Market, amount

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    count, seed = (int(a) for a in sys.argv[1:3])
    market = Market.open(ROOT / "data")
    with (ROOT / "data" / "medicines.csv").open(encoding="utf-8-sig", newline="") as f:
        said = [" ".join(r["scientific_name"].split()) for r in csv.DictReader(f)]
    rng = random.Random(seed)
    groups = [g for g in market.groups if len({p.label.brand for p in g.products}) > 1]
    n = 0
    while n < count:
        g = rng.choice(groups)
        a, b = rng.sample(g.products, 2)
        if a.label.brand == b.label.brand or not a.fits(b):
            continue
        n += 1
        form = f"{g.family} {g.release}".strip()
        what = said[a.row] if said[a.row] == said[b.row] else f"{said[a.row]} || {said[b.row]}"
        print(f"{n}. {a.name} = {b.name} | {what} | {amount(g.strength, g.micro)}, {form}")


if __name__ == "__main__":
    main()
