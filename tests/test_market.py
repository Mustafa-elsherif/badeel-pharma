import pytest

from badeel.care import DOCTOR, NONE, SPECIALIST, care
from badeel.ingredients import canon, comparable, split
from badeel.market import Product, compare
from badeel.names import read


def product(row, name, what, maker="A", price=10.0, kind="X"):
    return Product(row, name, "", maker, maker, price, kind, split(what), read(name))


def together(*rows):
    """The groups that a list of (name, ingredients) falls into, as sets of row numbers."""
    made = [product(i, name, what) for i, (name, what) in enumerate(rows)]
    return [{p.row for p in g.products} for g in compare(made)], made


def test_salts_that_do_not_matter_are_dropped_and_those_that_do_are_kept():
    assert canon("METFORMIN HYDROCHLORIDE") == canon("METFORMIN")
    assert canon("PARACETAMOL(ACETAMINOPHEN)") == "PARACETAMOL"
    assert canon("DICLOFENAC POTASSIUM") != canon("DICLOFENAC SODIUM")
    assert canon("METOPROLOL SUCCINATE") != canon("METOPROLOL TARTRATE")
    assert canon("SODIUM CHLORIDE") != canon("POTASSIUM CHLORIDE")
    assert canon("BENZATHINE PENICILLIN G") != canon("PENICILLIN G")
    assert canon("PENICILLIN G PROCAINE") != canon("PENICILLIN G")


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("CHLORPROPAMIDE", "CHLORPROMAZINE"),
        ("PREDNISONE", "PREDNISOLONE"),
        ("CLOBETASOL", "CLOBETASONE"),
        ("VINCRISTINE", "VINBLASTINE"),
        ("HYDROXYZINE", "HYDRALAZINE"),
    ],
)
def test_names_that_look_alike_stay_apart(one, other):
    assert canon(one) != canon(other)


def test_plants_and_cosmetics_are_not_compared():
    assert comparable(split("AMOXICILLIN+CLAVULANIC ACID"))
    assert not comparable(split("TEA TREE OIL"))
    assert not comparable(split("CHAMOMILE EXTRACT+ZINC"))
    assert not comparable(split("MULTIVITAMINS"))


def test_the_same_thing_written_two_ways_is_one_group():
    groups, _ = together(
        ("BRUFEN 600 MG 30 F.C. TABS.", "IBUPROFEN"),
        ("MARCOFEN 0.6 GM 20 TABS", "IBUPROFEN"),
        ("BRUFEN 400 MG 30 F.C. TABS.", "IBUPROFEN"),
        ("BRUFEN 600 MG 20 EFF. GR. IN SACHETS", "IBUPROFEN"),
    )
    assert {0, 1} in groups and {2} in groups and {3} in groups


def test_a_total_is_split_only_when_one_split_is_known():
    groups, made = together(
        ("CURAM 875MG/125MG 14 F.C. TABS.", "AMOXICILLIN+CLAVULANIC ACID"),
        ("HIBIOTIC 1 GM 16 TABS.", "AMOXICILLIN+CLAVULANIC ACID"),
        ("MEGAMOX 375 MG 20 TABS.", "AMOXICILLIN+CLAVULANIC ACID"),
    )
    assert groups == [{0, 1}]
    assert made[2].why_not == "one amount for several ingredients"


def test_two_orders_of_the_same_pair_are_not_mixed():
    groups, made = together(
        ("CADUET 5MG/10MG 30 TABS.", "AMLODIPINE+ATORVASTATIN"),
        ("OTHER 10MG/5MG 30 TABS.", "AMLODIPINE+ATORVASTATIN"),
    )
    assert groups == [] and all("orders" in p.why_not for p in made)


def test_slow_release_is_not_the_same_as_plain():
    groups, _ = together(
        ("TRAMAL 100MG 10 TABS.", "TRAMADOL"), ("CONTRAMAL 100 MG S.R. 10 TABS.", "TRAMADOL")
    )
    assert len(groups) == 2


def test_a_vial_twice_as_large_is_another_strength():
    groups, _ = together(
        ("A 500I.U./10ML VIAL", "GENTAMICIN"), ("B 1000I.U./20ML VIAL", "GENTAMICIN")
    )
    assert len(groups) == 2


def test_price_of_one_tablet():
    assert product(0, "X 5 MG 20 TABS.", "AMLODIPINE", price=30).unit_price == 1.5
    assert product(0, "X 5MG/5ML SYRUP 100ML", "LORATADINE", price=25).unit_price == 0.25
    assert product(0, "X 5 MG TABS.", "AMLODIPINE", price=30).unit_price is None


@pytest.mark.parametrize(
    ("what", "family", "release", "kind", "level"),
    [
        ("PARACETAMOL", "tablet", "", "ANALGESIC", NONE),
        ("CARBAMAZEPINE", "tablet", "", "ANTI-EPILEPTIC", DOCTOR),
        ("LEVOTHYROXINE", "tablet", "", "THYROID", DOCTOR),
        ("WARFARIN", "tablet", "", "ANTICOAGULANT", DOCTOR),
        ("DICLOFENAC SODIUM", "tablet", "modified", "NSAID", DOCTOR),
        ("SALBUTAMOL", "inhaler", "", "BRONCHODILATOR", DOCTOR),
        ("TACROLIMUS", "capsule", "", "", SPECIALIST),
        ("INSULIN GLARGINE", "pen", "", "", SPECIALIST),
        ("RITUXIMAB", "infusion", "", "", SPECIALIST),
        ("ENOXAPARIN", "injection", "", "", SPECIALIST),
        ("NILOTINIB", "capsule", "", "ANTINEOPLASTIC", SPECIALIST),
        ("ERYTHROPOIETIN-ALPHA", "injection", "", "", SPECIALIST),
        ("AMPHOTERICIN B LIPOSOMAL", "infusion", "", "", SPECIALIST),
        ("AZATHIOPRINE", "tablet", "", "IMMUNOSUPPRESSANT", SPECIALIST),
        ("ABIRATERONE", "tablet", "", "", SPECIALIST),
        ("GEFITINIB", "tablet", "", "EGFR INHIBITOR", SPECIALIST),
        ("RUXOLITINIB", "tablet", "", "", SPECIALIST),
        ("RUXOLITINIB", "cream", "", "VITILIGO", NONE),
        ("TRETINOIN", "capsule", "", "", SPECIALIST),
        ("TRETINOIN", "cream", "", "ANTI-ACNE", NONE),
        ("TOFACITINIB", "tablet", "", "ANTI RHEUMATIC", DOCTOR),
        ("DIVALPROEX", "tablet", "", "", DOCTOR),
    ],
)
def test_when_not_to_switch(what, family, release, kind, level):
    assert care((what,), family, release, kind)[0] == level


def test_a_price_far_below_the_rest_is_pointed_out():
    made = [
        product(i, f"X{i} 5 MG 10 TABS.", "AMLODIPINE", price=price)
        for i, price in enumerate((2, 30, 33, 36, 40))
    ]
    (group,) = compare(made)
    assert group.old_prices == {0}
    (few,) = compare(made[:3])
    assert few.old_prices == set(), "three prices are too few to say which one is odd"


def test_a_solution_is_not_called_oral_unless_the_label_says_so():
    groups, made = together(
        ("CANDISTAN 1% SOLUTION 20 ML", "CLOTRIMAZOLE"),
        ("LOCASTEN 1% TOP. SOLUTION 20 ML", "CLOTRIMAZOLE"),
    )
    assert made[0].why_not == "form not known"
    assert groups == [{1}] and made[1].family == "skin solution"


def test_under_the_tongue_is_not_a_plain_tablet():
    groups, _ = together(
        ("DINITRA 5MG 60 TAB.", "ISOSORBIDE DINITRATE"),
        ("EPI-DINITRA 5 MG 30 SUBLINGUAL TAB.", "ISOSORBIDE DINITRATE"),
    )
    assert len(groups) == 2


@pytest.mark.parametrize(
    ("name", "what", "why"),
    [
        ("ZILOSPORE 125MG PD. FOR ORAL SUSP. 60 ML", "CEFPROZIL", "no volume beside the strength"),
        ("CHOLETRIX-D3 400 IU ORAL DROPS 10ML", "VITAMIN D3", "no volume beside the strength"),
        ("SOLVAZINC 50 MG 30 CAPS.", "ZINC", "the amount may be of the mineral or of its salt"),
        ("VENCLEXTA 10 50 100 MG 42 TABS.", "VENETOCLAX", "no strength on the label"),
        ("CAPTOBACT 600 GM 10 F.C. TABS.", "CLARITHROMYCIN")
        + ("more than one could swallow, so probably a slip",),
    ],
)
def test_an_ambiguous_amount_is_not_compared(name, what, why):
    groups, (p,) = together((name, what))
    assert groups == [] and p.why_not == why


def test_a_vial_for_the_vein_does_not_replace_one_for_the_muscle():
    _, (vein, muscle, both, unsaid) = together(
        ("A 1 GM I.V. VIAL", "CEFTRIAXONE"),
        ("B 1 GM I.M. VIAL", "CEFTRIAXONE"),
        ("C 1 GM I.M./I.V. VIAL", "CEFTRIAXONE"),
        ("D 1 GM VIAL", "CEFTRIAXONE"),
    )
    assert not vein.fits(muscle) and not muscle.fits(vein)
    assert vein.fits(both) and both.fits(muscle) and unsaid.fits(vein)


def test_cyproterone_alone_is_not_the_contraceptive():
    assert care(("CYPROTERONE",), "tablet", "")[0] == SPECIALIST
    assert care(("CYPROTERONE", "ETHINYL ESTRADIOL"), "tablet", "")[0] == NONE
