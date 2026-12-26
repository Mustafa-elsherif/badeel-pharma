# Badeel · بديل

[![ci](https://github.com/Mustafa-elsherif/badeel-pharma/actions/workflows/ci.yml/badge.svg)](https://github.com/Mustafa-elsherif/badeel-pharma/actions/workflows/ci.yml)
[![security](https://github.com/Mustafa-elsherif/badeel-pharma/actions/workflows/security.yml/badge.svg)](https://github.com/Mustafa-elsherif/badeel-pharma/actions/workflows/security.yml)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-3a2d24)](LICENSE)

**The medicine is missing, or too dear. What else has the same active ingredient, strength and form?**

[Open the pharmacy](https://mustafa-elsherif.github.io/badeel-pharma/) · [بالعربية](README.ar.md) · [Safety](docs/safety.md) · [Method](docs/method.md) · [Evaluation](docs/evaluation.md)

![The front of the Anwar Pharmacy in Cairo, with worn plaster and wooden windows full of medicine boxes, above the name Badeel](docs/images/top.webp)

Badeel covers 25,070 products sold in Egypt. Type a name the way you would say it, in Arabic or Latin
letters, or photograph the box, pick the exact one, and it shows what else holds the same thing and what one tablet of each costs.
When a change is not a free choice, it says so and why.

It lives in the phone. After the first visit it works with no connection, and nothing typed or
photographed leaves the device.

> Badeel reads labels. It does not know the patient, and no health authority has reviewed it. The
> pharmacist or doctor has the last word. [How it decides, and what it cannot know](docs/safety.md).

![Shelves of alternatives to one antibiotic, each box with its price for one tablet](docs/images/shelves.webp)

## What it found

* **The same tablet often costs three times as much.** In half of the 1,035 groups with three companies or
  more, the dearest product costs at least 3.0 times the cheapest, tablet for tablet. One group in ten is
  above 6.9 times.
* **One company stands behind 480 of 1,270 prescribed medicines.** If the five most critical companies
  stopped together, 66 medicines would have nobody left to make them.
* **Fifty second makers would nearly halve that.** Give 50 well-chosen medicines one more maker and the worst
  failure of five companies takes 35 instead of 66. No other fifty can do better, and that is proved.
* **People's spellings can be read.** On 191 everyday Arabic spellings of brands it had never seen, the search
  puts the right one first 98% of the time. Nearest spelling on the list manages 63%.

* **A photo of the box is enough.** On 120 photos of real Egyptian boxes, taken at any angle by two phones kept for
  the test, the right medicine and strength came first in 114, and in 118 once a mistake they showed was fixed. Ten
  medicines only, so the person still confirms.

Prices are from June 2026, and [the evaluation](docs/evaluation.md) says how far each figure can be trusted.

## Use it from the command line

```bash
pip install "badeel-pharma[mcp] @ git+https://github.com/Mustafa-elsherif/badeel-pharma"
badeel find "كتافلام"
badeel like "CATAFLAM 50 MG 20 SUGAR C.TABS."
badeel weak 5
```

```text
$ badeel find "كتافلام"
CATAFLAM: diclofenac potassium
    CATAFLAM 50 MG 20 SUGAR C.TABS.
    ...

$ badeel like "CATAFLAM 50 MG 20 SUGAR C.TABS."
DICLOFENAC POTASSIUM, 50 mg, tablet
Care: a pharmacist can offer it
     1.25  DICLORAPID 50MG 30 F.C.TAB.               37.50  SPIMACO MISR
     1.30  ACTIFAST 50 MG 30 F.C.TAB.                39.00  SIGMA
     1.40  POTAFEN 50 MG 20 F.C. TABS.               28.00  SIGMA
     ...
First column: one tablet, ampoule, ml or g. Then the pack. EGP, June 2026.
```

## Give it to an AI assistant

An assistant asked for "something like Augmentin" will answer from memory. With Badeel's
[MCP](https://modelcontextprotocol.io) server it answers from the list, and the safety rules hold whatever
the assistant thinks: for cancer, transplant and biological medicines the tools return no alternative at
all, so there is nothing to pass on.

```json
{
  "mcpServers": {
    "badeel": { "command": "badeel", "args": ["--data", "/path/to/keep/the/list", "mcp"] }
  }
}
```

Three tools, all read-only: `find_medicine`, `alternatives` and `supply_risk`.

## How it works

![How it works. Reads the box: Brand, strengths, form, pack and status are taken apart (What is missing stays missing). Joins ingredients: By lists that a person read, never by likeness. Hears the name: 83,000 weights place what was typed beside brands that sound like it. Shows the same: Same ingredient, strength and form, with the price of one tablet.](docs/diagrams/how-it-works.webp)

1. **It reads the box.** `VOKANAMET 150MG/1000MG 60 F.C. TABS. (N/A)` is taken apart into brand, strengths,
   form, pack and status. What is missing stays missing.
2. **It matches only what matches in everything.** Ingredients are joined by lists that a person read, never
   by likeness: chlorpropamide and chlorpromazine are two letters apart.
3. **It hears names.** A neural network of 83,000 weights, one byte each, places what was typed beside the
   brands it sounds like. It runs in plain JavaScript in the page.
4. **It sees the box.** Two networks of 5.8 MB together find the writing and read it in the phone, whichever way up.
   If the name is not clear it says nothing.
5. **It measures the market.** Which companies' failure would hurt most, and which medicines most need another
   maker, are solved exactly as integer programs.

[The method](docs/method.md) goes through each part. [Related work](docs/related-work.md) says what already
existed and what is different.

## Run and test it

```bash
git clone https://github.com/Mustafa-elsherif/badeel-pharma && cd badeel-pharma
pip install -e ".[dev,mcp]"
pytest                                      # no network needed
python -m http.server --directory docs      # the page, on http://localhost:8000
```

`python scripts/measure.py` works out every market figure again in a minute, and
`scripts/train_search.py` teaches the search again in about a quarter of an hour on a laptop.

## Data and licences

The list is the [Egyptian Drug Database](https://github.com/karem505/egyptian-drug-database) (CC0), in one
fixed version checked by its hash. The photograph of the pharmacy is by 𐰇𐱅𐰚𐰤, CC BY-SA 4.0.
The photos that
the reader is tested on are by Esraa Abdelmaksoud, Ahmed Gadallah and Ahmed Asad, CC BY 4.0, and the two networks
are from PaddleOCR, Apache 2.0. [More about the data](docs/data.md). The code is under the [MIT licence](LICENSE).

Badeel is independent of the Egyptian Drug Authority and of every company named in the list.
