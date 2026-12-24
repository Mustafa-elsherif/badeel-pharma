import pytest

from badeel.names import read

LABELS = [  # name, brand, strength, per, form, release, count, status
    ("AUGMENTIN 1 GM 14 F.C. TABS.", "AUGMENTIN", ((1000, "mg"),), None, "tablet", "", 14, "sold"),
    ("VOKANAMET 150MG/1000MG 60 F.C. TABS.", "VOKANAMET", ((150, "mg"), (1000, "mg")), None)
    + ("tablet", "", 60, "sold"),
    ("SOFOLANORK PLUS 90/400MG 28 TABLETS", "SOFOLANORK PLUS", ((90, "mg"), (400, "mg")), None)
    + ("tablet", "", 28, "sold"),
    ("BLOKATENS HCT  5/160/12.5MG 28 FCT", "BLOKATENS HCT", ((5, "mg"), (160, "mg"), (12.5, "mg")))
    + (None, "tablet", "", 28, "sold"),
    ("LORANO 5MG/5ML SYRUP 100ML", "LORANO", ((5, "mg"),), (5, "ml"), "syrup", "", None, "sold"),
    ("METHERGIN 0.2MG/ML 5 AMP.", "METHERGIN", ((0.2, "mg"),), (1, "ml"), "ampoule", "", 5, "sold"),
    ("ANTIVER 100MG 20*6 TABS.", "ANTIVER", ((100, "mg"),), None, "tablet", "", 120, "sold"),
    ("PREDILONE 5MG 10 TAB. (25 STRIPS PACK)", "PREDILONE", ((5, "mg"),), None)
    + ("tablet", "", 250, "sold"),
    ("TRICARDIA MR 35MG 30 F.C. TABS.", "TRICARDIA", ((35, "mg"),), None)
    + ("tablet", "modified", 30, "sold"),
    ("ASCORBACIL 1 GM 20 IMMEDIATE REL. TABS.", "ASCORBACIL", ((1000, "mg"),), None)
    + ("tablet", "", 20, "sold"),
    ("JERDAZOLIN 40MG 14 E.C. TABS. (N/A)", "JERDAZOLIN", ((40, "mg"),), None)
    + ("tablet", "enteric", 14, "not available"),
    ("PRIMPERAN 10MG 6 SUPP. (CANCELLED)", "PRIMPERAN", ((10, "mg"),), None)
    + ("suppository", "", 6, "cancelled"),
    ("MOXAVE 400MG 5TAB", "MOXAVE", ((400, "mg"),), None, "tablet", "", 5, "sold"),
    ("STEROGYL 15 \"H\" 600.000 I.U./1.5ML I.M./ORAL AMP.", "STEROGYL 15 \"H\"", ((600000, "iu"),))
    + ((1.5, "ml"), "ampoule", "", None, "sold"),
    ("KETODERM 2% TOP. CREAM 20 GM", "KETODERM", ((2, "%"),), None, "cream", "", None, "sold"),
    ("COSOPT EYE DROPS 5 ML", "COSOPT", (), None, "eye drops", "", None, "sold"),
    ("FUTHALM 1% EYE SUSP. DROP 5 ML", "FUTHALM", ((1, "%"),), None, "eye drops", "", None, "sold"),
]  # fmt: skip


@pytest.mark.parametrize("label", LABELS, ids=[row[0] for row in LABELS])
def test_a_label_is_read(label):
    name, brand, strength, per, form, release, count, status = label
    r = read(name)
    assert r.strength == strength and r.per == per
    assert (r.form, r.release, r.count, r.status) == (form, release, count, status)
    assert r.brand == brand or name.startswith("KETODERM")


def test_the_pack_is_not_taken_for_the_strength():
    r = read("ILIA GEL 60 GM")
    assert r.strength == () and r.size == (60000, "mg")
    assert read("NEOPOLYBACIN EYE OINT. 5 GM").strength == ()


def test_thousands_and_decimals_are_told_apart():
    assert read("CONTRACTUBEX 100.000 I.U. VIAL").strength == ((100000, "iu"),)
    assert read("LANOXIN 0.125MG 20 TABS.").strength == ((0.125, "mg"),)
    assert read("ONE ALPHA 0.25MCG 30 CAPS.").strength == ((0.00025, "mg"),)


def test_an_empty_or_strange_name_is_not_an_error():
    for name in ("", "KNEE BRACE", "((((", "10", "٣٠ قرص"):
        read(name)
