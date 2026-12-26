# Safety

Badeel tells people that two boxes hold the same medicine. A mistake there can hurt someone, so
these are the rules it follows, where they come from, and what it still cannot know.

**It is a list, not a prescription.** It was written by a student of data science, not by a
pharmacist, and no health authority has reviewed it. The pharmacist or doctor has the last word.

## When two products are called the same

All of these must match, and all must have been written on the label:

* every active ingredient, by lists and never by how alike two names look;
* the strength of each ingredient, per tablet, per ml, or in the whole vial;
* the kind of form: a tablet is not a capsule, a skin solution is not a syrup, a gel for the mouth
  is not a gel for the knee;
* how it is released: slow release, enteric coated, under the tongue and plain are four things.

When one is missing or could be read two ways, the product is left out and the page says why. That
happens to about 4,100 products whose ingredients are known. The commonest reasons are no strength in the name, one
amount for several ingredients, a liquid whose strength does not say in how many ml, and minerals,
where the amount may be of the metal or of its salt.

Two injections of the same thing are not offered for each other when one label says vein only and
the other says muscle only.

## When it stays silent, and when it warns

| | What the page does | Medicines |
|---|---|---|
| **Only the treating doctor decides** | Names no alternative, only how many companies sell it | Cancer medicines, transplant medicines, clozapine, liposomal amphotericin, insulins, heparins, vaccines, antibodies and other biological medicines, iron given by injection |
| **Ask the doctor first** | Shows alternatives with the reason to ask, and never urges a saving | Epilepsy medicines, narrow-margin medicines, medicines that a specialist starts and follows (HIV, hepatitis, multiple sclerosis, pulmonary hypertension, JAK inhibitors, isotretinoin), controlled medicines, slow-release products, mesalazine, inhalers, patches, pens, other injections |
| **A pharmacist can offer it** | Shows alternatives, cheapest first | Everything else |

The list does not always give a medicine's class, so a class alone is not trusted. On 26 December 2026 every one of
the 1,150 ingredient names below the strictest level was read, and cancer and transplant medicines that had slipped
through, such as abiraterone, gefitinib and azathioprine, were moved up to it: 64 more groups now show no alternative.

The rules are in [`care.py`](../src/badeel/care.py), and when two apply the stricter wins. They follow:

* The UK Specialist Pharmacy Service's [examples of medicines to prescribe by brand
  name](https://sps.nhs.uk/articles/example-medicines-to-prescribe-by-brand-name/): biological
  medicines, ciclosporin, tacrolimus, lithium, mesalazine, slow-release opioids, methylphenidate,
  diltiazem and nifedipine, patches, inhalers. It also gives the MHRA's categories 1 and 2 of
  epilepsy medicines, from carbamazepine and phenytoin to lamotrigine and valproate.
* Health Canada's critical dose drugs, listed by [BEBAC](https://bebac.at/news/2006-05-31.phtml):
  ciclosporin, digoxin, flecainide, lithium, phenytoin, sirolimus, tacrolimus, theophylline and
  warfarin.
* The MHRA's [advice on levothyroxine](https://www.gov.uk/drug-safety-update/levothyroxine-new-prescribing-advice-for-patients-who-experience-symptoms-on-switching-between-different-levothyroxine-products):
  most people can change between makers, and some feel unwell when they do.

Badeel is stricter than these sources in places. That is on purpose: a warning too many costs a
question, and a warning too few can cost more.

## When it reads a photo

* It never chooses for the person. It shows up to three boxes with their full names and asks which one it is.
* The rules above come after that choice, and are the same as for a typed name.
* If the name is not clear it offers nothing. It does not fall back on the ingredient in small print, which would lead to
  another company's box.
* The photo is read in the phone. It is not sent, stored or logged.

## When there are two ingredients

The list gives the ingredients in one order and the box may print the strengths in another: 110/50 mcg is indacaterol 110
and glycopyrronium 50. Badeel matches boxes with the same pair printed the same way, but does not say which amount
belongs to which ingredient, and tells the reader so.

## What it cannot know

* **You.** Allergies, pregnancy, age, kidneys, liver and other medicines are not on the label.
* **Bioequivalence.** Two products with the same words on the box are registered separately. The list
  does not say how each was compared with the original.
* **What is on the shelf today.** Prices and availability are from a list dated June 2026. A price
  far below the rest of its group is marked as probably old.
* **Inactive ingredients.** Lactose, gluten, sugar and colours differ between makers.
* **A mistake in the list itself.** If the source names the wrong ingredient, so will Badeel.

## If you find a mistake

Open an [issue](https://github.com/Mustafa-elsherif/badeel-pharma/issues/new/choose) with both names
as the page shows them. A wrong match is treated as the most serious kind of bug: it is fixed before
anything else, and a test with that label is added so that it cannot come back.

To report a side effect or a medicine you cannot find in Egypt, call the Egyptian Drug Authority on
**15301**. In an emergency call an ambulance on **123**.
