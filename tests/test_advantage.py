"""Conditional advantages, paired evidence, split isolation and negative checks."""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path

import numpy as np
import pytest

from axiom.adaptive import plan
from axiom_portable import verify as v
from experiments.advantage import (
    audit,
    check,
    design as d,
    diagnostics,
    lookup,
    simulate,
    summarize as u,
)

ROOT = Path(__file__).resolve().parents[1]
MODEL = json.loads((ROOT / "results/advantage/model.json").read_bytes())


def test_fixed_family_split_and_complete_grid():
    assert d.validate_model(MODEL) == MODEL
    assert len(d.groups()) == 12
    assert len(d.PAIRS) + len(d.groups()) == d.CFG["family"] == 18
    assert d.CFG["development"]["seed"] != d.CFG["validation"]["seed"]
    matrices = []
    for split in d.SPLITS:
        for i, (_, _, matrix) in enumerate(d.CFG[split]["responses"]):
            assert matrix not in matrices
            matrices.append(matrix)
            for side in (0, 1):
                for margin in range(3):
                    theta = d.scenario(split, [0, 0, i, side, margin])[-1]
                    assert 0 < theta < 1 and (theta > d.T) == bool(side)
                    r, q = simulate.population(matrix, theta, [3, 2, 0, 1])
                    np.testing.assert_allclose(r.sum(0), 1)
                    assert np.isclose(q.sum(), 1)
    assert len(matrices) == 14


@pytest.mark.parametrize(
    "indices",
    [[0, 0, True, 0, 0], [0, 0, 0, 0, -1], [3, 0, 0, 0, 0], [0, 0, 8, 1, 1], [0, 0, 0, 0]],
)
def test_invalid_design_indices(indices):
    with pytest.raises(ValueError):
        d.scenario("validation", indices)


def test_fit_rejects_changed_bins_and_wrong_protocol():
    for key in ("quantity", "sum", "protocol", "missing"):
        model = deepcopy(MODEL)
        if key == "quantity":
            model["pending"] += 1
        elif key == "sum":
            model["bins"]["0_1_low_positive"]["d"] = 5000
        elif key == "protocol":
            model["protocol"]["protocol.json"] = "replaced"
        else:
            del model["bins"]["1_1_low_positive"]
        with pytest.raises(ValueError):
            d.validate_model(model)


@pytest.mark.parametrize(
    "gap,band",
    [(-(10**11) - 1, "negative"), (-(10**11), "near"), (10**11, "near"), (10**11 + 1, "positive")],
)
def test_exact_contrast_boundary_and_bins(gap, band):
    counts = dict(
        y=[1024] * 4,
        cal=[
            [1024, 1024, 1024, 3072],
            [1024, 1024, 1024, 512],
            [1024, 1024, 1024, 256],
            [1024, 1024, 1024, 256],
        ],
    )
    p = dict(
        initial=dict(counts=counts),
        budget=4096,
        request=dict(resolution_ticks=dict(measure=d.S // 2 + gap, calibrate=d.S // 2)),
    )
    assert d.features(p) == dict(group="0_0_high", contrast="1/2", gap=gap, bin="0_0_high_" + band)
    counts["cal"][0][-1] -= 1
    counts["cal"][1][-1] += 1
    assert d.features(p)["group"] == "0_0_low"
    counts["cal"].reverse()
    assert d.contrast(counts) == F(2047, 4096)


@pytest.mark.parametrize(
    "total,diff,gap,tie,chosen",
    [
        (0, 0, -1, "calibrate", "calibrate"),
        (0, 0, 0, "measure", "measure"),
        (10, 1, -5 * 10**10, "calibrate", "calibrate"),
        (10, 1, -5 * 10**10 + 1, "calibrate", "measure"),
        (10, -1, 5 * 10**10 - 1, "measure", "calibrate"),
        (10, -1, 5 * 10**10, "measure", "measure"),
    ],
)
def test_fallback_and_score_boundary(total, diff, gap, tie, chosen):
    arm, estimate = d.rank(dict(bin="x", gap=gap), dict(bins=dict(x=dict(n=total, d=diff))), tie)
    assert arm == chosen and F(estimate) == (diff + 20 * F(gap, d.S)) / (total + 20)


@pytest.mark.parametrize("split", d.SPLITS)
def test_generation_and_independent_replay(split):
    model = MODEL if split == "validation" else None
    seed = 117
    r = simulate.trial(np.random.default_rng(seed), 0, split, model)
    s, stats = audit.verify_trial(r, 0, split, model)
    training = {k: (x["n"], x["d"]) for k, x in MODEL["bins"].items()} if model else None
    assert check.baseline(r, training) < 5e-10
    check.replay(np.random.default_rng(seed), split, r)
    assert not stats["failures"] and stats["terminals"] == 2 * int(s["pending"])
    fake = deepcopy(r)
    fake["actions"]["triage"] = "fabricated"
    with pytest.raises(ValueError, match="invalid assignment"):
        audit.verify_trial(fake, 0, split, model)
    wrong = deepcopy(r)
    wrong["increments"]["calibrate"]["cal"][0][0] += 1
    with pytest.raises(ValueError, match="wrong block size"):
        audit.verify_trial(wrong, 0, split, model)
    with pytest.raises(ValueError, match="RNG mismatch"):
        check.replay(np.random.default_rng(seed), split, wrong)
    with pytest.raises(ValueError, match="wrong trial"):
        audit.verify_trial(r, 0, split, None if model else MODEL)
    with pytest.raises(ValueError, match="wrong model"):
        simulate.trial(np.random.default_rng(seed), 0, split, None if model else MODEL)


def test_decision_precedes_both_increments(monkeypatch):
    events = []
    original = simulate.allocation

    def log_choice(p, model):
        events.append("choice")
        return original(p, model)

    class Recorder:
        def __init__(self):
            self.rng = np.random.default_rng(349)

        def multinomial(self, n, p):
            events.append("draw")
            return self.rng.multinomial(n, p)

        def __getattr__(self, name):
            return getattr(self.rng, name)

    monkeypatch.setattr(simulate, "allocation", log_choice)
    simulate.trial(Recorder(), 0, "validation", MODEL)
    assert events == 5 * ["draw"] + ["choice"] + 5 * ["draw"]


def test_substitution_of_assigned_stream_is_rejected():
    rng = np.random.default_rng(142)
    for i in range(20):
        trial = simulate.trial(rng, i, "validation", MODEL)
        if trial["ends"]:
            break
    assert trial["ends"]
    trial["baseline"]["gap"] += 1
    with pytest.raises(ValueError, match="invalid assignment"):
        audit.verify_trial(trial, i, "validation", MODEL)
    trial["baseline"]["gap"] -= 1
    ends = trial["ends"]
    ends["measure"], ends["calibrate"] = ends["calibrate"], ends["measure"]
    with pytest.raises(ValueError):
        audit.verify_trial(trial, i, "validation", MODEL)


def test_empty_strata_and_failures_cannot_suggest_promotion():
    summary = u.summarize([], 0)
    assert not summary["promote_learned"] and not summary["moderators"]
    assert all(
        c["advantage"] == "unresolved" and c["effect"] is None for c in summary["strata"].values()
    )
    assert u.direction(dict(low="0", high="1/4")) == "unresolved"
    assert u.direction(dict(low="-1/3", high="0")) == "unresolved"


def test_paired_intervals_valid_at_edges_and_antisymmetric():
    def row(a, b):
        return dict(
            actions=dict(measure="measure", calibrate="calibrate"),
            outcomes=dict(measure=dict(correct=a), calibrate=dict(correct=b)),
        )

    for x in (0, 31, 300):
        data = [row(1, 0)] * x + [row(0, 1)] * (300 - x)
        e = u.effect(data, "measure", "calibrate")
        inverse = u.effect(data, "calibrate", "measure")
        assert F(e["low"]) == -F(inverse["high"])
        assert F(e["high"]) == -F(inverse["low"])
        assert e["wins"] == x and e["losses"] == 300 - x
        assert F(e["low"]) <= F(2 * x - 300, 300) <= F(e["high"])
    equal = u.effect([row(0, 0), row(1, 1)] * 100, "measure", "calibrate")
    assert u.direction(equal) == "unresolved" and F(equal["low"]) < 0 < F(equal["high"])


def test_lookup_rejects_valid_plan_from_a_different_design(tmp_path):
    c = v.load(ROOT / "examples/choice/win-counts.json")
    p = v.load(ROOT / "examples/choice/win-triage-plan.json")
    with pytest.raises(ValueError, match="outside study"):
        lookup.inspect(p, c, tmp_path)
    with pytest.raises(ValueError, match="symmetric triage"):
        lookup.inspect(v.load(ROOT / "examples/choice/win-adjusted-plan.json"), c, tmp_path)


def test_no_conditional_choice_after_stop(tmp_path):
    c = dict(y=[0, 0, 0, 4096], cal=(4096 * np.eye(4, dtype=int)).tolist())
    p = plan(c, 3, "0.25", 4096, policy="triage", region="cross")
    result = lookup.inspect(p, c, tmp_path)
    assert (
        result["decision"] == "above"
        and result["original_action"] == "stop"
        and result["cohort"] is None
    )
    assert "learned" not in d.allocation(p, None)[1]
    assert d.allocation(p, MODEL)[1]["learned"] == "stop"


def test_exact_diagnostic_tail_and_observed_exclusion():
    assert diagnostics.binomial_left(1, 3, F(1, 3)) == F(20, 27)
    assert diagnostics.binomial_left(2, 3, F(1)) == 0
    assert diagnostics.binomial_left(0, 3, F(0)) == 1
    assert diagnostics.binomial_left(1027, 4096, F(1103, 4000)) < F(3, 1600)


def test_example_matches_archived_cohort_without_changing_plan():
    folder = ROOT / "examples/advantage"
    p = v.load(folder / "measure-plan.json")
    old = v.digest(p)
    c = v.load(folder / "measure-counts.json")
    result = lookup.inspect(p, c, ROOT / "results/advantage")
    assert result["verified_plan"] == v.digest(p) == old
    group = result["cohort"]
    assert (group["advantage"], group["n"], group["measure_only"], group["calibrate_only"]) == (
        "measure",
        454,
        260,
        0,
    )
    assert group["simultaneous_95_pp"][0] > 0
    assert result["decision"] == "inconclusive"


@pytest.mark.parametrize("case", ["measure", "calibrate", "unresolved", "exception"])
def test_original_embedded_choice_stays_binding(case):
    folder = ROOT / "examples/advantage"
    index = json.loads((folder / "index.json").read_bytes())[case]

    def load(tag):
        return v.load(folder / (case + "-" + tag + ".json"))

    report = v.inspect_proof(
        load("result"), pinned=load("plan"), initial=load("counts"), increment=load("increment")
    )
    assert report["decision"] == index["decision"]
    assert report["request"]["action"] == index["original_action"]
    if case == "exception":
        assert index["advantage"] == "measure" and report["decision"] == "inconclusive"
        assert index["paired_decisions"]["calibrate"] == "at_or_below"
