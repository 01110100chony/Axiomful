from copy import deepcopy
from decimal import Inexact, localcontext
from fractions import Fraction as F
import json
from math import comb, erfc, prod, sqrt
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from axiom.adaptive import plan, finish
from axiom.lp import InferenceError, solve
from axiom_portable import verify as v
from experiments.resolution import audit, simulate, summarize

ROOT = Path(__file__).resolve().parents[1]
BASE = v.load(ROOT / "examples/counts.json")


def make(**options):
    return plan(BASE, 3, "0.45", 8192, policy="resolution", **options)


def test_projection_rounding_and_column_conservation():
    assert v.projected_block([0, 0, 2], 3) == [1, 0, 4]
    assert v.projected_block([0, 0, 0, 10], 12) == [1, 1, 0, 20]
    assert v.projected_block([1, 1, 1, 1], 3) == [2, 2, 2, 1]
    updated = v.project_counts(BASE, "calibrate", 8192, 511)
    assert updated["y"] == BASE["y"]
    assert [sum(col) for col in zip(*updated["cal"])] == [2559] * 4


def test_predictive_moments_by_exact_beta_binomial_enumeration():
    y = [2, 4]
    z = v.projected_block(y, 5)
    g = [F(5, 7), F(-1, 3)]
    correction, variance = v.shift_moments(y, z, g)

    def rising(x, n):
        return prod(x + j for j in range(n))

    probs = [
        comb(5, j) * rising(F(5, 2), j) * rising(F(9, 2), 5 - j) / F(rising(7, 5)) for j in range(6)
    ]
    errors = [((2 + j - z[0]) * g[0] + (9 - j - z[1]) * g[1]) / 11 for j in range(6)]
    assert sum(probs) == 1 and correction != 0
    assert sum(w * x for w, x in zip(probs, errors)) == correction
    assert sum(w * (x - correction) ** 2 for w, x in zip(probs, errors)) == variance
    assert v.shift_moments(y, z, [3, 3]) == (0, 0)


@pytest.mark.parametrize("column", [None, 0, 1])
def test_signed_gradient_agrees_with_lp_finite_differences(column):
    # A two-state box away from changes of active set. Shift both endpoints
    # in opposite directions across the two outcomes to stay on the simplex.
    def evaluate(delta):
        response = np.array([[[75, 15], [15, 75]], [[85, 25], [25, 85]]], dtype=np.int64) * (
            v.GRID // 100
        )
        measured = np.array([[40, 40], [60, 60]], dtype=np.int64) * (v.GRID // 100)
        block = measured if column is None else response[:, :, column]
        block += np.array([delta, -delta])
        return solve(response, measured, 1)

    step = v.GRID // 100000
    center, plus, minus = evaluate(0), evaluate(step), evaluate(-step)
    signed = [plus.lower - minus.lower, minus.upper - plus.upper]
    for j, lam in enumerate(center.multipliers):
        g = v.margin_gradient(lam, 2, center.points[j].sum(axis=0), column)
        assert g[0] - g[1] == pytest.approx(signed[j] * v.GRID / (2 * step), abs=1e-8)


def test_cdf_ticks_and_zero_variance_boundaries():
    with localcontext() as ctx:
        ctx.traps[Inexact] = True
        for i in range(-1000, 1001, 7):
            z = F(i, 100)
            assert (
                abs(v.normal_ticks(z, F(1), False) - v.PROB_SCALE * erfc(-float(z) / sqrt(2)) / 2)
                <= 0.501
            )
    assert v.normal_ticks(F(0), 0, False) == 0
    assert v.normal_ticks(F(0), 0, True) == v.PROB_SCALE
    assert v.normal_ticks(F(1, 10**70), 0, False) == v.PROB_SCALE
    assert v.normal_ticks(F(-1, 10**70), 0, True) == 0


def test_price_and_all_tie_breaks():
    rates = dict(measure=F(49, 1000), calibrate=F(1, 1000))
    prices = dict(measure=100, calibrate=50)
    s = dict(measure=80, calibrate=41)
    assert v.rank_forecasts(s, prices, rates, BASE, 1) == "calibrate"
    assert v.rank_forecasts(s, prices, rates, BASE, 1, False) == "measure"
    s["calibrate"] = 40
    assert v.rank_forecasts(s, prices, rates, BASE, 1) == "calibrate"
    prices["calibrate"] = 100
    s["calibrate"] = 80
    assert v.rank_forecasts(s, prices, rates, BASE, 1) == "measure"
    rates["calibrate"] = rates["measure"]
    assert v.rank_forecasts(s, prices, rates, BASE, 1) == "calibrate"
    assert v.rank_forecasts(s, prices, rates, BASE, 2) == "measure"


@pytest.mark.parametrize("cost,action", [(1, "calibrate"), (4, "measure")])
def test_end_to_end_weighted(cost, action):
    p = make(calibration_cost=cost, protection="weighted")
    assert p["request"]["action"] == action
    assert p["initial"]["alpha"] == [1, 1000]
    assert p["forecasts"][action]["projection"]["alpha"] == [49, 1000]
    inc = v.load(ROOT / f"examples/adaptive/{action}-increment.json")
    cert, lim = finish(p, inc)
    assert v.verify_adaptive(cert, initial=BASE, increment=inc, pinned=p) == lim
    assert v.inspect_proof(cert)["policy"] == "resolution"
    assert cert["final"]["alpha"] == [49, 1000]
    cert["final"] = p["forecasts"][action]["projection"]
    with pytest.raises(ValueError):
        v.verify_adaptive(cert)


def test_capped_cost_and_strict_increments():
    p = make(protection="weighted", calibration_cap=4098)
    req = p["request"]
    assert (req["per_state"], req["spend"], req["unspent"]) == (1024, 4096, 4096)
    inc = v.load(ROOT / "examples/adaptive/calibrate-increment.json")
    with pytest.raises(ValueError, match="increment"):
        finish(p, inc)


@pytest.mark.parametrize("cap", [0, -1, 3, True, 8193, 0.25])
def test_bad_cap(cap):
    with pytest.raises(ValueError):
        make(calibration_cap=cap)


def test_preserve_old_contract():
    assert plan(BASE, 3, "0.45", 8192)["version"] == "axiom/plan-1"
    with pytest.raises(ValueError):
        plan(BASE, 3, "0.45", 8192, calibration_cap=4096)
    with pytest.raises(ValueError):
        plan(BASE, 3, "0.45", 8192, policy="future")


def test_stop_no_hypothetical_draws():
    p = plan(BASE, 3, "0.44", 8192, policy="resolution")
    assert p["request"]["spend"] == 0 and p["forecasts"] == {}
    assert v.inspect_proof(p)["decision"] == "above"
    with pytest.raises(ValueError):
        finish(p, {})


def test_projection_failure_does_not_issue_a_plan(monkeypatch):
    import axiom.adaptive as a

    real = a.infer_with_witnesses

    def fail(counts, *args):
        if counts != BASE:
            raise InferenceError("projected LP failed")
        return real(counts, *args)

    monkeypatch.setattr(a, "infer_with_witnesses", fail)
    with pytest.raises(InferenceError):
        make()


def test_reject_altered_forecasts_inputs_or_actions():
    p = make()
    with pytest.raises(ValueError):
        v.verify(p["forecasts"]["measure"]["projection"])
    for path, value in [
        (("calibration_cap",), 4096),
        (("calibration_cap",), None),
        (("request", "resolution_ticks", "measure"), 0),
        (("request", "prices", "measure"), 8191),
        (("request", "action"), "measure"),
        (("forecasts", "measure", "projection", "design"), "two_prefix"),
        (("forecasts", "measure", "projection", "counts", "y", 0), 0),
        (("forecasts", "measure", "projection", "alpha"), [1, 20]),
        (("forecasts", "calibrate", "points", 0, 0, 0), -1),
        (("forecasts", "calibrate"), p["forecasts"]["measure"]),
    ]:
        bad = deepcopy(p)
        part = bad
        for key in path[:-1]:
            part = part[key]
        part[path[-1]] = value
        with pytest.raises(ValueError):
            v.verify_plan(bad, BASE)


def test_paired_trial_rejects_pilot_leakage_and_changed_controls():
    case = simulate.CFG["cases"][4]
    R, x = simulate.population(dict(response=case[1], truth=case[4]))
    row = simulate.trial(np.random.default_rng(123), R, R @ x, case, 0)
    records, proofs, failures = audit.verify_trial(row, case, 0)
    assert proofs == 9 and not failures and len(records) == 7
    for key, value in [
        ("heldout", row["fixed"][row["pilot_action"]]),
        ("pilot_counts", row["counts"]),
    ]:
        with pytest.raises(ValueError):
            audit.verify_trial(dict(row, **{key: value}), case, 0)
    row["locked"]["actions"]["sensitivity"] = "stop"
    with pytest.raises(ValueError):
        audit.verify_trial(row, case, 0)


def test_summary_ratio_and_calibration_accounting():
    r = [dict(wrong=0, inconclusive=i, spend=s) for i, s in [(1, 4096), (0, 8192)]]
    rate, inf = summarize.efficiency(r)
    assert rate == pytest.approx(2 / 3) and sum(inf) == pytest.approx(0)
    forecasts = [dict(measure_ticks=v.PROB_SCALE * k, measure_resolved=k) for k in (0, 1)]
    forecasts.append(dict(measure_ticks="", measure_resolved=""))
    stats, bins = summarize.calibration("test", forecasts, "measure")
    assert stats["n"] == 2 and stats["brier"] == 0 and stats["loo_brier"] == 1
    assert bins[0]["n"] == bins[-1]["n"] == 1 and sum(b["n"] for b in bins) == 2


def test_cli_and_portable_checker(tmp_path):
    p = tmp_path / "plan.json"
    path = ROOT / "examples/counts.json"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "axiom",
            "plan",
            path,
            "--target",
            "3",
            "--threshold",
            "0.45",
            "--budget",
            "8192",
            "--policy",
            "resolution",
            "--calibration-cap",
            "4096",
            "--out",
            p,
        ],
        check=True,
    )
    out = subprocess.check_output(
        [sys.executable, "-I", "-S", ROOT / "standalone/verify.py", p, "--counts", path]
    )
    report = json.loads(out)
    assert report["policy"] == "resolution" and report["request"]["prices"]["calibrate"] == 4096
