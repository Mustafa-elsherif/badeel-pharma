import csv
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from badeel.search import LETTERS, LONGEST, Encoder, ids
from badeel.spell import heard, query, simple, slip

ROOT = Path(__file__).resolve().parent.parent
RUN = """
const fs = require("fs");
globalThis.window = {};
(0, eval)(fs.readFileSync(process.argv[1], "utf8"));
const { names, bytes, asked } = JSON.parse(fs.readFileSync(0, "utf8"));
const saved = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const s = window.makeSearch(saved, names, Int8Array.from(bytes));
process.stdout.write(JSON.stringify(asked.map((a) => ({
  simple: s.simple(a), place: Array.from(s.place(a) || []),
  found: s.find(a, 8).map(([, i]) => names[i]),
}))));
"""


def test_letters_fit_and_are_not_repeated():
    assert len(set(LETTERS)) == len(LETTERS)
    assert ids("x" * 100).shape == (LONGEST,) and ids("").sum() == 0


def test_arabic_spelling_differences_that_carry_no_sound_are_dropped():
    assert simple("أُوجْمِنْتين") == simple("اوجمنتين")
    assert simple("  Co-Diovan®  80 ") == "CO DIOVAN 80"
    assert simple("سيمفاستاتين ة ى") == simple("سيمفاستاتين ه ي")


def test_vectors_have_length_one_and_do_not_depend_on_company(market):
    alone = market.encoder(["CONCOR"])
    beside = market.encoder(["CONCOR", "AUGMENTIN ES 600", "X"])
    assert np.allclose(np.linalg.norm(beside, axis=1), 1)
    assert np.allclose(alone[0], beside[0])


def test_practice_queries_can_be_read():
    import random

    rng = random.Random(1)
    for name in ("AUGMENTIN", "CO DIOVAN 80", "B COM", "ZITHROMAX"):
        for _ in range(50):
            for text in (heard(rng, name), query(rng, name), slip(rng, name, 0.5)):
                assert simple(text) == simple(simple(text))


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_the_page_searches_exactly_as_python_does(market):
    """The same weights read by two programs must give the same vectors and the same order."""
    with (ROOT / "tests" / "everyday_names.csv").open(encoding="utf-8") as f:
        asked = [r["arabic"] for r in csv.DictReader(f)][:60]
    asked += ["augmenten", "concor", "CONCOR C", "gluco phage", "نيكسيوم ٤٠", "إيه ده؟", "b", "كون"]
    asked += ["AUGMENTIN 1 GM 14 F.C.TABS. AND MORE LETTERS THAN FIT"]
    told = {
        "names": market.brands,
        "bytes": np.round(market.index * 127).astype(int).ravel().tolist(),
        "asked": asked,
    }
    out = subprocess.run(
        ["node", "-e", RUN, ROOT / "docs/search.js", ROOT / "src/badeel/search.json"],
        input=json.dumps(told),
        capture_output=True,
        text=True,
        check=True,
        encoding="utf-8",
    )
    page = json.loads(out.stdout)
    ours = market.encoder(asked)
    for text, a, b in zip(asked, page, ours, strict=True):
        assert a["simple"] == simple(text)
        assert np.allclose(a["place"], b, atol=1e-4), text
        assert a["found"] == market.find(text), text


def test_the_weights_are_small_and_whole():
    saved = json.loads((ROOT / "src" / "badeel" / "search.json").read_text())
    assert sum(len(v["hex"]) // 2 for v in saved.values()) < 100_000
    assert Encoder().w["out"].shape == (64, 192)
