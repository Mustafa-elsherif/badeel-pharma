"""badeel: ask about medicines sold in Egypt.

badeel find "اوجمنتين"               which medicine is meant
badeel like "AUGMENTIN 1 GM 14 F.C. TABS."   what has the same ingredient, strength and form
badeel weak 5                        the makers whose stop would hurt the most
badeel mcp                           the same questions, for an AI assistant
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .ask import Market
from .supply import worst


def show_like(market: Market, asked: str) -> int:
    p = market.product(asked)
    if p is None:
        names = market.find(asked)
        packs = market.packs(names[0]) if names else []
        print(f"No product has exactly the name {asked!r}.", file=sys.stderr)
        if packs:
            print("Closest packs:", *(f"  {q.name}" for q in packs[:12]), sep="\n", file=sys.stderr)
        return 1
    a = market.alternatives(p)
    print(p.name, "|", p.arabic, "|", p.maker)
    if "active_ingredients" in a:
        print(f"{' + '.join(a['active_ingredients'])}, {a['strength']}, {a['form']}")
        if "strength_order" in a:
            print("Note:", a["strength_order"])
        print("Care:", a["care"] + (f". {a['why_care']}" if "why_care" in a else ""))
    if not a["alternatives"]:
        print("Nothing to offer:", a["why_none"])
        return 0
    wide = max(len(q["name"]) for q in a["alternatives"])
    for q in a["alternatives"]:
        one = f"{q['price_of_one_egp']:9.2f}" if q["price_of_one_egp"] else " " * 9
        note = "  (price may be old)" if q["price_may_be_old"] else ""
        print(f"{one}  {q['name']:<{wide}}  {q['pack_price_egp']:8.2f}  {q['company']}{note}")
    print("First column: one tablet, ampoule, ml or g. Then the pack. EGP, June 2026.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="badeel", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--data", type=Path, default=Path("data"), help="where the list is kept")
    ask = parser.add_subparsers(dest="ask", required=True)
    one = ask.add_parser("find", help="which medicine is meant")
    one.add_argument("name")
    one = ask.add_parser("like", help="what matches a product")
    one.add_argument("name")
    one.add_argument("--json", action="store_true")
    one = ask.add_parser("weak", help="the makers whose stop would hurt the most")
    one.add_argument("makers", type=int, choices=range(1, 21), metavar="1-20")
    ask.add_parser("mcp", help="serve an AI assistant over stdio")
    a = parser.parse_args(argv)

    if a.ask == "mcp":
        from .server import build

        build(a.data).run()
        return 0
    market = Market.open(a.data)
    if a.ask == "find":
        for name in market.find(a.name):
            packs = market.packs(name)
            print(f"{name}: {' + '.join(packs[0].ingredients).lower()}")
            print(*(f"    {p.name}" for p in packs[:6]), sep="\n")
        return 0
    if a.ask == "like":
        p = market.product(a.name)
        if a.json and p:
            print(json.dumps(market.alternatives(p), ensure_ascii=False, indent=1))
            return 0
        return show_like(market, a.name)
    made_by = market.makers()
    w = worst(made_by, a.makers)
    print(f"If these stopped together, {len(w.lost)} of {len(made_by)} medicines would have")
    print("nobody left to make them" + (":" if w.proved else " (best found, not proved):"))
    print(*(f"  {m}" for m in w.makers), sep="\n")
    print("Lost:", ", ".join(m.lower() for m in w.lost))
    return 0


if __name__ == "__main__":
    sys.exit(main())
