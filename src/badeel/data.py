"""The list of medicines: 25,070 products sold in Egypt, June 2026, public domain (CC0)."""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

COMMIT = "7d76aa2ac3474684f142aefa52452e1963eb0cc6"
URL = (
    "https://raw.githubusercontent.com/karem505/egyptian-drug-database/"
    f"{COMMIT}/data/egyptian-drugs.csv"
)
SHA256 = "43f91aaf53537222dcdcf538c41e125c4e5d65570a77c4e044e38f1ce107f030"
LIMIT = 8_000_000


def fetch(folder: Path = Path("data")) -> Path:
    """Download the list once, and refuse anything but the expected file."""
    path = Path(folder) / "medicines.csv"
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == SHA256:
        return path
    with urllib.request.urlopen(URL, timeout=120) as reply:  # noqa: S310 - fixed https
        raw = reply.read(LIMIT + 1)
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("The list is not the expected file; refusing to use it")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path
