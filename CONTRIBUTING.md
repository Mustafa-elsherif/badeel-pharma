# Contributing

Pharmacists: a wrong match is the most useful thing you can report. There is a
[form for it](https://github.com/Mustafa-elsherif/badeel-pharma/issues/new/choose), in Arabic and English.

Everyone else: spellings. If the search did not understand how you write a medicine, send what you typed and
what you meant.

## Code

```bash
pip install -e ".[dev,mcp]"
pytest
ruff check . && ruff format --check .
```

`python tests/browser_smoke.py` opens the page in a real browser, then again with the network off
(`pip install playwright` first).

* **Reading and matching.** Every rule exists because of a real label. Add that label to
  `tests/test_names.py` or `tests/test_market.py` with the change.
* **Ingredients** are joined only from a list a person read. No likeness, however convincing.
* **Safety.** A rule can be made stricter freely. Making one looser needs a source.
* **The page and Python must agree.** `search.js` and `search.py` are tested against each other.
* **Numbers.** Run `scripts/measure.py` and `scripts/export_page.py`, and commit what they write. The checks
  work them out again and refuse a difference.

To read random matches yourself: `python scripts/draw_pairs.py 200 5`.

## Words

Arabic and English on the page say the same thing. Prefer the word a patient would use.
