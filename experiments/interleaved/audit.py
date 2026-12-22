"""Scalar rational checks and a separate event-level interleaved emulator."""

from fractions import Fraction as F
import hashlib
import json
from math import ceil
from typing import NamedTuple

import numpy as np

from axiom.boxes import intervals
from axiom_portable.challenge import G, PROBE, SOURCE
from axiom_portable.recognition import decide, project
from axiom_portable.verify import check_box, tail_ok
from .design import (
    ANALYZED,
    REJECTED,
    WITHHELD,
    P,
    ROLES,
    TOTALS,
    UNSAFE,
    WITHHOLD,
    require,
)


def rational_outcome(hits, totals, x, arm):
    hits = list(map(int, hits))
    totals = list(map(int, totals))
    full = totals == TOTALS.tolist()
    if arm == WITHHOLD:
        return (0, 0, 0, -1, WITHHELD if full else REJECTED)
    if not full and (arm != UNSAFE or totals[:5] != TOTALS[:5].tolist() or not all(totals[5:])):
        return (0, 0, 0, -1, REJECTED)
    bands = []
    for count, size, tail in zip(hits, totals, SOURCE + PROBE, strict=True):
        lo, hi = intervals(np.array([count]), size, tail, True)
        bands.append([int(lo[0]), int(hi[0])])
    for count, size, (lo, hi), tail in zip(hits[:5], totals[:5], bands[:5], SOURCE, strict=True):
        check_box(count, size, lo, hi, tail)
    uc, ud, lp = (bands[5][1], bands[6][1], bands[7][0])
    for count, size, endpoint, tail in zip(
        [totals[5] - hits[5], totals[6] - hits[6], hits[7]],
        totals[5:],
        [G - uc, G - ud, lp],
        PROBE,
        strict=True,
    ):
        require(tail_ok(count, size, endpoint, tail), "rational tag tail")
    cap = F(1)
    if F(lp, G) > F(1, 2) and F(min(uc, ud), G) >= F(1, 2):
        ratio = (F(max(uc, ud), G) - F(1, 2)) / (F(lp, G) - F(1, 2))
        cap = min(F(1), F(ceil(1000 * ratio), 1000))
    interval = project(bands[:5], cap)
    verdict = {"above": 1, "at_or_below": -1, "inconclusive": 0}[decide(interval)]
    excluded = interval is None or not interval[0] <= F(x, 100) <= interval[1]
    return (verdict, int(excluded), int(interval is None), int(1000 * cap), ANALYZED)


class Event(NamedTuple):
    role: str
    precursor: str
    committed_visible: bool
    actual_visible: bool
    tag: int | None
    readout: int
    retained: bool


def event_trace(profile, index, x=50):
    """Use percent draws at event level, separately from the aggregate sampler."""
    rng = np.random.Generator(
        np.random.PCG64DXSM(np.random.SeedSequence([P["event_seed"], index, x]))
    )
    order = rng.permutation(np.repeat(ROLES, TOTALS)).tolist()

    def draw(percent):
        return bool(rng.integers(100) < percent)

    for role in order:
        precursor = {"TC": "C", "TD": "D"}.get(role, role)
        if role == "P":
            precursor = "C" if draw(50) else "D"
        if precursor in ("C", "D"):
            side = int(precursor == "D")
            cue = role in ("TC", "TD") and draw(profile.get("cue", 0))
            committed = draw(profile["route"][side]) and not cue
        else:
            side = int(role == "B" or (role == "Q" and not draw(x)))
            committed = role in ("A", "B")

        if role in ("TC", "TD", "P"):
            tag = int(rng.integers(2))
            actual = role == "P" or (committed and profile.get("stress") != "deferred")
            faithful = profile["copy"][2 if role == "P" else side]
            readout = (tag if draw(faithful) else 1 - tag) if actual else int(rng.integers(2))
            retained = role == "P" or tag != readout or not draw(profile.get("drop_match", 0))
        else:
            tag = None
            actual = committed
            readout = int(not draw(profile["visible" if actual else "ordinary"][side]))
            retained = True
        yield Event(role, precursor, committed, actual, tag, readout, retained)


def event_snapshot(profile, index):
    events = list(event_trace(profile, index))
    hits = dict.fromkeys(ROLES, 0)
    totals = dict.fromkeys(ROLES, 0)
    planned = dict.fromkeys(ROLES, 0)
    for row in events:
        planned[row.role] += 1
        if row.retained:
            totals[row.role] += 1
            hits[row.role] += int(row.readout == (row.tag if row.tag is not None else 0))
    require(list(planned.values()) == TOTALS.tolist(), "event emulator role totals")
    return {
        "sha256": hashlib.sha256(json.dumps(events, separators=(",", ":")).encode()).hexdigest(),
        "observed_successes": list(hits.values()),
        "observed_totals": list(totals.values()),
    }
