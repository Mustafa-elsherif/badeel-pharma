"""How many factories stand between patients and an empty shelf.

A medicine is lost when every maker still selling it stops. With one maker, one failure is
enough. The question here is harder: if K makers failed together, which K would hurt most? That
is a maximum-coverage problem over sets of makers, solved exactly as an integer program.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from .market import Group

SOFT = re.compile(  # classes of supplements, cosmetics and other things nobody is prescribed
    r"VITAMIN|SUPPLEMENT|HERB|SKIN|HAIR|COSMET|ANTIOXID|MINERAL|WEIGHT|TONIC|WHITEN|MOISTUR|"
    r"IMMUN\w* (?:BOOST|STIM)|SUN |CARE|MASSAGE|OMEGA|NUTRI|FOOD|DIET|SWEET|MEMORY|ENERGY|"
    r"LACTOFERRIN|JOINT|STERILE|PROTEIN|SOAP|SHAMPOO|ACNE|ANTISEPTIC|COUGH|COLD",
    re.IGNORECASE,
)


@dataclass
class Worst:
    makers: list[str]
    lost: list[str]  # medicines that nobody sells any more
    proved: bool


def prescribed(groups: list[Group]) -> list[Group]:
    """Leaves out what is sold beside medicines, and what the list gives no class for."""
    return [
        g for g in groups if g.products[0].drug_class and not SOFT.search(g.products[0].drug_class)
    ]


def medicines(groups: list[Group]) -> dict[str, set[str]]:
    """Each combination of ingredients, and the makers still selling it in any strength or form."""
    out: dict[str, set[str]] = defaultdict(set)
    for g in groups:
        for p in g.sold:
            if p.maker:
                out["+".join(g.ingredients)].add(p.maker)
    return dict(out)


def worst(made_by: dict[str, set[str]], k: int, seconds: float = 120) -> Worst:
    """The k makers whose loss would take the most medicines off the market."""
    names = sorted(m for m, by in made_by.items() if len(by) <= k)
    makers = sorted({b for m in names for b in made_by[m]})
    at = {b: i for i, b in enumerate(makers)}
    n, m = len(makers), len(names)
    if not names:
        return Worst([], [], True)
    # y_m <= x_b for every maker b of medicine m; no more than k makers fail
    row, col, val = [], [], []
    r = 0
    for j, name in enumerate(names):
        for b in sorted(made_by[name]):  # the same order every run
            row += [r, r]
            col += [n + j, at[b]]
            val += [1.0, -1.0]
            r += 1
    row += [r] * n
    col += range(n)
    val += [1.0] * n
    high = np.r_[np.zeros(r), k]
    a = coo_matrix((val, (row, col)), (r + 1, n + m)).tocsr()
    found = milp(
        -np.r_[np.zeros(n), np.ones(m)],
        constraints=LinearConstraint(a, -np.inf, high),
        integrality=np.r_[np.ones(n), np.zeros(m)],
        bounds=Bounds(0, 1),
        options={"time_limit": seconds},
    )
    x = found.x
    out = [b for b in makers if x[at[b]] > 0.5]
    lost = [name for j, name in enumerate(names) if x[n + j] > 0.5]
    return Worst(out, lost, found.status == 0)


def greedy(made_by: dict[str, set[str]], k: int) -> Worst:
    """The same question answered one maker at a time, for comparison."""
    out: set[str] = set()
    makers = {b for by in made_by.values() for b in by}
    for _ in range(k):
        best = max(
            sorted(makers - out),
            key=lambda b: (
                sum(by <= out | {b} for by in made_by.values()),
                sum(1 / len(by - out) for by in made_by.values() if b in by - out),
            ),
        )
        out.add(best)
    return Worst(sorted(out), sorted(m for m, by in made_by.items() if by <= out), False)


@dataclass
class Shield:
    medicines: list[str]  # the ones that should gain another, independent maker
    worst: Worst  # what the worst failure would still take away
    at_least: int  # no choice of the same size could do better than this
    rounds: int  # how many failures had to be answered


def shield(made_by: dict[str, set[str]], n: int, k: int, rounds: int = 400) -> Shield:
    """Which n medicines to give another maker, so that the worst failure of k makers takes as
    few as possible.

    A choice is answered by the worst failure against it, which becomes a rule for the next
    choice (constraint generation). It stops when no choice can beat the best one found."""
    names = sorted(m for m, by in made_by.items() if len(by) <= k)
    at = {m: i for i, m in enumerate(names)}
    rules: list[list[int]] = []
    chosen: set[str] = set()
    best: tuple[int, set[str], Worst] | None = None
    low = 0
    for _ in range(rounds):
        hit = worst({m: by for m, by in made_by.items() if m not in chosen}, k)
        if best is None or len(hit.lost) < best[0]:
            best = (len(hit.lost), set(chosen), hit)
        if low >= best[0]:
            break
        failed = set(hit.makers)
        rules.append([at[m] for m in names if made_by[m] <= failed])
        # smallest t with t >= what each known failure takes, less the shielded part of it
        size = len(names)
        rows, cols, vals = [], [], []
        for r, rule in enumerate(rules):
            rows += [r] * (len(rule) + 1)
            cols += [*rule, size]
            vals += [1.0] * len(rule) + [1.0]
        rows += [len(rules)] * size
        cols += range(size)
        vals += [1.0] * size
        a = coo_matrix((vals, (rows, cols)), (len(rules) + 1, size + 1)).tocsr()
        need = np.r_[[len(r) for r in rules], -np.inf]
        found = milp(
            np.r_[np.full(size, 1e-4), 1.0],
            constraints=LinearConstraint(a, need, np.r_[np.full(len(rules), np.inf), n]),
            integrality=np.r_[np.ones(size), 0],
            bounds=Bounds(0, np.r_[np.ones(size), np.inf]),
            options={"time_limit": 60, "mip_rel_gap": 0},
        )
        chosen = {m for m in names if found.x[at[m]] > 0.5}
        low = max(low, int(np.ceil(found.x[size] - 1e-6)))
    count, kept, hit = best
    return Shield(sorted(kept), hit, min(low, count), len(rules))
