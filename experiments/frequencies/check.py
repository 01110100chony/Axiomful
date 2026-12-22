"""Cross-check input pairing and intervals independently of LP generation."""

import csv
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta

from .design import B, C, CFG, N, K, T, inputs, labels
from axiom_portable.verify import require


def population(code):
    # Construct the prescribed probabilities separately from the trial generator.
    name, u, v, margin = CFG["responses"][code // 2]
    theta = T + F(margin) * (2 * (code % 2) - 1)
    if name == "leitura_11":
        columns = [
            [a * b for a in left for b in right]
            for left in [(0.98, 0.02), (0.07, 0.93)]
            for right in [(0.97, 0.03), (0.11, 0.89)]
        ]
        middle = F(3, 100), F(2, 100)
    elif name.startswith("detector"):
        sigma = float(name.split("_")[1])
        weights = np.exp(-0.5 * ((np.arange(4)[:, None] - np.arange(4)) / sigma) ** 2)
        columns = (weights / weights.sum(0)).T
        middle = F(3, 10), F(15, 100)
    else:
        columns = [
            [float(u) if i == 3 else (1 - float(u)) * (0.9 if i == j else 0.05) for i in range(4)]
            for j in range(3)
        ]
        columns.append([(1 - float(v)) / 3] * 3 + [float(v)])
        middle = (1 - theta) / 3, (1 - theta) / 6
    matrix = np.asarray(columns).T.copy()
    x = np.array([1 - theta - sum(middle), *middle, theta], dtype=float)
    require(
        np.allclose(matrix.sum(0), 1) and np.isclose(x.sum(), 1) and x.min() >= 0, "bad population"
    )
    return matrix, matrix @ x


def check_stream(rng, r):
    code = int(rng.integers(0, 10))
    require(code == r["world"], "wrong scenario")
    R, q = population(code)

    def draw_cal(total):
        return np.array([rng.multinomial(total // 4, p) for p in R.T]).T.tolist()

    for key in ("subject", "donor"):
        expected = dict(y=rng.multinomial(N, q).tolist(), cal=draw_cal(K))
        item = r[key]
        actual = item["counts"] if "error" in item else item["plan"]["initial"]["counts"]
        require(actual == expected, "mismatched " + key)
    increments = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()), calibrate=dict(cal=draw_cal(B // C))
    )
    require(increments == r["increments"], "mismatched potential outcomes")


def validate(folder):
    env = json.loads((folder / "environment.json").read_bytes())
    require(env["inputs"] == inputs(), "different design")
    checked = 0
    for label, seed in zip(
        labels(), np.random.SeedSequence(CFG["seed"]).spawn(CFG["shards"]), strict=True
    ):
        rng = np.random.Generator(np.random.PCG64(seed))
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for i in range(CFG["per_shard"]):
                check_stream(rng, json.loads(f.readline()))
                checked += 1
            require(not f.read(1), "extra records")
    errors = []
    for name in ("primary", "exploratory"):
        with (folder / (name + ".csv")).open(newline="") as f:
            for row in csv.DictReader(f):
                n = int(row["pairs"])
                if not n:
                    continue
                tail = float(CFG["family_error"]) / (4 * int(row["family"]))

                def limits(k):
                    return (
                        beta.ppf(tail, k, n - k + 1) if k else 0,
                        beta.isf(tail, k + 1, n - k) if k < n else 1,
                    )

                u, v = limits(int(row["wins"]))
                s, t = limits(int(row["losses"]))
                errors.extend([u - t - float(row["low"]), float(row["high"]) - v + s])
    require(min(errors) >= -1e-14 and max(errors) < 2.01e-10, "interval cross-check failed")
    result = dict(
        matched_units=checked, intervals=len(errors) // 2, max_outward_difference=max(errors)
    )
    (folder / "crosscheck.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(result)


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
