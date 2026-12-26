# Method

Badeel answers three questions, one after another: which medicine is meant, what matches it, and
how careful to be. A fourth part looks at the market as a whole.

## 1. Reading the label

An Egyptian trade name holds nearly everything. `VOKANAMET 150MG/1000MG 60 F.C. TABS. (N/A)` is a
brand, two strengths, a pack of sixty, a form, and a note that it cannot be found.
[`names.py`](../src/badeel/names.py) takes it apart with about sixty rules:

* **Numbers.** `100.000 I.U.` is a hundred thousand and `0.125 MG` is an eighth. `400 000 I.U.` is one
  number, and the 30 in `NOVOMIX 30 100 I.U./ML` is not part of the next one.
* **What a number means.** `ILIA GEL 60 GM` has no strength: sixty grams is the tube. `20*6 TABS.` is
  120 tablets. `10 50 100 MG 42 TABS.` is a starting pack and has no single strength.
* **Forms.** Thirty-nine, tried in an order that matters. `D.P.S.` means drops, and `EYE` in front of it
  changes where they go.
* **Release.** `S.R.`, `XR`, `CHRONO`, `DUAL RELEASE`, `E.C.`, `SUBLINGUAL`.
* **Status.** `N/A`, `CANCELLED`, `ILLEGAL IMPORT`, `HOSPITALS ONLY`.

What is missing stays missing. Nothing is guessed from similar products.

## 2. One name for each ingredient

[`ingredients.py`](../src/badeel/ingredients.py) gives each active ingredient one name. Salts are
dropped where labels use them loosely, so metformin and metformin hydrochloride are one thing, and
kept where they change the medicine: diclofenac potassium and sodium, metoprolol succinate and
tartrate, benzathine and plain penicillin.

Spellings are joined only from a list that a person read. Likeness is never used, because names two
letters apart can be different medicines: chlorpropamide lowers blood sugar and chlorpromazine
treats psychosis.

## 3. Groups that match in everything

Two products share a group when ingredients, strengths, form and release are all the same
([`market.py`](../src/badeel/market.py)). Two cases need care:

* **One amount for two ingredients.** `HIBIOTIC 1 GM` is amoxicillin with clavulanic acid. Other labels
  write 875/125, no other listed pair adds up to a gram, and so its split is known. When two splits
  would fit, or none, the product is left out.
* **Two amounts in either order.** If some makers of a pair write 5/10 and others 10/5, nobody can tell
  which ingredient is which, and all of them are left out.

The price of one is the pack price over the count, or over the millilitres or grams. A price under 30%
of the middle price of its group is marked as probably out of date and put last.

## 4. How careful to be

[Safety](safety.md) has the rules and their sources.

## 5. Finding a name by its sound

People write medicines as they hear them, in either script: اوجمنتين, اوجمنتن, augmenten. The list has
9,713 brand names, so a query is compared with all of them by a small neural network
([`search.py`](../src/badeel/search.py)):

1. Letters become numbers. Arabic letters that differ only in writing, such as أ and ا, are one.
2. Three convolutions read three letters at a time, each keeping what came before it.
3. Two summaries, one that looks where it is told to and one that keeps the strongest signs, give 64
   numbers of length one.
4. Names whose numbers point the same way sound alike.

It learns from 15,733 brands. For each, [`spell.py`](../src/badeel/spell.py) makes up spellings the way
Egyptians write Latin names: P becomes ب, G becomes ج or غ, vowels come and go, and the ending is
heard several ways. A slip of the keyboard is added to some. Each spelling must be nearer to its own
name than to the 255 others in the batch (a contrastive loss), and every 600 steps the names it now
confuses are put in the same batch.

The weights are stored as single bytes, 83 kB in all. The same network runs in NumPy and in plain
JavaScript, and a test checks that both give the same numbers and the same order.

## 6. Reading a photo of the box

The camera button gives the photo to a worker inside the page
([`worker.js`](reader/worker.js)):

1. **Where the writing is.** A network marks the pixels that belong to text. Joined marks become strips, each the
   smallest rectangle that holds them, at whatever angle the box lies.
2. **What it says.** Each strip is turned level and a second network reads it as a line of letters. The three
   largest strips are read both ways round, and the way that makes sense is tried first for the rest. Egyptian boxes
   often have the price and date stamped upside down, so a line that reads badly is turned and read again.
3. **Which product it is** ([`match.js`](reader/match.js)). The brand must be there, nearly letter for letter, in large
   print. A slip between O and 0 costs less than one between O and T. The ingredient, strength, count and form then
   choose between that brand's products, and a word such as XR or RETARD on only one side counts against it.
4. **Silence.** If no brand is clear enough, it says so. Otherwise it offers up to three boxes, and the person picks.

The two networks are from [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) (PP-OCRv3, Apache 2.0). They were made
for Chinese. Only the 95 Latin letters, digits and signs of the last layer are kept here, and weights are stored in half
the bytes, which takes them from 13.1 MB to 5.8 MB. They run in
[ONNX Runtime](https://github.com/microsoft/onnxruntime) (MIT). The page fetches all of this only when a box is
first photographed, then keeps it.

## 7. What if a company stops

A medicine is lost when every company making it stops. Which *k* companies would take the most
medicines with them? That is a maximum-coverage problem, solved exactly as an integer program
([`supply.py`](../src/badeel/supply.py)): choose *k* companies, and count a medicine as lost only if all
its makers are chosen.

The next question is harder: if *n* medicines could each be given one more, independent maker, which
should they be, so that even the worst failure of *k* companies takes as few as possible? It is a
decision inside a decision. It is solved by constraint generation:

1. Choose *n* medicines that do best against the failures seen so far.
2. Find the worst failure against that choice, exactly, as above.
3. If it is no worse than the bound from step 1, the choice is proved best. Otherwise add that failure
   to the list and go back.

Tests compare both answers with every possible choice on small random markets.

## What the page carries

Everything: the products, the groups, the name index and the network, 2.7 MB before compression.
There is no server to send a question to. A service worker keeps it all in the phone after the first
visit, which the browser test checks by turning the server off and reloading.
