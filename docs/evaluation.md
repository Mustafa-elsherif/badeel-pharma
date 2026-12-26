# Evaluation

Market figures come from [`scripts/measure.py`](../scripts/measure.py) and are in [`results.json`](results.json). Every push works them out
again from the source list and fails if one differs. Search figures come from
[`scripts/train_search.py`](../scripts/train_search.py) and are in [`search.json`](search.json).

## Are the matches right?

Random pairs of matched products were drawn and read one by one: both trade names, both compositions, and
what Badeel took them to be. Groups were drawn first, so small groups count as much as large ones.
`python scripts/draw_pairs.py 200 2027` prints the last set again.

| Round | Pairs | Wrong | What was found |
|---|---:|---:|---|
| First | 200 | 1 | A starting pack with three strengths, read as one. Three more pairs could not be settled from the label, and four right pairs had the wrong form name: an antiseptic was called an oral liquid |
| Second, after correcting those | 200 | 2 | `400 000 I.U.` read as zero, and `DUAL RELEASE` missed. Looking further found benzathine penicillin grouped with plain penicillin |
| Third, after correcting those | 200 | 0 | |

Each mistake led to a rule and a test with the label that showed it. With no mistake in 200, the true rate could
still be up to 1.5% (95% confidence). **The reader was the author, who is not a pharmacist.** A pharmacist reading
the same pairs is the check this most needs.

Of the 25,070 products, 11,692 are compared. The others are left out, with the reason:

| Reason | Products |
|---|---:|
| Not a medicine with a few named ingredients | 6,960 |
| No strength on the label | 2,367 |
| No composition listed | 2,319 |
| Form not known | 683 |
| The amount may be of the mineral or of its salt | 453 |
| One amount for several ingredients | 355 |
| Amounts listed in different orders | 160 |
| No volume beside the strength | 39 |
| Amounts do not match the ingredients | 23 |
| More than one could swallow, so probably a slip | 19 |

## Does the search understand people?

It is tested only on brands it never saw while learning. The first row matters most: 191 everyday spellings of
well-known brands, written by hand before training. The others are made by the same rules as the practice
spellings, so they are easier than life.

| Right name comes first | Badeel | Nearest spelling on the list | Consonants, by rules |
|---|---:|---:|---:|
| Everyday Arabic spellings, by hand (191) | **98.4%** | 63.3% | 59.2% |
| Arabic as heard, names never seen (1,000) | **98.4%** | 72.5% | 76.5% |
| Arabic with a slip, names never seen (1,000) | **90.1%** | 60.9% | 61.8% |
| Latin with a slip, names never seen (1,000) | 95.2% | **96.0%** | 69.5% |

| Right name in the first five | Badeel | Nearest spelling on the list | Consonants, by rules |
|---|---:|---:|---:|
| Everyday Arabic spellings, by hand | **99.5%** | 70.7% | 82.7% |
| Arabic as heard, names never seen | **99.9%** | 80.5% | 92.5% |
| Arabic with a slip, names never seen | **97.8%** | 71.9% | 80.2% |
| Latin with a slip, names never seen | **99.3%** | 99.2% | 87.6% |

*Nearest spelling* compares letters with the Arabic names in the source, or with the Latin names when Latin
was typed. *Consonants* turns both scripts into one set of consonants and compares those.

* **In Arabic it helps a great deal.**
* **In Latin letters it does not.** Plain letter comparison does as well. A network was still used for both, so
  that one index answers either script.
* The person who wrote the everyday spellings also wrote the rules for practice spellings. Strangers' spellings
  would be a harder test.

## Does it read the box?

The test uses 260 photos of ten boxes sold in Egypt, taken at random angles with six phones: some in poor light, some
with flash, some upside down. They come from an
[open set](https://doi.org/10.17632/bjy2svvmn8.1) and are at most 640 pixels wide, far below what a phone gives. All
ten medicines are on the list, and each photo is compared with one exact product, strength and count included.

The reader was built on four phones. The other two were kept for the test.

| | Photos | Right box first | Right box offered | Said nothing | Wrong medicine first |
|:--|--:|--:|--:|--:|--:|
| Four phones used while building | 140 | 140 | 140 | 0 | 0 |
| Two phones kept for the test | 120 | 118 | 119 | 1 | 0 |

**These figures flatter it.** Before anything was changed because of the two phones, it had 114 right and 4 wrong on
them. All four were one box with a crease through the name, read as GLUCOPH and AGE. A rule for names cut short by a
crease was added after seeing that, so the 118 is no longer a blind result. And ten boxes, however many times they are photographed, are only
ten boxes.

**A medicine that is not on the list** is the dangerous case, since something else could be offered in its place. Each of
the ten was taken off the list in turn. At first a product with the same ingredient was often offered. The brand now has
to be clear in large print, and nothing was offered for any of the 260 photos. That limit was also set on these photos.

Reading takes about 2 seconds a photo on a laptop. Phones have not been timed yet.

`node scripts/measure_reader.js` works the table out again from the lines that were read, in
`tests/box_lines.json`.

## Prices

In 1,035 groups with three companies or more that a pharmacist may offer or a doctor may approve, tablet for tablet:

| | |
|---|---:|
| Dearest over cheapest, middle group | 3.0× |
| The same, one group in ten is above | 6.9× |
| Middle price over cheapest, middle group | 1.56× |
| Dearest over cheapest, counting prices that are probably old | 3.3× |

Leaving out 123 prices that are probably out of date lowers the gap from 3.3 to 3.0. Others that are old but not so
far off are still in, so the true gap today may be smaller. A gap is not proof of overcharging: pack, quality and
service differ too.

## What has gone from the shelves

| Price of a pack, EGP | Products | Not available or cancelled |
|---|---:|---:|
| up to 5 | 403 | 21.3% |
| 5 to 10 | 987 | 20.9% |
| 10 to 20 | 1,454 | 17.1% |
| 20 to 40 | 1,979 | 10.5% |
| 40 to 80 | 2,217 | 6.2% |
| 80 to 160 | 1,886 | 3.8% |
| 160 to 400 | 1,326 | 3.2% |
| over 400 | 1,282 | 4.4% |

Cheap medicines are missing far more often. **This does not show that low prices drive medicines away.** A product that
left the market keeps its last price while the rest rise, so having gone also makes a product look cheap. The list
has one date only, and one date cannot separate the two.

## If companies stop

Of 1,270 prescribed medicines (any strength or form of the same ingredients), 480 are made by one company.

| Companies that stop together | Medicines with nobody left |
|---:|---:|
| 1 | 21 |
| 3 | 45 |
| 5 | 66 |
| 10 | 114 |

Each row is the worst choice of that many companies, proved by the solver. Now give some medicines one more,
independent maker, and let the worst happen again:

| Companies that stop | Medicines given another maker | Lost before | Lost after, best choice | Lost after, a simple rule |
|---:|---:|---:|---:|---:|
| 3 | 25 | 45 | **27** | 31 |
| 3 | 50 | 45 | **21** | 28 |
| 5 | 25 | 66 | **44** | 50 |
| 5 | 50 | 66 | **35** | 47 |

The best choice is proved best: a lower bound meets it in every row. The simple rule gives another maker first to
single-maker medicines of the companies that have most of them. On small random markets, tests compare both answers
with every possible choice.

What this leaves out: many single-maker medicines are under patent and nobody else may make them; two companies may
buy the same raw material from one factory abroad; and a medicine with one maker may have a good substitute with
another ingredient, which only a doctor can judge.

## The Drug Authority's list

The Authority publishes products whose equivalents it wants registered. If counting makers found the same need, products
on its list should have few. Of 78 that could be found here in the same form, 63% have one maker or none, against
55% of other medicines. The difference leans the right way, but with 78 products it could be chance, so no claim
rests on it.
