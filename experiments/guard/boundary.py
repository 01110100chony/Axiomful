"""Rigorous post hoc enclosures, summing over disjoint blocks at the clean tie."""

import argparse
from bisect import bisect_left, bisect_right
from fractions import Fraction as F
from itertools import accumulate, product
from math import comb

from axiom_portable import guard, verify as v
from experiments.ibm.archive import json_bytes, require
from .study import emit

GRID = 10**12


def enclose(low, high):
    return [int(low * GRID), -((-high * GRID) // 1)]


def ranges(columns, lower, upper, start, end):
    """Partition a source range. Endpoint equality is on the lower side."""
    (al, au), (bl, bu) = columns
    if al > au or bl > bu:
        return (start,) * 4
    require(bu < al, "expected positive orientation")

    def clip(j):
        return min(end, max(start, j))

    left = clip(bisect_left(upper, 2 * bl))
    right = clip(bisect_right(lower, 2 * au))
    return (left, clip(bisect_right(upper, al + bl)), clip(bisect_right(lower, au + bu)), right)


def blocks(n, cap):
    # One control column in each block is represented by its readout errors.
    return [comb(n, k) * 999 ** (n - k) for k in range(cap + 1)]


def proof(n=1024, h=128, cap=12):
    source = [v.binary_band(i, n, guard.RATE) for i in range(n + 1)]
    lo, hi = ([2 * row[j] for row in source] for j in (0, 1))
    prefix = list(accumulate((comb(n, i) for i in range(n + 1)), initial=0))
    p, e = blocks(h, cap), blocks(n - h, cap)
    pilots = [v.binary_band(i, h, guard.RATE) for i in range(cap + 1)]
    totals = [v.binary_band(i, n, guard.RATE) for i in range(2 * cap + 1)]

    def intersect(i, j):
        a, b = pilots[i]
        c, d = totals[i + j]
        return max(a, c), min(b, d)

    def reflect(b):
        return v.GRID - b[1], v.GRID - b[0]

    right = wrong = extra = 0
    for a, b in product(range(cap + 1), repeat=2):
        pilot = reflect(pilots[a]), pilots[b]
        i, j, k, lft = ranges(pilot, lo, hi, 0, n + 1)
        require(i <= j <= k <= lft, "invalid pilot partition")
        # Include latent increments also for paths that stop immediately.
        factor = p[a] * p[b] * sum(e) ** 2
        right += (prefix[j] - prefix[i]) * factor
        wrong += (prefix[lft] - prefix[k]) * factor
        extra += (prefix[k] - prefix[j]) * factor
        more_right = more_wrong = 0
        for c, d in product(range(cap + 1), repeat=2):
            final = reflect(intersect(a, c)), intersect(b, d)
            u, v1, w, z = ranges(final, lo, hi, j, k)
            require(u <= v1 <= w <= z, "invalid final partition")
            mass = e[c] * e[d]
            more_right += mass * (prefix[v1] - prefix[u])
            more_wrong += mass * (prefix[z] - prefix[w])
        right += p[a] * p[b] * more_right
        wrong += p[a] * p[b] * more_wrong
    denominator = (1000 ** (2 * n)) << n
    omitted = denominator - ((sum(p) * sum(e)) ** 2 << n)
    issued = right + wrong
    require(0 < issued <= denominator - omitted and 0 <= omitted, "mass inconsistent")

    def limits(weight):
        return enclose(F(weight, denominator), F(weight + omitted, denominator))

    # Minimum ratio assigns the omitted mass to correct issuance, maximum to wrong.
    return dict(
        grid=GRID,
        cap=cap,
        source=n,
        pilot=h,
        omitted=enclose(F(omitted, denominator), F(omitted, denominator)),
        issued=limits(issued),
        wrong=limits(wrong),
        topup=limits(extra),
        wrong_given_issued=enclose(
            F(wrong, issued + omitted), F(wrong + omitted, issued + omitted)
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = proof()
    emit({"boundary.json": json_bytes(result)}, args.write)
    print(result)
