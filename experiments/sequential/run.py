"""Predeclared paired sequential study. Recording requires fresh output paths."""

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import numpy as np
import scipy
from axiom.boxes import intervals
from axiom_portable.verify import GRID, check_box
from experiments.temporal.run import write_csv
from .design import N, P, R, digest, evaluate, generate, require

METRICS = (
    "seq_correct",
    "seq_wrong",
    "seq_open",
    "fixed_correct",
    "fixed_wrong",
    "fixed_open",
    "reversal",
    "gain",
    "loss",
)
EPS = GRID // 10**9
RADIUS = 14 * GRID // 1000 + EPS


def cell(pid, x):
    name = P["profiles"][pid]["id"]
    paths = generate(pid, x)
    seq, fixed, cycles, count = evaluate(paths)
    idx = [0, 1, R - 2, R - 1]
    trace = dict(
        sha256=hashlib.sha256(paths.tobytes()).hexdigest(),
        fallbacks=count,
        scores=paths[idx].tolist(),
        seq=seq[idx].tolist(),
        fixed=fixed[idx].tolist(),
        cycles=cycles[idx].tolist(),
    )
    truth = 1 if x > 50 else -1
    row = dict(profile=name, x=x)
    for arm, code in [("seq", seq), ("fixed", fixed)]:
        for suffix, v in [("correct", truth), ("wrong", -truth), ("open", 0)]:
            row[arm + "_" + suffix] = int(np.count_nonzero(code == v))
    row.update(
        reversal=int(np.count_nonzero(seq * fixed == -1)),
        gain=int(np.count_nonzero((seq == truth) & (fixed != truth))),
        loss=int(np.count_nonzero((seq != truth) & (fixed == truth))),
        earlier=int(np.count_nonzero(cycles < N)),
        cycles=int(cycles.sum()),
        median=int(np.sort(cycles)[(R - 1) // 2]),
        p90=int(np.sort(cycles)[(9 * R - 1) // 10]),
    )
    require(row["gain"] - row["loss"] == row["seq_correct"] - row["fixed_correct"], "paired counts")
    require(not np.any((seq == 0) & (fixed != 0)), "missed fixed hit")
    saved = GRID * (N * R - row["cycles"])
    row["saved_low"] = max(0, saved // (N * R) - RADIUS)
    row["saved_high"] = min(GRID, -(-saved // (N * R)) + RADIUS)
    return row, trace


def attach(rows):
    rate = F(P["mc_family_alpha"]) / (2 * len(rows) * (len(METRICS) + 1))
    counts = np.array([r[m] for r in rows for m in METRICS])
    lo, hi = intervals(counts, R, rate, True)
    for i, row in enumerate(rows):
        for j, m in enumerate(METRICS):
            k = i * len(METRICS) + j
            a, b = max(0, int(lo[k]) - EPS), min(GRID, int(hi[k]) + EPS)
            check_box(row[m], R, a, b, rate)
            row[m + "_low"], row[m + "_high"] = a, b
        row["net_low"] = row["gain_low"] - row["loss_high"]
        row["net_high"] = row["gain_high"] - row["loss_low"]
    return rate


def summarize(rows, rate):
    def find(profile, x):
        return next(r for r in rows if (r["profile"], r["x"]) == (profile, x))

    valid = [r for r in rows if r["profile"] != "anticipating"]
    ramp, bad = find("ramp", 55), find("anticipating", 50)
    worst = max(valid, key=lambda r: r["seq_wrong_high"])
    passed = dict(
        ramp=ramp["saved_low"] * 4 > GRID and ramp["net_low"] * 100 > -GRID,
        valid=worst["seq_wrong_high"] * 20 < GRID,
        anticipating=bad["seq_wrong_low"] * 20 > GRID,
    )
    return dict(
        protocol=digest(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        paths=len(rows) * R,
        cycles=N * len(rows) * R,
        replicates=R,
        mc_tail=str(rate),
        grid=GRID,
        passed=passed,
        success=all(passed.values()),
        worst_valid=worst,
        ramp=ramp,
        anticipating=bad,
    )


def run(folder, record):
    require(
        digest() == "227b2b9886d444abd36bcd08b8aca64ebb7931f31ac6ffd9980f07144a89be3d",
        "specification changed",
    )
    rows, probes = [], {}
    for pid, profile in enumerate(P["profiles"]):
        print(profile["id"], flush=True)
        for x in P["population_percent"]:
            row, probe = cell(pid, x)
            rows.append(row)
            probes[f"{profile['id']}/{x}"] = probe
    summary = summarize(rows, attach(rows))
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in {
        "risks.csv": write_csv(rows),
        "replay.json": json.dumps(probes, separators=(",", ":")) + "\n",
        "summary.json": json.dumps(summary, indent=2) + "\n",
    }.items():
        if record:
            with (folder / name).open("x", encoding="utf8", newline="\n") as f:
                f.write(data)
        else:
            require((folder / name).read_bytes() == data.encode(), "stale " + name)
    print(summary["paths"], summary["passed"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.record)
