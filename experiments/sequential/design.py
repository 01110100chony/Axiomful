"""History-dependent score generator and certified first-passage comparisons."""

from functools import lru_cache
import hashlib
import json
from math import prod
from pathlib import Path

import numpy as np
from experiments.temporal.design import SCORE, UNIT, cycle_law, rates, require

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
R, N = P["replicates"], P["cycles"]
DEN, CUT = P["factor_denominator"], P["cut"]
SCALE = 2**18
BINS = 2**53


def digest():
    return hashlib.sha256(
        b"".join(
            (HERE / f).read_bytes().replace(b"\r\n", b"\n")
            for f in ("PROTOCOL.md", "protocol.json")
        )
    ).hexdigest()


def probabilities(profile, x, regime):
    if "main_only_percent" in profile:
        change = profile["main_only_percent"]
        # A detector that sees the current labels modifies only unknowns.
        q = 100 * ((100 - change) * x + 100 * change)
        return ((q, UNIT, 0),) * 10
    return rates(profile, x, regime)


@lru_cache(maxsize=128)
def cutpoints(probs):
    nums, total = cycle_law(probs, False)
    counts = [0] * 17
    for s, w in zip(SCORE.tolist(), nums, strict=True):
        counts[s + 8] += w
    return np.array([sum(counts[:i]) * BINS // total for i in range(1, 17)], dtype=np.int64)


def generate(pid, x, size=R):
    profile = P["profiles"][pid]
    rng = np.random.Generator(np.random.PCG64DXSM(np.random.SeedSequence([P["seed"], pid, x])))
    out = np.empty((size, N), dtype=np.int8)
    feedback = profile["id"] == "feedback"
    rules = [cutpoints(probabilities(profile, x, j)) for j in range(2 if feedback else 4)]
    for start in range(0, size, P["batch"]):
        block = out[start : start + P["batch"]]
        u = rng.integers(BINS, size=block.shape, dtype=np.int64)
        if feedback:
            negative, positive = [
                np.searchsorted(r, u, side="right").astype(np.int8) - 8 for r in rules
            ]
            block[:, 0] = negative[:, 0]
            for i in range(1, N):
                block[:, i] = np.where(block[:, i - 1] > 0, positive[:, i], negative[:, i])
        else:
            for j, rule in enumerate(rules):
                cols = slice(j * 128, (j + 1) * 128)
                block[:, cols] = np.searchsorted(rule, u[:, cols], side="right") - 8
    return out


@lru_cache(maxsize=32)
def log_floor(v):
    return (v**SCALE).bit_length() - 1


def exact(row, direction):
    counts = np.bincount(row + 8, minlength=17)
    return prod(
        (DEN + direction * (i - 8)) ** int(k) for i, k in enumerate(counts)
    ) >= CUT * DEN ** len(row)


def hits(scores, direction):
    # Each prefix log lies in [lower,lower+t). Ambiguities use the full product.
    require(direction in (-1, 1), "direction")
    table = np.array(
        [log_floor(DEN + direction * i) - log_floor(DEN) for i in range(-8, 9)], dtype=np.int32
    )
    require(N * max(abs(int(v)) for v in table) + N < 2**31, "prefix overflow")
    lower = np.cumsum(table[scores + 8], axis=1, dtype=np.int32)
    mark = log_floor(CUT)
    passed = lower > mark
    unclear = (~passed) & (lower + np.arange(1, N + 1, dtype=np.int32) > mark)
    indices = np.nonzero(unclear)
    for i, j in zip(*indices, strict=True):
        passed[i, j] = exact(scores[i, : j + 1], direction)
    return passed, len(indices[0])


def evaluate(paths):
    require(paths.ndim == 2 and paths.shape[1] == N and paths.dtype == np.int8, "path shape")
    require(np.all((paths >= -8) & (paths <= 8)), "score range")
    first, final, when = [np.empty(len(paths), dtype=np.int32) for _ in range(3)]
    fallbacks = 0
    for start in range(0, len(paths), P["batch"]):
        span = slice(start, start + P["batch"])
        pos, a = hits(paths[span], 1)
        neg, b = hits(paths[span], -1)
        require(not np.any(pos & neg), "opposite crossings at one time")
        labels = pos.astype(np.int8) - neg.astype(np.int8)
        seen = pos | neg
        idx = np.where(seen.any(axis=1), seen.argmax(axis=1), N - 1)
        first[span] = labels[np.arange(len(idx)), idx]
        final[span] = labels[:, -1]
        when[span] = idx + 1
        fallbacks += a + b
    return first, final, when, fallbacks
