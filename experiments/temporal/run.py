"""Prospective simulation and pointwise decision comparisons on paired paths."""

import argparse
import csv
from fractions import Fraction as F
import io
import json
from pathlib import Path

import numpy as np
import scipy
from axiom_portable.verify import GRID, check_box
from axiom.boxes import intervals
from .design import P, R, bands, digest, require, run_schedule

METRICS = ("correct", "wrong", "inconclusive", "conflict")


def write_csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def attach_limits(rows):
    rate = F(P["mc_family_alpha"]) / (2 * len(rows) * len(METRICS))
    k = np.array([r[m] for r in rows for m in METRICS])
    lo, hi = intervals(k, R, rate, True)
    for i, row in enumerate(rows):
        for j, name in enumerate(METRICS):
            idx = 4 * i + j
            a, b = int(lo[idx]), int(hi[idx])
            check_box(row[name], R, a, b, rate)
            row[name + "_low"] = a
            row[name + "_high"] = b
    return rate


def summarize(rows, pairs, rate):
    index = {(r["profile"], r["x"], r["arm"]): r for r in rows}

    def phase(s):
        return index["phase_up", 50, s]

    product = index["ramp", 55, "random_product"]
    epochs = index["ramp", 55, "random_epochs"]
    found = next(
        r for r in pairs if (r["profile"], r["x"], r["other"]) == ("ramp", 55, "random_epochs")
    )
    gain = product["correct"] - epochs["correct"]
    require(gain == found["wins"] - found["losses"], "unpaired gain")
    low = product["correct_low"] - epochs["correct_high"]
    high = product["correct_high"] - epochs["correct_low"]
    ok1 = (
        phase("random_product")["wrong_high"] * 20
        < GRID
        < phase("locked_product")["wrong_low"] * 20
    )
    ok2 = low * 20 > GRID
    random = [r for r in rows if r["arm"] == "random_product"]
    return dict(
        protocol=digest(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        replicates=R,
        rows=len(rows),
        mc_rate=str(rate),
        grid=GRID,
        phase_pass=ok1,
        ramp_pass=ok2,
        success=ok1 and ok2,
        phase={s: phase(s)["wrong"] for s in P["arms"]},
        ramp=dict(net=gain, low=low, high=high, **found),
        worst_random=max(random, key=lambda r: r["wrong"]),
        largest_random_upper=max(r["wrong_high"] for r in random),
    )


def run(folder, record):
    tables = bands()
    rows = []
    probes = {}
    pairs = []
    for pid, profile in enumerate(P["profiles"]):
        name = profile["id"]
        print(name, flush=True)
        for x in P["population_percent"]:
            truth = 1 if x > 50 else -1
            rand, rdata = run_schedule(pid, x, False, tables)
            if "slot_percent" in profile:
                locked, ldata = run_schedule(pid, x, True, tables)
            else:
                locked = {s: rand[s] for s in ("product", "pool")}
                ldata = None
            probes[f"{name}/{x}"] = dict(random=rdata, locked=ldata)
            for arm in P["arms"]:
                schedule, method = arm.split("_")
                outcomes = (rand if schedule == "random" else locked)[method]
                counts = {
                    key: int(np.count_nonzero(outcomes == flag))
                    for key, flag in zip(METRICS, [truth, -truth, 0, 2], strict=True)
                }
                require(sum(counts.values()) == R, "outcome partition")
                rows.append(dict(profile=name, x=x, arm=arm, **counts))
            for other in ("pool", "epochs"):
                a, b = rand["product"] == truth, rand[other] == truth
                w, lost = int(np.count_nonzero(a & ~b)), int(np.count_nonzero(~a & b))
                pairs.append(
                    dict(
                        profile=name,
                        x=x,
                        other="random_" + other,
                        wins=w,
                        losses=lost,
                        ties=R - w - lost,
                    )
                )
    rate = attach_limits(rows)
    report = summarize(rows, pairs, rate)
    files = {
        "bands.json": json.dumps(tables, separators=(",", ":")) + "\n",
        "risks.csv": write_csv(rows),
        "pairs.csv": write_csv(pairs),
        "replay.json": json.dumps(probes, separators=(",", ":")) + "\n",
        "summary.json": json.dumps(report, indent=2) + "\n",
    }
    folder.mkdir(exist_ok=True, parents=True)
    for name, data in files.items():
        if record:
            with (folder / name).open("x", encoding="utf8", newline="\n") as f:
                f.write(data)
        else:
            require((folder / name).read_text(encoding="utf8") == data, "stale " + name)
    print(json.dumps(report, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    run(args.folder, args.record)


if __name__ == "__main__":
    main()
