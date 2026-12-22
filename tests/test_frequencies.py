from copy import deepcopy
from decimal import Decimal, localcontext
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from axiom.adaptive import finish, plan
from axiom_portable import verify as v
from experiments.frequencies import audit, check, simulate, summarize
from experiments.frequencies.design import B, CFG, T, world

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples/frequencies"


def example(action, name):
    return v.load(DATA / f"{action}-{name}.json")


def test_crosscheck_all_populations():
    for i in range(10):
        R, x = simulate.population_at(i)
        R2, q = check.population(i)
        assert x[3] == float(world(i)[3])
        assert np.allclose(R.sum(axis=0), 1) and np.isclose(x.sum(), 1)
        assert np.allclose(R, R2) and np.allclose(R @ x, q)
        assert (x[3] > float(T)) == bool(i % 2)
    for i in (-1, True, 10):
        with pytest.raises(ValueError):
            world(i)


@pytest.mark.parametrize("action,decision", [("measure", "inconclusive"), ("calibrate", "above")])
def test_realized_contrast_plan_and_portable_proof(action, decision):
    counts = example(action, "counts")
    locked = plan(counts, 3, "0.25", B, policy="contrast")
    assert locked == example(action, "plan")
    inc = example(action, "increment")
    result, lim = finish(locked, inc)
    assert result == example(action, "result")
    assert result["final"]["alpha"] == [1, 40]
    assert v.verify_adaptive(result, pinned=locked, initial=counts, increment=inc) == lim
    report = v.inspect_proof(result)
    assert report["policy"] == "contrast" and report["decision"] == decision
    assert report["request"]["action"] == action
    with pytest.raises(ValueError):
        finish(locked, example("measure" if action == "calibrate" else "calibrate", "increment"))


def test_choice_ignores_main_frequencies_after_stop_check():
    counts = example("calibrate", "counts")
    prior = plan(counts, 3, "0.25", B, policy="contrast")
    counts["y"][0] -= 5
    counts["y"][1] += 5
    changed = plan(counts, 3, "0.25", B, policy="contrast")
    assert changed["initial"] != prior["initial"]
    assert changed["request"] == prior["request"]
    stopped = plan(counts, 3, "0.99", B, policy="contrast")
    assert stopped["request"]["action"] == "stop" and stopped["request"]["row"] is None
    assert stopped["request"]["spend"] == 0
    with pytest.raises(ValueError):
        finish(stopped, example("calibrate", "increment"))


def test_exact_score_against_independent_decimal_formula():
    counts = example("measure", "counts")
    cal = counts["cal"]
    i, m, c = v.contrast_scores(cal, 12288, 3, T, B, B // 4)
    with localcontext() as ctx:
        ctx.prec = 85
        scale = 10**12

        def root(x):
            return F(int(x.sqrt() * scale), scale)

        def bound(p, s):
            return (1 - root(Decimal("0.5"))) * root(p * (1 - p) / s)

        p = [
            [Decimal(k + Decimal("0.5")) / (sum(col) + 1) for k, col in zip(row, zip(*cal))]
            for row in cal
        ]
        sep = [abs(row[-1] - sum(row[:-1]) / 3) for row in p]
        assert i == sep.index(max(sep))
        assert m == bound(sum(p[i]) / 4, 12288)
        assert c == sum(bound(vj, 3072) for vj in p[i]) / 4


def test_contrast_rectangular_and_first_row_tie():
    cal = [[900, 100], [100, 900]]
    assert v.contrast_scores(cal, 1500, 1, F(3, 10), 1000, 500)[0] == 0
    counts = dict(cal=[[800, 100], [100, 800], [100, 100]], y=[450, 450, 100])
    result = plan(counts, 1, "0.5", 1001, policy="contrast")
    assert result["request"]["row"] == 0
    assert result["request"]["spend"] + result["request"]["unspent"] == 1001
    assert v.inspect_proof(result)["stage"] == "collect"


def test_unequal_increments_at_equal_frequencies():
    initial = dict(counts=dict(cal=[[50, 50], [50, 50]], y=[50, 50]), target=1)
    request = v.contrast_request(initial, (F(0), F(1)), F(1, 2), 100, 1)
    assert request["measure_score"] != request["calibrate_score"]
    assert request["action"] == "measure"


@pytest.mark.parametrize("n,expected", [(199, "measure"), (200, "measure"), (201, "calibrate")])
def test_identical_scores_use_investment_tie_rule(monkeypatch, n, expected):
    monkeypatch.setattr(v, "contrast_scores", lambda *args: (0, F(1, 7), F(1, 7)))
    initial = dict(counts=dict(cal=[[50, 50], [50, 50]], y=[n, 0]), target=1)
    request = v.contrast_request(initial, (F(0), F(1)), F(1, 2), 100, 1)
    assert request["reason"] == "tie" and request["action"] == expected


def test_plan_weighted_branch_and_tampering():
    base = v.load(ROOT / "examples/counts.json")
    locked = plan(base, 3, "0.45", 8192, policy="contrast", protection="weighted")
    report = v.inspect_proof(locked)
    assert report["protection"] == "weighted" and report["prefix_alpha"] == [1, 1000]
    action = report["request"]["action"]
    inc = v.load(ROOT / f"examples/adaptive/{action}-increment.json")
    result, _ = finish(locked, inc)
    assert result["final"]["alpha"] == report["branch_alpha"][action]
    for field, value in [
        ("row", True),
        ("measure_score", [0, 1]),
        ("calibrate_score", [1, 1]),
        ("spend", 0),
        ("reason", "tie"),
    ]:
        bad = deepcopy(locked)
        bad["request"][field] = value
        with pytest.raises(ValueError):
            v.verify_plan(bad, base)
    with pytest.raises(ValueError):
        v.verify_plan(dict(locked, version="axiom/plan-weighted-1"))
    with pytest.raises(ValueError):
        plan(base, 3, "0.45", 8192, policy="contrast", calibration_cap=512)


def test_audit_and_independent_rng_detect_changes():
    seed = np.random.SeedSequence(CFG["seed"]).spawn(1)[0]

    def rng():
        return np.random.Generator(np.random.PCG64(seed))

    with gzip.open(ROOT / "results/frequencies/part_00.jsonl.gz") as f:
        row = json.loads(f.readline())
    assert simulate.trial(rng(), 0) == row
    check.check_stream(rng(), row)
    records, verified, projections, failures = audit.verify_trial(row, 0)
    assert verified == 6 + projections and not failures and len(records) == 7
    with pytest.raises(ValueError):
        check.check_stream(rng(), dict(row, world=(row["world"] + 1) % 10))
    for role in ("subject", "donor"):
        bad = deepcopy(row)
        bad[role]["contrast"]["action"] = "invalid"
        with pytest.raises(ValueError):
            audit.verify_trial(bad, 0)
    bad = deepcopy(row)
    bad["increments"]["measure"]["y"][0] += 1
    with pytest.raises(ValueError):
        audit.verify_trial(bad, 0)
    bad = deepcopy(row)
    bad["fixed"]["calibrate"] = bad["protected"]["calibrate"]
    with pytest.raises(ValueError):
        audit.verify_trial(bad, 0)


def test_matched_comparison_uses_subject_outcomes_and_excludes_both_stops():
    def record(action, correct):
        return dict(action=action, decision="above" if correct else "inconclusive", correct=correct)

    def trial(a, d):
        return dict(
            contrast=dict(record(a, 1), donor_action=d),
            protected_measure=record("measure", 1),
            protected_calibrate=record("calibrate", 0),
        )

    rows = [
        trial("measure", "calibrate"),
        trial("measure", "measure"),
        trial("measure", "stop"),
        trial("stop", "measure"),
    ]
    result, _ = summarize.compare("fixture", rows, "contrast", "donor", 11)
    assert (result["pairs"], result["different_actions"], result["wins"], result["gain"]) == (
        2,
        1,
        1,
        0.5,
    )


def test_gate_strictness_and_failure_suppression():
    limit = F(1, 50)
    bounds = {
        (p, c): (limit, 2 * limit) for p in CFG["candidates"] for c in (*CFG["controls"], "donor")
    }
    bounds["resolution", "contrast"] = (limit, limit * 2)
    bounds["contrast", "donor"] = (-limit, limit)
    result = summarize.gates(bounds, True)
    assert result["contrast_protected"]["both_positive"]
    assert not result["contrast_fixed"]["both_practical"]
    assert not result["contrast_within"]["equivalent"]
    assert not result["resolution_extra_cost_justified"]
    assert summarize.gates(bounds, False)["status"] == "suppressed"


def test_contrast_cli_and_isolated_verification(tmp_path):
    out = tmp_path / "p.json"
    base = DATA / "measure-counts.json"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "axiom",
            "plan",
            base,
            "--target",
            "3",
            "--threshold",
            "0.25",
            "--budget",
            str(B),
            "--policy",
            "contrast",
            "--out",
            out,
        ],
        check=True,
    )
    report = json.loads(
        subprocess.check_output(
            [sys.executable, "-I", "-S", ROOT / "standalone/verify.py", out, "--counts", base]
        )
    )
    assert report["policy"] == "contrast" and report["request"]["action"] == "measure"
