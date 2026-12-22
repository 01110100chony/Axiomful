"""Fixed-cost paired count laws for the interleaved challenge study."""

from fractions import Fraction as F
from functools import cache
import hashlib
import json
from pathlib import Path

import numpy as np

from axiom.boxes import intervals
from axiom_portable.challenge import G, PROBE, SOURCE
from experiments.challenge.design import analyze, edges, ratios

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
FROZEN = "bb73948074ce9e23a3abce02fcae2124a9bbe5b30f5c23e5e0ea03ccb51ba2cd"
ROLES = tuple(P["roles"])
TOTALS = np.array(P["totals"], dtype=np.int64)
N = P["replicates_per_cell_per_seed"]
LENGTH = 320
SPLIT, MIXED = "split", "interleaved"
UNSAFE, WITHHOLD = "interleaved_ignore_missing", "interleaved_withhold"
IDENTITY = ("clean", 55), ("cue_100", 50)
DECISION, MISS, EMPTY, CAP, STATUS = range(5)
ANALYZED, REJECTED, WITHHELD = range(3)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def frozen_hash():
    return hashlib.sha256(
        b"".join(
            (HERE / name).read_bytes().replace(b"\r\n", b"\n")
            for name in ("PROTOCOL.md", "protocol.json")
        )
    ).hexdigest()


def profiles():
    for entry in P["profiles"]:
        profile = P["stress_base"] | entry if "stress" in entry else entry.copy()
        if profile.get("stress") == "suppression":
            profile["copy"] = P["suppression_copy"]
        yield profile


def probability(profile, field):
    return tuple(F(value, 100) for value in profile[field])


def rates(profile, x, arm):
    a, b = probability(profile, "visible")
    u, v = probability(profile, "ordinary")
    rc, rd = probability(profile, "route")
    sc, sd, sp = probability(profile, "copy")
    q = x * u + (1 - x) * v
    ordinary = (q, a, b, (1 - rc) * u + rc * a, (1 - rd) * v + rd * b)
    stress = profile.get("stress")
    if stress == "phase":
        fraction = F(0) if arm == SPLIT else 1 - F(profile["cue"], 100)
    else:
        fraction = F(stress != "deferred")
    return (
        *ordinary,
        F(1, 2) + rc * fraction * (sc - F(1, 2)),
        F(1, 2) + rd * fraction * (sd - F(1, 2)),
        sp,
    )


def stream(seed, index, profile, x, n):
    if (profile["id"], x) == IDENTITY[1]:
        index = next(i for i, item in enumerate(P["profiles"]) if item["id"] == IDENTITY[0][0])
        x = IDENTITY[0][1]
    bitgen = np.random.PCG64DXSM(np.random.SeedSequence([seed, index, x]))
    return (bitgen.random_raw((n, 10)) >> 11).astype(np.int64)


def binomial(size, rate, uniforms):
    ticks = rate * 10000
    require(ticks.denominator == 1, "count probability must be on the 1/10000 grid")
    return np.searchsorted(edges(int(size), int(ticks)), uniforms, side="right")


def sample(profile, x, arm, uniforms):
    """Return observed successes and observed totals, both in final-role order."""
    law = rates(profile, F(x, 100), arm)
    hits = np.column_stack(
        [binomial(size, p, word) for size, p, word in zip(TOTALS, law, uniforms.T[:8], strict=True)]
    )
    totals = np.broadcast_to(TOTALS, hits.shape).copy()
    drop = F(profile.get("drop_match", 0), 100)
    if drop:
        for role, word in zip((5, 6), uniforms.T[8:], strict=True):
            for count in np.unique(hits[:, role]):
                rows = hits[:, role] == count
                missing = binomial(count, drop, word[rows])
                hits[rows, role] -= missing
                totals[rows, role] -= missing
    return hits, totals


@cache
def band_table(size, tail):
    counts = np.arange(size + 1)
    return np.column_stack(intervals(counts, size, tail, True))


def source_bands(hits):
    return [
        band_table(int(size), tail)[observed].T
        for size, tail, observed in zip(TOTALS[:5], SOURCE, hits.T[:5], strict=True)
    ]


def tag_limits(hits, totals, *, complete_case):
    limits = []
    for i, (observed, size, tail) in enumerate(zip(hits.T, totals.T, PROBE, strict=True)):
        side = int(i < 2)
        if complete_case:
            # Compute only observed (k, n) pairs in this deliberately misspecified arm.
            pairs, inverse = np.unique(
                np.column_stack([observed, size]), axis=0, return_inverse=True
            )
            lo, hi = intervals(pairs[:, 0], pairs[:, 1], tail, True)
            endpoint = (hi if side else lo)[inverse]
        else:
            endpoint = band_table(LENGTH, tail)[observed, side]
        limits.append(endpoint)
    return limits


def evaluate(hits, totals, x, arm):
    """Apply the strict fixed-design rule or the suppression-only comparison rule."""
    require(
        hits.shape == totals.shape
        and hits.ndim == 2
        and hits.shape[1] == len(ROLES)
        and np.all((0 <= hits) & (hits <= totals) & (totals <= TOTALS)),
        "invalid observed counts",
    )
    complete = np.all(totals == TOTALS, axis=1)
    out = np.zeros((len(hits), 5), dtype=np.int64)
    out[:, CAP] = -1
    out[:, STATUS] = REJECTED
    if arm == WITHHOLD:
        out[complete, STATUS] = WITHHELD
        return out
    valid = complete
    if arm == UNSAFE:
        valid = np.all(totals[:, :5] == TOTALS[:5], axis=1) & np.all(totals[:, 5:] > 0, axis=1)
    if np.any(valid):
        limits = tag_limits(hits[valid, 5:], totals[valid, 5:], complete_case=arm == UNSAFE)
        cap = ratios(*limits, G)
        out[valid, :STATUS] = np.column_stack(analyze(source_bands(hits[valid]), x, cap))
        out[valid, STATUS] = ANALYZED
    return out


def digest(*arrays):
    return hashlib.sha256(np.column_stack(arrays).astype("<i2").tobytes()).hexdigest()
