"""Reading a trade name: brand, strength, form, pack and status out of one line of text.

Egyptian trade names carry nearly everything: "VOKANAMET 150MG/1000MG 60 F.C. TABS. (N/A)" is
canagliflozin 150 mg with metformin 1,000 mg, sixty film-coated tablets, not available. The
rules below read what is written and nothing more: a strength that is missing stays missing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

NUM = r"\d+(?:[.,]\d+)*"
UNITS = {  # as written: (kind, how many of the base unit)
    "MG": ("mg", 1.0),
    "GM": ("mg", 1000.0),
    "G": ("mg", 1000.0),
    "GRAM": ("mg", 1000.0),
    "GR": ("mg", 1000.0),
    "MCG": ("mg", 0.001),
    "UG": ("mg", 0.001),
    "MIU": ("iu", 1e6),
    "IU": ("iu", 1.0),
    "UNITS": ("iu", 1.0),
    "UNIT": ("iu", 1.0),
    "MEQ": ("meq", 1.0),
    "MMOL": ("mmol", 1.0),
    "ML": ("ml", 1.0),
    "L": ("ml", 1000.0),
    "LITRE": ("ml", 1000.0),
    "DOSE": ("dose", 1.0),
    "PUFF": ("dose", 1.0),
    "HR": ("hour", 1.0),
    "HOUR": ("hour", 1.0),
    "H": ("hour", 1.0),
    "DROP": ("drop", 1.0),
    "%": ("%", 1.0),
}
PER = {"ml", "dose", "hour", "drop"}  # units a strength can be "per"
UNIT = (
    r"M\.?I\.?U\.?|I\.?U\.?|MILLION UNITS?|MCG|UG|MG|GM\.?|GRAMS?|GR\.|G(?![A-Z.])|MEQ|MMOL|ML|"
    r"LITRES?|L(?![A-Z])|UNITS?|DOSE|PUFF|DROP(?!S)|HR|HOURS?|H(?![A-Z.])|%"
)
AMOUNT = rf"(?P<n>{NUM})\s*(?P<u>{UNIT})?"
STATUS = [
    ("not yet sold", r"N/?A YET|NOT YET"),
    ("not available", r"\bN/A\b|\(N\.A\.?\)"),
    ("cancelled", r"CANCEL|WITHDRAW"),
    ("smuggled", r"ILLEGAL"),
    ("hospitals only", r"HOSPITALS?(?: ONLY| PRICE)?\)|TENDER"),
]
ROUTES = {  # where an injection goes, when the label says
    "muscle": r"\bI\.?\s?M\b|INTRAMUSC",
    "vein": r"\bI\.?\s?V\b|\bINF\b|INFUSION|INTRAVEN",
    "under the skin": r"\bS\.?\s?C\b|SUBCUT",
    "joint": r"INTRA-?\s?ARTIC",
    "eye": r"INTRAVIT|INTRACAM|INTRAOC",
}
INJECTED = {"injection", "vial", "ampoule", "syringe", "infusion"}
RELEASE = [
    (
        "modified",
        r"\bS\.?R\b|\bX\.?R\b|\bM\.?R\b|\bC\.?R\b|\bX\.?L\b|\bL\.?A\b|\bE\.?R\b|\bO\.?D\.?C\b|"
        r"\bRETARD\b|\bEXT(?:\.|ENDED)|\bPROLONGED|\bSUSTAINED|\bCONTROLLED|\bMODIFIED|\bDEPOT\b|"
        r"\bSLOW\b|\bDEL(?:\.|AYED)|\bCHRONO|\bXTEND|\bREL\.|\bRELEASE\b",
    ),
    ("enteric", r"\bE\.C\b|\bENTERIC|\bGASTRO"),
    ("under the tongue", r"SUBLING|\bS\.L\b"),
    ("in the cheek", r"BUCCAL"),
]
HOW = [  # tablets a person takes in different ways, though the dose is the same
    ("melts", r"ORODISP|ORO-DISP|\bORAL(?:LY)? DIS\b|\bDIS\.? ?TAB|\bMELT\b"),
    ("chewed", r"\bCHEW"),
    ("in water", r"\bDISP(?:\.|ERS)|SOLUBLE"),
]
FORMS = [  # the first that matches wins
    ("nasal", r"NASAL|\bNOSE\b"),
    ("nebulizer", r"NEBULI[SZ]|RESPIRATOR|\b(?:AMP|VIAL)\w*\.?(?: SOLN?\.?)? FOR INH"),
    ("inhaler", r"INHALER|METERED|EVOHALER|TURBUHALER|DISKUS|DISCUS|INHALATION|\bINH\b"),
    ("eye drops", r"\bEYE\b.*\b(?:D[RO]*PS?|SUSP|SOL|EMUL)|OPH?TH"),
    ("eye ointment", r"\bEYE\b.*(?:OINT|GEL|CREAM)"),
    ("ear drops", r"\bEAR\b|\bOTIC\b"),
    ("vaginal", r"\bVAG"),
    ("suppository", r"\bSUPP|RECTAL"),
    ("patch", r"PATCH|TRANSDERMAL"),
    ("pen", r"\bPENS?\b|KWIKPEN|FLEXPEN|SOLOSTAR|CARTRIDGE|PENFILL"),
    ("syringe", r"SYRINGE|\bPREF"),
    ("irrigation", r"IRRIG"),
    ("dialysis", r"DIALYSIS"),
    ("vial", r"\bVIALS?\b"),
    ("ampoule", r"\bAMP(?:S|OULE|OULES|ULES)?\b"),
    ("infusion", r"\bINF(?:\b|USION)|I\.?V\.? SOL"),
    ("injection", r"\bINJ|\bI\.?M\b|\bS\.C\b(?!\.? ?TAB)|INTRA-?ARTIC"),
    ("effervescent", r"\bEFF(?:\b|ERV)"),
    ("lozenge", r"LOZENGE|PASTILLE|TROCHE"),
    ("gummy", r"GUMM|(?:CHOCOLATE|CHEW\.?) PIECES"),
    ("tablet", r"\bTAB(?:S|LET|LETS)?\b|CAPLET|\bPILLS?\b"),
    ("capsule", r"\bCAPS?\b|CAPSULE|SOFT ?GEL|\bS\.G\b|\bH\.G\b|LICAPS"),
    ("skin sachet", r"\bTOP\w*\.? (?:GEL|CREAM).*SACH?ET"),
    ("sachet", r"SACH?ET|GRANULES|STICKS?\b"),
    (
        "skin solution",
        r"\b(?:TOP(?:ICAL)?|HAIR|NAIL)\b.*\bSOL|ANTISEPTIC|SCALP|\bSCRUB|CLEANSER|FILM.FORMING",
    ),
    ("oral drops", r"\bD[RP]?[OP]*S\b|DROPS?"),
    ("suspension", r"\bSUSP|SUSPENSION"),
    ("syrup", r"SYRUP|\bSYR\b|ELIXIR|LINCTUS"),
    ("oral solution", r"\bORAL (?:SOL|LIQUID)"),
    ("solution", r"SOLUTION|\bSOLN?\b"),
    ("cream", r"CREAM"),
    ("ointment", r"\bOINT"),
    ("mouth gel", r"\b(?:ORAL|DENTAL|MOUTH|TEETHING|GINGIVAL)\b.*\b(?:GEL|PASTE)\b"),
    ("gel", r"EMULGEL|HYDROGEL|\bGEL\b"),
    ("lotion", r"LOTION|EMULSION|\bMILK\b"),
    ("shampoo", r"SHAMPOO"),
    ("mouth wash", r"MOUTH|GARGLE"),
    ("spray", r"SPRAY|AEROSOL|FOAM"),
    ("powder", r"POWDER|\bPD\b|\bPWD\b"),
]
COUNTED = {
    "tablet": r"TAB(?:LET)?S?|CAPLETS?|PILLS?",
    "capsule": r"CAPS?(?:ULES?)?|SOFT ?GELS?",
    "sachet": r"SACH?ETS?|STICKS?|BAGS?",
    "suppository": r"SUPP(?:OSITOR(?:Y|IES))?",
    "ampoule": r"AMP(?:OULE)?S?",
    "vial": r"VIALS?",
    "syringe": r"SYRINGES?|PREF",
    "pen": r"PENS?|CARTRIDGES?",
    "patch": r"PATCH(?:ES)?",
    "lozenge": r"LOZENGES?",
    "gummy": r"GUMM(?:Y|IES)|PIECES?",
    "inhaler": r"DOSES?|PUFFS?|CAPS?(?:ULES?)?",
    "nebulizer": r"AMPS?|VIALS?|(?:UNIT DOSE )?VIALS?",
    "effervescent": r"TAB(?:LET)?S?|SACH?ETS?",
    "vaginal": r"TAB(?:LET)?S?|SUPP|CAPS?|PESSAR(?:Y|IES)|OVULES?",
}
# what may stand between a count and what is counted: "20 F.C. TABS", "6 ADULT SUPP."
BETWEEN = rf"(?!(?:{UNIT})[\s./)])(?:[A-Z][A-Z.\-/&]*[ .]+){{0,5}}?"
TOPICAL = {
    "cream",
    "ointment",
    "gel",
    "lotion",
    "shampoo",
    "eye ointment",
    "mouth wash",
    "spray",
} | {"mouth gel"}


WEIGHED = TOPICAL | {"powder", "eye drops", ""}  # a lone weight in grams is the pack, not the dose


@dataclass(frozen=True)
class Read:
    brand: str
    strength: tuple[tuple[float, str], ...]  # amounts of each ingredient, as written, in order
    per: tuple[float, str] | None  # and what they are in: (1, "ml"), or None for one tablet
    form: str
    release: str
    count: float | None  # tablets, sachets, ampoules in the pack
    size: tuple[float, str] | None  # volume or weight of one container
    status: str
    how: str = ""  # a tablet that melts, is chewed, or goes in water
    routes: frozenset[str] = frozenset()  # where an injection may go; empty when not said


def _number(text: str, unit: str = "") -> float:
    """100.000 units means a hundred thousand; 0.125 mg means an eighth."""
    text = text.replace(",", ".") if re.fullmatch(r"\d+,\d{1,2}", text) else text.replace(",", "")
    if text.count(".") > 1 or (re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", text) and unit in ("iu", "")):
        text = text.replace(".", "")
    return float(text)


def _unit(text: str) -> tuple[str, float]:
    plain = text.upper().replace(".", "").replace(" ", "").rstrip("S")
    plain = {"UNIT": "UNITS", "MILLIONUNIT": "MIU", "GRAM": "GRAM", "LITRE": "LITRE"}.get(
        plain, plain
    )
    return UNITS.get(plain) or UNITS[plain + "S"]


# words about the form that end up at the end of a brand: "PAROXEDEP CR", "ALFUZOSINE PROLONGED"
LEFT_OVER = re.compile(
    r"(?:\s(?:FILM|COATED|SCORED|CHEW\w*|SUBLINGUAL|ORO\w*|PROLONGED|EXTENDED|SUSTAINED|MODIFIED|"
    r"REL\w*|SR|XR|MR|CR|XL|LA|RETARD|ORAL|TOPICAL|TOP\.|ADULTS?|INFANTS?|VAG\w*|FOR|I|IV|IM|SC|IN|AND|"
    r"F|C|E|S|R|G|H)[ .]*)+$"
)
SEQUENCE = re.compile(
    rf"(?<![\w.]){NUM}\s*(?:{UNIT})?(?:\s*[/+]\s*{NUM}\s*(?:{UNIT})?)*", re.IGNORECASE
)
BARE = re.compile(rf"\s*/\s*({UNIT})", re.IGNORECASE)  # "MG/ML" with no number under the line
SEVERAL = re.compile(
    rf"(?<![\w.])(?:{NUM}\s+){{2,}}{NUM}\s*(?:{UNIT})"
)  # "10 50 100 MG" to start with


def _amounts(text: str):
    """The amounts of one run such as 90/400MG or 250 MG/5ML: (parts, per)."""
    parts = [(m["n"], m["u"]) for m in re.finditer(AMOUNT, text, re.IGNORECASE)]
    unit = None
    out = []
    for n, u in reversed(parts):
        unit = _unit(u) if u else unit
        if unit is None:
            return None
        kind, scale = unit
        out.append((round(_number(n, kind) * scale, 6), kind))
    out.reverse()
    per = None
    if len(out) > 1 and out[-1][1] in PER and out[0][1] not in PER:
        per = out.pop()
    return tuple(out), per


def _spaced(name: str) -> str:
    """One spelling for the abbreviations, and a space between a number and its word."""
    text = name.upper().replace("µ", "MC").replace("*", " X ").replace("\\", "/")
    text = re.sub(r"\s+PER\s+(?=DROP|ML|DOSE)", "/", text)
    text = re.sub(  # "400 000 I.U." is one number, but the 30 of "NOVOMIX 30 100 I.U." is not
        r"(?<![\w./,])\d{1,4}(?:\s+000)+(?=\s*(?:I\.?\s?U|UNIT))",
        lambda m: re.sub(r"\s", "", m[0]),
        text,
    )
    text = re.sub(r"(?<=\d)(?=[A-Z])", " ", text)
    # "REMINYL16 MG" and "M.R.100 MG", but not "B12"
    text = re.sub(r"(?:(?<=[A-Z]{3})|(?<=[A-Z]\.))(?=\d[\d.]*\s*(?:MG|MCG|GM|ML)\b)", " ", text)
    text = re.sub(r"\bF\.?\s?C\.?\s?T\b\.?", " F.C. TAB ", text)
    text = re.sub(r"\b(?:ORALLY )?DISINTEG\w*\.?|\bO\.?D\.?T\b\.?", " ORODISPERSIBLE TAB ", text)
    text = re.sub(r"\bTABS?\.? TAB", " TAB", re.sub(r"\bTAB\s+TAB(LETS?|S)?\b", " TAB ", text))
    return " " + re.sub(r"\s+", " ", text) + " "


def read(name: str) -> Read:
    text = _spaced(name)
    status = next((s for s, p in STATUS if re.search(p, text)), "sold")
    text = re.sub(r"\((?:N/?A(?: YET)?|N\.A\.?|CANCELLED|ILLEGAL IMPORT|NOT YET)[^)]*\)", " ", text)
    form = next((f for f, p in FORMS if re.search(p, text)), "")
    how = next((h for h, p in HOW if re.search(p, text)), "") if form == "tablet" else ""
    slow = re.sub(r"(?:IMMEDIATE|RAPID|VAPOU?R)[- ]REL\w*\.?", " ", text)
    release = next((r for r, p in RELEASE if re.search(p, slow)), "")
    routes = frozenset(r for r, p in ROUTES.items() if form in INJECTED and re.search(p, text))
    count = None
    if form in COUNTED:
        m = re.search(rf"(?<![\w.])(?:(\d+)\s?X\s?)?({NUM})\s+{BETWEEN}(?:{COUNTED[form]})\b", text)
        if m:
            count = _number(m[2]) * float(m[1] or 1)
            text = text[: m.start()] + " | " + text[m.end() :]
        strips = re.search(r"\((\d+) STRIPS?", text)
        if count and strips:
            count *= float(strips[1])
    boxes = re.search(
        rf"(?<![\w.])(\d+)\s(?:UNI|UNIT |SINGLE )?DOSE\w*(?: [A-Z.]+)*? X (?={NUM}\s*ML)|"
        rf"(?<![\w.])(\d+) X (?={NUM}\s*ML)|(?<![\w.])(\d+)\s(?:UNI|UNIT |SINGLE )DOSES?\b",
        text,
    )
    if boxes and count is None:
        count = float(boxes[1] or boxes[2] or boxes[3])
        text = text[: boxes.start()] + " | " + text[boxes.end() :]
    strength, per, size, first = (), None, None, len(text)
    several = SEVERAL.search(text)
    for m in SEQUENCE.finditer(text):
        found = _amounts(m[0])
        if not found or not found[0]:
            continue
        amounts, under = found
        bare = BARE.match(text, m.end()) if under is None else None
        if bare and _unit(bare[1])[0] in PER | {"mg"}:
            under = (_unit(bare[1])[1], _unit(bare[1])[0])
        kinds = {k for _, k in amounts}
        alone = len(amounts) == 1 and under is None
        weight = (
            alone
            and amounts[0][1] == "mg"
            and re.search(r"G[MR.]?|GRAM", m[0])
            and "MG" not in m[0]
        )
        if alone and (kinds == {"ml"} or (weight and form in WEIGHED)):
            size = size or amounts[0]
        elif not strength and not kinds & PER and all(v > 0 for v, _ in amounts):
            strength, per = amounts, under
        else:
            continue
        first = min(first, m.start())
    stop = [m.start() for f, p in FORMS if (m := re.search(p, text))]
    stop += [several.start()] if several else []
    brand = text[: min([first, *stop, text.find("|") if "|" in text else len(text)])]
    brand = re.sub(r"[(|].*", "", brand)
    brand = LEFT_OVER.sub(" ", brand + " ")
    brand = " ".join(brand.split()).strip(" .-")
    if several:
        strength, per = (), None
    return Read(brand, strength, per, form, release, count, size, status, how, routes)
