# Related work

## Apps that list alternatives

Egypt already has drug indexes that show products with the same ingredient. Some are
[Drug Eye](https://apps.apple.com/eg/app/drug-eye-index/id1536569602),
[DawaLens](https://apps.apple.com/eg/app/dawalens/id6444487505),
[PharmaSearch](https://apps.apple.com/eg/app/pharmasearch/id6477401089),
[Drug Deal](https://apps.apple.com/us/app/-/id1565732393) and
[DrugGo](https://apps.apple.com/ma/app/druggo/id1546760898). They are written for pharmacists and doctors,
and several also cover doses and interactions, which Badeel does not. In August 2025 the health
ministry [announced a service](https://cairoscene.com/Buzz/Ministry-of-Health-Launches-New-Platform-for-Medication-Alternatives)
for alternatives on the Drug Authority's site.

What differs here:

* **It is open.** The rules, the data and the mistakes can be read, tested and corrected. The apps above
  do not publish how they match products or how often they are wrong.
* **It is written for the person holding the box.** It says when not to change, and why, in Egyptian Arabic.
* **It asks nothing and needs nothing.** No account, no server, no connection after the first visit.
* **It says "not sure".** 4,099 products with known ingredients are left out, with the reason.

## Finding names by sound

* Zhang, Habash and Toussaint, [Robust dictionary lookup in multiple noisy
  orthographies](https://aclanthology.org/W17-1315/) (2017), search Arabic words typed in either script with a
  phonetic distance that can be learned.
* Tissot and Dobson, [Combining string and phonetic similarity matching to identify misspelt names of
  drugs](https://doi.org/10.1186/s13326-019-0216-2) (2019), do it for drug names in Portuguese records.
* Older and simpler: Soundex and its relatives, which keep the consonants. A version for this pair of
  scripts is the second baseline in the [evaluation](evaluation.md).

Badeel's search is a small contrastive encoder, a standard idea. What is particular is the pair of
scripts, the practice spellings written for Egyptian habits, and that it runs in a phone in 83 kB.

## When suppliers stop

* Tucker and Daskin, [Pharmaceutical supply chain reliability and effects on drug
  shortages](https://arxiv.org/abs/2107.09167) (2021), model one injectable cancer medicine in detail and find that
  adding a back-up supplier is the single change that helps most.
* Badejo and Ierapetritou, [Enhancing pharmaceutical supply chain
  resilience](https://par.nsf.gov/servlets/purl/10556820), plan a chain under disruption with several goals.
* Choosing the worst set to lose, and what to protect against it, is an interdiction problem with a long
  history in operations research.

Those studies follow a few products through a whole chain. Badeel looks the other way: every prescribed
medicine in one country, with only its list of makers. It says nothing about raw materials, though
[about 95% are imported](https://businessmonthlyeg.com/pharmaceutical-shortages-worsen-in-egypt-how-government-and-pharmacists-respond/)
and two companies may buy from the same factory abroad.

If you know of closer work, please open an issue so that it can be added here.
