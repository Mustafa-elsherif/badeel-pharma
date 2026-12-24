from pathlib import Path

import pytest

from badeel.ask import Market
from badeel.market import load

HERE = Path(__file__).parent


@pytest.fixture(scope="session")
def market() -> Market:
    """77 products of the real list, so tests need no network."""
    return Market(load(HERE / "small.csv"))
