"""The same questions for an AI assistant, over the Model Context Protocol.

The server decides what is safe to show, not the assistant: for cancer, transplant and
biological medicines the tools return no alternatives at all, so there is nothing to pass on.
"""

from __future__ import annotations

from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from . import __version__
from .ask import Market
from .supply import worst

READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)
RULES = """Medicines sold in Egypt, from a public list dated June 2026.
First call find_medicine with the name as the person wrote it, in Arabic or Latin letters, and
let them choose the exact pack: strength and form matter. Then call alternatives with that name.
Always pass on the care line and its reason. The pharmacist or doctor has the last word. Prices
and availability may have changed; the Egyptian Drug Authority answers on 15301."""
LONGEST = 80  # letters in a name; nothing on the list is longer


def build(folder: Path = Path("data"), ready: Market | None = None) -> MCPServer:
    server = MCPServer("badeel", version=__version__, instructions=RULES)
    kept = [ready] if ready else []

    def market() -> Market:
        if not kept:
            kept.append(Market.open(folder))
        return kept[0]

    @server.tool(annotations=READ_ONLY)
    def find_medicine(name: str) -> list[dict]:
        """Which medicines a name could mean, however it is spelled, with every pack sold."""
        m = market()
        return [
            {
                "brand": brand,
                "active_ingredients": list(m.packs(brand)[0].ingredients),
                "packs": [
                    {"name": p.name, "pack_price_egp": p.price, "status": p.label.status}
                    for p in m.packs(brand)[:20]
                ],
            }
            for brand in m.find(name[:LONGEST], 5)
        ]

    @server.tool(annotations=READ_ONLY)
    def alternatives(product: str) -> dict:
        """What has the same active ingredient, strength and form as one exact product, cheapest
        first, with how careful to be. The name must be one that find_medicine returned."""
        m = market()
        p = m.product(product[: 4 * LONGEST])
        if p is None:
            return {"error": "No product has exactly this name. Call find_medicine first."}
        found = m.alternatives(p)
        found["alternatives"] = found["alternatives"][:25]
        return found

    @server.tool(annotations=READ_ONLY)
    def supply_risk(makers: int = 3) -> dict:
        """The companies whose stop, together, would leave the most medicines with no maker."""
        made_by = market().makers()
        w = worst(made_by, max(1, min(makers, 10)))
        return {
            "companies": w.makers,
            "medicines_lost": [m.lower() for m in w.lost],
            "out_of": len(made_by),
            "proved_to_be_the_worst": w.proved,
        }

    return server
