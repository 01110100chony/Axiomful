"""Paired, fixed-cost prefix simulation with exact integer CDF cuts."""

from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import numpy as np

from axiom_portable.verify import GRID
from experiments.temporal.design import require, cp_table

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
N = P["replicates"]
SPLITS = P["per_role"]
TICKS = P["tails_per_1000"]
BINS = 1 << 53
FROZEN = "47eebd04e792ab76b97b328637b70741426d5e181aa55aa1c885939142009334"


def digest():
    return hashlib.sha256(
        b"".join(
            (HERE / f).read_bytes().replace(b"\r\n", b"\n")
            for f in ("PROTOCOL.md", "protocol.json")
        )
    ).hexdigest()


def sizes(n):
    cycles, rem = divmod(P["total"] - 3 * n, 10)
    require(not rem and n in [0, *SPLITS], "unknown split")
    return [6 * cycles] + [cycles] * 4 + ([n] * 3 if n else [])


def keys(n):
    return [(m, k, 1000 if n else 800) for m, k in zip(sizes(n), TICKS)]


def table_id(key):
    return "_".join(map(str, key))


def tables():
    return {
        table_id(key): cp_table(key[0], F(*key[1:]))
        for key in sorted({key for n in [0, *SPLITS] for key in keys(n)})
    }


def rates(profile, x):
    a, b = profile["visible"]
    u, v = profile["source"]
    r, s = profile["operating"]
    f, g, h = profile["copy"]
    j, k = profile["probe"]
    return [
        x * u + (100 - x) * v,
        100 * a,
        100 * b,
        (100 - r) * u + r * a,
        (100 - s) * v + s * b,
        5000 + j * (f - 50),
        5000 + k * (g - 50),
        100 * h,
    ]


def supported(profile):
    return all(
        r <= h and s >= profile["copy"][2]
        for r, h, s in zip(profile["operating"], profile["probe"], profile["copy"][:2], strict=True)
    )


@lru_cache(None)
def edges(n, rate):
    p = F(rate, 10000)
    a, b = p.numerator, p.denominator - p.numerator
    if b == 0:
        return np.zeros(n, dtype=np.int64)
    mass = b**n
    total = (a + b) ** n
    subtotal = 0
    cuts = []
    for k in range(n):
        subtotal += mass
        cuts.append((subtotal << 53) // total)
        mass = mass * (n - k) * a // ((k + 1) * b)
    require(subtotal + mass == total, "mass sum")
    return np.array(cuts, dtype=np.int64)


def sample(pid, x):
    rate = rates(P["profiles"][pid], x)
    rng = np.random.Generator(np.random.PCG64DXSM(np.random.SeedSequence([P["seed"], pid, x])))
    raw = rng.integers(BINS, size=(N, 29), dtype=np.int64)
    chunks = []
    src, tag = {}, {}
    col = 0
    for lengths, probs, store in [([*reversed(SPLITS), 0], rate[:5], src), (SPLITS, rate[5:], tag)]:
        prev = [0] * len(probs)
        current = np.zeros((N, len(probs)), dtype=np.int64)
        for n in lengths:
            totals = sizes(n)[:5] if store is src else [n] * 3
            chunk = np.column_stack(
                [
                    np.searchsorted(edges(t - b, p), raw[:, col + j], side="right")
                    for j, (t, b, p) in enumerate(zip(totals, prev, probs, strict=True))
                ]
            )
            chunks.append(chunk)
            col += len(probs)
            current = current + chunk
            store[n] = current
            prev = totals
    require(col == 29, "draw count")
    stream = np.column_stack(chunks).astype("<u2")
    return (
        src,
        tag,
        dict(sha256=hashlib.sha256(stream.tobytes()).hexdigest(), counts=stream[[0, -1]].tolist()),
    )


def bounds(n, counts, t):
    return [t[table_id(key)][c].T for key, c in zip(keys(n), counts.T)]


def ratios(uc, ud, low, scale, *, plugin=False):
    denominator = 2 * low - scale
    weak = denominator <= 0
    if not plugin:
        weak |= (2 * uc < scale) | (2 * ud < scale)
    safe = np.maximum(denominator, 1)
    value = (1000 * (2 * np.maximum(uc, ud) - scale) + safe - 1) // safe
    return np.where(weak, 1000, np.clip(value, 0, 1000))


def analyze(bands, x, cap):
    # All products including the truth comparison are below 2*10^15.
    (ql, qu), a, b, c, d = bands
    full = cap == 1000
    scale = np.maximum(1000 - cap, 1)

    def expand(hidden, visible):
        lower, h = hidden
        u, v = visible
        lo = np.maximum(0, np.minimum(scale * lower, 1000 * lower - cap * v))
        hi = np.minimum(scale * GRID, np.maximum(scale * h, 1000 * h - cap * u))
        return np.where(full, np.where(lower <= v, 0, lower), lo), np.where(
            full, np.where(u <= h, GRID, h), hi
        )

    cl, cu = expand(c, a)
    dl, du = expand(d, b)
    empty = (np.minimum(cl, dl) > scale * qu) | (np.maximum(cu, du) < scale * ql)
    above = np.zeros_like(empty)
    below = np.zeros_like(empty)
    miss = np.zeros_like(empty)
    for slope, rhs in [(cl - dl, scale * qu - dl), (du - cu, du - scale * ql)]:
        above |= (slope < 0) & (2 * rhs < slope)
        below |= (slope > 0) & (2 * rhs <= slope)
        miss |= slope * x > 100 * rhs
    require(not np.any(above & below & ~empty), "contradictory decision")
    dec = np.where(empty, 0, above.astype(int) - below.astype(int))
    return dec, miss, empty, cap


def arms(src, tag, t, x, r):
    b = bounds(0, src[0], t)
    result = {}
    for arm, k in [("full", 1000), ("fixed", 250), ("oracle", r)]:
        result[arm] = analyze(b, x, np.full(N, k, dtype=np.int64))
    for n in SPLITS:
        box = bounds(n, np.column_stack([src[n], tag[n]]), t)
        if n == P["primary"]:
            result["plugin"] = analyze(box[:5], x, ratios(*tag[n].T, n, plugin=True))
        result[str(n)] = analyze(box[:5], x, ratios(box[5][1], box[6][1], box[7][0], GRID))
    return result
