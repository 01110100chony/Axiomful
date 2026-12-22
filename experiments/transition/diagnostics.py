"""Descriptive decomposition of switches and failures of target coverage."""

from collections import Counter
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
A, D, CFG = U["A"], U["D"], U["CFG"]
GRID = A["V"]["GRID"]


def excluded(proof, r, theta, matrix):
    R, q = D["population"](matrix, theta, r["order"])
    out = []
    for key, values in [("q", q), ("R", R)]:
        lo, hi = proof[key]
        for i, v in enumerate(values):
            for j, p in enumerate(v if key == "R" else [v]):
                a, b = (F(x[i][j] if key == "R" else x[i], GRID) for x in (lo, hi))
                if not a <= p <= b:
                    out.append(
                        dict(
                            stream=key if key == "q" else f"calibration_{j}",
                            row=i,
                            true=str(p),
                            bounds=[str(a), str(b)],
                        )
                    )
    return out


def trace(folder, offset, s, action, *, shard_label=None):
    shard, i = divmod(offset, CFG["per_shard"])
    label = shard_label or D["labels"]()[shard]
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for _ in range(i + 1):
            r = json.loads(f.readline())
    A["require"](A["verify_trial"](r, i)[0] == s, "record differs from isolated audit")
    _, _, _, _, matrix, theta = D["scenario"](r["indices"])
    initial = r["plan"]["initial"]
    final = r["ends"][action] if s["pending"] else initial
    result = s["outcomes"][action]
    missed = excluded(final, r, theta, matrix)
    A["require"](
        missed and not F(result["lower"]) <= theta <= F(result["upper"]), "unexpected exclusion"
    )
    return dict(
        shard=label,
        replica=i,
        theta=str(theta),
        action=action,
        decision=result["decision"],
        limits=[result["lower"], result["upper"]],
        initial_exclusions=excluded(initial, r, theta, matrix),
        final_exclusions=missed,
    )


def run(folder):
    rows, audit = A["read"](folder)
    A["require"](not audit["failures"], "missing paths")
    report = dict(descriptive=True, misses=[], geometry={})
    for i, r in enumerate(rows):
        for a, result in r["outcomes"].items():
            if not result["covered"]:
                report["misses"].append(trace(folder, i, r, a))
    for p in D["PANELS"]:
        cases = [r for r in rows if p == "pooled" or r["geometry"] == p]
        pending = [r for r in cases if r["pending"]]
        info = U["describe"](pending)
        info.update(
            total=len(cases),
            pending_by_margin=dict(Counter(CFG["margins"][r["indices"][-1]] for r in pending)),
            full_vs_row=U["changes"](pending, "full", "row"),
            full_vs_triage=U["changes"](pending, "full", "triage"),
        )
        report["geometry"][p] = info
    A["save"](folder / "diagnostics.json", report)
    print("target misses on distinct paths", len(report["misses"]))
    for key, group in report["geometry"].items():
        print(key, group["total"], group["n"], group["full_vs_row"])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
