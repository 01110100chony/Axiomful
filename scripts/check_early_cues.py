"""Independent exact sums for the phase-aware detector at the decision boundary."""

from bisect import bisect_right
import csv
from fractions import Fraction as F
import json
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G = 10**10
N = 320


def masses(n, p):
    a, b = p.as_integer_ratio()
    return [comb(n, k) * a**k * (b - a) ** (n - k) for k in range(n + 1)]


def conditional_counts():
    """Numerators for a wrong source decision given each larger admissible tag count."""
    tables = json.loads((ROOT / "results/challenge/bands.json").read_bytes())
    q = [lo for lo, hi in tables["2496_12_1000"]]
    tags = [hi for lo, hi in tables["320_4_1000"]]
    positive = tables["320_2_1000"][N][0]
    d = tables["416_3_1000"][0][1]
    if len(q) != 2497 or len(tags) != N + 1 or sorted(q) != q or sorted(tags) != tags:
        raise ValueError("unexpected grid")
    if not (2 * positive > G and 0 < d < G):
        raise ValueError("incorrect positive or hidden limit")
    # Q ~ Bin(2496, 11/20). The C and D intervals contain 1 and 0 respectively.
    sums = masses(2496, F(11, 20)) + [0]
    for i in range(2495, -1, -1):
        sums[i] += sums[i + 1]
    wrong = []
    for upper in tags:
        if 2 * upper < G:
            wrong.append(None)
            continue
        # Positive denominator. Round recognition upward to thousandths.
        cap = -(-(2 * upper - G) * 1000 // (2 * positive - G))
        if cap >= 1000:
            wrong.append(0)
            continue
        dmax = min(G, F(d * 1000, 1000 - cap))
        # The integer Q lower endpoint must strictly exceed the midpoint.
        first = bisect_right(q, (G + dmax) / F(2))
        wrong.append(sums[first])
    return wrong


def risk(wrong, cue_percent):
    """Sum over max(TC,TD), excluding pairs that trigger the below-chance guard."""
    match = 1 - F(cue_percent, 200)
    prefix = numerator = 0
    for mass, count in zip(masses(N, match), wrong, strict=True):
        if count is not None:
            numerator += count * mass * (mass + 2 * prefix)
            prefix += mass
    return F(numerator, 20**2496 * match.denominator ** (2 * N))


def compare():
    wrong = conditional_counts()
    risks = [risk(wrong, cue) for cue in range(101)]
    profiles = {
        "phase_aware": 0,
        "cue_25": 25,
        "cue_50": 50,
        "cue_75": 75,
        "cue_100": 100,
        "deferred": 100,
    }
    seen = set()
    with (ROOT / "results/interleaved/rates.csv").open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            name, arm = row["profile"], row["arm"]
            if (
                name not in profiles
                or row["x_percent"] != "50"
                or arm not in ("split", "interleaved")
            ):
                continue
            exact = risks[100 if arm == "split" else profiles[name]]
            if not int(row["wrong_low"]) <= G * exact <= int(row["wrong_high"]):
                raise ValueError(f"outside simultaneous limits: {name}, {arm}, {row['seed']}")
            seen.add((name, arm, row["seed"]))
    if len(seen) != 24:
        raise ValueError("missing simulation comparisons")
    return risks


if __name__ == "__main__":
    risks = compare()
    first = next(i for i, p in enumerate(risks) if p > F(1, 20))
    print("24 simultaneous interval comparisons matched")
    for cue in sorted({0, 25, 50, 75, 100, first - 1, first}):
        print(f"{cue}% cue: {float(risks[cue]):.10%} wrong")
