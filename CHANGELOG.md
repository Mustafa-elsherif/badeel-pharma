# Changelog

## 0.2.1 (2026-12-27)

* For a medicine with several ingredients, the strengths are now said to be in the order printed on the box. Until now a
  reader could take the first strength for the first ingredient, which is wrong for some, such as indacaterol with
  glycopyrronium.

## 0.2.0 (2026-12-26)

Photograph the box.

* The page reads the box from a photo, at any angle, inside the phone and without a connection after the first time. It
  offers up to three products and the person picks one.
* On 120 photos from two phones kept for the test, the right medicine and strength came first in 114, and in 118
  once a mistake they showed was fixed. It covers ten
  medicines, and [the evaluation](docs/evaluation.md) says why the figure flatters it.
* When the name is not clear, or the medicine is not on the list, it offers nothing.

## 0.1.1 (2026-12-26)

Stricter rules on when to stay silent. If you use 0.1.0, update.

* Cancer and transplant medicines whose class the list leaves out, such as abiraterone, gefitinib and azathioprine, and
  some biological medicines, such as epoetin, no longer show alternatives. 64 more groups are now left to the doctor.
* A new warning for medicines that a specialist starts and follows.
* Every ingredient name was read again, and tests hold the ones that had slipped through.

## 0.1.0 (2026-12-24)

First version.

* Trade names taken apart into brand, strength, form, release, pack, injection route and status.
* 11,692 products matched in 4,210 groups, and a reason for every product left out.
* Three levels of care, from published lists of medicines not to change freely.
* A search that finds names by sound, typed in Arabic or Latin letters.
* The worst failures of 1 to 10 companies, and which medicines most need another maker, solved exactly.
* An installable page that works with no connection, a command line, and an MCP server.
