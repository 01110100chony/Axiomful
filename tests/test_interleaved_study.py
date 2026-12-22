"""Checks for the frozen synthetic interleaving comparison."""

from collections import Counter
from fractions import Fraction as F
import json

import numpy as np
import pytest

from experiments.interleaved import audit, design as d, run

PROFILES = {p["id"]: (i, p) for i, p in enumerate(d.profiles())}


def sample(name, x, arm, n=32):
    i, profile = PROFILES[name]
    return d.sample(profile, x, arm, d.stream(d.P["seeds"][0], i, profile, x, n))


def test_frozen_budget_and_identity():
    assert d.frozen_hash() == d.FROZEN
    assert tuple(d.TOTALS) == (2496, 416, 416, 416, 416, 320, 320, 320)
    assert sum(d.TOTALS) == d.P["total"] == 5120
    for i, profile in PROFILES.values():
        if "stress" not in profile:
            raw = d.stream(d.P["seeds"][0], i, profile, 50, 32)
            left = d.sample(profile, 50, d.SPLIT, raw)
            right = d.sample(profile, 50, d.MIXED, raw)
            np.testing.assert_array_equal(left, right)
    for arm in (d.SPLIT, d.MIXED):
        left = sample("clean", 55, arm)
        right = sample("cue_100", 50, arm)
        np.testing.assert_array_equal(left, right)
        assert np.any(d.evaluate(*left, 55, arm)[:, d.DECISION] == 1)
        np.testing.assert_array_equal(
            d.evaluate(*left, 55, arm)[:, d.DECISION], d.evaluate(*right, 50, arm)[:, d.DECISION]
        )


@pytest.mark.parametrize(
    ("name", "match"),
    [
        ("phase_aware", F(1)),
        ("cue_25", F(7, 8)),
        ("cue_50", F(3, 4)),
        ("cue_75", F(5, 8)),
        ("cue_100", F(1, 2)),
        ("deferred", F(1, 2)),
    ],
)
def test_hidden_probe_marginals(name, match):
    _, profile = PROFILES[name]
    split = d.rates(profile, F(1, 2), d.SPLIT)
    mixed = d.rates(profile, F(1, 2), d.MIXED)
    assert split[:5] == mixed[:5] == (F(11, 20), F(1), F(0), F(1), F(0))
    assert split[5:] == (F(1, 2), F(1, 2), F(1))
    assert mixed[5:] == (match, match, F(1))


@pytest.mark.parametrize("role", range(len(d.ROLES)))
def test_strict_rejects_every_role_omission(role):
    totals = d.TOTALS.copy().reshape(1, -1)
    hits = np.zeros_like(totals)
    totals[0, role] -= 1
    for arm in (d.SPLIT, d.MIXED, d.WITHHOLD):
        outcome = d.evaluate(hits, totals, 50, arm)[0]
        assert tuple(outcome) == (0, 0, 0, -1, d.REJECTED)
    if role < 5:
        assert d.evaluate(hits, totals, 50, d.UNSAFE)[0, d.STATUS] == d.REJECTED


def test_selective_omission_and_rational_checker():
    hits, totals = sample("suppression", 50, d.MIXED)
    assert np.all(totals[:, :5] == d.TOTALS[:5])
    assert np.all(totals[:, 5:7] < d.LENGTH)
    assert np.all(d.evaluate(hits, totals, 50, d.MIXED)[:, d.STATUS] == d.REJECTED)
    unsafe = d.evaluate(hits, totals, 50, d.UNSAFE)
    assert np.all(unsafe[:, d.STATUS] == d.ANALYZED)
    for i, outcome in enumerate(unsafe):
        assert tuple(outcome) == audit.rational_outcome(hits[i], totals[i], 50, d.UNSAFE)


def test_event_trace_realizes_precursors_and_silent_breach():
    i, profile = PROFILES["deferred"]
    events = list(audit.event_trace(profile, i))
    assert Counter(row.role for row in events) == dict(zip(d.ROLES, d.TOTALS, strict=True))
    assert {row.precursor for row in events if row.role == "P"} == {"C", "D"}
    for row in events:
        assert row.retained
        if row.role in ("TC", "TD"):
            assert row.role == "T" + row.precursor
            assert row.committed_visible and not row.actual_visible
            assert row.tag in (0, 1)
        elif row.role == "P":
            assert row.actual_visible and row.tag in (0, 1) and row.readout == row.tag
        else:
            assert row.tag is None
    i, profile = PROFILES["suppression"]
    missing = [row for row in audit.event_trace(profile, i) if not row.retained]
    assert missing and all(row.role in ("TC", "TD") and row.tag == row.readout for row in missing)


def test_saved_replication_metadata():
    summary = json.loads((run.OUTPUT / "summary.json").read_bytes())
    assert summary["protocol_sha256"] == d.FROZEN
    assert [r["seed"] for r in summary["replications"]] == d.P["seeds"]
    assert summary["paired_runs"] == len(d.P["seeds"]) * summary["cells_per_seed"] * d.N
    assert summary["rational_checks"] == summary["arm_rows"] * len(d.P["rational_rows"])
    assert 2 * summary["mc_family_event_rates"] * F(summary["mc_alpha_per_tail"]) == F("1/100")
