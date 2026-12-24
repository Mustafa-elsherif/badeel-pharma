"""Finding a medicine by a name that was misheard, misspelled, or typed in the other script.

A small convolutional network reads the letters of a query, Arabic or Latin, and places it near
the brand names it sounds like. It has about 60,000 weights, stored as bytes, and runs here in
NumPy and on the page in plain JavaScript, with the same numbers.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .spell import simple

LETTERS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" + "ابتثجحخدذرزسشصضطظعغفقكلمنهويء"
LONGEST = 26
HERE = Path(__file__).parent


def ids(text: str) -> np.ndarray:
    """Letters as numbers; 0 is nothing there."""
    out = np.zeros(LONGEST, np.int64)
    for i, c in enumerate(simple(text)[:LONGEST]):
        out[i] = LETTERS.find(c) + 1
    return out


class Encoder:
    def __init__(self, path: Path = HERE / "search.json"):
        saved = json.loads(Path(path).read_text(encoding="ascii"))
        self.w = {
            k: np.frombuffer(bytes.fromhex(v["hex"]), np.int8).reshape(v["shape"]) * v["scale"]
            for k, v in saved.items()
        }

    def __call__(self, texts: list[str]) -> np.ndarray:
        w = self.w
        x = np.array([ids(t) for t in texts])
        there = x > 0
        h = (w["letters"][x] + w["places"]) * there[..., None]
        h = np.maximum(_conv(h, w["conv1"], w["bias1"]), 0) * there[..., None]
        h = (h + np.maximum(_conv(h, w["conv2"], w["bias2"]), 0)) * there[..., None]
        h = (h + np.maximum(_conv(h, w["conv3"], w["bias3"]), 0)) * there[..., None]
        score = np.where(there, h @ w["look"], -1e9)
        share = np.exp(score - score.max(1, keepdims=True))
        share /= share.sum(1, keepdims=True)
        seen = np.concatenate([(h * share[..., None]).sum(1), h.max(1)], axis=1)
        out = seen @ w["out"].T + w["bias"]
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def _conv(h: np.ndarray, w: np.ndarray, bias: np.ndarray) -> np.ndarray:
    """Three letters at a time. w is (out, in, 3)."""
    wide = np.pad(h, ((0, 0), (1, 1), (0, 0)))
    n = h.shape[1]
    return sum(wide[:, k : k + n] @ w[:, :, k].T for k in range(3)) + bias
