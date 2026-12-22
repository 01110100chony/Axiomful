from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
from math import comb
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from axiom.adaptive import extend, finish, plan
from axiom.lp import InferenceError
from axiom_portable.verify import (
    allocation,
    digest,
    inspect_proof,
    load,
    verify,
    verify_plan,
    verify_adaptive,
    check_extension,
)
from experiments.adaptive import audit, simulate, weighted, weighted_audit

ROOT = Path(__file__).resolve().parents[1]
BASE = load(ROOT / "examples/counts.json")


def test_weighted_validity_spending():
    p = plan(BASE, 3, "0.45", 8192, protection="weighted")
    assert p["initial"]["alpha"] == [1, 1000]
    assert p["request"]["action"] == "calibrate"
    data, limits = finish(p, demo("calibrate", "increment"))
    assert data["final"]["alpha"] == [49, 1000]
    assert verify_adaptive(data, pinned=p) == limits
    data["final"]["alpha"] = [1, 20]
    with pytest.raises(ValueError, match="analysis changed"):
        verify_adaptive(data)
    p["version"] = "axiom/plan-1"
    with pytest.raises(ValueError):
        verify_plan(p)


def test_weighted_precommitted_rates():
    from axiom_portable.verify import branch_rates

    for cost, numerator in [(1, 1), (2, 25), (4, 49)]:
        rates = branch_rates(BASE, F(1, 20), cost, "axiom/plan-weighted-1")
        assert rates["measure"] == F(numerator, 1000)
        assert sum(rates.values()) == F(1, 20)
    with pytest.raises(ValueError):
        plan(BASE, 3, "0.45", 8192, protection="post_selection")
    with pytest.raises(ValueError):
        plan(BASE, 3, "0.45", 8192, alpha="0.00000001", protection="weighted")


def test_weighted_trial_standalone():
    case = weighted.CONFIG["cases"][1]
    R, x = simulate.population(dict(response=case[1], truth=case[4]))
    r = weighted.trial(np.random.default_rng(53263), R, R @ x, case, 0)
    assert len(weighted_audit.inspect(r, case, 0)) == 4
    r["weighted"] = r["symmetric"]
    with pytest.raises(ValueError):
        weighted_audit.inspect(r, case, 0)


def demo(action, key):
    return load(ROOT / f"examples/adaptive/{action}-{key}.json")


def test_exact_optional_look_counterexample():
    # Two looks at a Bernoulli(1/2) process. Fixed-look one-sided p-values.
    def rejects(bits, n, alpha):
        return F(sum(comb(n, j) for j in range(sum(bits[:n]), n + 1)), 2**n) <= alpha

    def risk(alpha):
        return F(
            sum(any(rejects(x, n, alpha) for n in (5, 11)) for x in product((0, 1), repeat=11)),
            2**11,
        )

    assert risk(F(1, 20)) == F(109, 2048) > F(1, 20)
    assert risk(F(1, 40)) == F(12, 2048) < F(1, 20)


@pytest.mark.parametrize("cost,action", [(1, "calibrate"), (4, "measure")])
def test_both_actions(cost, action):
    locked = plan(BASE, 3, "0.45", 8192, calibration_cost=cost)
    req = locked["request"]
    assert req["action"] == action and req["spend"] == 8192
    assert locked["initial"]["alpha"] == [1, 40] and locked["alpha"] == [1, 20]
    assert inspect_proof(locked)["stage"] == "collect"
    inc = demo(action, "increment")
    terminal, limits = finish(locked, inc)
    assert verify_adaptive(terminal, extend(locked, inc), locked, BASE, inc) == limits
    assert inspect_proof(terminal)["stage"] == "complete"
    with pytest.raises(ValueError):
        verify(terminal["final"])
    with pytest.raises(ValueError):
        finish(terminal, inc)
    with pytest.raises(ValueError):
        finish(locked, demo("measure" if cost == 1 else "calibrate", "increment"))


@pytest.mark.parametrize("t,decision", [("0.44", "above"), ("0.51", "at_or_below")])
def test_stops_before_spend(t, decision):
    p = plan(BASE, 3, t, 8192)
    out = inspect_proof(p)
    assert out["stage"] == "complete" and out["decision"] == decision
    assert p["request"]["action"] == "stop" and p["request"]["spend"] == 0
    with pytest.raises(ValueError):
        finish(p, demo("calibrate", "increment"))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"budget": 0},
        {"budget": 3},
        {"budget": 16385},
        {"budget": True},
        {"calibration_cost": 0},
        {"calibration_cost": False},
        {"calibration_cost": 2049},
        {"alpha": "0.000000001"},
        {"threshold": "1e-1"},
        {"threshold": "NaN"},
        {"target": True},
    ],
)
def test_invalid_menus(kwargs):
    args = dict(target=3, threshold="0.45", budget=8192)
    with pytest.raises(ValueError):
        plan(BASE, **(args | kwargs))


def test_rectangular_unused_budget_and_tie():
    c = {"y": [30, 25, 45], "cal": [[30, 0], [60, 15], [10, 85]]}
    p = plan(c, 1, "0.5", 101, calibration_cost=2)
    verify_plan(p, c)
    r = p["request"]
    assert r["spend"] + r["unspent"] == 101
    assert r["main_draws"] + r["per_state"] * 4 == r["spend"]
    initial = deepcopy(p["initial"])
    for row in initial["dual"]:
        row[:] = [[0, 1] for _ in row]
    z = initial["witness"]
    loose = allocation(initial, (F(0), F(1)), [z, z], F(1, 2), 101, 2)
    assert loose["reason"] == "loose_witness" and loose["action"] == "measure"


@pytest.mark.parametrize(
    "field,value",
    [
        ("threshold", "0.51"),
        ("budget", 8193),
        ("alpha", [1, 20_000]),
        ("calibration_cost", 4),
        ("version", "other"),
    ],
)
def test_modified_plan(field, value):
    p = demo("calibrate", "plan")
    p[field] = value
    with pytest.raises(ValueError):
        verify_plan(p)


def test_forged_action_and_negative_extension():
    p = demo("calibrate", "plan")
    p["request"]["measure_score"] += 1
    with pytest.raises(ValueError):
        verify_plan(p)
    p = demo("measure", "plan")
    inc = demo("measure", "increment")
    for bad in (True, -1, 0.25):
        with pytest.raises(ValueError):
            extend(p, {"y": [bad, 0, 0, 8192]})
    with pytest.raises(ValueError):
        extend(p, {"y": [1, 2, 3, 4]})
    terminal = extend(p, inc)
    terminal["cal"][0][0] -= 1
    terminal["cal"][1][0] += 1
    with pytest.raises(ValueError):
        check_extension(p, terminal)


def test_per_state_and_claims():
    p = demo("calibrate", "plan")
    inc = demo("calibrate", "increment")
    inc["cal"][0][0] -= 1
    inc["cal"][0][1] += 1
    with pytest.raises(ValueError):
        finish(p, inc)
    data = demo("calibrate", "result")
    for kw in [
        dict(pinned=demo("measure", "plan")),
        dict(initial=extend(p, demo("calibrate", "increment"))),
        dict(increment=inc),
        dict(threshold="0.451"),
    ]:
        with pytest.raises(ValueError):
            inspect_proof(data, **kw)
    data["plan_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        verify_adaptive(data)
    data["plan_sha256"] = digest(data["plan"])
    data["final"]["alpha"] = [1, 20]
    with pytest.raises(ValueError):
        verify_adaptive(data)


def test_fails_closed():
    with pytest.raises(InferenceError):
        plan({"y": [1000, 0], "cal": [[0, 0], [1000, 1000]]}, 1, "0.5", 40)


def test_trace_order_and_audit(monkeypatch):
    case = simulate.CFG["cases"][0]
    R, x = simulate.population(dict(response=case[1], truth=case[4]))
    events = []

    class Recorder:
        gen = np.random.default_rng(19256)

        def multinomial(self, n, p):
            events.append("draw")
            return self.gen.multinomial(n, p)

    original = simulate.prepare

    def freeze(counts, t, cost):
        events.append("plan")
        return original(counts, t, cost)

    monkeypatch.setattr(simulate, "prepare", freeze)
    row = simulate.trial(Recorder(), R, R @ x, case, 0)
    assert events == ["draw"] * 5 + ["plan"] + ["draw"] * 5
    results, failures = audit.verify_trial(row, case, 0)
    assert failures == 0 and results["adaptive"]["action"] == row["plan"]["request"]["action"]
    row["increments"]["measure"]["y"][0] += 1
    with pytest.raises(ValueError):
        audit.verify_trial(row, case, 0)


def test_cli_isolated(tmp_path):
    first = tmp_path / "plan.json"
    last = tmp_path / "final.json"
    src = ROOT / "examples/counts.json"
    inc = ROOT / "examples/adaptive/calibrate-increment.json"

    def run(*args):
        return json.loads(subprocess.check_output([sys.executable, *args], cwd=tmp_path))

    report = run(
        "-m",
        "axiom",
        "plan",
        src,
        "--budget",
        "8192",
        "--target",
        "3",
        "--threshold",
        "0.45",
        "--out",
        first,
    )
    assert report["request"]["action"] == "calibrate"
    run("-m", "axiom", "finish", first, inc, "--out", last)
    checker = tmp_path / "verify.py"
    checker.write_bytes((ROOT / "standalone/verify.py").read_bytes())
    report = run(
        "-I", "-S", checker, last, "--initial-counts", src, "--plan", first, "--increment", inc
    )
    assert report["plan_matched"] and report["increment_matched"] and report["initial_matched"]
    assert report["decision"] == "inconclusive"
    assert report["alpha"] == [1, 20]
