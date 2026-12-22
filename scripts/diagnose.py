"""Trace reference tie handling in disposable storage and compare example solvers."""

import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import zipfile

import numpy as np
from scipy.optimize import linprog

from axiom.legacy import adapt
from axiom.lp import constraints

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "reference/Unfold_Axiom_Piloto.zip"


class Trace:
    def __init__(self):
        self.totals = Counter()
        self.min_gap = float("inf")

    def __getattr__(self, key):
        return getattr(np, key)

    def argmin(self, widths):
        self.totals["predictions"] += 1
        a, b, _ = sorted(widths)
        self.totals["exact_min_ties"] += int(a == b)
        self.totals["near_min_ties_1e-10"] += int(b - a <= 1e-10)
        self.min_gap = min(self.min_gap, float(b - a))
        return np.argmin(widths)

    def argsort(self, v):
        order = np.argsort(v)
        # Each vector is floors minus desired counts with integer total.
        k = round(float(-sum(v)))
        if 0 < k < len(v):
            self.totals["nontrivial_remainders"] += 1
            self.totals["tied_cutoffs"] += int(v[order[k - 1]] == v[order[k]])
        return order


def example():
    data = json.loads((ROOT / "reference/original/exemplo.json").read_bytes())
    G, h = constraints(np.array(data["R"]), np.array(data["q"]))
    results = {}
    for method in ("highs", "highs-ds", "highs-ipm"):
        dual = []
        for sign in (1, -1):
            r = linprog(
                np.tile([0, 0, 0, sign], 4),
                A_ub=G,
                b_ub=h,
                A_eq=np.ones((1, 16)),
                b_eq=[1.0],
                bounds=(0, None),
                method=method,
            )
            if not r.success:
                raise RuntimeError(r.message)
            dual.append(
                [
                    list(float(v).as_integer_ratio())
                    for v in np.maximum(0, -r.ineqlin.marginals).astype(np.float32)
                ]
            )
        _, limits = adapt(dict(data, dual=dual))
        results[method] = dict(same_dual=dual == data["dual"], limits=list(map(str, limits)))
    return results


def trace():
    if (
        hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
        != "15b17eade270ac78190e79c7c3b8ba5ba7438b939c1c6d69ae541c642c9dc35c"
    ):
        raise ValueError("wrong reference")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as z:
        z.extractall(tmp)
        pilot = runpy.run_path(str(Path(tmp) / "unfold_axiom.py"))
        with (Path(tmp) / "validacao.csv").open(newline="") as f:
            expected = {
                (r["cenario"], int(r["replica"]), r["metodo"]): r for r in csv.DictReader(f)
            }
        log = Trace()
        trial = pilot["trial"]
        trial.__globals__["np"] = log
        for (label, R, x), seed in zip(pilot["cases"](), np.random.SeedSequence(76241).spawn(3)):
            rng = np.random.default_rng(seed)
            for i in range(300):
                for name, row in zip(pilot["NAMES"], trial(rng, R, x), strict=True):
                    ref = expected.pop((label, i, name))
                    if list(map(float, row)) != [
                        float(ref[k]) for k in "l u w64 w32 w16 cobriu falha n0 n1 n2 n3".split()
                    ]:
                        raise ValueError((label, i, name))
        if expected:
            raise ValueError("incomplete replay")
    return dict(**log.totals, min_gap=log.min_gap, example=example())


if __name__ == "__main__":
    result = json.dumps(trace(), indent=2)
    print(result)
    (ROOT / "results/replication/diagnostics.json").write_text(result + "\n")
