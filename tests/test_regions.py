"""Coverage, independent row selection, frozen acquisition and portable proof adversaries."""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from axiom.adaptive import plan, finish
from axiom.certificate import infer
from axiom.lp import InferenceError
from axiom_portable import verify as v
from experiments.regions import audit, check, exact, simulate, summarize

ROOT = Path(__file__).resolve().parents[1]
BASE = v.load(ROOT / "examples/counts.json")


def workflow(**kw):
    return plan(BASE, 3, "0.45", 8192, policy="triage", region="cross", **kw)


@pytest.mark.parametrize("stream", range(5))
def test_own_observations_cannot_change_own_focus(stream):
    data = deepcopy(BASE)
    orig = v.region_definition(data, 3, "cross")["rows"]
    for i in range(4):
        extreme = [int(k == i) * 1000 for k in range(4)]
        if stream == 0:
            data["y"] = extreme
        else:
            for k, row in enumerate(data["cal"]):
                row[stream - 1] = extreme[k]
        assert v.region_definition(data, 3, "cross")["rows"][stream] == orig[stream]


def test_different_column_sizes_absolute_contrast_and_tie_breaking():
    d = dict(y=[20, 10, 10], cal=[[300, 1], [50, 4], [50, 5]])
    assert v.region_definition(d, 1, "cross")["rows"] == [0, 0, 0]
    tied = dict(y=[1, 1, 1], cal=[[1, 1], [1, 1], [1, 1]])
    assert v.region_definition(tied, 0, "cross")["rows"] == [0, 0, 0]
    proof, lim = infer(d, 1, region="cross")
    assert v.verify(proof, d) == lim


@pytest.mark.parametrize("mode,row", [("focus", 3), ("cross", None)])
def test_repair_and_independent_tail_budget(mode, row):
    cert, _ = infer(BASE, 3, region=mode, focus_row=row, precision=64)
    m, n = v.dimensions(BASE)
    half = F(1, 20) / (2 * (n + 1))
    low, high = cert["R"]
    streams = [(BASE["y"], *cert["q"]), *zip(zip(*BASE["cal"]), zip(*low), zip(*high))]
    total = F(0)
    for idx, (data, lo, hi) in enumerate(streams):
        for i, (k, a, b) in enumerate(zip(data, lo, hi, strict=True)):
            share = F(3, 4) if i == cert["region"]["rows"][idx] else F(1, 4 * (m - 1))
            total += 2 * share * half
            assert v.tail_ok(k, sum(data), a, half * share)
            assert v.tail_ok(sum(data) - k, sum(data), v.GRID - b, half * share)
    assert total == F(1, 20)
    assert v.inspect_proof(cert)["independent_streams_required"] == (mode == "cross")


@pytest.mark.parametrize(
    "opts",
    [
        dict(region="auto"),
        dict(region="focus"),
        dict(region="focus", focus_row=True),
        dict(region="focus", focus_row=4),
        dict(region="focus", focus_row=-1),
        dict(region="cross", focus_row=3),
        dict(focus_row=3),
        dict(region="cross", design="fresh_after_pilot"),
    ],
)
def test_reject_malformed_design(opts):
    with pytest.raises(ValueError):
        infer(BASE, 3, **opts)


@pytest.mark.parametrize("policy", ["contrast", "sensitivity", "resolution"])
def test_reject_unimplemented_policies(policy):
    with pytest.raises(ValueError, match="triage"):
        plan(BASE, 3, "0.45", 8192, policy=policy, region="cross")


def test_fixed_and_adaptive_tags_cannot_be_swapped():
    proof, _ = infer(BASE, 3, region="focus", focus_row=3)
    proof["region"]["rows"][0] = 2
    with pytest.raises(ValueError):
        v.verify(proof)
    proof["region"]["rows"] = [2] * 5
    with pytest.raises(ValueError, match="narrow"):
        v.verify(proof)
    proof["version"] = "axiom/1"
    with pytest.raises(ValueError):
        v.verify(proof)
    proof.pop("region")
    with pytest.raises(ValueError, match="narrow"):
        v.verify(proof)
    p = workflow()
    with pytest.raises(ValueError):
        v.verify(p["initial"])


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p["initial"]["region"]["rows"].__setitem__(0, True),
        lambda p: p["initial"]["region"]["rows"].__setitem__(1, 1),
        lambda p: p["initial"]["region"].update(mode="focus"),
        lambda p: p["initial"]["region"].update(share="0.80"),
        lambda p: p["forecasts"]["measure"]["projection"]["region"]["rows"].__setitem__(0, 2),
        lambda p: p["forecasts"]["calibrate"]["projection"].pop("region"),
        lambda p: p["forecasts"]["calibrate"]["projection"].update(version="axiom/projection-1"),
    ],
)
def test_reject_changing_the_selected_region(change):
    p = workflow()
    change(p)
    with pytest.raises(ValueError):
        v.verify_plan(p)


@pytest.mark.parametrize("protection", ["symmetric", "weighted"])
def test_whole_envelope_and_terminal_region_lock(protection):
    p = workflow(protection=protection)
    inc = v.load(ROOT / f"examples/adaptive/{p['request']['action']}-increment.json")
    terminal, lim = finish(p, inc)
    assert v.verify_adaptive(terminal, pinned=p, initial=BASE, increment=inc) == lim
    terminal["final"]["region"]["rows"][0] = 2
    with pytest.raises(ValueError, match="confidence region"):
        v.verify_adaptive(terminal)
    assert p["initial"]["region"]["rows"][0] == 3


def test_incompatible_observed_marginals_do_not_issue_a_plan():
    d = dict(y=[300, 300, 400], cal=[[300, 400], [400, 300], [300, 300]])
    with pytest.raises(InferenceError):
        plan(d, 1, "0.5", 300, policy="triage", region="cross", calibration_cost=50)


def test_actual_shift_keeps_initial_rule():
    # A small change in measured frequencies breaks an initial tie for a nuisance stream.
    d = dict(y=[350, 350, 300], cal=[[300, 400], [400, 300], [300, 300]])
    locked = plan(d, 1, "0.5", 300, policy="triage", region="cross", calibration_cost=50)
    assert locked["request"]["action"] == "measure"
    proof, _ = finish(locked, dict(y=[120, 105, 75]))
    first = locked["initial"]["region"]
    assert proof["final"]["region"] == first
    updated = v.region_definition(proof["final"]["counts"], 1, "cross")
    assert updated != first
    proof["final"]["region"] = updated
    with pytest.raises(ValueError, match="changed confidence region"):
        v.verify_adaptive(proof)


def test_portable_cli(tmp_path):
    path = tmp_path / "new.json"
    cli = [
        sys.executable,
        "-m",
        "axiom",
        "plan",
        "examples/counts.json",
        "--target",
        "3",
        "--threshold",
        "0.45",
        "--budget",
        "8192",
        "--policy",
        "triage",
        "--region",
        "cross",
        "--out",
        str(path),
    ]
    r = json.loads(subprocess.check_output(cli, cwd=ROOT))
    checked = json.loads(
        subprocess.check_output(
            [
                sys.executable,
                "-I",
                "-S",
                "standalone/verify.py",
                str(path),
                "--counts",
                "examples/counts.json",
            ],
            cwd=ROOT,
        )
    )
    assert checked["plan_sha256"] == r["plan_sha256"] and checked["region"]["mode"] == "cross"


def test_exact_invalid_selection_and_two_prefix_coverage():
    r = exact.invalid_selection()
    assert F(r["fixed"]) <= F(r["budget"]) < F(r["own"])
    assert F(r["fixed_family"]) < F(1, 20) < F(r["own_family"])
    q = exact.exact_family()
    assert q["paths"] == 21**6
    assert all(F(x) >= F(19, 20) for x in q["coverage"].values())


def test_study_replay_and_anti_substitution():
    row = simulate.trial(np.random.default_rng(221500), 0)
    check.recreate(np.random.default_rng(221500), row)
    result, stats = audit.verify_trial(row, 0)
    assert stats["failures"] == 0
    assert check.assignments(row["counts"]) == result["results"]["cross"]["rows"]
    assert summarize.paired([result], "cross", "correct")["n"] == 1
    assert summarize.paired([], "focus", "correct") is None
    row["plans"]["cross"] = deepcopy(row["plans"]["uniform"])
    with pytest.raises(ValueError, match="wrong arm"):
        audit.verify_trial(row, 0)
