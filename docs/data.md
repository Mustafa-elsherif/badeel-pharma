# Data

## The list of medicines

[Egyptian Drug Database](https://github.com/karem505/egyptian-drug-database), dated June 2026: 25,070
products sold in Egypt with trade name, Arabic name, scientific name, company, class, route and price.
It is in the public domain (CC0). Badeel uses one fixed version of it and refuses any file whose
SHA-256 is different ([`data.py`](../src/badeel/data.py)).

What is good about it: it is wide, open, and its trade names are written in the pharmacists' own way,
with strength, form, pack and status.

What to know before trusting it:

* It is not an official register. It was gathered from public sources by a volunteer.
* 2,319 products have no composition, and 6,960 are cosmetics, supplements or plant mixtures. They can be
  searched in the source but are not compared here.
* A price has no date. Some are clearly old: for 123 products it is under 30% of the middle price of the
  others with the same ingredient, strength and form.
* A product that left the market keeps its last price, so old products look cheaper than they were.
* Its Arabic names were partly made by a machine and are often not how people write them. That is why
  they are only used as a baseline, never to teach the search.

## The names people type

[`tests/everyday_names.csv`](../tests/everyday_names.csv) holds 201 Arabic spellings of well-known brands,
written by hand before the first training run. 191 of them match a brand in the list. All those brands,
and a tenth of the rest, are kept out of training.

They were written by the same person who wrote the rules that make practice spellings. Spellings by
strangers would be a harder and better test, and are the first thing to collect next.

## The Drug Authority's list

[`reference/eda_support_2026q3.csv`](../reference/eda_support_2026q3.csv) copies the 96 active ingredients
and forms in the Egyptian Drug Authority's tenth list of products whose equivalents it supports
(July to September 2026, under decision 450 of 2023). It is used once, in the
[evaluation](evaluation.md#the-drug-authoritys-list), as a comparison.

## Photographs

| File | What it shows | By | Licence |
|---|---|---|---|
| `docs/photos/anwar*.webp` | [Anwar Pharmacy, Cairo](https://commons.wikimedia.org/wiki/File:Pharmacy_Anwar.jpg) | 𐰇𐱅𐰚𐰤 | CC BY-SA 4.0, cropped |
| `docs/photos/druggist.webp` | [A Cairo street with a barber and a druggist's scales](https://commons.wikimedia.org/wiki/File:A_satisfied_customer_stands_by_a_drug_store_on_a_street_in_C_Wellcome_V0019265.jpg) | Amedeo Preziosi, Wellcome Collection | Public domain |

The page's colours, letters and shelves come from the first one. The boxes on the shelves are drawings:
the real packs look different.

## Photos of boxes

Esraa Abdelmaksoud, Ahmed Gadallah and Ahmed Asad, *Mobile-Captured Pharmaceutical Medication Packages*, Mendeley Data,
2022, [doi:10.17632/bjy2svvmn8.1](https://doi.org/10.17632/bjy2svvmn8.1), CC BY 4.0. Ten of its products were used, in
the 640-pixel copies kept by [MedScan Vision](https://github.com/ENGINEER045/MedScan-Vision-AI). This repository has one
of the photos, `tests/photos/flagyl.jpg`, unchanged, and the words that were read on the others.

## The reader

`docs/reader/find.onnx` and `read.onnx` are PP-OCRv3 models from
[PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), © PaddlePaddle Authors, Apache 2.0, in the ONNX form published by
[RapidOCR](https://github.com/RapidAI/RapidOCR), Apache 2.0. They were changed here: weights are stored in 16 bits, and
the last layer keeps only Latin letters, digits and signs ([`shrink_reader.py`](../scripts/shrink_reader.py)).
`ort*` is [ONNX Runtime Web](https://github.com/microsoft/onnxruntime) 1.31.1, © Microsoft Corporation, MIT, unchanged but for being
compressed.
Both licences are in `docs/reader/licences/`.

## Fonts

Reem Kufi, Alexandria and Rokkitt, all under the SIL Open Font Licence, cut down to the letters used.
Their licences are beside them in [`docs/fonts`](fonts).
