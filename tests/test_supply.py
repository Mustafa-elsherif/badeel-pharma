from itertools import combinations

import numpy as np
import pytest

from badeel.supply import greedy, shield, worst


def market(seed, medicines=14, makers=7):
    rng = np.random.default_rng(seed)
    return {
        f"m{i}": {f"f{j}" for j in rng.choice(makers, rng.integers(1, 4), replace=False)}
        for i in range(medicines)
    }


def lost(made_by, failed):
    return {m for m, by in made_by.items() if by <= set(failed)}


@pytest.mark.parametrize("seed", range(8))
def test_the_worst_failure_is_the_worst_of_all(seed):
    made_by = market(seed)
    makers = sorted(set().union(*made_by.values()))
    for k in (1, 2, 3):
        most = max(len(lost(made_by, c)) for c in combinations(makers, k))
        found = worst(made_by, k)
        assert found.proved and len(found.makers) <= k
        assert len(found.lost) == most == len(lost(made_by, found.makers))
        assert len(greedy(made_by, k).lost) <= most


@pytest.mark.parametrize("seed", range(5))
def test_no_other_choice_of_second_makers_does_better(seed):
    made_by = market(seed, medicines=9, makers=5)
    makers = sorted(set().union(*made_by.values()))

    def after(chosen):
        rest = {m: by for m, by in made_by.items() if m not in chosen}
        return max(len(lost(rest, c)) for c in combinations(makers, 2))

    best = min(after(c) for c in combinations(sorted(made_by), 3))
    found = shield(made_by, 3, 2)
    assert len(found.medicines) <= 3
    assert len(found.worst.lost) == found.at_least == best


def test_a_market_with_many_makers_has_nothing_to_lose():
    made_by = {"m": {"a", "b", "c", "d"}}
    assert worst(made_by, 3).lost == []
