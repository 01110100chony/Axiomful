"""Exchangeable slots within each cycle. Couple the two designs by shared uniforms."""

from functools import lru_cache
import hashlib
import json
from math import comb
from pathlib import Path

import numpy as np
from experiments.sequential.design import BINS, evaluate, require

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
N, R = P["cycles"], P["replicates"]
UNIT = 10**8


def digest():
    return hashlib.sha256(
        b"".join(
            (HERE / f).read_bytes().replace(b"\r\n", b"\n")
            for f in ("PROTOCOL.md", "protocol.json")
        )
    ).hexdigest()


def probabilities(profile, x, epoch):
    a, b = profile["baseline"]
    delta = profile["replacement"]
    recognized = profile["recognition"]
    common = profile.get("epochs", [0] * 4)[epoch]
    require(not (common and delta), "overlapping mechanisms")

    def readout(state, pct):
        # State and replacement probabilities on a 100 and 10000 grid, respectively.
        effective = state * (10000 - abs(pct)) + 100 * max(pct, 0)
        return b * 10**6 + (a - b) * effective

    return (
        readout(x, 100 * (common + delta)),
        readout(100, 100 * common),
        readout(0, 100 * common),
        readout(100, 100 * common + (100 - recognized) * delta),
        readout(0, 100 * common + (100 - recognized) * delta),
    )


@lru_cache(maxsize=256)
def cdf(q):
    nums = [comb(6, k) * q**k * (UNIT - q) ** (6 - k) for k in range(7)]
    require(sum(nums) == UNIT**6, "Q distribution")
    return np.array([BINS * sum(nums[:j]) // UNIT**6 for j in range(1, 7)], dtype=np.int64)


def paths(pid, x, size=R):
    rng = np.random.Generator(np.random.PCG64DXSM(np.random.SeedSequence([P["seed"], pid, x])))
    profile = P["profiles"][pid]
    laws = [probabilities(profile, x, e) for e in range(4)]
    out = np.empty((size, N, 6), dtype=np.int8)
    for start in range(0, size, P["batch"]):
        block = out[start : start + P["batch"]]
        u = rng.integers(BINS, size=(len(block), N, 5), dtype=np.int64)
        for e, law in enumerate(laws):
            cols = slice(128 * e, 128 * (e + 1))
            draws = u[:, cols]
            dst = block[:, cols]
            dst[:, :, 0] = np.searchsorted(cdf(law[0]), draws[:, :, 0], side="right")
            q, *rest = [prob * BINS // UNIT for prob in law]
            dst[:, :, 1:5] = draws[:, :, 1:] < rest
            dst[:, :, 5] = (draws[:, :, 3:] < q).sum(axis=2)
    return out


@lru_cache(maxsize=1)
def minimum_favorable():
    # With m discordances and k favorable ones the product equals 3^k/2^m.
    k = 0
    limits = []
    for m in range(N + 1):
        while 3**k < 80 * 2**m:
            k += 1
        limits.append(k)
    return np.array(limits, dtype=np.int16)


def breaches(diff):
    pos = np.cumsum(diff > 0, axis=1, dtype=np.int16)
    neg = np.cumsum(diff < 0, axis=1, dtype=np.int16)
    return np.maximum(pos, neg) >= minimum_favorable()[pos + neg]


def alarms(data):
    when = np.empty(len(data), dtype=np.int32)
    for start in range(0, len(data), P["batch"]):
        span = slice(start, start + P["batch"])
        _, a, b, c, d, _ = data[span].transpose(2, 0, 1)
        hit = breaches(c - a) | breaches(d - b)
        when[span] = np.where(hit.any(axis=1), hit.argmax(axis=1) + 1, 0)
    return when


def compare(data):
    q, a, b, c, d, extra = data.transpose(2, 0, 1)
    first, fixed, base_cycles, fb1 = evaluate(q + extra - 4 * (a + b))
    candidate, _, candidate_cycles, fb2 = evaluate(q - 3 * (c + d))
    alarm = alarms(data)
    audited = np.where(alarm == 0, candidate, 0)
    return dict(
        first=first,
        fixed=fixed,
        audited=audited,
        candidate=candidate,
        first_cycles=base_cycles,
        candidate_cycles=candidate_cycles,
        alarm=alarm,
    ), fb1 + fb2
