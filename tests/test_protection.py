"""Cross-check the operating contract against the adaptive Lean bridge."""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import runpy

import pytest

from axiom.adaptive import finish, plan

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
BRIDGE = runpy.run_path(str(ROOT / "scripts/formal.py"))
A = runpy.run_path(str(ROOT / "scripts/check_adaptive.py"))
V = BRIDGE["V"]


@pytest.mark.parametrize(
    "case,verdict,side",
    [("stop", "above", None), ("lower", "above", 0), ("upper", "at_or_below", 1)],
)
def test_terminal_baseline_export(case, verdict, side):
    path = EX / f"triage/{case}-plan.json"
    raw = V["load"](path)
    before = deepcopy(raw)
    cert, info = BRIDGE["checked"](path, counts=EX / "counts.json", threshold=raw["threshold"])
    assert BRIDGE["completed_prefix"](raw, info) == cert
    assert raw == before
    assert info["stage"] == "complete" and info["decision"] == verdict
    initial = raw["initial"]
    assert cert == dict(initial, dual=cert["dual"])
    actual = V["_verify"](cert, initial["counts"], prefix=True)
    assert actual == (F(info["lower"]), F(info["upper"]))
    if side is None:
        assert cert == initial
    else:
        assert cert["dual"][side] == raw["candidate"]
        assert cert["dual"][1 - side] == initial["dual"][1 - side]
        old = V["_verify"](initial, initial["counts"], prefix=True)
        assert V["decide"](*old, F(raw["threshold"])) == "inconclusive"
        assert old[0] <= actual[0] <= actual[1] <= old[1]


@pytest.mark.parametrize("name", ["measure", "calibrate", "unresolved"])
def test_no_export_before_increment(name):
    path = EX / f"triage/{name}-plan.json"
    with pytest.raises(ValueError, match="pending"):
        BRIDGE["checked"](path, counts=EX / "counts.json", threshold=V["load"](path)["threshold"])


@pytest.mark.parametrize("side", ["lower", "upper"])
def test_reject_refinement_tampering(tmp_path, side):
    obj = V["load"](EX / f"triage/{side}-plan.json")
    obj["candidate"][0] = [-1, 1]
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(obj))
    with pytest.raises(ValueError):
        BRIDGE["checked"](path, counts=EX / "counts.json", threshold=obj["threshold"])


@pytest.mark.parametrize("cost,action,ticks", [(1, "calibrate", 1), (4, "measure", 49)])
def test_weighted_examples(cost, action, ticks):
    counts = V["load"](EX / "counts.json")
    locked = plan(counts, 3, "0.45", 8192, calibration_cost=cost, protection="weighted")
    assert locked == V["load"](EX / f"protection/{action}-plan.json")
    inc = V["load"](EX / f"adaptive/{action}-increment.json")
    data, _ = finish(locked, inc)
    assert data == V["load"](EX / f"protection/{action}-result.json")
    first = list(A["rows"](locked))
    last = list(A["rows"](locked, data["final"]))
    assert len(first) == len(last) == 20
    for (base, (t, n, r)), (end, (u, m, s)) in zip(first, last, strict=True):
        assert t == u == ticks
        assert base[0] == 0 and end[0] == A["ACTIONS"].index(action)
        assert r == F(1, 40000) and s == F(49, 40000)
        assert m - n == (end[-1] if (action == "measure") == (base[5] == 0) else 0)


def test_budget_not_increased_after_selection():
    proof = V["load"](EX / "protection/measure-result.json")
    proof["final"]["alpha"] = proof["plan"]["alpha"]
    with pytest.raises(ValueError, match="analysis changed"):
        V["verify_adaptive"](proof)


def test_fixed_label_must_be_retained():
    proof = V["load"](EX / "regions/win-cross-result.json")
    rows = proof["final"]["region"]["rows"]
    rows[0] = (rows[0] + 1) % len(proof["final"]["counts"]["y"])
    with pytest.raises(ValueError, match="region"):
        V["verify_adaptive"](proof)
