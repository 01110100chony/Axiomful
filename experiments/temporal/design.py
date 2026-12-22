"""Exact finite cycle law and fast, certified decision comparisons."""

from fractions import Fraction as F
from functools import lru_cache
import hashlib
from itertools import permutations, product
import json
from pathlib import Path

import numpy as np
from axiom.boxes import intervals
from axiom_portable.verify import check_box
from axiom_portable.temporal import CYCLES, DEN, LIMIT, decide, numerators

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
OUTCOMES = tuple(product(range(9), range(2), range(2)))
COUNTS = np.array(OUTCOMES, dtype=np.int64)
SCORE = COUNTS @ np.array([1, -4, -4])
UNIT = 10**6
R = P["replicates"]
SCALE = 65536


def require(condition, why):
    if not condition:
        raise ValueError(why)


def digest():
    return hashlib.sha256(
        b"".join(
            (HERE / f).read_bytes().replace(b"\r\n", b"\n")
            for f in ("PROTOCOL.md", "protocol.json")
        )
    ).hexdigest()


def rates(profile, x, epoch):
    """Return integer numerators for the three roles at each slot."""
    a0, b0 = profile["baseline"]
    changes = profile.get("slot_percent") or [profile["epoch_percent"][epoch]] * 10
    probs = []
    for delta in changes:
        dest = a0 if delta > 0 else b0
        a, b = [(100 - abs(delta)) * p + abs(delta) * dest for p in [a0, b0]]
        probs.append((x * a + (100 - x) * b, 100 * a, 100 * b))
    return tuple(probs)


@lru_cache(maxsize=256)
def cycle_law(probs, locked):
    """Sum over possible ordered control positions. Conditional Q is Poisson-binomial."""
    assignments = [(0, 9)] if locked else list(permutations(range(10), 2))
    nums = [0] * 36
    for i, j in assignments:
        poly = [1]
        for k, (p, _, _) in enumerate(probs):
            if k not in (i, j):
                nxt = [0] * (len(poly) + 1)
                for t, v in enumerate(poly):
                    nxt[t] += v * (UNIT - p)
                    nxt[t + 1] += v * p
                poly = nxt
        a, b = probs[i][1], probs[j][2]
        for t, (q, r, s) in enumerate(OUTCOMES):
            nums[t] += poly[q] * (a if r else UNIT - a) * (b if s else UNIT - b)
    den = len(assignments) * UNIT**10
    require(sum(nums) == den and min(nums) >= 0, "cycle mass")
    return tuple(nums), den


def simulate_epoch(pid, x, epoch, locked):
    profile = P["profiles"][pid]
    key = [P["seed"], pid, x, epoch, int(locked)]
    rng = np.random.Generator(np.random.PCG64DXSM(np.random.SeedSequence(key)))
    nums, den = cycle_law(rates(profile, x, epoch), locked)
    return rng.multinomial(P["cycles_per_epoch"], [v / den for v in nums], size=R)


def cp_table(n, rate):
    lo, hi = intervals(np.arange(n + 1), n, rate, True)
    result = [[int(lv), int(hv)] for lv, hv in zip(lo, hi, strict=True)]
    for k, (lv, hv) in enumerate(result):
        check_box(k, n, lv, hv, rate)
    return result


def bands():
    return {
        str(n): cp_table(n, rate)
        for n, rate in [(4096, F(3, 200)), (512, F(1, 200)), (1024, F(3, 800)), (128, F(1, 800))]
    }


def project(counts, tables, n):
    """0 abstain, +1 above, -1 at or below, 2 incompatible or conflicting."""
    main = np.asarray(tables[str(n)], dtype=np.int64)
    ctrl = np.asarray(tables[str(n // 8)], dtype=np.int64)
    ql, qu = main[counts[:, 0]].T
    al, au = ctrl[counts[:, 1]].T
    bl, bu = ctrl[counts[:, 2]].T
    ordered = al > bu
    out = np.zeros(len(counts), dtype=np.int8)
    out[ordered & (2 * ql > au + bu)] = 1
    out[ordered & (2 * qu <= al + bl)] = -1
    out[ordered & ((qu < bl) | (ql > au))] = 2
    return out


def combine(votes):
    pos = (votes == 1).any(axis=0)
    neg = (votes == -1).any(axis=0)
    out = pos.astype(np.int8) - neg.astype(np.int8)
    out[(votes == 2).any(axis=0) | (pos & neg)] = 2
    return out


def score_histogram(row):
    h = [0] * 17
    for (q, a, b), n in zip(OUTCOMES, row, strict=True):
        h[q - 4 * (a + b) + 8] += int(n)
    return h


@lru_cache(maxsize=32)
def log_floor(v):
    # Exact floor of scale*log2(v), evaluated once for small positive integers.
    return (v**SCALE).bit_length() - 1


def product_rule(hist):
    require(np.all(hist >= 0) and np.all(hist.sum(axis=1) == CYCLES), "wrong cycle histogram")
    sign_table = np.array(
        [[log_floor(DEN + int(s) * sign) - log_floor(DEN) for sign in (1, -1)] for s in SCORE],
        dtype=np.int64,
    )
    floor = hist @ sign_table
    cutoff = log_floor(LIMIT)
    passed = floor > cutoff
    uncertain = ((floor <= cutoff) & (floor + CYCLES > cutoff)).any(axis=1)
    require(not np.any(passed.all(axis=1)), "product conflict")
    out = passed[:, 0].astype(np.int8) - passed[:, 1].astype(np.int8)
    code = {"above": 1, "at_or_below": -1, "inconclusive": 0}
    for i in np.flatnonzero(uncertain):
        out[i] = code[decide(*numerators(score_histogram(hist[i])))]
    return out, int(uncertain.sum())


def run_schedule(pid, x, locked, tables):
    pooled = np.zeros((R, 36), dtype=np.int64)
    epoch_votes = []
    probes = []
    digests = []
    cases = [0, 1, R // 2, R - 1]
    for epoch in range(4):
        hist = simulate_epoch(pid, x, epoch, locked)
        pooled += hist
        probes.append(hist[cases].tolist())
        digests.append(hashlib.sha256(hist.astype("<i8", copy=False).tobytes()).hexdigest())
        if not locked:
            epoch_votes.append(project(hist @ COUNTS, tables, 1024))
    out, fallback = product_rule(pooled)
    pool = project(pooled @ COUNTS, tables, 4096)
    decisions = {"product": out, "pool": pool}
    if not locked:
        decisions["epochs"] = combine(np.stack(epoch_votes))
    return decisions, dict(
        histograms=probes,
        sha256=digests,
        exact_fallbacks=fallback,
        decisions={name: vec[cases].tolist() for name, vec in decisions.items()},
    )
