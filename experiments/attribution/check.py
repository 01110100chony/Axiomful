"""Cross-check the draw order, eligibility tables, rates and interval arithmetic."""

import csv
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta

from axiom_portable.verify import require
from experiments.frequencies.check import population
from .design import ARMS, B, C, CFG, K, N, T, inputs, labels, world


def check_stream(rng, row):
    code = int(rng.integers(0, 10))
    require(code == row["world"], "wrong population index")
    R, q = population(code)

    def draw_cal(total):
        return np.array([rng.multinomial(total // 4, col) for col in R.T]).T.tolist()

    for role in ("subject", "donor"):
        table = dict(y=rng.multinomial(N, q).tolist(), cal=draw_cal(K))
        require(row[role] == table, "wrong " + role + " baseline")
    extra = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()), calibrate=dict(cal=draw_cal(B // C))
    )
    require(extra == row["increments"], "wrong extensions")


def bounds(wins, losses, n, tail):
    def interval(k):
        return (
            beta.ppf(tail, k, n - k + 1) if k else 0,
            beta.isf(tail, k + 1, n - k) if k < n else 1,
        )

    a, b = interval(wins)
    c, d = interval(losses)
    return a - d, b - c


def check_rows(folder, label, seed, report):
    rng = np.random.Generator(np.random.PCG64(seed))
    digest = hashlib.sha256()
    units = []
    with (
        gzip.open(folder / (label + ".jsonl.gz"), "rb") as raw,
        gzip.open(folder / (label + ".csv.gz"), "rt", newline="") as table,
    ):
        reader = csv.DictReader(table)
        for i in range(CFG["per_shard"]):
            line = raw.readline()
            digest.update(line)
            row = json.loads(line)
            require(row["replica"] == i, "wrong subject")
            check_stream(rng, row)
            theta = world(row["world"])[3]
            reward = []
            eligible = []
            for arm in ARMS:
                data = next(reader)
                require(
                    int(data["world"]) == row["world"]
                    and data["arm"] == arm
                    and int(data["replica"]) == i,
                    "pair mismatch",
                )
                if data["decision"] == "failed":
                    raise ValueError("cannot certify a failed fit")
                lo, hi = F(data["lower"]), F(data["upper"])
                correct = int((lo > T and theta > T) or (hi <= T and theta <= T))
                require(
                    correct == int(data["correct"])
                    and int(data["covered"]) == int(lo <= theta <= hi),
                    "wrong classification",
                )
                expected = row["choices"][arm]["action"] if row["choices"] else "stop"
                require(data["action"] == expected, "action mismatch")
                eligible.append(int(data["matched"]))
                reward.append(correct)
            require(len(set(eligible)) == 1, "different matched masks")
            units.append((bool(row["choices"]), eligible[0], *reward))
        require(not raw.read(1) and next(reader, None) is None, "extra units")
    require(digest.hexdigest() == report["records_sha256"], "wrong raw digest")
    return units


def crosscheck(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    require(audit["inputs"] == inputs(), "wrong protocol")
    units = []
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(CFG["shards"])
    for label, seed in zip(labels(), seeds, strict=True):
        units.extend(check_rows(folder, label, seed, audit["cells"][label]))
    data = np.array(units, dtype=np.int64)
    pending = data[data[:, 0] == 1, 2:]
    matched = data[data[:, 1] == 1, 2:]
    require(
        len(pending) == audit["pending"] and len(matched) == audit["matched"], "bad denominators"
    )
    errors = []
    for name in ("primary", "exploratory"):
        with (folder / (name + ".csv")).open(newline="") as f:
            for rec in csv.DictReader(f):
                n = int(rec["pairs"])
                if not n:
                    continue
                wins, losses = int(rec["wins"]), int(rec["losses"])
                tail = float(CFG["family_error"]) / (4 * int(rec["family"]))
                lo, hi = bounds(wins, losses, n, tail)
                errors.extend([lo - float(rec["low"]), float(rec["high"]) - hi])
                if name == "primary":
                    sample = pending if rec["group"] == "pending" else matched
                    differences = (
                        sample[:, ARMS.index(rec["left"])] - sample[:, ARMS.index(rec["right"])]
                    )
                    require(
                        n == len(sample)
                        and wins == int(sum(differences == 1))
                        and losses == int(sum(differences == -1)),
                        "disagreement in paired outcomes",
                    )
    require(min(errors) >= -1e-14 and max(errors) < 2.01e-10, "interval mismatch")
    # Columns are own, main only, calibration only, donor. Evaluate all identities
    # as a matrix multiplication, independently of the path implementation.
    contrasts = np.array([[0.5, 0.5, -0.5, -0.5], [0.5, -0.5, 0.5, -0.5], [1, -1, -1, 1]])
    effects = pending @ contrasts.T
    require(
        np.array_equal(effects[:, 0] + effects[:, 1], pending[:, 0] - pending[:, 3]),
        "nonadditive attribution",
    )
    require(
        np.array_equal(effects[:, 0] - effects[:, 1], pending[:, 1] - pending[:, 2]),
        "wrong ranking",
    )
    with (folder / "components.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    for r, values in zip(rows, effects.T, strict=True):
        require(
            abs(float(r["gain"]) - values.mean()) < 1e-13
            and abs(float(r["mcse"]) - values.std(ddof=1) / np.sqrt(len(values))) < 1e-13,
            "wrong component",
        )
    result = dict(
        units=len(units),
        pending=len(pending),
        matched=len(matched),
        intervals=len(errors) // 2,
        max_outward_difference=float(max(errors)),
        component_identities=True,
    )
    (folder / "crosscheck.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(result)


if __name__ == "__main__":
    crosscheck(Path(sys.argv[1]))
