"""Post-study verification by finite binomial sums, independent of the simulated rows."""

import argparse
from bisect import bisect_left, bisect_right
import csv
from fractions import Fraction as F
from functools import cache
import hashlib
from itertools import accumulate
from math import comb

from experiments.comparison import design as d, run as old
from .run import MODES, OUT


@cache
def masses(n, p):
    a, b = p.as_integer_ratio()
    weights = [comb(n, k) * a**k * (b - a) ** (n - k) for k in range(n + 1)]
    d.require(sum(weights) == b**n, "mass conservation")
    return weights


def source_lookup(bands):
    """Index both monotone source endpoints, scaled to integer percentages."""
    low, high = ([100 * y for y in row] for row in zip(*bands))
    d.require(low == sorted(low) and high == sorted(high), "source grid not monotone")
    return low, high


def ranges(lookup, a, b, x):
    """Half-open count ranges compatible with all x, truth, x<=1/2 and x>1/2."""
    low, high = lookup
    al, au = a
    bl, bu = b
    midlo, midhi = 50 * (al + bl), 50 * (au + bu)
    full = (bisect_left(high, 100 * min(al, bl)), bisect_right(low, 100 * max(au, bu)))
    covered = (
        bisect_left(high, x * al + (100 - x) * bl),
        bisect_right(low, x * au + (100 - x) * bu),
    )
    left = (bisect_left(high, min(100 * bl, midlo)), bisect_right(low, max(100 * bu, midhi)))
    # At x>1/2 an extremum attained only at x=1/2 is excluded.
    right = (
        bisect_right(high, midlo) if al > bl else bisect_left(high, 100 * al),
        bisect_left(low, midhi) if au < bu else bisect_right(low, 100 * au),
    )
    return full, covered, left, right


def overlap(first, second):
    return max(first[0], second[0]), min(first[1], second[1])


def projected_totals(lookups, calibrations, x, source, first, second):
    """Integrate both procedures and the joint decision events on the same counts."""
    cdf = list(accumulate(source, initial=0))
    all_mass = cdf[-1] * sum(first) * sum(second)
    sums = [0] * 10
    paired = tuple(zip(*calibrations, strict=True))
    for (a0, a1), wa in zip(paired, first, strict=True):
        block = [0] * 10
        for (b0, b1), wb in zip(paired, second, strict=True):
            u = ranges(lookups[0], a0, b0, x)
            c = ranges(lookups[1], a1, b1, x)
            # The corrected set is nested in the uniform one. If uniform decides,
            # a nonempty corrected set must give the same direction. To recover
            # joint releases subtract the part that still allowed the opposite side.
            joint = overlap(c[0], u[2]), overlap(c[0], u[3])
            for i, (start, end) in enumerate((*u, *c, *joint)):
                if end > start:
                    block[i] += (cdf[end] - cdf[start]) * wb
        for i, value in enumerate(block):
            sums[i] += wa * value
    uniform, binary = (event_masses(sums[i : i + 4], x, all_mass) for i in (0, 4))
    above, below = (F(sums[4] - v, all_mass) for v in sums[8:])
    correct, wrong = (above, below) if x > 50 else (below, above)
    both = dict(
        covered=binary["covered"],
        unavailable=uniform["unavailable"],
        abstain=uniform["abstain"] + binary["abstain"] - 1 + correct + wrong,
        correct=correct,
        wrong=wrong,
    )
    changes = {}
    for key, p in both.items():
        d.require(0 <= p <= min(uniform[key], binary[key]), "invalid joint mass")
        changes[key + "_gain"] = binary[key] - p
        changes[key + "_loss"] = uniform[key] - p
    return uniform, binary, changes


def event_masses(sums, x, all_mass):
    feasible, covered, left, right = sums
    above, below = feasible - left, feasible - right
    correct, wrong = (above, below) if x > 50 else (below, above)
    unavailable = all_mass - feasible
    abstain = all_mass - correct - wrong
    d.require(
        0 <= covered <= feasible <= all_mass
        and 0 <= unavailable <= abstain <= all_mass
        and min(correct, wrong) >= 0
        and covered + wrong <= all_mass,
        "invalid event masses",
    )
    return dict(
        zip(
            old.EVENTS,
            (F(m, all_mass) for m in (covered, unavailable, abstain, correct, wrong)),
            strict=True,
        )
    )


@cache
def grids(n, method):
    # Independently certify both tails and their immediate neighbours for every tick.
    mode = d.AXIOM if method == MODES[0] else d.REFERENCE
    bands = d.band_table(n, mode)
    rate = d.ALPHA / (12 if mode == d.AXIOM else 6)
    for k, (lo, hi) in enumerate(bands):
        for hits, tick in ((k, lo), (n - k, d.G - hi)):
            d.require(
                d.reference_tail_ok(hits, n, tick, rate)
                and not d.reference_tail_ok(hits, n, tick + 1, rate),
                "grid boundary",
            )
    return bands


def cell(profile, allocation, x):
    a, b = (F(p, 100) for p in profile["response_percent"])
    q = (x * a + (100 - x) * b) / 100
    n, m = allocation["main"], allocation["per_state"]
    return projected_totals(
        [source_lookup(grids(n, method)) for method in MODES],
        [grids(m, method) for method in MODES],
        x,
        masses(n, q),
        masses(m, a),
        masses(m, b),
    )


def exact_row(key, values):
    # Save outward bracketing ticks and a fingerprint of the unrounded rational vector.
    digest = hashlib.sha256("\n".join(map(str, values.values())).encode()).hexdigest()
    profile, allocation, x, method = key
    row = dict(profile=profile, allocation=allocation, x_percent=x, method=method, sha256=digest)
    for name, p in values.items():
        row[name + "_floor"] = int(d.G * p)
        row[name + "_ceil"] = -((-d.G * p) // 1)
    return row


def crosscheck(exact):
    checks, outside = 0, []
    for filename, paired in [("rates.csv", False), ("paired.csv", True)]:
        with (OUT / filename).open(encoding="utf8", newline="") as stream:
            for row in csv.DictReader(stream):
                key = (
                    row["profile"],
                    row["allocation"],
                    int(row["x_percent"]),
                    row.get("method", "paired"),
                )
                values = exact[key].copy()
                if paired:
                    for event in old.EVENTS:
                        values[event + "_net"] = values[event + "_gain"] - values[event + "_loss"]
                for stem, p in values.items():
                    checks += 1
                    if not int(row[stem + "_low"]) <= d.G * p <= int(row[stem + "_high"]):
                        outside.append([row["seed"], *key, stem])
    d.require(checks == 2500, "incomplete Monte Carlo records")
    return dict(checked=checks, outside=outside, grid=d.G)


def run():
    d.require(d.frozen_hash() == d.FROZEN, "comparison design changed")
    exact = {}
    rows, paired = [], []
    for allocation in d.P["allocations"]:
        for profile in d.P["profiles"]:
            for x in d.P["x_percent"]:
                results = cell(profile, allocation, x)
                for method, values in zip((*MODES, "paired"), results, strict=True):
                    key = profile["id"], allocation["id"], x, method
                    exact[key] = values
                    output = paired if method == "paired" else rows
                    output.append(exact_row(key, values))
            print(allocation["id"], profile["id"], flush=True)
    # Report any outlying Monte Carlo bounds without treating their absence as a proof.
    summary = crosscheck(exact)
    print(summary)
    return {
        "exact.csv": old.csv_bytes(rows),
        "exact_paired.csv": old.csv_bytes(paired),
        "crosscheck.json": old.json_bytes(summary),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for name, data in run().items():
        if args.write:
            (OUT / name).write_bytes(data)
        else:
            d.require((OUT / name).read_bytes() == data, f"exact sum mismatch for {name}")
