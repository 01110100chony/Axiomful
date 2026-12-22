"""Fit a small integer rule on the archived development subjects only."""

from fractions import Fraction as F
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

SCALE = 10**12
GRID = list(
    product([-80, -40, -20, -10, 0, 10, 20, 40, 80], [-10, -5, -2, 0, 2, 5, 10], range(-5, 6))
)


def read(folder):
    records = []
    for label, expected in json.loads((folder / "hashes.json").read_bytes()).items():
        raw = gzip.decompress((folder / (label + ".dev.gz")).read_bytes())
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("wrong development data")
        for line in raw.splitlines():
            r = json.loads(line)
            m, c = (r["ticks"][a] for a in ("measure", "calibrate"))
            if (m >= c) != (r["selected"] == "measure"):
                raise ValueError("different incumbent")
            y, z = (r["outcomes"][a] for a in ("measure", "calibrate"))
            records.append(
                (r["world"] // 2, m - c, round(F(r["gain"]) * SCALE), m + c - SCALE, y, z)
            )
    return records


def evaluate(records, weights):
    a, b, c = weights
    wins = losses = changed = measure = correct = 0
    for _, d, w, h, y, z in records:
        m = 20 * d + a * w + b * h + c * SCALE >= 0
        measure += m
        value = y if m else z
        correct += value
        changed += m != (d >= 0)
        diff = value - (y if d >= 0 else z)
        wins += diff > 0
        losses += diff < 0
    return dict(
        n=len(records), correct=correct, wins=wins, losses=losses, changed=changed, measure=measure
    )


def select(records):
    def utility(x):
        result = evaluate(records, x)
        return (
            40 * result["correct"] - result["changed"],
            -sum(bool(w) for w in x),
            -sum(map(abs, x)),
        )

    return max(GRID, key=utility)


def fit(folder):
    rows = read(folder)
    chosen = select(rows)
    folds = []
    for j in sorted({r[0] for r in rows}):
        train = [r for r in rows if r[0] != j]
        test = [r for r in rows if r[0] == j]
        w = select(train)
        folds.append(dict(held_family=j, weights=w, **evaluate(test, w)))
    result = dict(
        grid=len(GRID),
        weights=chosen,
        incumbent=evaluate(rows, (0, 0, 0)),
        fitted=evaluate(rows, chosen),
        folds=folds,
        always_measure=sum(v[-2] for v in rows),
        always_calibrate=sum(v[-1] for v in rows),
        oracle=sum(max(v[-2:]) for v in rows),
    )
    (folder / "selection.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(result)


if __name__ == "__main__":
    fit(Path(sys.argv[1]))
