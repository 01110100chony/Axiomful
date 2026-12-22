"""Prospective paired runs and simultaneous Monte Carlo bounds."""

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
from .design import N, P, R, compare, digest, paths, require

ARMS = ("first", "fixed", "audited")
METRICS = tuple(arm + "_" + key for arm in ARMS for key in ("correct", "wrong", "open")) + (
    "alert",
    "candidate_wrong",
    "gain",
    "loss",
    "late",
)
EPS = GRID // 10**9


def counts(x, v):
    truth = 1 if x > 50 else -1
    row = {}
    for arm in ARMS:
        for name, code in [("correct", truth), ("wrong", -truth), ("open", 0)]:
            row[arm + "_" + name] = int(np.count_nonzero(v[arm] == code))
    win = v["audited"] == truth
    base = v["first"] == truth
    t = v["alarm"]
    candidate = v["candidate"] != 0
    when = v["candidate_cycles"]
    row.update(
        alert=int(np.count_nonzero(t)),
        candidate_wrong=int(np.count_nonzero(v["candidate"] == -truth)),
        gain=int(np.count_nonzero(win & ~base)),
        loss=int(np.count_nonzero(base & ~win)),
        late=int(np.count_nonzero(t > when)),
        before=int(np.count_nonzero((t > 0) & (t < when) & candidate)),
        same=int(np.count_nonzero((t == when) & candidate)),
        no_candidate_alert=int(np.count_nonzero((t > 0) & ~candidate)),
        candidate_open=int(np.count_nonzero(~candidate)),
        first_cycles=int(v["first_cycles"].sum()),
        alert_cycle_sum=int(t.sum()),
    )
    require(
        row["gain"] - row["loss"] == row["audited_correct"] - row["first_correct"], "discordances"
    )
    require(
        sum(row[k] for k in ["late", "before", "same", "no_candidate_alert"]) == row["alert"],
        "timing",
    )
    return row


def bounds(rows):
    rate = F(P["mc_family_alpha"]) / (2 * len(rows) * len(METRICS))
    require(rate == F(1, 126000), "MC budget")
    values = np.array(sorted({row[m] for row in rows for m in METRICS}))
    lo, hi = intervals(values, R, rate, True)
    limits = {}
    for k, lower, upper in zip(values, lo, hi, strict=True):
        check_box(int(k), R, int(lower), int(upper), rate)
        limits[int(k)] = (max(0, int(lower) - EPS), min(GRID, int(upper) + EPS))
    for row in rows:
        for m in METRICS:
            row[m + "_low"], row[m + "_high"] = limits[row[m]]
        row["net_low"] = row["gain_low"] - row["loss_high"]
        row["net_high"] = row["gain_high"] - row["loss_low"]
    return rate


def summarize(rows, rate):
    lookup = {(r["profile"], r["x"]): r for r in rows}
    up = lookup["up", 50]
    recognized = lookup["recognized", 50]
    clean = lookup["clean", 55]
    null = [r for r in rows if r["profile"] in {"clean", "noisy", "shared_drift"}]
    valid = [r for r in rows if r["profile"] not in {"partial", "recognized"}]
    passed = dict(
        selective=min(up["alert_low"], up["first_wrong_low"]) * 10 > 9 * GRID
        and up["audited_wrong_high"] * 20 < GRID,
        matched=max(r["alert_high"] for r in null) * 20 < GRID,
        clean=clean["net_low"] * 50 > -GRID,
        recognized=recognized["alert_high"] * 20 < GRID
        and recognized["audited_wrong_low"] * 10 > 9 * GRID,
    )
    return dict(
        protocol=digest(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        cells=len(rows),
        pairs=len(rows) * R,
        paired_cycles=len(rows) * R * N,
        replicates=R,
        mc_tail=str(rate),
        grid=GRID,
        passed=passed,
        success=all(passed.values()),
        max_matched_alert_upper=max(r["alert_high"] for r in null),
        max_valid_wrong_upper=max(r["audited_wrong_high"] for r in valid),
        clean_net=[clean["net_low"], clean["net_high"]],
        selective_wrong=up["audited_wrong"],
        recognized_wrong=recognized["audited_wrong"],
    )


def run(folder, record):
    require(
        digest() == "3095f84b699275ef6e6836095174538ed7f9c35eb7a476e89181c0d92743b654",
        "changed protocol",
    )
    rows, probes = [], {}
    for pid, profile in enumerate(P["profiles"]):
        name = profile["id"]
        print(name, flush=True)
        for x in P["x_percent"]:
            data = paths(pid, x)
            v, fallbacks = compare(data)
            rows.append(dict(profile=name, x=x, **counts(x, v)))
            probes[f"{name}/{x}"] = dict(
                sha256=hashlib.sha256(data.tobytes()).hexdigest(),
                fallbacks=fallbacks,
                paths=data[[0, -1]].tolist(),
                **{k: a[[0, -1]].tolist() for k, a in v.items()},
            )
    summary = summarize(rows, bounds(rows))
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in {
        "risks.csv": write_csv(rows),
        "replay.json": json.dumps(probes, separators=(",", ":")) + "\n",
        "summary.json": json.dumps(summary, indent=2) + "\n",
    }.items():
        if record:
            with (folder / name).open("x", encoding="utf8", newline="\n") as f:
                f.write(content)
        else:
            require((folder / name).read_bytes() == content.encode(), "stale " + name)
    print(summary["pairs"], summary["passed"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.record)
