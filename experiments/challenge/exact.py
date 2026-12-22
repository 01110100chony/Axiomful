"""Post-study integration of the finite tag law. No sampling or fitted parameters."""

import argparse
from bisect import bisect_left, bisect_right
import csv
from fractions import Fraction as F
from functools import lru_cache
import json
from math import comb
from pathlib import Path

from axiom_portable import challenge as v
from experiments.temporal.run import write_csv
from .design import P, GRID, rates, require
from .run import save

SCALE = 10**15


@lru_cache(None)
def prefix(n, rate):
    p = F(rate, 10000)
    a = p.numerator
    b = p.denominator - a
    sums = [0]
    for i in range(n + 1):
        sums.append(sums[-1] + comb(n, i) * a**i * b ** (n - i))
    require(sums[-1] == p.denominator**n, "normalization")
    return sums


def probability(up, lo, scale, match, k, plugin=False):
    """Integrate indicators of common bound < k/1000 over C, D and P counts."""
    n = len(up) - 1
    require(up == sorted(up) and len(lo) == n + 1, "ordered limits")
    if k == 0:
        return F(0)
    c, d, p = [prefix(n, rate) for rate in match]
    first = 0 if plugin else bisect_left(up, (scale + 1) // 2)
    num = 0
    for i, lw in enumerate(lo):
        if 2 * lw <= scale:
            continue
        limit = (1000 * scale + (k - 1) * (2 * lw - scale)) // 2000
        end = bisect_right(up, limit)
        if end <= first:
            continue
        num += (c[end] - c[first]) * (d[end] - d[first]) * (p[i + 1] - p[i])
        if not plugin:
            require(v.cap_milli(up[first], up[end - 1], lw) < k, "rightmost count")
            if end <= n:
                require(v.cap_milli(up[first], up[end], lw) >= k, "next count")
    return F(num, c[-1] * d[-1] * p[-1])


def integrate(folder):
    tab = json.loads((folder / "bands.json").read_bytes())
    with (folder / "risks.csv").open() as f:
        rows = list(csv.DictReader(f))
    result = []
    for profile in P["profiles"]:
        k = 10 * max(profile["operating"])
        match = rates(profile, 50)[5:]
        for arm in ["100", "320", "640", "plugin"]:
            plugin = arm == "plugin"
            n = 320 if plugin else int(arm)
            if plugin:
                up = lo = list(range(n + 1))
            else:
                up = [t[1] for t in tab[f"{n}_4_1000"]]
                lo = [t[0] for t in tab[f"{n}_2_1000"]]
            risk = probability(up, lo, n if plugin else GRID, match, k, plugin)
            cells = [row for row in rows if row["profile"] == profile["id"] and row["arm"] == arm]
            require(len(cells) == 5, "expected five source probabilities")
            inside = sum(
                int(row["under_low"]) <= risk * GRID <= int(row["under_high"]) for row in cells
            )
            result.append(
                dict(
                    profile=profile["id"],
                    arm=arm,
                    supported=cells[0]["supported"],
                    lower=risk * SCALE // 1,
                    upper=-(-risk * SCALE // 1),
                    mc_contain=inside,
                )
            )
    return write_csv(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    report = integrate(args.folder)
    save(args.folder, "exact_under.csv", report, args.record)
    print(report)
