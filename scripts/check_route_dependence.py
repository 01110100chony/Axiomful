"""Exact counterexample to replacing the binomial laws by single-slot marginals."""

from fractions import Fraction as F
from math import comb
from pathlib import Path
import json
import runpy

ROOT = Path(__file__).resolve().parents[1]


def compare():
    v = runpy.run_path(str(ROOT / "standalone/challenge.py"))
    tables = json.loads((ROOT / "results/challenge/bands.json").read_bytes())
    n = 320
    upper = [pair[1] for pair in tables["320_4_1000"]]
    if len(upper) != n + 1 or upper != sorted(upper):
        raise ValueError("expected a complete monotone grid")
    low = tables["320_2_1000"][n][0]
    for k, limit in enumerate(upper):
        v["core"].check_box(k, n, 0, limit, F(4, 1000))
    v["core"].check_box(n, n, low, v["G"], F(2, 1000))

    # Both roles share the same fair latent bit. If it is zero every probe
    # sees a fresh independent decoy, otherwise every tag is copied.
    if v["cap_milli"](upper[n], upper[n], low) < 500:
        raise ValueError("full-copy case must be safe")

    # Each hidden route has population rate 1/2, and P always copies.
    # A single probe matches with probability 3/4 in either study.
    def mass(k, numerator, denominator):
        return comb(n, k) * numerator**k * (denominator - numerator) ** (n - k)

    def conditional_under(a, b):
        total = 0
        # Sum joint masses by the larger count. Both counts must clear
        # the below-chance guard of the calibrated procedure.
        prefix = 0
        for k, limit in enumerate(upper):
            if limit * 2 < v["G"]:
                continue
            value = mass(k, a, b)
            if v["cap_milli"](limit, limit, low) < 500:
                total += value * (value + 2 * prefix)
            prefix += value
        return F(total, b ** (2 * n))

    independent = conditional_under(3, 4)
    shared = conditional_under(1, 2) / 2
    if not independent < F(1, 100) < shared:
        raise ValueError("dependence counterexample failed")
    return independent, shared


if __name__ == "__main__":
    iid, shared = compare()
    print(
        f"Probability of a bound below 1/2: independent {float(iid):.12g}, shared {float(shared):.12g}"
    )
