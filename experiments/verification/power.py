"""Exact post hoc randomization power on the four historical-error records."""

import argparse
from collections import Counter
import csv
from fractions import Fraction as F
from itertools import product
from math import comb

import numpy as np
from scipy.stats import hypergeom

from axiom_portable import verification as a
from experiments.ibm.archive import ROOT, json_bytes, require
from experiments.ibm.run import read_records
from .run import D, OUT, T, masses, missed, truth

BUDGETS = (64, 256, 1024, 1536, 2000, 2048, 2112, 4096)


def support(N, K, m):
    law = masses(N, K, m)
    require(sum(law.values()) == comb(N, m), "unnormalized law")
    pairs = [a.population(N, m, k) for k in law]
    low, high = np.array(pairs).T
    ks = np.array(list(law))
    # An independent numerical check on both retained endpoints and outside neighbours.
    for observed, keep in ((ks, low), (m - ks, N - high)):
        passed = hypergeom.sf(observed - 1, N, keep, m)
        failed = hypergeom.sf(observed - 1, N, np.maximum(keep - 1, 0), m)
        require(
            np.all(passed >= 1 / 280 - 1e-12) and np.all((keep == 0) | (failed <= 1 / 280 + 1e-12)),
            "tail disagreement",
        )
    return list(law.items())


def plan(both, calibration, h):
    (y, r), (z, s) = both
    m, t = min(y, h), min(z, h)
    actual = truth(y, y + z, (r, s), calibration)
    A = support(y, r, m)
    B = support(z, s, t)
    count = Counter()
    for (i, u), (j, v) in product(A, B):
        result = a.describe(a.finite(y, y + z, [(m, i, 0), (t, j, 0)], calibration), T, D)
        issued = result["decision"] != "inconclusive"
        wrong = issued and ((result["decision"] == "above") != (actual[0] > T))
        count.update(
            total=u * v,
            detected=u * v * (result["status"] == "exceeded"),
            issued=u * v * issued,
            wrong=u * v * wrong,
            missed=u * v * missed(result, actual),
        )
    total = comb(y, m) * comb(z, t)
    require(total == count["total"], "mass mismatch")
    require(count["wrong"] <= count["missed"] and count["missed"] * 70 <= total, "error cap")
    if m + t == y + z:
        require(
            count["missed"] == 0
            and count["issued"] == total
            and count["detected"] == int(actual[-1] > D) * total,
            "census mismatch",
        )
    return dict(
        h=h,
        labels=m + t,
        paths=len(A) * len(B),
        **{k: str(F(v, total)) for k, v in count.items() if k != "total"},
    )


def cases():
    jobs = {job.path: job for job in read_records()}
    with (ROOT / "results/guard/archive.csv").open(encoding="ascii") as stream:
        rows = [
            row
            for row in csv.DictReader(stream)
            if row["old_error"] == "1" and row["gap"] == "0" and row["pilot"] == "128"
        ]
    require(len(rows) == 4, "wrong cohort")
    result = []
    for row in rows:
        job = jobs[row["snapshot"]]
        pct = int(row["x_percent"])
        (_, _, n), src = job.split(False)
        (a, b, m), _ = jobs[row["history"]].split(False)
        controls = [(a, m), (b, m)]
        selected = [(c >= pct, src[int(c >= pct)][i]) for i, c in enumerate(job.selectors())]
        both = [(sum(y == k for _, y in selected), selected.count((False, k))) for k in "01"]
        require(both[0][0] == int(row["y"]) and sum(N for N, _ in both) == n, "readouts")
        plans = [plan(both, controls, h) for h in BUDGETS]
        first = next(r for r in plans if F(r["detected"]) >= F(9, 10))
        result.append(
            dict(snapshot=job.path, percent=pct, strata=both, first_90=first["h"], plans=plans)
        )
        print(job.path, pct, first["h"], first["labels"], flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    path = OUT / "power.json"
    args = parser.parse_args()
    data = json_bytes(cases())
    if args.write:
        path.write_bytes(data)
    else:
        require(data == path.read_bytes(), "changed exact power")


if __name__ == "__main__":
    main()
