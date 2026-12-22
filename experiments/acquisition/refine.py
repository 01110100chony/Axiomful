"""Post hoc numerical sensitivity check on unchanged proof boxes. Keeps original results intact."""

import csv
from fractions import Fraction
import gzip
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linprog

from axiom.certificate import _inside
from axiom_portable.verify import decide, verify
from axiom.lp import constraints
from .audit import inner
from .design import cells, thresholds


def tighter(cert):
    G, h = constraints(np.array(cert["R"]), np.array(cert["q"]))
    obj = np.tile(np.arange(4) == cert["target"], 4).astype(int)
    dual, points = [], []
    for sign in (1, -1):
        res = linprog(
            sign * obj,
            A_ub=G,
            b_ub=h,
            A_eq=np.ones((1, 16)),
            b_eq=[1.0],
            method="highs",
            options={"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9},
        )
        if not res.success:
            raise RuntimeError(res.message)
        dual.append(
            [list(float(x).as_integer_ratio()) for x in np.maximum(-res.ineqlin.marginals, 0)]
        )
        points.append(_inside(cert, res.x.reshape(4, 4), Fraction(*cert["alpha"]) / 40))
    updated = dict(cert, dual=dual)
    limits = verify(updated)
    a, b = inner(updated, points, limits)
    return limits, float(limits[1] - limits[0] - (b - a))


def diagnose(folder):
    cases = []
    for cell in cells():
        path = folder / cell["name"]
        with (
            gzip.open(str(path) + ".csv.gz", "rt") as data,
            gzip.open(str(path) + ".jsonl.gz") as proofs,
        ):
            for row, line in zip(csv.DictReader(data), proofs, strict=True):
                if row["error"] or float(row["gap"]) <= 1e-6:
                    continue
                raw = json.loads(line)
                cert = raw["proof"]
                old = verify(cert)
                if (str(old[0]), str(old[1])) != (row["lower"], row["upper"]):
                    raise ValueError("unmatched certificate")
                new, gap = tighter(cert)
                grid = thresholds(cell).values()
                cases.append(
                    dict(
                        cell=cell["name"],
                        replica=row["replica"],
                        arm=row["arm"],
                        original_gap=row["gap"],
                        new_gap=gap,
                        max_outer_change=float(max(abs(x - y) for x, y in zip(old, new))),
                        decisions=len(grid),
                        changed=sum(decide(*old, t) != decide(*new, t) for t in grid),
                    )
                )
    if not cases:
        print("No slack above 1e-6")
        return
    with (folder / "refinement.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cases[0]))
        w.writeheader()
        w.writerows(cases)
    print(len(cases), "intervals,", sum(d["changed"] for d in cases), "changed decisions")
    print("Worst remaining gap", max(d["new_gap"] for d in cases))
    print("Largest outer endpoint change", max(d["max_outer_change"] for d in cases))


if __name__ == "__main__":
    diagnose(Path(sys.argv[1]))
