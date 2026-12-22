"""Transition grid, exact directional geometry, time ordering and paired inference."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import permutations, product
from pathlib import Path

import numpy as np
import pytest

from axiom.adaptive import plan
from axiom_portable import verify as v
from experiments.transition import (
    audit,
    check,
    design as d,
    exact,
    lookup,
    simulate,
    summarize as u,
)

ROOT = Path(__file__).resolve().parents[1]


def test_matched_geometry_and_permutation():
    report = exact.matched()
    assert len(report) == 4 and sum(r["matches"] for r in report.values()) == 40
    for j in range(4):
        flat = d.scenario([5, j, 0, 1, 2])
        tilted = d.scenario([5, j, 1, 1, 2])
        assert flat[4] != tilted[4]
        for order in permutations(range(4)):
            rf, qf = d.population(flat[4], flat[-1], order)
            rt, qt = d.population(tilted[4], tilted[-1], order)
            assert qf == qt and rf != rt
            assert [row[3] for row in rf] == [row[3] for row in rt]


@pytest.mark.parametrize(
    "indices",
    [
        [0, 0, False, 0, 0],
        [9, 0, 0, 0, 0],
        [1, 2, -1, 0, 0],
        [0, 0, 0, 1, 5],
        [0, 0, 0, 3, 1],
        [0, 0, 0],
    ],
)
def test_reject_invalid_population_indices(indices):
    with pytest.raises(ValueError):
        d.scenario(indices)


def test_grid_dimensions_and_total_protection():
    assert len(d.labels()) * d.CFG["per_shard"] == 13500
    assert d.CFG["family"] == len(d.PANELS) * len(d.CFG["main"]) + len(d.PAIRS) == 33
    for i in range(9):
        n, k, *_ = d.scenario([i, 0, 0, 0, 0])
        assert n + k == 20480 and k % 4 == 0 and n + d.B <= v.MAX_COUNT


@pytest.mark.parametrize(
    "w", [[0, 1, 0, 0], [-6, 4, -3, 4], [5, 5, 5, 5], [-(2**59), 11, -9, 2**58]]
)
def test_simplex_support_by_exhaustion(w):
    grid = 9
    for lo, hi in [([0] * 4, [9] * 4), ([3, 0, 2, 1], [6, 1, 4, 5]), ([1, 2, 3, 3], [1, 2, 3, 3])]:
        points = [z for z in product(*(range(a, b + 1) for a, b in zip(lo, hi))) if sum(z) == grid]
        values = [sum(x * y for x, y in zip(z, w)) for z in points]
        width = d.width(w, lo, hi, grid)
        assert width == max(values) - min(values)
        assert d.width([10 - 3 * x for x in w], lo, hi, grid) == 3 * width


@pytest.mark.parametrize(
    "lo,hi", [([3] * 4, [4] * 4), ([0] * 4, [1] * 4), ([3, 0, 0, 0], [1, 4, 4, 4])]
)
def test_invalid_simplex_bounds(lo, hi):
    with pytest.raises(ValueError):
        d.width([1, 2, 3, 4], lo, hi, 8)


def test_cofactor_identity_for_every_response():
    for j, g in product(range(4), range(2)):
        matrix = d.scenario([4, j, g, 1, 3])[4]
        original = d.cofactors(matrix)
        det = check.determinant(matrix)
        assert det
        assert [sum(x * y for x, y in zip(original, c)) for c in zip(*matrix)] == [0, 0, 0, det]
        for order in permutations(range(4)):
            new = [matrix[i] for i in order]
            assert [F(z, check.determinant(new)) for z in d.cofactors(new)] == [
                F(original[i], det) for i in order
            ]


def test_singular_falls_back_without_manufacturing_an_inverse():
    p = v.load(ROOT / "examples/advantage/measure-plan.json")
    p["initial"]["counts"]["cal"] = [[100] * 4 for _ in range(4)]
    scores, actions = d.allocation(p)
    assert scores["determinant"] == 0 and scores["full"] is None
    assert actions["full"] == p["request"]["action"]


def test_score_uses_no_later_draws(monkeypatch):
    events = []
    original = simulate.allocation

    def choose(p):
        events.append("choose")
        return original(p)

    class Logged:
        def __init__(self):
            self.rng = np.random.default_rng(111)

        def multinomial(self, n, p):
            events.append("draw")
            return self.rng.multinomial(n, p)

        def __getattr__(self, key):
            return getattr(self.rng, key)

    monkeypatch.setattr(simulate, "allocation", choose)
    simulate.trial(Logged(), 0)
    assert events == 5 * ["draw"] + ["choose"] + 5 * ["draw"]


def test_replay_assignment_and_forged_inputs():
    rng = np.random.default_rng(93)
    other = np.random.default_rng(93)
    for i in range(30):
        r = simulate.trial(rng, i)
        check.replay(other, r)
        assert check.baseline(r) < 5e-10
        s, stats = audit.verify_trial(r, i)
        if s["pending"]:
            break
    assert stats["terminals"] == stats["projections"] == 2
    bad = deepcopy(r)
    bad["scores"]["full"][0] += 1
    with pytest.raises(ValueError, match="invalid assignment"):
        audit.verify_trial(bad, i)
    bad = deepcopy(r)
    bad["increments"]["measure"]["y"][0] += 1
    with pytest.raises(ValueError, match="wrong block size"):
        audit.verify_trial(bad, i)
    bad = deepcopy(r)
    bad["ends"]["measure"] = bad["ends"]["calibrate"]
    with pytest.raises(ValueError):
        audit.verify_trial(bad, i)
    bad = deepcopy(r)
    bad["actions"]["row"] = "fake"
    with pytest.raises(ValueError):
        check.baseline(bad)


@pytest.mark.parametrize(
    "w,lost,n", [(0, 0, 30), (35, 0, 35), (0, 21, 40), (16, 16, 51), (173, 54, 500)]
)
def test_paired_coverage_and_antisymmetry(w, lost, n):
    a = u.paired(w, lost, n)
    b = u.paired(lost, w, n)
    low, high = check.beta_bounds(w, lost, n)
    assert F(a["low"]) == -F(b["high"]) and F(a["high"]) == -F(b["low"])
    assert F(a["low"]) <= F(w - lost, n) <= F(a["high"])
    assert -1e-14 <= low - float(F(a["low"])) < 3.01e-10
    assert -1e-14 <= float(F(a["high"])) - high < 3.01e-10


def test_no_discordance_and_no_cases():
    assert u.paired(0, 0, 0) is None
    assert u.direction(None) == "unresolved"
    assert u.paired(0, 0, 100)["conditional_win"] == ["0", "1"]
    assert u.direction(u.paired(0, 0, 100)) == "unresolved"
    assert u.direction(u.paired(20, 0, 200)) == "measure"
    assert u.direction(u.paired(0, 20, 200)) == "calibrate"
    with pytest.raises(ValueError):
        u.paired(10, 20, 25)
    assert not u.summarize([], 0)["promote_full"]


def test_missing_support_and_reversal_are_explicit():
    def panel(*signs):
        return u.bracket([dict(ratio=str(F(i + 1, 3)), advantage=a) for i, a in enumerate(signs)])

    assert panel("calibrate", "unresolved", "measure")["status"] == "reversal"
    assert panel("measure", "unresolved")["status"] == "missing_side"
    assert panel("measure", "unresolved", "calibrate") == dict(
        status="ordered", last_measure="1/3", first_calibrate="1", unresolved=["2/3"]
    )


def test_small_exact_coverage():
    r = exact.finite()
    assert (r["count_pairs"], r["probability_pairs"]) == (231, 66)
    assert F(r["max_miss"]) <= F(r["per_comparison_budget"])


def test_same_single_row_can_hide_opposite_sides():
    a, b = exact.ambiguity()["examples"]
    assert a["q"][3] == b["q"][3] == "11/40"
    assert a["q"][:3] != b["q"][:3]
    assert F(a["recovered"]) < d.T < F(b["recovered"])


def test_lookup_respects_stops_and_rejects_off_grid(tmp_path):
    c = dict(y=[0, 0, 0, 10240], cal=(2560 * np.eye(4, dtype=int)).tolist())
    p = plan(c, 3, "0.25", 16384, policy="triage", region="cross")
    result = lookup.inspect(p, c, tmp_path)
    assert result["cohort"] is None and result["decision"] == "above"
    bad = plan(c, 3, "0.25", 4096, policy="triage", region="cross")
    with pytest.raises(ValueError, match="outside transition"):
        lookup.inspect(bad, c, tmp_path)
