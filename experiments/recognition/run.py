"""Generate predeclared paired comparisons and audited Monte Carlo intervals."""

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
from .design import P, R, compare, digest, generate, require, tables

COMMON = ("correct", "wrong", "open", "gain", "loss")
EXTRA = ("miss", "empty")
RATE = F(1, 499200)
EPS = GRID // 10**9


def cell(pid, x, t):
    profile = P["profiles"][pid]
    data = generate(pid, x)
    counts, base, alert, fb, results = compare(data, x, t)
    truth = 1 if x > 50 else -1
    idx = [0, -1]
    probe = dict(
        sha256=hashlib.sha256(data.tobytes()).hexdigest(),
        paths=data[idx].tolist(),
        counts=counts[idx].tolist(),
        alert=alert[idx].tolist(),
        fallbacks=fb,
        baseline=base[idx].tolist(),
        caps={},
    )
    rows = []
    for arm, cap, v in [
        ("withhold", None, np.zeros_like(base)),
        ("v026", None, base),
        *(("bounded", k, res[0]) for k, res in results.items()),
    ]:
        win = v == truth
        ref = base == truth
        row = dict(
            profile=profile["id"],
            x=x,
            arm=arm,
            cap=cap,
            supported=int(cap >= max(profile["recognition"])) if cap is not None else None,
            correct=int(win.sum()),
            wrong=int((v == -truth).sum()),
            open=int((v == 0).sum()),
            gain=int((win & ~ref).sum()),
            loss=int((ref & ~win).sum()),
            miss=None,
            empty=None,
        )
        if cap is not None:
            _, miss, empty = results[cap]
            row["miss"], row["empty"] = int(miss.sum()), int(empty.sum())
            require(not np.any(((v == -truth) | empty) & ~miss), "uncovered error")
            probe["caps"][str(cap)] = dict(
                decision=v[idx].tolist(), miss=miss[idx].tolist(), empty=empty[idx].tolist()
            )
        require(row["gain"] - row["loss"] == row["correct"] - int(ref.sum()), "pairing")
        rows.append(row)
    return rows, probe


def attach(rows):
    count = sum(r[m] is not None for r in rows for m in COMMON + EXTRA)
    require(2 * RATE * count == F(P["mc_family_alpha"]), "MC spending")
    vals = np.array(sorted({r[m] for r in rows for m in COMMON + EXTRA if r[m] is not None}))
    lo, hi = intervals(vals, R, RATE, True)
    limits = {None: (None, None)}
    for z, u, v in zip(vals, lo, hi, strict=True):
        check_box(int(z), R, int(u), int(v), RATE)
        limits[int(z)] = (max(0, int(u) - EPS), min(GRID, int(v) + EPS))
    for r in rows:
        for m in COMMON + EXTRA:
            r[m + "_low"], r[m + "_high"] = limits[r[m]]
        r["net_low"] = r["gain_low"] - r["loss_high"]
        r["net_high"] = r["gain_high"] - r["loss_low"]


def summary(rows):
    lookup = {(r["profile"], r["x"], r["cap"]): r for r in rows if r["arm"] == "bounded"}
    recovery = lookup["up", 60, 25]
    covered = [r for r in rows if r["supported"]]
    valid_upper = max(max(r["wrong_high"], r["miss_high"]) for r in covered)
    stress = lookup["recognized", 50, 0]
    safe = lookup["recognized", 50, 100]
    passed = dict(
        recovery=recovery["net_low"] * 2 > GRID,
        coverage=valid_upper * 20 < GRID,
        underestimated=stress["wrong_low"] * 4 > 3 * GRID and safe["wrong_high"] * 20 < GRID,
    )
    return dict(
        protocol=digest(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        pairs=48 * R,
        replicates=R,
        rows=len(rows),
        valid_cells=len(covered),
        grid=GRID,
        mc_tail=str(RATE),
        passed=passed,
        success=all(passed.values()),
        recovery=[recovery["net_low"], recovery["net_high"]],
        worst_miss_upper=max(r["miss_high"] for r in covered),
        worst_wrong_upper=max(r["wrong_high"] for r in covered),
        false_cap_wrong=stress["wrong"],
        valid_cap_wrong=safe["wrong"],
    )


def run(folder, record):
    require(
        digest() == "9387473783d60aa087ffe3b05caac9a19bddeaeac5cc52d54f13dceebd71225d",
        "changed study",
    )
    print("checking binomial endpoints", flush=True)
    t = tables()
    rows = []
    probes = {}
    for pid, profile in enumerate(P["profiles"]):
        name = profile["id"]
        print(name, flush=True)
        for x in P["x_percent"]:
            rowset, probes[f"{name}/{x}"] = cell(pid, x, t)
            rows.extend(rowset)
    attach(rows)
    report = summary(rows)
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in {
        "risks.csv": write_csv(rows),
        "bands.json": json.dumps(t, separators=(",", ":")) + "\n",
        "replay.json": json.dumps(probes, separators=(",", ":")) + "\n",
        "summary.json": json.dumps(report, indent=2) + "\n",
    }.items():
        if record:
            with (folder / name).open("x", encoding="utf8", newline="\n") as f:
                f.write(content)
        else:
            require((folder / name).read_bytes() == content.encode(), "stale " + name)
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.record)
