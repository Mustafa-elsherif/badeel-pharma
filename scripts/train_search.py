"""Teach the search model, and test it on names it never saw.

    pip install torch rapidfuzz
    python scripts/train_search.py          # about ten minutes on two cores

Held out: a tenth of all brands, and every brand in tests/everyday_names.csv, whose Arabic
spellings were written by hand before the first training run. Practice queries come from
badeel.spell. Writes src/badeel/search.json and docs/search.json with the measurements.
"""

from __future__ import annotations

import csv
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from rapidfuzz import fuzz, process
from torch import nn

from badeel.market import load
from badeel.search import LETTERS, LONGEST, Encoder, ids
from badeel.spell import heard, query, simple, slip

ROOT = Path(__file__).resolve().parent.parent
STEPS, BATCH, WIDE, OUT = 6000, 256, 96, 64
torch.set_num_threads(1)  # small tables: a second thread only gets in the way


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.letters = nn.Embedding(len(LETTERS) + 1, 40, padding_idx=0)
        self.places = nn.Parameter(torch.zeros(LONGEST, 40))
        self.conv1 = nn.Conv1d(40, WIDE, 3, padding=1)
        self.conv2 = nn.Conv1d(WIDE, WIDE, 3, padding=1)
        self.conv3 = nn.Conv1d(WIDE, WIDE, 3, padding=1)
        self.look = nn.Parameter(torch.randn(WIDE) * 0.02)
        self.out = nn.Linear(2 * WIDE, OUT)

    def forward(self, x):
        there = (x > 0).float()[..., None]
        h = ((self.letters(x) + self.places) * there).transpose(1, 2)
        gate = there.transpose(1, 2)
        h = torch.relu(self.conv1(h)) * gate
        h = (h + torch.relu(self.conv2(h))) * gate
        h = (h + torch.relu(self.conv3(h))) * gate
        h = h.transpose(1, 2)
        score = (h @ self.look).masked_fill(x == 0, -1e9)
        seen = torch.cat([(h * score.softmax(1)[..., None]).sum(1), h.max(1).values], 1)
        return nn.functional.normalize(self.out(seen), dim=1)


def batch(texts):
    return torch.from_numpy(np.array([ids(t) for t in texts]))


def teach(train: list[str], rng: random.Random) -> Net:
    torch.manual_seed(1)
    net = Net()
    best = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=1e-3)
    plan = torch.optim.lr_scheduler.OneCycleLR(best, 3e-3, total_steps=STEPS)
    begin, near = time.time(), None
    for step in range(STEPS):
        if step % 600 == 0 and step:  # names the model now confuses make better practice
            with torch.no_grad():
                e = torch.cat([net(batch(train[i : i + 2048])) for i in range(0, len(train), 2048)])
            near = torch.cat(
                [(e[i : i + 512] @ e.T).topk(9).indices for i in range(0, len(e), 512)]
            )
        if near is None or step % 2:
            names = rng.sample(train, BATCH)
        else:
            seeds = rng.sample(range(len(train)), BATCH // 6)
            picked = {int(j) for s in seeds for j in near[s][:7]}
            names = [train[j] for j in list(picked)[:BATCH]]
        asked = [query(rng, n) or n for n in names]
        sim = net(batch(asked)) @ net(batch(names)).T / 0.06
        goal = torch.arange(len(names))
        loss = (
            nn.functional.cross_entropy(sim, goal) + nn.functional.cross_entropy(sim.T, goal)
        ) / 2
        best.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        best.step()
        plan.step()
        if step % 500 == 499:
            print(
                f"{step + 1} steps, loss {loss.item():.3f}, {time.time() - begin:.0f} s", flush=True
            )
    return net


def save(net: Net, path: Path) -> None:
    """Every weight as one signed byte and a scale for its table."""
    named = {
        "letters": net.letters.weight,
        "places": net.places,
        **{f"conv{i}": getattr(net, f"conv{i}").weight for i in (1, 2, 3)},
        **{f"bias{i}": getattr(net, f"conv{i}").bias for i in (1, 2, 3)},
        "look": net.look,
        "out": net.out.weight,
        "bias": net.out.bias,
    }
    out = {}
    for name, w in named.items():
        a = w.detach().numpy()
        scale = float(np.abs(a).max() / 127)
        q = np.round(a / scale).astype(np.int8)
        out[name] = {"shape": list(a.shape), "scale": scale, "hex": q.tobytes().hex()}
    path.write_text(json.dumps(out) + "\n", encoding="ascii")


def ranks(order: list[list[int]], right: list[set[int]]) -> dict:
    """How often a right name is first, in the first five, and in the first ten."""
    n = len(right)
    hit = {
        k: sum(bool(set(o[:k]) & r) for o, r in zip(order, right, strict=True)) / n
        for k in (1, 5, 10)
    }
    return {"asked": n, **{f"in first {k}": round(v, 4) for k, v in hit.items()}}


def main() -> None:
    products = load(ROOT / "data" / "medicines.csv")
    stored: dict[str, str] = {}
    for p in products:
        name = simple(p.label.brand)
        if len(name) >= 3 and any("A" <= c <= "Z" for c in name):
            stored.setdefault(name, simple(p.arabic))
    names = sorted(stored)
    with (ROOT / "tests" / "everyday_names.csv").open(encoding="utf-8") as f:
        everyday = [(simple(r["latin"]), r["arabic"]) for r in csv.DictReader(f)]
    asked = {}
    for latin, arabic in everyday:
        same = {i for i, n in enumerate(names) if n == latin or n.startswith(latin + " ")}
        if same:
            asked[arabic] = same
    rng = random.Random(4)
    held = {names[i] for s in asked.values() for i in s} | set(rng.sample(names, len(names) // 10))
    train = [n for n in names if n not in held]
    print(len(names), "names,", len(train), "to learn from,", len(asked), "everyday spellings")
    if "--test" not in sys.argv:
        save(teach(train, rng), ROOT / "src" / "badeel" / "search.json")

    model = Encoder(ROOT / "src" / "badeel" / "search.json")
    index = model(names)
    fresh = random.Random(9)
    unseen = fresh.sample(sorted(held), 1000)
    at = {n: i for i, n in enumerate(names)}
    tests = {
        "Everyday Arabic spellings, by hand": [(q, r) for q, r in asked.items()],
        "Arabic as heard, names never seen": [(simple(heard(fresh, n)), {at[n]}) for n in unseen],
        "Arabic with a slip, names never seen": [
            (simple(slip(fresh, heard(fresh, n), 0.12)), {at[n]}) for n in unseen
        ],
        "Latin with a slip, names never seen": [
            (simple(slip(fresh, n, 0.12)), {at[n]}) for n in unseen
        ],
    }
    arabic = [stored[n] for n in names]
    plain = [bones(n) for n in names]
    out = {"names": len(names), "learned from": len(train), "tests": {}}
    for title, pairs in tests.items():
        q, right = [a for a, _ in pairs], [b for _, b in pairs]
        near = np.argsort(-(model(q) @ index.T), axis=1, kind="stable")[:, :10].tolist()
        out["tests"][title] = {
            "model": ranks(near, right),
            "nearest spelling on the list": ranks(
                closest(q, names if title.startswith("Latin") else arabic), right
            ),
            "consonants, by rules": ranks(closest([bones(a) for a in q], plain), right),
        }
        print(title, json.dumps(out["tests"][title], indent=1))
    path = ROOT / "docs" / "search.json"
    path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


BONES = {
    **dict(zip("بتثجحخدذرزسشصضطظعغفقكلمنهويا", "BTSGHHDZRZSSSDTZ GFKKLMNH   ", strict=True)),
    "C": "K",
    "Q": "K",
    "V": "F",
    "P": "B",
    "J": "G",
    "X": "KS",
    "W": "",
    "Y": "",
    "H": "",
    **dict.fromkeys("AEIOU", ""),
}


def bones(text: str) -> str:
    """Only the consonants, in one alphabet: a common way to match names by sound."""
    text = simple(text).replace("PH", "F").replace("CK", "K").replace("TH", "S").replace("SH", "S")
    text = "".join(BONES.get(c, c) for c in text)
    out = ""
    for c in text.replace(" ", ""):
        out += c if out[-1:] != c else ""
    return out


def closest(asked: list[str], among: list[str]) -> list[list[int]]:
    return [
        [i for _, _, i in process.extract(q, among, scorer=fuzz.ratio, limit=10)] for q in asked
    ]


if __name__ == "__main__":
    main()
