"""The experimental width adjustment must never decide the scientific endpoint."""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from axiom import adaptive
from axiom_portable import verify as v
from experiments.choice import audit, check, design, simulate, summarize

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/choice"
BASE = v.load(ROOT / "examples/counts.json")
S = v.PROB_SCALE


def load(name):
    return v.load(EXAMPLES / (name + ".json"))


@pytest.mark.parametrize(
    "twice,tick,action", [(1, 0, "measure"), (3, 2, "measure"), (-3, -2, "calibrate")]
)
def test_round_to_even_and_frozen_tie_break(twice, tick, action):
    scores = dict.fromkeys(design.ACTIONS, S // 2)
    widths = dict(measure=F(1, 4), calibrate=F(1, 4) + F(twice, 2 * S))
    move, info = v.adjusted_choice(scores, widths, (F(0), F(1)), "measure")
    assert move == action
    assert info == dict(
        reference_action="measure", relative_width_ticks=tick, signed_score=40 * tick
    )


def test_zero_width_is_ineligible():
    with pytest.raises(ValueError, match="zero initial width"):
        v.adjusted_choice({}, {}, (F(1), F(1)), "measure")


@pytest.mark.parametrize("case", ["win", "loss"])
@pytest.mark.parametrize("policy", ["triage", "adjusted"])
def test_portable_examples(case, policy):
    initial = load(case + "-counts")
    stem = case + "-" + policy
    p = adaptive.plan(initial, 3, "0.25", 12288, policy=policy, region="cross")
    assert p == load(stem + "-plan")
    inc = load(stem + "-increment")
    cert, _ = adaptive.finish(p, inc)
    assert cert == load(stem + "-result")
    report = v.inspect_proof(cert, pinned=p, initial=initial, increment=inc)
    assert (report["decision"] == "above") == ((case == "win") == (policy == "adjusted"))
    assert report["decision"] in ("above", "inconclusive")
    other = "triage" if policy == "adjusted" else "adjusted"
    with pytest.raises(ValueError):
        v.inspect_proof(
            cert, pinned=load(case + "-" + other + "-plan"), initial=initial, increment=inc
        )
    with pytest.raises(ValueError):
        adaptive.finish(p, load(case + "-" + other + "-increment"))


def test_standalone_can_verify_pinned_adjustment():
    args = [
        sys.executable,
        "-I",
        "-S",
        ROOT / "standalone/verify.py",
        EXAMPLES / "win-adjusted-result.json",
        "--plan",
        EXAMPLES / "win-adjusted-plan.json",
        "--initial-counts",
        EXAMPLES / "win-counts.json",
        "--increment",
        EXAMPLES / "win-adjusted-increment.json",
    ]
    report = json.loads(subprocess.check_output(args))
    assert report["decision"] == "above"


@pytest.mark.parametrize(
    "key",
    [
        "signed_score",
        "reference_action",
        "relative_width_ticks",
        "reason",
        "resolution_ticks",
        "version",
        "budget",
        "calibration_cap",
        "projection",
        "missing",
    ],
)
def test_reject_relabeling_and_changed_scores(key):
    p = load("win-adjusted-plan")
    req = p["request"]
    info = req["adjustment"]
    if key == "reference_action":
        info[key] = "measure"
    elif key in info:
        info[key] += 1
    elif key == "reason":
        req[key] = "resolution_per_cost"
    elif key == "version":
        p[key] = "axiom/triage-1"
    elif key in ("budget", "calibration_cap"):
        p[key] += 1 if key == "budget" else -1
    elif key == "resolution_ticks":
        req[key]["measure"] += 1
    elif key == "projection":
        p["forecasts"]["calibrate"]["projection"]["counts"]["cal"][0][0] += 1
    else:
        del req["adjustment"]
    with pytest.raises(ValueError):
        v.verify_plan(p)


@pytest.mark.parametrize(
    "region,budget,cap", [("uniform", 8192, None), ("cross", 8193, None), ("cross", 8192, 4096)]
)
def test_restricted_design(region, budget, cap):
    with pytest.raises(ValueError, match="adjusted requires"):
        adaptive.plan(
            BASE, 3, "0.45", budget, policy="adjusted", region=region, calibration_cap=cap
        )


@pytest.mark.parametrize(
    "threshold,decision", [("0.3", "stop"), ("0.4428196780622471920612977158", "refine")]
)
def test_no_adjustment_after_a_decision(threshold, decision):
    p = adaptive.plan(BASE, 3, threshold, 8192, policy="adjusted", region="cross")
    assert p["request"]["action"] == decision
    assert p["request"]["spend"] == 0 and not p["forecasts"] and "adjustment" not in p["request"]
    assert v.inspect_proof(p, counts=BASE)["decision"] == "above"
    assert audit.reference_plan(p) == adaptive.plan(
        BASE, 3, threshold, 8192, policy="triage", region="cross"
    )
    with pytest.raises(ValueError, match="already decided"):
        adaptive.finish(p, {})


def test_weighted_branch_is_bound():
    p = adaptive.plan(
        BASE, 3, "0.45", 8192, policy="adjusted", region="cross", protection="weighted"
    )
    assert p["version"] == "axiom/adjusted-weighted-1"
    assert v.inspect_proof(p, counts=BASE)["stage"] == "collect"
    with pytest.raises(ValueError):
        v.verify_plan(dict(p, version="axiom/adjusted-1"))


@pytest.mark.parametrize("suite", design.SUITES)
def test_audit_rng_population_and_extension_substitution(suite):
    seed = 21
    trial = simulate.trial(np.random.default_rng(seed), 0, suite)
    check.recreate(np.random.default_rng(seed), trial)
    assert check.verify_choice(trial) < 5e-10
    s, stats = audit.verify_trial(trial, 0, suite)
    assert not stats["failures"] and stats["terminals"] == 2 * int(s["pending"])
    fake = deepcopy(trial)
    fake["actions"]["triage"] = "fabricated"
    with pytest.raises(ValueError, match="changed allocations"):
        audit.verify_trial(fake, 0, suite)
    fake = deepcopy(trial)
    fake["increments"]["measure"]["y"][0] += 1
    with pytest.raises(ValueError):
        audit.verify_trial(fake, 0, suite)
    with pytest.raises(ValueError, match="input mismatch"):
        check.recreate(np.random.default_rng(seed), fake)


def test_no_pending_no_claim_and_common_denominator():
    stop = dict(
        pending=False,
        actions=dict.fromkeys(design.ARMS, "stop"),
        outcomes={"stop": dict(decision="above", correct=1, covered=1, wrong=0, width=0.1)},
    )
    report = summarize.suite_report([stop])
    assert report["all"]["n"] == 1 and report["pending"]["n"] == 0
    assert set(report["effects"].values()) == {None}
    assert report["all"]["mean_spend"] == 0
    assert all(r is None for r in report["forecast"].values())


def test_protocol_is_bound_to_selection_and_has_disjoint_substreams():
    assert design.inputs()["selection.json"] == design.CFG["selection_sha256"]
    assert len(set(design.labels())) == 24
    assert len(design.COMPARISONS) * len(design.SUITES) == design.CFG["family"]
    for j in range(12):
        theta = design.world("transfer", j)[1]
        assert (theta > design.T) == bool(j % 2)
        r, x = simulate.population("transfer", j, [0, 1, 2, 3])
        np.testing.assert_allclose(r.sum(0), 1)
        assert np.isclose(x.sum(), 1) and float(theta) == x[-1]
