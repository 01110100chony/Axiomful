"""Independent integer assignment DP, direct product replay and Monte Carlo checks."""

import argparse
from collections import defaultdict
import csv
from fractions import Fraction as F
from functools import lru_cache
import json
from math import comb
from pathlib import Path

from scipy.stats import beta
from axiom_portable.controls import interpret
from axiom_portable.verify import GRID, check_box
from .design import P, R, UNIT, cycle_law, digest, require, rates


@lru_cache(maxsize=256)
def by_slot(probs, locked):
    """Process time slots in order. State records used labels and successes so far."""
    states = {(0, 0, 0, 0, 0): 1}
    for t, slot in enumerate(probs):
        new = defaultdict(int)
        choices = ([1] if t == 0 else [2] if t == 9 else [0]) if locked else [0, 1, 2]
        for (i, j, q, a, b), w in states.items():
            for role in choices:
                u, v = i + int(role == 1), j + int(role == 2)
                if u > 1 or v > 1 or t + 1 - u - v > 8:
                    continue
                for hit in (0, 1):
                    k = [q, a, b]
                    k[role] += hit
                    new[(u, v, *k)] += w * (slot[role] if hit else UNIT - slot[role])
        states = new
    return tuple(states[1, 1, k, i, j] for k in range(9) for i in range(2) for j in range(2))


def verify_laws():
    distinct = set()
    comparisons = 0
    for profile in P["profiles"]:
        a0, b0 = [F(v, 100) for v in profile["baseline"]]
        for x in P["population_percent"]:
            for e in range(4):
                changes = (
                    profile["slot_percent"]
                    if "slot_percent" in profile
                    else [profile["epoch_percent"][e]] * 10
                )
                ps = []
                for change in changes:
                    fraction = F(abs(change), 100)

                    def readout(f):
                        z = f * (1 - fraction) + fraction * int(change > 0)
                        y = UNIT * (b0 + (a0 - b0) * z)
                        require(y.denominator == 1, "rate precision")
                        return int(y)

                    ps.append((readout(F(x, 100)), readout(1), readout(0)))
                ps = tuple(ps)
                require(ps == rates(profile, x, e), "physical law")
                for locked in (False, True):
                    w = by_slot(ps, locked)
                    require((w, sum(w)) == cycle_law(ps, locked), "assignment law")
                    distinct.add((ps, locked))
                    m = sum((k // 4 - 4 * ((k // 2) % 2 + k % 2)) * v for k, v in enumerate(w))
                    if not locked:
                        rhs = (
                            F(8, 10) * (F(x, 100) - F(1, 2)) * sum(F(a - b, UNIT) for _, a, b in ps)
                        )
                        require(F(m, sum(w)) == rhs, "randomized score expectation")
                    if locked and x == 50 and profile["id"] == "phase_up":
                        require(F(m, sum(w)) == F(2, 5), "locked score")
                    comparisons += 1
                if "epoch_percent" in profile:
                    rand, lock = by_slot(ps, False), by_slot(ps, True)
                    require(all(a == 90 * b for a, b in zip(rand, lock, strict=True)), "coupling")
    return comparisons, len(distinct)


def check_replay(tables, probes):
    checks = 0
    require(len(probes) == 35, "profile grid")
    for key, data in probes.items():
        for label in ["random", "locked"]:
            item = data[label]
            if item is None:
                require(label == "locked" and "phase" not in key, "omitted path")
                continue
            for index in range(4):
                pos = neg = 1
                totals = [0] * 3
                votes = set()

                def verdict(values, n):
                    q, a, b = values
                    table = tables[str(n // 8)]
                    info = interpret([tables[str(n)][q], table[a], table[b]], "shared")
                    return {"above": 1, "inconclusive": 0, "at_or_below": -1, None: 2}[
                        info["decision"]
                    ]

                for block in item["histograms"]:
                    counts = [0] * 3
                    hist = block[index]
                    require(len(hist) == 36 and sum(hist) == 128, "replay histogram")
                    for j, count in enumerate(hist):
                        q, a, b = j // 4, (j // 2) % 2, j % 2
                        counts[0] += q * count
                        counts[1] += a * count
                        counts[2] += b * count
                        score = q - 4 * (a + b)
                        pos *= (16 + score) ** count
                        neg *= (16 - score) ** count
                    totals = [u + v for u, v in zip(totals, counts, strict=True)]
                    votes.add(verdict(counts, 1024))
                decisions = dict(
                    product=1 if pos >= 20 * 16**512 else -1 if neg >= 20 * 16**512 else 0,
                    pool=verdict(totals, 4096),
                )
                if label == "random":
                    votes.discard(0)
                    decisions["epochs"] = (
                        2 if 2 in votes or len(votes) > 1 else next(iter(votes), 0)
                    )
                for name, v in decisions.items():
                    require(item["decisions"][name][index] == v, "direct decision mismatch")
                    checks += 1
    return checks


def audit(folder):
    summary = json.loads((folder / "summary.json").read_bytes())
    require(summary["protocol"] == digest(), "protocol mismatch")
    tables = json.loads((folder / "bands.json").read_bytes())
    probes = json.loads((folder / "replay.json").read_bytes())
    comparisons, unique = verify_laws()
    checks = check_replay(tables, probes)
    with (folder / "risks.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    with (folder / "pairs.csv").open(newline="") as f:
        pairs = list(csv.DictReader(f))
    index = {(row["profile"], int(row["x"]), row["arm"]): row for row in rows}
    require(len(index) == len(rows) == 175 and len(pairs) == 70, "cell count")
    rate = F(1, 140000)
    require(F(summary["mc_rate"]) == rate, "MC budget")
    metrics = ("wrong", "correct", "inconclusive", "conflict")
    for row in rows:
        require(sum(int(row[k]) for k in metrics) == R, "MC mass")
        for k in metrics:
            value = int(row[k])
            lo, hi = int(row[k + "_low"]), int(row[k + "_high"])
            check_box(value, R, lo, hi, rate)
            lower = 0 if value == 0 else beta.ppf(float(rate), value, R - value + 1)
            upper = 1 if value == R else beta.isf(float(rate), value + 1, R - value)
            require(max(abs(lower - lo / GRID), abs(upper - hi / GRID)) < 2 / GRID, "MC limits")
    for row in pairs:
        a = index[row["profile"], int(row["x"]), "random_product"]
        b = index[row["profile"], int(row["x"]), row["other"]]
        require(sum(int(row[k]) for k in ("wins", "losses", "ties")) == R, "discordant counts")
        require(
            int(a["correct"]) - int(b["correct"]) == int(row["wins"]) - int(row["losses"]), "net"
        )
    m = sum(F(comb(8, k) * 11**k * 9 ** (8 - k), 20**8) * F(16, 12 + k) for k in range(9))
    bound = 1 - 20 * m**512
    require(bound > F(9969, 10000), "locked inverse lower bound")
    return dict(
        protocol=digest(),
        epoch_laws=comparisons,
        distinct_inputs=unique,
        direct_decisions=checks,
        mc_intervals=len(rows) * 4,
        inverse_moment=str(m),
        locked_lower_floor_12=(bound * 10**12).__floor__(),
        exact_fallbacks=sum(
            v["exact_fallbacks"] for z in probes.values() for v in z.values() if v is not None
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    report = audit(args.folder)
    path = args.folder / "audit.json"
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(report, indent=2) + "\n")
    else:
        require(json.loads(path.read_bytes()) == report, "audit drift")
    print(report)


if __name__ == "__main__":
    main()
