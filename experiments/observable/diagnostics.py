"""Exploratory diagnostics for rare estimation errors and unproductive switches."""

from collections import Counter
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import runpy
from statistics import fmean
import sys

U = runpy.run_path(str(Path(__file__).with_name("summarize.py")))
A, D, CFG = U["A"], U["D"], U["CFG"]


def switching(part, control):
    changes = Counter()
    for s in part:
        if s["actions"][control] != s["actions"]["augmented"]:
            a, b = U["reward"](s, "augmented"), U["reward"](s, control)
            changes[("neither", "loss", "win", "both")[2 * a + b]] += 1
    return dict(n=len(part), changed=changes.total(), patterns=dict(changes))


def trace(folder, index, s):
    j, i = divmod(index, CFG["per_shard"])
    name = D["labels"]()[j]
    with gzip.open(folder / (name + ".jsonl.gz"), "rb") as f:
        for _ in range(i + 1):
            r = json.loads(f.readline())
    A["require"](A["verify_trial"](r, i)[0] == s, "changed case")
    _, _, _, h, _, mat, theta = D["scenario"](r["indices"])
    R, q, x = D["population"](mat, theta, r["order"], h)
    point = s["scores"]["diagnostic"]
    row = point["row"]
    k = s["calibration"] // 4
    cal = r["counts"]["cal"][row]
    z = list(map(F, point["masses"]))

    def delta(masses, response):
        return sum((v - (1 - masses[-1]) / 3) * p for v, p in zip(masses[:3], response[:3]))

    ref = delta(x, R[row])
    intermediate = delta(z, R[row])
    observed = delta(z, [F(v, k) for v in cal])
    A["require"](
        ref == F(s["truth"]["shift"]) and observed == F(point["shift"]), "decomposition error"
    )
    return dict(
        shard=name,
        replica=i,
        family=s["family"],
        true_masses=list(map(str, x)),
        point=point,
        true_shift=str(ref),
        mass_term=str(intermediate - ref),
        response_term=str(observed - intermediate),
    )


def diagnostics(folder, rows):
    active = [r for r in rows if r["pending"]]
    masks = {"all": active}
    for name, _ in CFG["matrices"]:
        masks[name] = [s for s in active if s["family"] == name]
    for m in CFG["margins"]:
        masks[f"margin_{m}"] = [s for s in active if CFG["margins"][s["indices"][-1]] == m]
    errors = []
    midpoint = []
    for i, s in enumerate(rows):
        diag = s["scores"]["diagnostic"]
        true = F(s["truth"]["shift"])
        a, b = map(F, diag["shift_bounds"])
        midpoint.append(float(abs((a + b) / 2 - true)))
        if abs(F(diag["shift"]) - true) > F(CFG["tolerance"]):
            errors.append(trace(folder, i, s))
    return dict(
        switches={
            c: {k: switching(group, c) for k, group in masks.items()} for c in ("base", "triage")
        },
        outside_tolerance=errors,
        shift_interval_midpoint_mae=fmean(midpoint),
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    rows, report = A["read"](folder)
    A["require"](not report["failures"], "failed proof")
    result = diagnostics(folder, rows)
    A["save"](folder / "diagnostics.json", result)
    print(result["switches"]["base"], result["shift_interval_midpoint_mae"])
    for r in result["outside_tolerance"]:
        print(
            r["shard"],
            r["replica"],
            *[float(F(r[k])) for k in ("true_shift", "mass_term", "response_term")],
        )
