"""Finite-sample coverage check using integer multinomial masses and ideal CP tails."""

from fractions import Fraction as F
from functools import lru_cache
from itertools import product
import json
from math import comb, factorial, prod
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
V = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
# Each probability vector has denominator 20. The main mixture has equal weights.
STREAMS = ((7, 6, 7), (2, 6, 12), (12, 6, 2))
SIZE = 5
ALPHA = F(1, 20)


def tables(n, m):
    if m == 1:
        yield (n,)
        return
    for k in range(n + 1):
        for rest in tables(n - k, m - 1):
            yield (k, *rest)


def weight(row, p):
    return (
        factorial(sum(row))
        // prod(map(factorial, row))
        * prod(x**k for x, k in zip(p, row, strict=True))
    )


@lru_cache(maxsize=None)
def tail(n, k, a, d):
    return F(sum(comb(n, j) * a**j * (d - a) ** (n - j) for j in range(k, n + 1)), d**n)


def min_tail(n, k, a, d):
    return min(tail(n, k, a, d), tail(n, n - k, d - a, d))


def covers(row, p, focus):
    for i, (k, a) in enumerate(zip(row, p, strict=True)):
        share = F(1, 3) if focus is None else (F(3, 4) if i == focus else F(1, 8))
        if min_tail(sum(row), k, a, 20) < ALPHA * share / (2 * 3 * 2):
            return False
    return True


@lru_cache(maxsize=None)
def good_paths(row, p, focus):
    if not covers(row, p, focus):
        return 0
    # Conditional on the baselines, extension draws are independent.
    return weight(row, p) * sum(
        weight(extra, p)
        for extra in tables(SIZE, 3)
        if covers(tuple(a + b for a, b in zip(row, extra, strict=True)), p, focus)
    )


def exact_family():
    configs = list(tables(SIZE, 3))
    masses = dict(uniform=0, focus=0, cross=0)
    for baseline in product(configs, repeat=3):
        y, c0, c1 = baseline
        table = dict(y=list(y), cal=[list(pair) for pair in zip(c0, c1, strict=True)])
        rows = V["region_definition"](table, 1, "cross")["rows"]
        for arm, focus in (("uniform", [None] * 3), ("focus", [0] * 3), ("cross", rows)):
            masses[arm] += prod(
                good_paths(row, p, f) for row, p, f in zip(baseline, STREAMS, focus, strict=True)
            )
    coverage = {k: F(m, 20 ** (6 * SIZE)) for k, m in masses.items()}
    V["require"](
        all(1 - ALPHA <= v <= 1 for v in coverage.values()), "simultaneous coverage failure"
    )
    return dict(paths=len(configs) ** 6, coverage={k: str(v) for k, v in coverage.items()})


def invalid_selection(n=30):
    # Fixed-sample stream budget 0.05/3. Select the most extreme own category under p=1/4.
    budget = ALPHA / 3
    # An excluded truth must also be excluded after directed rounding to the grid.
    for k in range(n + 1):
        for rate in (budget * F(3, 8), budget * F(1, 24)):
            grid = V["GRID"]
            excluded = V["tail_ok"](k, n, grid // 4 + 1, rate) or V["tail_ok"](
                n - k, n, 3 * grid // 4 + 1, rate
            )
            V["require"](excluded == (min_tail(n, k, 1, 4) < rate), "grid changes counterexample")
    errors = dict(fixed=0, own=0)
    for row in tables(n, 4):
        tails = [min_tail(n, k, 1, 4) for k in row]
        for key, focus in (("fixed", 0), ("own", tails.index(min(tails)))):
            if any(
                val < budget * (F(3, 4) if i == focus else F(1, 12)) / 2
                for i, val in enumerate(tails)
            ):
                errors[key] += weight(row, (1, 1, 1, 1))
    rates = {k: F(v, 4**n) for k, v in errors.items()}
    return dict(
        n=n,
        budget=str(budget),
        **{k: str(v) for k, v in rates.items()},
        **{k + "_family": str(1 - (1 - v) ** 3) for k, v in rates.items()},
    )


if __name__ == "__main__":
    report = dict(small=exact_family(), counterexample=invalid_selection())
    print(json.dumps(report, indent=2))
    (Path(sys.argv[1]) / "exact.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8"
    )
