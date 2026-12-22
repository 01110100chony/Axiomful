"""Paired 512-cycle paths and exact integer classifications for six external caps."""

from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import numpy as np
from axiom_portable.verify import GRID
from experiments.temporal.design import cp_table, require
from experiments.sequential.design import BINS, evaluate
from experiments.blind.design import UNIT, breaches, cdf

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
N, R = P["cycles"], P["replicates"]
CAPS = P["caps_percent"]
SIZES = (3072, 512, 512, 512, 512)
TICKS = P["per_tail_800"]


def digest():
    return hashlib.sha256(
        b"".join(
            (HERE / f).read_bytes().replace(b"\r\n", b"\n")
            for f in ("PROTOCOL.md", "protocol.json")
        )
    ).hexdigest()


def tables():
    return {str(k): cp_table(n, F(k, 800)) for n, k in sorted(set(zip(SIZES, TICKS, strict=True)))}


def rates(profile, x):
    a, b = profile["visible"]
    u, v = profile["source_path"]
    r, s = profile["recognition"]
    return [
        10000 * k
        for k in [
            x * u + (100 - x) * v,
            100 * a,
            100 * b,
            (100 - r) * u + r * a,
            (100 - s) * v + s * b,
        ]
    ]


def generate(pid, x, size=R):
    rates0 = rates(P["profiles"][pid], x)
    edges = cdf(rates0[0])
    cuts = [k * BINS // UNIT for k in rates0[1:]]
    rng = np.random.Generator(np.random.PCG64DXSM(np.random.SeedSequence([P["seed"], pid, x])))
    paths = np.empty((size, N, 5), dtype=np.int8)
    for start in range(0, size, P["batch"]):
        block = paths[start : start + P["batch"]]
        draws = rng.integers(BINS, size=block.shape, dtype=np.int64)
        block[:, :, 0] = np.searchsorted(edges, draws[:, :, 0], side="right")
        block[:, :, 1:] = draws[:, :, 1:] < cuts
    return paths


def baseline(paths):
    q, a, b, c, d = paths.transpose(2, 0, 1)
    first, _, _, fallbacks = evaluate(q - 3 * (c + d))
    blocked = np.empty(len(paths), dtype=bool)
    for start in range(0, len(paths), P["batch"]):
        span = slice(start, start + P["batch"])
        blocked[span] = (breaches(c[span] - a[span]) | breaches(d[span] - b[span])).any(axis=1)
    return np.where(blocked, 0, first), blocked, fallbacks


def bands(counts, t):
    return [
        np.asarray(t[str(k)], dtype=np.int64)[vec].T for k, vec in zip(TICKS, counts.T, strict=True)
    ]


def latent(hidden, visible, k):
    hl, hu = hidden
    vl, vu = visible
    if k == 100:
        return np.where(hl <= vu, 0, hl), np.where(hu >= vl, GRID, hu)
    scale = 100 - k
    return (
        np.maximum(0, np.minimum(scale * hl, 100 * hl - k * vu)),
        np.minimum(scale * GRID, np.maximum(scale * hu, 100 * hu - k * vl)),
    )


def estimate(b, x, k):
    (ql, qu), a, bb, c, d = b
    scale = max(100 - k, 1)
    cl, cu = latent(c, a, k)
    dl, du = latent(d, bb, k)
    # All endpoint comparisons have magnitude at most 2*100*100*GRID.
    empty = (np.minimum(cl, dl) > scale * qu) | (np.maximum(cu, du) < scale * ql)
    above = np.zeros_like(empty)
    below = np.zeros_like(empty)
    miss = np.zeros_like(empty)
    for slope, rhs in [(cl - dl, scale * qu - dl), (du - cu, du - scale * ql)]:
        above |= (slope < 0) & (2 * rhs < slope)
        below |= (slope > 0) & (2 * rhs <= slope)
        miss |= slope * x > 100 * rhs
    require(not np.any(above & below & ~empty), "conflict")
    dec = np.where(empty, 0, above.astype(np.int8) - below.astype(np.int8))
    return dec, miss, empty, (cl, cu, dl, du), scale


def compare(paths, x, t):
    counts = paths.sum(axis=1, dtype=np.int64)
    base, blocked, fb = baseline(paths)
    b = bands(counts, t)
    results = {}
    previous = None
    for k in CAPS:
        dec, miss, empty, ends, scale = estimate(b, x, k)
        if previous is not None:
            earlier, old_scale, oldmiss, oldempty = previous
            for j, (old, new) in enumerate(zip(earlier, ends, strict=True)):
                change = new * old_scale - old * scale
                require(np.all(change >= 0 if j % 2 else change <= 0), "interval nesting")
            require(not np.any((~oldmiss & miss) | (~oldempty & empty)), "set inclusion")
        results[k] = (dec, miss, empty)
        previous = ends, scale, miss, empty
    return counts, base, blocked, fb, results
