"""Independent floating convolution and replay of policy and decision boundaries."""

import argparse
import csv
from fractions import Fraction as F
import json
from pathlib import Path

import numpy as np
from scipy.stats import binom

from .generate import PROTOCOL, baseline, interval, protocol_hash, terminal

TOL = 3e-11
RHO = F(PROTOCOL["guard"])
T = F(PROTOCOL["threshold"])


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def classify(pair, rho):
    # Invert the contamination model at both extreme replacement populations.
    lo, hi = map(F, pair)
    if (lo - rho) / (1 - rho) > T:
        return 1
    if hi / (1 - rho) <= T:
        return -1
    return 0


def code(pair):
    return tuple(classify(pair, r) for r in (0, RHO))


def edges(values):
    return {k for i in range(1, len(values)) if values[i] != values[i - 1] for k in (i - 1, i)} | {
        0,
        len(values) - 1,
    }


def replay(doc):
    d = doc["design"]
    direct, pooled = doc["direct"], doc["pooled"]
    actions = doc["actions"]
    initial = edges(actions)
    initial.update(
        edges([code(direct[str(k)]) if str(k) in direct else None for k in range(len(actions))])
    )
    keys = sorted(map(int, pooled))
    probes = {}
    if keys:
        choices = [k for k, a in enumerate(actions) if a == "measure"]
        for i in sorted(edges([code(pooled[str(k)]) for k in keys])):
            total = keys[i]
            eligible = [k for k in choices if 0 <= total - k <= d["budget"]]
            # Test the cache with different starting plans for the same pooled count.
            for k in sorted({min(eligible), max(eligible)}):
                probes.setdefault(k, []).append(total)
    initial.update(probes)
    for k in sorted(initial):
        locked, info = baseline(d, k)
        a = locked["request"]["action"]
        check(a == actions[k], (d, k, "action"))
        if a == "measure":
            check(locked["request"]["main_draws"] == d["budget"], "increment")
            for total in probes.get(k, ()):
                pair = interval(terminal(locked, total - k))
                check(pair == pooled[str(total)], (d, k, total, "pooled"))
        else:
            pair = interval(terminal(locked, None) if a == "calibrate" else info)
            check(pair == direct[str(k)], (d, k, "direct"))
    return {
        "plans": len(initial),
        "measurement_replays": sum(map(len, probes.values())),
        "calibration_replays": sum(actions[k] == "calibrate" for k in initial),
    }


def verdicts(table, size):
    result = np.full((size, 2), 2, dtype=np.int8)
    for k, pair in table.items():
        result[int(k)] = code(pair)
    return result


def compare(doc, rows):
    """Work on uncompressed count vectors. Check every probability printed in the CSV."""
    d = doc["design"]
    n, b = d["main"], d["budget"]
    a = np.array(doc["actions"])
    mask = a == "measure"
    direct = verdicts(doc["direct"], n + 1)
    pooled = verdicts(doc["pooled"], n + b + 1)
    biggest = 0.0
    seen = set()
    for row in rows:
        x, delta = (int(row[k]) for k in ("x_percent", "drift_percent"))
        dest = row["destination"]
        key = (x, delta, dest)
        check(key not in seen, "duplicate scenario")
        seen.add(key)
        q = F(x * (100 - delta) + (100 * delta if dest == "0" else 0), 10000)
        check(q == F(row["q"]), key)
        f = binom.pmf(np.arange(n + 1), n, float(q))
        g = binom.pmf(np.arange(b + 1), b, float(q))
        both = np.convolve(f * mask, g)
        stats = {act: f[a == act].sum() for act in ("stop", "measure", "refine", "calibrate")}
        stats["failure"] = 0.0  # This audit demands failure-free maps.
        correct = 1 if F(x, 100) > T else -1
        for col, prefix in enumerate(["", "guard_"]):
            for sign, name in [(correct, "correct"), (-correct, "error"), (0, "inconclusive")]:
                stats[prefix + name] = (
                    f[direct[:, col] == sign].sum() + both[pooled[:, col] == sign].sum()
                )
            diff = stats[prefix + "error"] - float(F(PROTOCOL["alpha"]))
            check(abs(diff) > TOL and (diff > 0) == bool(int(row[prefix + "exceeds_alpha"])), key)
        stats["lost_decisions"] = stats["guard_inconclusive"] - stats["inconclusive"]
        for k, value in stats.items():
            error = abs(float(row[k]) - value)
            check(error <= TOL, (key, k, error))
            biggest = max(biggest, error)
    check(
        seen
        == {
            (x, delta, dest)
            for x in PROTOCOL["true_percent"]
            for delta in PROTOCOL["replacement_percent"]
            for dest in (["none"] if delta == 0 else ["0", "1"])
        },
        "scenario coverage",
    )
    return biggest


def audit(folder):
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    report = {
        "protocol": protocol_hash(),
        "scenarios": len(rows),
        "absolute_tolerance": TOL,
        "replay": {},
    }
    discrepancies = []
    check({r["design"] for r in rows} == {d["id"] for d in PROTOCOL["designs"]}, "designs")
    for d in PROTOCOL["designs"]:
        name = d["id"]
        doc = json.loads((folder / (name + ".json")).read_bytes())
        check(doc["design"] == d and doc["protocol"] == protocol_hash(), "protocol")
        check(not doc["errors"] and "failure" not in doc["actions"], "unexpected failure")
        report["replay"][name] = replay(doc)
        discrepancies.append(compare(doc, [r for r in rows if r["design"] == name]))
    return report, max(discrepancies)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    report, diff = audit(args.folder)
    path = args.folder / "audit.json"
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(report, indent=2) + "\n")
    else:
        check(json.loads(path.read_bytes()) == report, "stale audit")
    print(report)
    print(f"Maximum absolute discrepancy against rounded table {diff:.3g}")


if __name__ == "__main__":
    main()
