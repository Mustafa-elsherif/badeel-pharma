"""How Egyptians write a Latin brand name in Arabic, and how anyone misspells one.

The database's own Arabic names were made letter by letter: INSECT BITE became "إنسيكت بيتي",
which nobody would type. People write what they hear. The rules here turn a Latin name into
spellings that people could write, each with a chance, and are used only to make practice
queries for the search model.
"""

from __future__ import annotations

import random
import re

ALIKE = str.maketrans("أإآٱىةؤئ", "اااايهوي", "ًٌٍَُِّْـءٰ")
GROUPS = [  # sounds written with more than one letter, longest first: (letters, spellings)
    ("TION", (("شن", 0.8), ("شون", 0.2))),
    ("OUGH", (("و", 1.0),)),
    ("PHTH", (("فث", 0.8), ("فت", 0.2))),
    ("EAU", (("و", 1.0),)),
    ("SCH", (("ش", 1.0),)),
    ("IUM", (("يوم", 1.0),)),
    ("PH", (("ف", 1.0),)),
    ("SH", (("ش", 1.0),)),
    ("TH", (("ث", 0.6), ("ت", 0.3), ("س", 0.1))),
    ("CH", (("ك", 0.6), ("ش", 0.25), ("تش", 0.15))),
    ("CK", (("ك", 1.0),)),
    ("QU", (("كو", 0.8), ("ك", 0.2))),
    ("GH", (("ج", 0.5), ("غ", 0.5))),
    ("KH", (("خ", 1.0),)),
    ("OO", (("و", 1.0),)),
    ("OU", (("و", 1.0),)),
    ("OW", (("او", 0.6), ("و", 0.4))),
    ("EE", (("ي", 1.0),)),
    ("EA", (("ي", 0.8), ("يا", 0.2))),
    ("AI", (("اي", 0.6), ("ي", 0.4))),
    ("AY", (("اي", 0.7), ("ي", 0.3))),
    ("EY", (("ي", 0.6), ("اي", 0.4))),
    ("EI", (("اي", 0.6), ("ي", 0.4))),
    ("AU", (("او", 0.8), ("و", 0.2))),
    ("AW", (("او", 1.0),)),
    ("EU", (("يو", 0.8), ("و", 0.2))),
    ("IE", (("ي", 0.7), ("يا", 0.1), ("اي", 0.2))),
    ("IA", (("يا", 1.0),)),
    ("IO", (("يو", 1.0),)),
    ("UA", (("وا", 1.0),)),
    ("X", (("كس", 1.0),)),
]
PLAIN = {
    **dict(zip("BDFHJKLMNPRTVWZ", "بدفهجكلمنبرتفوز", strict=True)),
    "G": "ج",
}
VOWELS = "AEIOUY"


def simple(text: str) -> str:
    """The form in which names are compared: one alef, one yeh, no marks, no punctuation."""
    text = str(text).translate(ALIKE).upper()
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9\u0621-\u064A ]", " ", text)).strip()


def _pick(rng: random.Random, options) -> str:
    x = rng.random() * sum(p for _, p in options)
    for text, p in options:
        x -= p
        if x <= 0:
            return text
    return options[-1][0]


def _vowel(rng: random.Random, w: str, i: int) -> str:
    c, first, last = w[i], i == 0, i == len(w) - 1
    if first:
        return _pick(
            rng,
            {
                "A": (("ا", 1.0),),
                "E": (("ا", 0.6), ("اي", 0.4)),
                "I": (("اي", 0.6), ("ا", 0.4)),
                "O": (("او", 0.8), ("ا", 0.2)),
                "U": (("يو", 0.6), ("ا", 0.2), ("او", 0.2)),
                "Y": (("ي", 1.0),),
            }[c],
        )
    if last:
        if c == "E":  # silent more often than not
            return _pick(rng, (("", 0.85), ("ي", 0.15)))
        return {"A": "ا", "I": "ي", "O": "و", "U": "و", "Y": "ي"}[c]
    if len(w) > i + 2 and w[i + 2] == "E" and i + 2 == len(w) - 1 and w[i + 1] not in VOWELS:
        # a long vowel before a silent E: -INE, -ATE, -IDE, -ONE
        long = {
            "A": (("ا", 0.5), ("ي", 0.5)),
            "I": (("ي", 0.6), ("اي", 0.4)),
            "O": (("و", 1.0),),
            "U": (("يو", 0.5), ("و", 0.5)),
            "E": (("ي", 1.0),),
            "Y": (("اي", 0.6), ("ي", 0.4)),
        }
        return _pick(rng, long[c])
    return _pick(
        rng,
        {
            "A": (("ا", 0.72), ("", 0.28)),
            "E": (("ي", 0.5), ("", 0.48), ("ا", 0.02)),
            "I": (("ي", 0.72), ("", 0.2), ("اي", 0.08)),
            "O": (("و", 0.82), ("", 0.16), ("ا", 0.02)),
            "U": (("و", 0.55), ("يو", 0.15), ("ا", 0.12), ("", 0.18)),
            "Y": (("ي", 0.75), ("اي", 0.15), ("", 0.1)),
        }[c],
    )


def _word(rng: random.Random, w: str) -> str:
    w = re.sub(r"([B-DF-HJ-NP-TV-Z])\1", r"\1", w)
    out, i = [], 0
    while i < len(w):
        if i == 0 and w[0] == "X":
            out.append("ز")
            i = 1
            continue
        for letters, spellings in GROUPS:
            if w.startswith(letters, i) and not (letters == "IA" and i == 0):
                text = _pick(rng, spellings)
                if i == 0 and letters[0] in VOWELS and not text.startswith(("ا", "ي")):
                    text = "ا" + text
                out.append(text)
                i += len(letters)
                break
        else:
            c, after = w[i], w[i + 1] if i + 1 < len(w) else ""
            if c in VOWELS:
                out.append(_vowel(rng, w, i))
            elif c == "C":
                out.append("س" if after and after in "EIY" else "ك")
            elif c == "S":
                between = i > 0 and w[i - 1] in VOWELS and after and after in VOWELS
                out.append("ز" if between and rng.random() < 0.45 else "س")
            elif c == "T" and rng.random() < 0.03:
                out.append("ط")
            elif c == "H" and i and rng.random() < 0.3:
                pass
            elif c.isdigit():
                out.append(c)
            else:
                out.append(PLAIN.get(c, ""))
            i += 1
    return "".join(out)


def heard(rng: random.Random, name: str) -> str:
    """One way a person could write this Latin name in Arabic."""
    words = [_word(rng, w) for w in simple(name).split()]
    text = " ".join(w for w in words if w)
    return re.sub(r"([ء-ي])\1", r"\1", text)


SWAPS_AR = {"س": "صزث", "ص": "س", "ت": "طث", "ط": "ت", "ك": "قج", "ز": "ذسظ", "ث": "ستذ"} | {
    "ج": "غك", "ه": "ح", "د": "ضذ", "ف": "ب", "ب": "ف", "ي": "ا", "ا": "ي", "و": "ا",
    "ن": "م", "م": "ن",
}  # fmt: skip
SWAPS_LA = {"C": "KS", "K": "C", "S": "ZC", "Z": "S", "V": "FB", "F": "V", "P": "B", "B": "P"} | {
    "I": "EY", "E": "IA", "Y": "I", "A": "EO", "O": "UA", "U": "O", "G": "J", "J": "G", "T": "D",
    "D": "T", "X": "S", "M": "N", "N": "M", "Q": "K",
}  # fmt: skip


def slip(rng: random.Random, text: str, chance: float = 0.12) -> str:
    """Misspell: a similar sound, a letter lost, doubled, or changed places with the next."""
    out, i = [], 0
    while i < len(text):
        c = text[i]
        if c != " " and rng.random() < chance:
            kind = rng.random()
            swaps = SWAPS_AR.get(c) or SWAPS_LA.get(c)
            if kind < 0.45 and swaps:
                out.append(rng.choice(swaps))
            elif kind < 0.7 and len(text) > 4:
                pass
            elif kind < 0.82:
                out.append(c + c)
            elif i + 1 < len(text) and text[i + 1] != " ":
                out.append(text[i + 1] + c)
                i += 1
            else:
                out.append(c)
        else:
            out.append(c)
        i += 1
    return "".join(out)


def query(rng: random.Random, name: str) -> str:
    """Something a person might type when looking for this name."""
    name = simple(name)
    words = name.split()
    if len(words) > 1 and rng.random() < 0.45:  # people often type only the first word or two
        name = " ".join(words[: rng.choice((1, 1, 2))])
    text = heard(rng, name) if rng.random() < 0.65 else name
    text = slip(rng, text, rng.choice((0.0, 0.06, 0.14)))
    if len(text) > 6 and rng.random() < 0.15:  # still typing
        text = text[: rng.randint(4, len(text))]
    return simple(text)
