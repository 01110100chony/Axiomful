"""Post-study check of all 50 contrast cells and 248 boundary points, standard library."""

import argparse
import csv
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from math import comb
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "results" / "selective"
PROFILES = dict(
    strong=(90, 10), reversed=(10, 90), asymmetric=(88, 32), weak=(57, 43), singular=(50, 50)
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def counts(n, p, den):
    weights = [comb(n, i) * p**i * (den - p) ** (n - i) for i in range(n + 1)]
    require(sum(weights) == den**n, "binomial normalization")
    return weights


@lru_cache(maxsize=2)
def convolution(m, a, b):
    # Group calibration weights by i+j before any source probability enters.
    # Opposite orders use opposite directions. Orientation ties always abstain.
    wa, wb = counts(m, a, 100), counts(m, b, 100)
    pos, neg = [0] * (2 * m + 1), [0] * (2 * m + 1)
    tied = 0
    for i in range(m + 1):
        tied += wa[i] * wb[i]
        for j in range(i):
            pos[i + j] += wa[i] * wb[j]
            neg[i + j] += wa[j] * wb[i]
    require(sum(pos) + sum(neg) + tied == 100 ** (2 * m), "calibration normalization")
    return pos, neg


def direct(m, a, b, x):
    # At the specified t=1/2 the central source count is 8*(i+j) or i+j.
    # A strict excess over 512*0.0294 requires 16 counts. At h=0 it takes one.
    multiplier, step = {32: (8, 16), 256: (1, 1)}[m]
    pos, neg = convolution(m, a, b)
    source = counts(512, x * a + (100 - x) * b, 10000)
    above = below = 0
    for r, (p, n) in enumerate(zip(pos, neg, strict=True)):
        low = sum(source[: max(0, multiplier * r - step + 1)])
        high = sum(source[multiplier * r + step :])
        above += p * high + n * low
        below += p * low + n * high
    scale = 100 ** (2 * m) * 10000**512
    require(0 <= above + below <= scale, "decision normalization")
    c, w = (above, below) if x > 50 else (below, above)
    return F(c, scale), F(w, scale)


def fingerprint(c, w):
    return hashlib.sha256(f"{c}\n{w}".encode()).hexdigest()


def run():
    with (OUT / "grid.csv").open(encoding="utf8", newline="") as stream:
        saved = {
            (r["allocation"], r["profile"], int(r["x_percent"])): r["mass_sha256"]
            for r in csv.DictReader(stream)
        }
    designs = json.loads((OUT / "summary.json").read_bytes())["designs"]
    samples = []
    result = {}
    for key, m, h in [("thin", 32, F(147, 5000)), ("balanced", 256, F(0))]:
        for name, (a, b) in PROFILES.items():
            for x in (25, 45, 50, 55, 75):
                require(
                    fingerprint(*direct(m, a, b, x)) == saved.pop((key, name, x)), "model mismatch"
                )
        cert = designs[key]
        evidence = cert["evidence"]
        require(
            F(evidence["cutoff"]) == h and cert["plan"]["totals"] == [512, m, m], "design changed"
        )
        cases = []
        for base in range(31):
            for a, b in [(base + 70, base), (base, base + 70)]:
                for x in (30, 70):
                    c, w = direct(m, a, b, x)
                    risk = w / (w + c)
                    require(
                        c * cert["grid"] >= evidence["correct_lower_ticks"]
                        and w * cert["grid"] <= evidence["wrong_upper_ticks"]
                        and risk <= F(evidence["selective_upper"]) <= F(1, 20),
                        "boundary check failed",
                    )
                    samples.append([m, a, b, x, fingerprint(c, w)])
                    cases.append((a, b, x, c, w, risk))
        worst = max(cases, key=lambda r: r[-1])
        result[key] = dict(
            cases=len(cases),
            minimum_correct_floor=int(min(r[3] for r in cases) * 10**12),
            maximum_risk_ceil=-((-worst[-1] * 10**12) // 1),
            one_maximizer_percent=worst[:3],
        )
        print(key, result[key], flush=True)
    require(not saved and len(samples) == 248, "incomplete grid")
    digest = hashlib.sha256(json.dumps(samples, separators=(",", ":")).encode()).hexdigest()
    return dict(original_matches=50, grid=10**12, boundary=result, boundary_sha256=digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    output = OUT / "boundary.json"
    payload = (json.dumps(run(), sort_keys=True, indent=2) + "\n").encode()
    if args.write:
        output.write_bytes(payload)
    else:
        require(output.read_bytes() == payload, "boundary results changed")
