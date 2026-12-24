import asyncio

import pytest

pytest.importorskip("mcp")

from mcp import Client  # noqa: E402

from badeel.server import build  # noqa: E402


def ask(market, *calls):
    async def talk():
        async with Client(build(ready=market)) as client:
            tools = (await client.list_tools()).tools
            return tools, [await client.call_tool(name, given) for name, given in calls]

    return asyncio.run(talk())


def told(result):
    return " ".join(part.text for part in result.content)


def test_every_tool_only_reads(market):
    tools, _ = ask(market)
    assert {t.name for t in tools} == {"find_medicine", "alternatives", "supply_risk"}
    assert all(t.annotations.read_only_hint for t in tools)


def test_an_assistant_can_go_from_a_misheard_name_to_the_answer(market):
    _, (found, like) = ask(
        market,
        ("find_medicine", {"name": "اوجمنتين"}),
        ("alternatives", {"product": "AUGMENTIN 1 GM 14 F.C.TABS."}),
    )
    assert "AUGMENTIN 1 GM 14 F.C.TABS." in told(found)
    assert "HIBIOTIC 1 GM 16 TABS." in told(like)


def test_the_server_never_names_a_substitute_for_a_cancer_medicine(market):
    _, (r,) = ask(market, ("alternatives", {"product": "GLIVEC 400 MG 30 F.C.TABS."}))
    assert "IMATINIB MYLAN 400" not in told(r) and "only the treating doctor" in told(r)


def test_unknown_names_and_long_text_are_answered_plainly(market):
    _, (a, b, c) = ask(
        market,
        ("alternatives", {"product": "NOTHING 5 MG"}),
        ("find_medicine", {"name": "ا" * 100_000}),
        ("supply_risk", {"makers": 10**9}),
    )
    assert "find_medicine first" in told(a)
    assert not b.is_error and not c.is_error
