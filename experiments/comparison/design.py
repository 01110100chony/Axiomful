"""Frozen shared counts and exact binary inversion of two confidence regions."""

from fractions import Fraction as F
from functools import cache
import hashlib
import json
from math import comb
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

from axiom.boxes import intervals
from axiom_portable.verify import tail_ok
from experiments.challenge.design import edges

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
FROZEN = "c25dd0176b736e568c3b46c8c1d184ec6077adbd3873ff4f3d42d4f358a90dbd"
G = P["grid"]
N = P["replicates"]
ALPHA = F(P["alpha"])
THRESHOLD = F(P["threshold"])
AXIOM_TAIL = ALPHA / 12
REFERENCE_TAIL = ALPHA / 6
AXIOM, REFERENCE = "axiom_uniform_projection", "binary_reference"
MODES = AXIOM, REFERENCE


def require(condition, message):
    if not condition:
        raise ValueError(message)


def frozen_hash():
    digest = hashlib.sha256()
    for name in ("PROTOCOL.md", "protocol.json"):
        digest.update((HERE / name).read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def sample(profile_index, allocation_index, x_percent):
    profile = P["profiles"][profile_index]
    a, b = profile["response_percent"]
    design = P["allocations"][allocation_index]
    sizes = (design["main"], design["per_state"], design["per_state"])
    rates = (x_percent * a + (100 - x_percent) * b, 100 * a, 100 * b)
    seed = np.random.SeedSequence([P["seed"], profile_index, allocation_index, x_percent])
    raw = (np.random.PCG64DXSM(seed).random_raw((N, 3)) >> 11).astype(np.int64)
    counts = np.column_stack(
        [
            np.searchsorted(edges(n, p), u, side="right")
            for n, p, u in zip(sizes, rates, raw.T, strict=True)
        ]
    )
    return counts, sizes


def count_table(counts, sizes):
    q, a, b = map(int, counts)
    n, na, nb = sizes
    return dict(y=[q, n - q], cal=[[a, b], [na - a, nb - b]])


def binomial_sum(k, n, p):
    """Binomial upper-tail numerator on denominator G**n, using exact integers."""
    other = G - p
    mass = comb(n, k) * p**k * other ** (n - k)
    total = mass
    for i in range(k, n):
        mass, remainder = divmod(mass * (n - i) * p, (i + 1) * other)
        require(remainder == 0, "integer mass recurrence")
        total += mass
    return total


@cache
def reference_tail_ok(k, n, p, alpha):
    # Use the same endpoint convention as a Clopper–Pearson lower interval.
    if p == 0:
        return True
    if k == 0 or p == G:
        return False
    scale = G**n
    if k <= n - k:
        total = scale - binomial_sum(n - k + 1, n, G - p)
    else:
        total = binomial_sum(k, n, p)
    return total * alpha.denominator <= scale * alpha.numerator


def canonical_lower(k, n, proposal, alpha, check):
    """Pin a quantile proposal to the greatest admissible grid point."""
    while not check(k, n, proposal, alpha):
        proposal -= 1
    while proposal < G and check(k, n, proposal + 1, alpha):
        proposal += 1
    return proposal


@cache
def band_table(n, mode):
    if mode == AXIOM:
        proposal, _ = intervals(np.arange(n + 1), n, AXIOM_TAIL, True)
        lowers = [
            canonical_lower(k, n, int(lo), AXIOM_TAIL, tail_ok) for k, lo in enumerate(proposal)
        ]
        # The binary complement has exactly the reflected limits, so its
        # intersection yields the same canonical interval for outcome zero.
        return tuple((lo, G - lowers[n - k]) for k, lo in enumerate(lowers))

    require(mode == REFERENCE, "unknown method")
    table = []
    for k in range(n + 1):
        proposed = binomtest(k, n).proportion_ci(
            confidence_level=float(1 - ALPHA / 3), method="exact"
        )
        lo = canonical_lower(k, n, int(proposed.low * G), REFERENCE_TAIL, reference_tail_ok)
        complement = canonical_lower(
            n - k, n, int((1 - proposed.high) * G), REFERENCE_TAIL, reference_tail_ok
        )
        table.append((lo, G - complement))
    return tuple(table)


def project(q, a, b):
    """Solve the two half-line constraints in x=P(true state 0)."""
    left, right = F(0), F(1)
    for slope, offset in ((a[0] - b[0], q[1] - b[0]), (b[1] - a[1], b[1] - q[0])):
        if slope > 0:
            right = min(right, F(offset, slope))
        elif slope < 0:
            left = max(left, F(offset, slope))
        elif offset < 0:
            return None
    return (left, right) if left <= right else None


def contains(outer, inner):
    return inner is None or (outer is not None and outer[0] <= inner[0] <= inner[1] <= outer[1])


def decision(interval):
    if interval is not None:
        if interval[0] > THRESHOLD:
            return 1
        if interval[1] <= THRESHOLD:
            return -1
    return 0


def covers(interval, truth):
    return interval is not None and interval[0] <= truth <= interval[1]


def near(interval, point, tolerance):
    return interval is not None and any(abs(endpoint - point) <= tolerance for endpoint in interval)


def width_ticks(interval):
    width = F(1) if interval is None else interval[1] - interval[0]
    return (2 * G * width.numerator + width.denominator) // (2 * width.denominator)


def paired_intervals(counts, sizes):
    """Compute both exact-grid intervals for one vector of shared success counts."""
    return tuple(
        project(*(band_table(n, mode)[int(k)] for k, n in zip(counts, sizes, strict=True)))
        for mode in MODES
    )
