"""Numerical cross-check. Condition on the main count and integrate the second control last."""

import argparse
import csv
from fractions import Fraction as F
from functools import lru_cache
import json
from pathlib import Path

import numpy as np
from scipy.stats import binom

from axiom.controls import certify
from .generate import P, digest

G = 10**10
TOL = float(P["crosscheck_absolute"])


def check(ok, message):
    if not ok:
        raise ValueError(message)


def pmf(n, p):
    return binom.pmf(np.arange(n + 1), n, float(p))


def conditional(main, ctrl, a, b, fixed):
    """Vectors indexed by main count, using integer comparisons on the second control."""
    ql, qu = np.asarray(main, dtype=np.int64).T
    bl, bu = np.asarray(ctrl, dtype=np.int64).T
    h = len(ctrl) - 1
    first = pmf(h, a)
    cdf = np.r_[0, np.cumsum(pmf(h, b))]
    above, below, invalid = np.zeros((3, len(main)))
    unresolved = 0.0
    left, right = (19, 21) if fixed else (20, 20)
    # Number of second-control counts satisfying the upper main feasibility constraint.
    allowed = np.searchsorted(bl, qu, side="right")
    for i in np.flatnonzero(first):
        al, au = ctrl[i]
        ordered = int(np.searchsorted(bu, al))
        unresolved += first[i] * (1 - cdf[ordered])
        if ordered == 0:
            continue
        end = np.where(ql <= au, np.minimum(allowed, ordered), 0)
        # Invert weighted comparisons as inequalities for control B, never for main q.
        cap = np.searchsorted(left * bu, 40 * ql - right * au, side="left")
        floor = np.searchsorted(right * bl, 40 * qu - left * al, side="left")
        above += first[i] * cdf[np.minimum(end, cap)]
        below += first[i] * (cdf[end] - cdf[np.minimum(end, floor)])
        invalid += first[i] * (cdf[ordered] - cdf[end])
    return dict(
        above=above,
        at_or_below=below,
        incompatible=invalid,
        inconclusive=1 - above - below - invalid,
        order_unresolved=unresolved,
    )


def diagnostic(ctrl, a, b, truth):
    h = len(ctrl) - 1
    first, second = pmf(h, a), pmf(h, b)
    i, j = np.flatnonzero(first), np.flatnonzero(second)
    weight = np.outer(first[i], second[j])
    lo, hi = np.asarray(ctrl, dtype=np.int64).T
    low = G - hi[i, None] + lo[j]
    high = G - lo[i, None] + hi[j]
    check((truth * G).denominator == 1, "loss off diagnostic grid")
    miss = (low > int(truth * G)) | (high < int(truth * G))
    return weight[low > 0].sum(), weight[miss].sum()


def worlds():
    for kind, cfg, orig in [
        ("identity", P, P["identity_percent"]),
        ("noisy", P["stress"], P["stress"]["response_percent"]),
    ]:
        first, second = [F(j, 100) for j in orig]

        def readout(t):
            return second + t * (first - second)

        for d in P["designs"]:
            if kind == "noisy" and cfg["design"] != d["name"]:
                continue
            for x in cfg["populations_percent"]:
                for delta in cfg["replacement_percent"]:
                    r = F(delta, 100)
                    for dest in ["0", "1"] if r else ["none"]:
                        offset = r if dest == "0" else 0
                        a, b = readout(1 - r + offset), readout(offset)
                        q = readout((1 - r) * F(x, 100) + offset)
                        for arm in P["arms"]:
                            control = (a, b) if arm == "shared" else (first, second)
                            key = (kind, d["name"], str(x), str(delta), dest, arm)
                            yield key, d, (q, a, b, *control)


def compare(tables, rows):
    labels = ("response", "design", "x_percent", "delta_percent", "destination", "arm")
    index = {tuple(r[name] for name in labels): r for r in rows}
    check(len(index) == len(rows), "duplicate row")

    @lru_cache(maxsize=48)
    def vectors(n, h, ca, cb, fixed):
        return conditional(tables[str(n)], tables[str(h)], ca, cb, fixed)

    @lru_cache(maxsize=96)
    def loss(h, ca, cb, truth):
        return diagnostic(tables[str(h)], ca, cb, truth)

    biggest = 0.0
    for key, d, params in worlds():
        row = index.pop(key)
        for col, p in zip(("q", "main_a", "main_b", "control_a", "control_b"), params, strict=True):
            check(F(row[col]) == p, (key, col))
        q, a, b, ca, cb = params
        n, h = d["n"], d["h"]
        v = vectors(n, h, ca, cb, key[-1] == "fixed")
        weights = pmf(n, q)
        stats = {
            k: (float(np.dot(weights, vv)) if np.ndim(vv) else float(vv)) for k, vv in v.items()
        }
        stats["positive_loss"], stats["loss_miss"] = loss(h, ca, cb, 1 - a + b)
        pos = int(key[2]) > 50
        stats["correct"] = stats["above" if pos else "at_or_below"]
        stats["error"] = stats["at_or_below" if pos else "above"]
        diff = stats["error"] - 0.05
        check(abs(diff) > TOL and int(diff > 0) == int(row["exceeds_alpha"]), key)
        for k, value in stats.items():
            e = abs(float(row[k]) - value)
            check(e <= TOL, (key, k, e))
            biggest = max(biggest, e)
    check(not index, "unexpected rows")
    return biggest


def replay(tables):
    """Replay both sides of every transition for six control histories per design."""
    count = 0
    statuses = set()
    for d in P["designs"]:
        n, h = d["n"], d["h"]
        main, ctrl = tables[str(n)], tables[str(h)]
        for i, j in [
            (h, 0),
            (h, round(0.04 * h)),
            (round(0.96 * h), 0),
            (round(0.98 * h), round(0.03 * h)),
            (h // 2, h // 2),
            (round(0.8 * h), round(0.2 * h)),
        ]:
            al, au = ctrl[i]
            bl, bu = ctrl[j]
            for mode in ["shared", "fixed", "ordinary"]:
                shift = 1 if mode == "fixed" else 0

                def expected(pair):
                    ql, qu = pair
                    if al <= bu:
                        return "order_unresolved", "inconclusive"
                    if ql > au or qu < bl:
                        return "incompatible", None
                    if 40 * ql > (20 + shift) * au + (20 - shift) * bu:
                        return "compatible", "above"
                    if 40 * qu <= (20 - shift) * al + (20 + shift) * bl:
                        return "compatible", "at_or_below"
                    return "compatible", "inconclusive"

                results = [expected(pair) for pair in main]
                probes = {
                    z for k in range(1, n + 1) if results[k] != results[k - 1] for z in [k - 1, k]
                }
                for k in sorted(probes | {0, n, n // 2}):
                    counts = {"y": [k, n - k], "cal": [[i, j], [h - i, h - j]]}
                    proof, info = certify(counts, mode)
                    check(proof["boxes"] == [main[k], ctrl[i], ctrl[j]], "frozen band mismatch")
                    check(
                        (info["status"], info["decision"]) == results[k], "threshold disagreement"
                    )
                    statuses.add(info["status"])
                    count += 1
    check(statuses == {"compatible", "incompatible", "order_unresolved"}, "missing status")
    return count


def audit(folder):
    raw = json.loads((folder / "bands.json").read_bytes())
    check(raw["protocol"] == digest() and raw["grid"] == G, "protocol or grid")
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    diff = compare(raw["endpoints"], rows)
    count = replay(raw["endpoints"])
    return dict(
        protocol=digest(),
        rows=len(rows),
        absolute_tolerance=TOL,
        boundary_proofs=count,
        all_statuses=True,
    ), diff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    report, error = audit(args.folder)
    path = args.folder / "audit.json"
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(report, indent=2) + "\n")
    else:
        check(json.loads(path.read_bytes()) == report, "stale report")
    print(report)
    print(f"Maximum absolute discrepancy against rounded table {error:.4g}")


if __name__ == "__main__":
    main()
