"""Exact finite-law checks for the separated contrast and the holdout cutoff."""

import csv
from fractions import Fraction as F
from functools import cache
import hashlib
from itertools import accumulate
from math import comb
from pathlib import Path

from axiom_portable import selective as s
from experiments.binary.exact import masses
from experiments.comparison import design as d

ROOT = Path(__file__).resolve().parents[2]
RISK = F(1, 20)
TAIL = F(1, 40)


def cutoff_table():
    # Each added observation can raise the critical count by at most one.
    # Verify both sides independently of the portable tail algorithm.
    last = -1
    steps = []
    for n in range(2049):
        den = 20**n

        def passes(k):
            return k >= 0 and 40 * sum(comb(n, j) * 19 ** (n - j) for j in range(k + 1)) <= den

        if passes(last + 1):
            last += 1
            steps.append(dict(max_errors=last, first_n=n))
        d.require((last < 0 or passes(last)) and not passes(last + 1), "invalid exact cutoff")
        if last >= 0:
            d.require(s.eligible(n, last, RISK, TAIL), "rejected passing boundary")
        d.require(not s.eligible(n, last + 1, RISK, TAIL), "accepted failing boundary")
    return steps


def separated_plan(m):
    return dict(
        mode="separated",
        population="synthetic-response",
        target=0,
        threshold="0.5",
        risk="0.05",
        totals=[512, m, m],
        contrast="0.70",
        margin="0.20",
        min_correct="0.10",
    )


@cache
def partitions(n, m, other, t, h):
    """The two strict tails of Y at fixed calibration counts. Half-open slices."""
    # Align both cutoffs to an integer denominator, including noncentral t.
    denominator = t.denominator * m * other * h.denominator
    shift = n * h.numerator * t.denominator * m * other
    left = n * t.numerator * other * h.denominator
    right = n * (t.denominator - t.numerator) * m * h.denominator
    slices = []
    for i in range(m + 1):
        group = []
        for j in range(other + 1):
            if i * other == j * m:
                continue
            z = i * left + j * right
            low = max(0, (z - shift + denominator - 1) // denominator)
            high = min(n + 1, (z + shift) // denominator + 1)
            group.append((j, low, high, i * other > j * m))
        slices.append(group)
    return slices


def integrate(sizes, t, h, x, a, b):
    """All parameters refer to the chosen target first. No simulated inputs."""
    n, m, other = sizes
    q = x * a + (1 - x) * b
    source = masses(n, q)
    first, second = masses(m, a), masses(other, b)
    prefix = list(accumulate(source, initial=0))
    above = below = 0
    table = partitions(n, m, other, t, h)
    for wa, group in zip(first, table, strict=True):
        up = down = 0
        for j, low, high, forward in group:
            lower, upper = prefix[low], prefix[-1] - prefix[high]
            if not forward:
                lower, upper = upper, lower
            up += upper * second[j]
            down += lower * second[j]
        above += up * wa
        below += down * wa
    den = sum(first) * sum(second) * prefix[-1]
    d.require(0 <= above + below <= den, "invalid mass")
    correct, wrong = (above, below) if x > t else (below, above)
    return F(correct, den), F(wrong, den)


def bound_ticks(row, name, value):
    row[name + "_floor"] = None if value is None else int(value * d.G)
    row[name + "_ceil"] = None if value is None else -((-value * d.G) // 1)


def old_bounds(row):
    """Enclose the ratio without dividing rounded percentages or using simulation."""
    wl, wh = int(row["wrong_floor"]), int(row["wrong_ceil"])
    cl, ch = int(row["correct_floor"]), int(row["correct_ceil"])
    d.require(wl + cl > 0, "unresolved baseline denominator")
    return F(wl, wl + ch), F(wh, wh + cl)


def grid():
    with (ROOT / "results/binary/exact.csv").open(encoding="utf8", newline="") as stream:
        archived = {
            (r["profile"], r["allocation"], int(r["x_percent"])): r
            for r in csv.DictReader(stream)
            if r["method"] == "binary"
        }
    rows = []
    designs = {}
    for allocation in d.P["allocations"]:
        key = allocation["id"]
        plan = separated_plan(allocation["per_state"])
        cert = s.certify(plan)
        ev = cert["evidence"]
        d.require(ev["enabled"], "design blocked")
        designs[key] = cert
        for profile in d.P["profiles"]:
            a, b = (F(v, 100) for v in profile["response_percent"])
            for x_pct in d.P["x_percent"]:
                x = F(x_pct, 100)
                valid = abs(a - b) >= F(plan["contrast"]) and abs(x - d.THRESHOLD) >= F(
                    plan["margin"]
                )
                correct, wrong = integrate(plan["totals"], d.THRESHOLD, F(ev["cutoff"]), x, a, b)
                release = correct + wrong
                risk = wrong / release if release else None
                if valid:
                    d.require(
                        correct * d.G >= ev["correct_lower_ticks"]
                        and wrong * d.G <= ev["wrong_upper_ticks"]
                        and risk is not None
                        and risk <= F(ev["selective_upper"]) <= RISK,
                        "violated certificate",
                    )
                row = dict(
                    profile=profile["id"], allocation=key, x_percent=x_pct, eligible=int(valid)
                )
                old = archived.pop((profile["id"], key, x_pct))
                lo, hi = old_bounds(old)
                row["binary_release_floor"] = d.G - int(old["abstain_ceil"])
                row["binary_release_ceil"] = d.G - int(old["abstain_floor"])
                row["binary_risk_floor"] = int(lo * d.G)
                row["binary_risk_ceil"] = -((-hi * d.G) // 1)
                for name, p in zip(
                    ("correct", "wrong", "release", "risk"),
                    (correct, wrong, release, risk),
                    strict=True,
                ):
                    bound_ticks(row, name, p)
                row["mass_sha256"] = hashlib.sha256(f"{correct}\n{wrong}".encode()).hexdigest()
                rows.append(row)
        print(f"Integrated {key}", flush=True)
    d.require(not archived and len(rows) == 50, "missing cells")
    return rows, designs
