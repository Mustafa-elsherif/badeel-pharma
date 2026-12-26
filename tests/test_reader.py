"""From the words read on a photographed box to a product, with the page's own code."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")

RUN = """
const fs = require("fs"); global.window = {};
eval(fs.readFileSync("docs/reader/match.js", "utf8"));
const M = JSON.parse(fs.readFileSync("docs/data/market.json", "utf8"));
M.byBrand = M.brands.map(() => []);
M.brand.forEach((b, i) => { if (b >= 0) M.byBrand[b].push(i); });
const match = window.makeMatcher(M), boxes = JSON.parse(fs.readFileSync(0, "utf8"));
const lines = (b) => b.map(([text, tall]) => ({ text, tall, sure: 0.9 }));
console.log(JSON.stringify(boxes.map((b) => match(lines(b)).map((f) => M.name[f.i]))));
"""


def match(*boxes: list[tuple[str, int]]) -> list[list[str]]:
    out = subprocess.run(
        ["node", "-e", RUN],
        input=json.dumps(boxes),
        capture_output=True,
        text=True,
        check=True,
        encoding="utf-8",
        cwd=ROOT,
    )
    return json.loads(out.stdout)


def test_strength_and_release_choose_the_box():
    small = [("Metformin HCl", 12), ("30 tablets", 12)]
    plain, slow, strong = match(
        [("GLUCOPHAGE", 40), ("500mg", 30), ("Metformin HCl", 12), ("50 tablets", 12)],
        [("GLUCOPHAGE XR", 40), ("500 mg", 30), *small],
        [("GLUCOPHAGE", 40), ("1000 mg", 30), *small],
    )
    assert plain[0] == "GLUCOPHAGE 500 MG 50 F.C.TABS."
    assert slow[0] == "GLUCOPHAGE XR 500 MG 30 TABS."
    assert strong[0] == "GLUCOPHAGE 1000 MG 30 F.C.TABS."


def test_letters_that_look_alike_are_forgiven():
    [found] = match([("CATAF1AM", 40), ("5O mg", 20), ("diclofenac potassium", 14)])
    assert found[0].startswith("CATAFLAM")


def test_it_says_nothing_rather_than_guess():
    unknown = [("Zorbaxine", 50), ("500 mg", 20), ("Paracetamol", 14), ("20 tablets", 12)]
    assert match(unknown, [], [("20", 30)], [("Keep out of reach of children", 30)]) == [[]] * 4


def test_the_published_figures_are_what_the_photos_give():
    published = ROOT / "docs" / "reader.json"
    before = published.read_bytes()
    subprocess.run(["node", "scripts/measure_reader.js"], check=True, capture_output=True, cwd=ROOT)
    assert published.read_bytes() == before
