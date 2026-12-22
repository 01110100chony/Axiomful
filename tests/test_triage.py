"""Numerical, protocol and adversarial checks for same-data refinement."""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from axiom import adaptive, refinement
from axiom.lp import InferenceError
from axiom_portable import verify as v
from experiments.refinement import audit, simulate, summarize

ROOT = Path(__file__).resolve().parents[1]
BASE = v.load(ROOT / "examples/counts.json")
LOW = "0.4403990839742102"
HIGH = "0.50926401441918464261"


def triage(threshold, **options):
    return adaptive.plan(BASE, 3, threshold, 8192, policy="triage", **options)


@pytest.mark.parametrize(
    "threshold,decision,side", [(LOW, "above", "lower"), (HIGH, "at_or_below", "upper")]
)
def test_same_data_endpoints_complete_without_acquisition(threshold, decision, side, monkeypatch):
    def no_forecast(*args):
        pytest.fail("no forecasts required after refinement")

    monkeypatch.setattr(adaptive, "_projected_forecasts", no_forecast)
    p = triage(threshold)
    report = v.inspect_proof(p, counts=BASE)
    before = v._verify(p["initial"], BASE, prefix=True)
    assert v.decide(*before, F(threshold)) == "inconclusive"
    req = p["request"]
    assert req["action"] == "refine" and req["numerical"]["gate"] == side
    assert req["spend"] == req["main_draws"] == req["per_state"] == 0 and req["unspent"] == 8192
    assert report["stage"] == "complete" and report["decision"] == decision
    assert report["prefix_alpha"] == [1, 40] and p["forecasts"] == {}
    assert [report["lower"], report["upper"]] == req["numerical"]["after"]
    with pytest.raises(ValueError, match="already decided"):
        adaptive.finish(p, {})
    with pytest.raises(ValueError, match="already decided"):
        v.check_extension(p, BASE)
    fake = dict(version="axiom/adaptive-1", plan=p, plan_sha256=v.digest(p), final=p["initial"])
    with pytest.raises(ValueError, match="already decided"):
        v.verify_adaptive(fake)


def test_analytic_two_state_endpoints():
    d = dict(y=[420, 580], cal=[[950, 100], [50, 900]])
    p = adaptive.plan(d, 1, "0.6", 100, policy="triage")
    first = p["initial"]
    lo, hi = first["R"]
    left, right = first["q"]
    # Eliminate the complementary row and solve the affine inequalities in x1.
    low = [max(lo[0][j], v.GRID - hi[1][j]) for j in range(2)]
    high = [min(hi[0][j], v.GRID - lo[1][j]) for j in range(2)]
    expected = (
        F(low[0] - min(right[0], v.GRID - left[1]), low[0] - low[1]),
        F(high[0] - max(left[0], v.GRID - right[1]), high[0] - high[1]),
    )
    for sign, side, goal in zip((1, -1), ("lower", "upper"), expected, strict=True):
        candidate = refinement.refine_endpoint(first, side)
        assert sign * v.bound(first, 2, 2, sign, candidate) == goal


@pytest.mark.parametrize("threshold", ["0", "1", "0.45"])
def test_no_unnecessary_attempt(monkeypatch, threshold):
    def never(*args):
        pytest.fail("unnecessary optimization")

    monkeypatch.setattr(adaptive, "refine_endpoint", never)
    p = triage(threshold)
    diag = p["request"]["numerical"]
    assert not diag["attempted"] and p["candidate"] is None
    if threshold == "0.45":
        assert diag["gate"] == "straddles"
        a, b = map(F, diag["inner"])
        lo, hi = map(F, diag["outer"])
        assert lo <= a <= F(threshold) < b <= hi
        assert hi - lo - (b - a) == F(diag["gap"])
        args = p["initial"], (lo, hi), p["points"]
        assert v.refinement_gate(*args, a)["gate"] == "straddles"
        assert v.refinement_gate(*args, b)["gate"] == "upper"
        assert v.refinement_gate(*args, hi)["gate"] == "decisive"
        assert v.refinement_gate(*args, lo)["gate"] == "lower"
    else:
        assert diag["gate"] == "decisive" and p["request"]["action"] == "stop"


@pytest.mark.parametrize("protection", ["symmetric", "weighted"])
@pytest.mark.parametrize("cost,action", [(1, "calibrate"), (4, "measure")])
def test_fallback_matches_resolution_and_locks_extension(cost, action, protection):
    p = triage("0.45", calibration_cost=cost, protection=protection)
    ref = adaptive.plan(
        BASE, 3, "0.45", 8192, policy="resolution", calibration_cost=cost, protection=protection
    )
    assert {k: v for k, v in p["request"].items() if k != "numerical"} == ref["request"]
    assert p["request"]["action"] == action
    inc = v.load(ROOT / f"examples/adaptive/{action}-increment.json")
    data, limits = adaptive.finish(p, inc)
    assert v.verify_adaptive(data, pinned=p, initial=BASE, increment=inc) == limits
    assert v.inspect_proof(data)["stage"] == "complete"
    with pytest.raises(ValueError):
        v.verify_adaptive(data, pinned=ref)
    with pytest.raises(ValueError):
        adaptive.finish(p, {"y": [0, 0, 0, 0]})


def test_inconclusive_attempt_retains_budget_and_envelope(monkeypatch):
    p = triage("0.44039908397423", calibration_cap=7000)
    diag = p["request"]["numerical"]
    assert diag["attempted"] and p["request"]["action"] in ("measure", "calibrate")
    assert F(diag["outer"][0]) < F(diag["after"][0]) <= F(p["threshold"])
    assert p["request"]["prices"]["calibrate"] == 7000
    assert v.inspect_proof(p)["stage"] == "collect"
    monkeypatch.setattr(adaptive, "refine_endpoint", lambda *a: [[0, 1]] * 40)
    q = triage(LOW)
    req = q["request"]
    assert req["numerical"]["after"] == req["numerical"]["outer"]
    assert req["action"] in ("measure", "calibrate") and req["spend"] == 8192


def test_rejected_solver_fails_closed(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(
        refinement, "linprog", lambda *a, **kw: SimpleNamespace(success=False, message="injected")
    )
    with pytest.raises(InferenceError, match="injected"):
        triage(LOW)


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(candidate=None),
        lambda p: p["candidate"].__setitem__(0, [-1, 1]),
        lambda p: p["candidate"].__setitem__(0, [1, 0]),
        lambda p: p["candidate"].__setitem__(0, [True, 1]),
        lambda p: p["request"].update(action="stop"),
        lambda p: p["request"].update(spend=1),
        lambda p: p["request"]["numerical"].update(attempted=False),
        lambda p: p["initial"].update(alpha=[1, 20]),
        lambda p: p["initial"].update(target=1),
        lambda p: p["points"].reverse(),
        lambda p: p.update(threshold="0.45"),
        lambda p: p.update(forecasts={"measure": {}}),
    ],
)
def test_tampering_is_rejected(change):
    p = triage(LOW)
    change(p)
    with pytest.raises(ValueError):
        v.verify_plan(p, BASE)


def test_no_candidate_on_blocked_gate():
    p = triage("0.45")
    p["candidate"] = p["initial"]["dual"][0]
    with pytest.raises(ValueError, match="unexpected refinement"):
        v.verify_plan(p)


def test_recovery_degeneracy_and_bounded_export():
    assert refinement._independent_solution([[0, 1, 3], [0, 2, 6]], 2) is None
    assert refinement._independent_solution([[0, 1, 3], [1, 2, 8]], 2) == [2, 3]
    assert refinement._export([F(2**140)]) is None
    assert refinement._export([F(1, 2**140)]) == [[0, 1]]
    assert refinement._recover(np.eye(2), np.array([1, 1]), np.zeros(2), np.ones(2)) is None


def test_cli_and_isolated_verification(tmp_path):
    dst = tmp_path / "plan.json"
    command = [
        sys.executable,
        "-m",
        "axiom",
        "plan",
        "examples/counts.json",
        "--target",
        "3",
        "--threshold",
        LOW,
        "--budget",
        "8192",
        "--policy",
        "triage",
        "--out",
        str(dst),
    ]
    report = json.loads(subprocess.check_output(command, cwd=ROOT))
    check = json.loads(
        subprocess.check_output(
            [
                sys.executable,
                "-I",
                "-S",
                "standalone/verify.py",
                str(dst),
                "--counts",
                "examples/counts.json",
            ],
            cwd=ROOT,
        )
    )
    assert check["decision"] == "above" and check["plan_sha256"] == report["plan_sha256"]
    assert check["request"]["action"] == "refine" and check["counts_matched"]


def test_trial_and_adversarial_replay():
    row = simulate.trial(np.random.default_rng(33197), 0)
    results, stats = audit.verify_trial(row, 0)
    assert stats["failures"] == 0 and results["replica"] == 0
    broken = deepcopy(row)
    broken["baseline"]["choices"]["stress"]["triage"]["request"]["numerical"]["gap"] = "0"
    with pytest.raises(ValueError):
        audit.verify_trial(broken, 0)
    row["increments"]["measure"]["y"][0] += 1
    with pytest.raises(ValueError):
        audit.verify_trial(row, 0)


def test_simultaneous_limits_and_stress_ties():
    assert audit.quantized([1, 512]) == [0, 256] and audit.quantized([3, 512]) == [2, 256]
    rate = summarize.interval(4800, 0)
    assert F(rate["low"]) == 0 and 0 < F(rate["high"]) < F(1, 500)
    pair = summarize.interval(4800, 0, 0)
    assert F(pair["low"]) == -F(pair["high"]) < 0
    assert F(pair["high"]) > F(rate["high"])
    with pytest.raises(ValueError):
        summarize.interval(10, 8, 3)


def test_rounded_stress_record_replays_without_changing_boxes():
    folder = ROOT / "examples/triage"
    counts = v.load(folder / "stress-counts.json")
    p = v.load(folder / "stress-triage.json")
    c = v.load(folder / "stress-resolution.json")
    assert c["initial"] == p["initial"]
    assert v.inspect_proof(c, counts=counts)["stage"] == "collect"
    assert v.inspect_proof(p, counts=counts)["decision"] == "at_or_below"
    assert p["request"]["action"] == "refine"
    native = adaptive.plan(counts, 3, "0.25", 12288, policy="triage")
    assert native["request"]["action"] == "stop"
    assert simulate.stress(native["initial"]) == p["initial"]
    p["candidate"] = c["initial"]["dual"][1]
    with pytest.raises(ValueError):
        v.verify_plan(p)


@pytest.mark.parametrize("m,n", [(3, 2), (8, 8)])
def test_non_square_and_largest_design(m, n):
    counts = dict(y=[100] * m, cal=[[100] * n for _ in range(m)])
    p = adaptive.plan(counts, n - 1, "0.5", 800, policy="triage")
    assert v.inspect_proof(p, counts=counts)["request"]["numerical"]["gate"] == "straddles"
    req = p["request"]

    def spread(total):
        return [total // m + int(i < total % m) for i in range(m)]

    inc = (
        {"y": spread(800)}
        if req["action"] == "measure"
        else {"cal": [[k] * n for k in spread(req["per_state"])]}
    )
    proof, limits = adaptive.finish(p, inc)
    assert len(json.dumps(proof, indent=2).replace("\n", "\r\n")) < v.MAX_BYTES
    assert v.verify_adaptive(proof, pinned=p, initial=counts, increment=inc) == limits
