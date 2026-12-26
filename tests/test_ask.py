import json

import pytest

from badeel import cli
from badeel.ask import Market, amount


def like(market, name):
    p = market.product(name)
    assert p is not None, name
    return market.alternatives(p)


def test_a_name_is_found_with_loose_spacing(market):
    assert market.product("augmentin 1 gm 14 F.C. TABS") is not None
    assert market.product("AUGMENTIN 1 GM 15 F.C.TABS.") is None
    # a dot between figures is part of the strength, not decoration
    assert market.product("CONCOR COR 25 MG 30 F.C. TABS.") is None


def test_the_cheapest_comes_first_and_doubtful_prices_last(market):
    a = like(market, "AUGMENTIN 1 GM 14 F.C.TABS.")
    names = [q["name"] for q in a["alternatives"]]
    sure = [q for q in a["alternatives"] if not q["price_may_be_old"]]
    assert names[-1].startswith("E-MOXCLAV") and a["alternatives"][-1]["price_may_be_old"]
    assert [q["price_of_one_egp"] for q in sure] == sorted(q["price_of_one_egp"] for q in sure)
    assert "as printed on the box" in a["strength_order"]
    assert a["strength"] == "875 mg + 125 mg" and a["care"] == "a pharmacist can offer it"
    assert "AUGMENTIN 1 GM 14 F.C.TABS." not in names


@pytest.mark.parametrize(
    "name", ["GLIVEC 400 MG 30 F.C.TABS.", "LANTUS SOLOSTAR 100 I.U./ML 5 PENS"]
)
def test_nothing_is_offered_for_cancer_or_insulin(market, name):
    a = like(market, name)
    assert a["alternatives"] == [] and a["care"] == "only the treating doctor decides"
    assert a["why_care"] and a["why_care_ar"]


def test_a_warning_travels_with_the_alternatives(market):
    a = like(market, "TEGRETOL 200MG 30 TAB.")
    assert a["care"] == "ask the doctor first" and "seizures" in a["why_care"]
    names = {q["name"] for q in a["alternatives"]}
    assert "CARBATOL 200 MG 20 TABS." in names
    assert not any("CR" in n.split() for n in names), "slow release is another medicine"


def test_a_product_that_cannot_be_compared_says_why(market):
    assert like(market, "KNEE BRACE")["why_none"] == "no composition listed"
    assert like(market, "PANADOL EXTRA 24 F.C. TABS.")["why_none"] == "no strength on the label"


def test_amounts_are_written_as_boxes_write_them():
    assert amount(((0.05, "mg", ""),)) == "50 mcg"
    assert amount(((5, "mg", "ml"),)) == "5 mg/ml"
    assert amount(((600000, "iu", "in 1.5 ml"),)) == "600,000 IU in 1.5 ml"
    assert amount(((1, "%", ""),)) == "1%"


@pytest.mark.parametrize(
    ("typed", "meant"),
    [
        ("اوجمنتين", "AUGMENTIN"),
        ("كونكور", "CONCOR"),
        ("تجريتول", "TEGRETOL"),
        ("بروفين", "BRUFEN"),
        ("جلوكوفاج", "GLUCOPHAGE"),
        ("nexiam", "NEXIUM"),
        ("concor", "CONCOR"),
    ],
)
def test_names_are_found_by_sound(market, typed, meant):
    assert market.find(typed)[0] == meant


def test_strange_text_is_not_an_error(market):
    for text in ("", "   ", "؟؟؟", "<script>", "x" * 500, "١٢٣", "\u202e"):
        assert isinstance(market.find(text), list)


def test_the_command_line(market, monkeypatch, capsys):
    monkeypatch.setattr(Market, "open", classmethod(lambda cls, folder: market))
    assert cli.main(["find", "كونكور"]) == 0
    assert capsys.readouterr().out.startswith("CONCOR: bisoprolol")
    assert cli.main(["like", "AUGMENTIN 1 GM 14 F.C.TABS."]) == 0
    out = capsys.readouterr().out
    assert "AMOXICILLIN + CLAVULANIC ACID, 875 mg + 125 mg" in out and "price may be old" in out
    assert cli.main(["like", "glivec"]) == 1
    assert "GLIVEC 400 MG" in capsys.readouterr().err
    assert cli.main(["like", "--json", "GLIVEC 400 MG 30 F.C.TABS."]) == 0
    assert json.loads(capsys.readouterr().out)["alternatives"] == []
    assert cli.main(["weak", "1"]) == 0
    assert "medicines would have" in capsys.readouterr().out
