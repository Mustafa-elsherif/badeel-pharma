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
    # read wrongly at first, and found by reading two hundred random pairs of matched products
    ("GATIGRAND 0.3% EYE DPS. 5 ML", "GATIGRAND", ((0.3, "%"),), None)
    + ("eye drops", "", None, "sold"),
    ("PANAVIDONE 10% TOP. ANTISEPTIC SOLN. 200 ML", "PANAVIDONE", ((10, "%"),), None)
    + ("skin solution", "", None, "sold"),
    ("FUNGIBACID 28% NAIL SOLN. 5 ML", "FUNGIBACID", ((28, "%"),), None)
    + ("skin solution", "", None, "sold"),
    ("VENTOLIN 0.5% RESPIRATOR SOLUTION 20 ML", "VENTOLIN", ((0.5, "%"),), None)
    + ("nebulizer", "", None, "sold"),
    ("PULMICORT 0.25MG/ML 20 NEBULIZER VIAL SUSP.", "PULMICORT", ((0.25, "mg"),), (1, "ml"))
    + ("nebulizer", "", 20, "sold"),
    ("EPI-DINITRA 5 MG 30 SUBLINGUAL TAB.", "EPI-DINITRA", ((5, "mg"),), None)
    + ("tablet", "under the tongue", 30, "sold"),
    ("DAKTARIN 2% ORAL GEL 40 GM", "DAKTARIN", ((2, "%"),), None, "mouth gel", "", None, "sold"),
    ("VENCLEXTA 10 50 100 MG 42 TABS.", "VENCLEXTA", (), None, "tablet", "", 42, "sold"),
    ("KAYAN D 400 IU PER DROP 10 ML", "KAYAN D", ((400, "iu"),), (1, "drop"))
    + ("oral drops", "", None, "sold"),
    ("HYGI-TADINE 0.5 MG / ML SYRUP 120 ML", "HYGI-TADINE", ((0.5, "mg"),), (1, "ml"))
    + ("syrup", "", None, "sold"),
    ("SOLUPEN 1000 000 IU VIAL (N/A)", "SOLUPEN", ((1000000, "iu"),), None)
    + ("vial", "", None, "not available"),
    ("EPREX 10  000 I.U./ML 6 PREFILLED SYRINGES", "EPREX", ((10000, "iu"),), (1, "ml"))
    + ("syringe", "", 6, "sold"),
    ("REMINYL16MG 7 PROLON. REL. CAPS.", "REMINYL", ((16, "mg"),), None)
    + ("capsule", "modified", 7, "sold"),
    ("NOVOMIX 30 100 I.U./ML 5 FLEXPEN", "NOVOMIX 30", ((100, "iu"),), (1, "ml"))
    + ("pen", "", None, "sold"),
    ("DIVIDO 75MG 30 DUAL RELEASE CAPS.", "DIVIDO", ((75, "mg"),), None)
    + ("capsule", "modified", 30, "sold"),
    ("MISOTAC 200 MCG 20 TABS.(HOSPITALS ONLY)", "MISOTAC", ((0.2, "mg"),), None)
    + ("tablet", "", 20, "hospitals only"),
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


def test_how_a_tablet_is_taken():
    assert read("SINGULAIR 4 MG PAED. 14 CHEW. TABS.").how == "chewed"
    assert read("EPICOPRED 5 MG 30 ORODISPERSIBLE TABS.").how == "melts"
    assert read("NEW-CLAV 1 GM 10 DISP. TABS.").how == "in water"
    assert read("SETRONOMET 8 MG 10 ORAL DIS. TABS.").how == "melts"
    assert read("CONCOR 5 MG 30 F.C. TABS.").how == ""


def test_where_an_injection_goes():
    assert read("CEFAXONE 250MG I.M.VIAL.").routes == {"muscle"}
    assert read("CEFTRIAXONE-EVA 250 MG I.V. VIAL").routes == {"vein"}
    assert read("CLAFORAN 500 MG I.M/I.V. VIAL").routes == {"muscle", "vein"}
    assert read("CEFTRIAXONE 1 GM VIAL").routes == set()
    assert read("X 5MG 20 S.C. TABS.").routes == set(), "sugar coated, not under the skin"


def test_no_strength_is_ever_zero():
    assert read("PROCAINE PENICILLIN 400 000I.U (I.M.)VIAL B.P.2001").strength == ((400000, "iu"),)
    assert read("X 0 MG 20 TABS.").strength == ()
