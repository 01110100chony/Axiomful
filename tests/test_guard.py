"""Operational safety and the finite-sample contracts of the two-look guard."""

from fractions import Fraction as F
from itertools import combinations_with_replacement, product
import json
from math import comb
from pathlib import Path
import subprocess
import sys

import pytest

from axiom_portable import guard as g, verify as v
from experiments.guard import boundary, models, study

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "results/guard"
PLAN = dict(
    source=4096, history=2048, pilot=128, total=1024, threshold="0.5", tolerance="0.05", max_gap="0"
)
DATA = dict(source=3300, history=[2048, 0], pilot=[128, 0])


def test_default_quarantines_despite_decisive_conditional_arithmetic():
    report = g.evaluate(PLAN, DATA)
    assert report["conditional_looks"][0]["result"] == "above"
    assert report["decision"] == "inconclusive" and report["interval"] is None
    assert report["history_action"] == "quarantine"
    assert report["action"] == "assumptions_required"
    assert not report["assumptions_verified"]
    assumed = g.evaluate(PLAN, DATA, assume_model=True)
    assert assumed["history_action"] == "within_tolerance"
    assert assumed["decision"] == "above" and assumed["controls_used"] == 256
    assert assumed["action"] == "use_current" and not assumed["assumptions_verified"]


@pytest.mark.parametrize("history", [[2048, 0], [0, 2048], [1024, 1024], [123, 430]])
def test_current_decision_cannot_be_overruled_by_history(history):
    expected = g.evaluate(PLAN, DATA, assume_model=True)
    changed = g.evaluate(PLAN, dict(DATA, history=history), assume_model=True)
    assert all(
        changed[k] == expected[k] for k in ("action", "decision", "interval", "controls_used")
    )
    if history != [2048, 0]:
        assert changed["history_action"] == "retire"


def test_reversed_and_singular_response():
    reverse = g.evaluate(PLAN, dict(DATA, pilot=[0, 128]), assume_model=True)
    assert reverse["decision"] == "at_or_below"
    singular = dict(DATA, pilot=[64, 64], source=2048)
    first = g.evaluate(PLAN, singular, assume_model=True)
    assert first["action"] == "recalibrate" and first["additional_per_state"] == 896
    assert first["interval"] is None
    second = g.evaluate(PLAN, singular, dict(additional=[448, 448]), assume_model=True)
    assert second["action"] == "withhold" and second["controls_used"] == 2048
    assert second["interval"] == ["0", "1"]


def test_already_exhausted_and_early_stop():
    data = dict(DATA, source=2048)
    assert g.evaluate(dict(PLAN, total=128), data, assume_model=True)["action"] == "withhold"
    for plan, record in ((dict(PLAN, total=128), data), (PLAN, DATA)):
        with pytest.raises(ValueError, match="no top-up"):
            g.evaluate(plan, record, dict(additional=[0, 0]), assume_model=True)


def test_negative_increment_and_wrong_cumulative_input():
    data = dict(DATA, source=2048)
    for inc in ([-1, 0], [1024, 0], [0, 897], [True, 0], [1], [1, 2, 3]):
        with pytest.raises(ValueError):
            g.evaluate(PLAN, data, dict(additional=inc), assume_model=True)


def test_disjoint_control_intervals_never_return_direction():
    out = g.evaluate(PLAN, dict(DATA, source=2048), dict(additional=[0, 896]), assume_model=True)
    last = out["conditional_looks"][1]
    assert last["result"] == "control_conflict" and last["drift_ticks"] is None
    assert out["action"] == "withhold" and out["decision"] == "inconclusive"


def test_source_outside_both_columns_is_terminal():
    out = g.evaluate(PLAN, dict(DATA, source=0, pilot=[128, 128]), assume_model=True)
    assert out["conditional_looks"][0]["result"] == "source_conflict"
    assert out["action"] == "withhold" and out["additional_per_state"] == 0


def test_hidden_channel_can_have_identical_observations():
    x, d, gap, visible = models.law("twin", models.SIZES)
    y, e, _, hidden = models.law("hidden", models.SIZES)
    assert x > F(1, 2) > y and visible == hidden and d == e == gap == 0
    assert visible[0][1] == F(141, 250)
    case = dict(source=2310, history=[1966, 82], pilot=[983, 41])
    small = dict(PLAN, pilot=1024)
    assert g.evaluate(small, case, assume_model=True)["decision"] == "above"
    wide = g.evaluate(dict(small, max_gap="0.2"), case, assume_model=True)
    assert wide["decision"] == "inconclusive"
    a, b = map(F, wide["interval"])
    assert a <= y < x <= b


@pytest.mark.parametrize(
    "key,value",
    [
        ("source", True),
        ("pilot", 0),
        ("pilot", 1025),
        ("total", 32769),
        ("history", -1),
        ("threshold", 1),
        ("threshold", " .5"),
        ("tolerance", "1.2"),
        ("max_gap", "0.00000000001"),
        ("max_gap", None),
        ("alpha", "0.05"),
        ("extra", 0),
    ],
)
def test_invalid_plan(key, value):
    with pytest.raises(ValueError):
        g.evaluate(dict(PLAN, **{key: value}), DATA)


@pytest.mark.parametrize(
    "key,value",
    [
        ("source", 4097),
        ("source", False),
        ("history", [-1, 0]),
        ("pilot", [129, 0]),
        ("pilot", [1]),
        ("actual", None),
    ],
)
def test_invalid_counts(key, value):
    with pytest.raises(ValueError):
        g.evaluate(PLAN, dict(DATA, **{key: value}))


def test_maximum_drift_is_sharp_and_ties_are_explicit():
    bands = list(combinations_with_replacement(range(3), 2))
    for a, b, c, d in product(bands, repeat=4):
        ds = [
            max(abs(i - k), abs(j - m))
            for i, j, k, m in product(*(range(lo, hi + 1) for lo, hi in (a, b, c, d)))
        ]
        assert g.distance([a, b], [c, d]) == (min(ds), max(ds))
    tick = v.GRID // 20
    assert g.classify((tick, tick), F(1, 20)) == "within"
    assert g.classify((tick, tick + 1), F(1, 20)) == "unresolved"
    assert g.classify((tick + 1, tick + 2), F(1, 20)) == "exceeded"


def test_early_and_late_bands_are_nested():
    for i, j in product(range(5), repeat=2):
        data = dict(DATA, source=2048, pilot=[125, 3])
        emitted = g.evaluate(PLAN, data, dict(additional=[890 + i, 2 + j]), assume_model=True)
        a, b = emitted["conditional_looks"]
        for key in ("drift_ticks", "interval"):
            l1, r1 = map(F, a[key])
            l2, r2 = map(F, b[key])
            assert l1 <= l2 <= r2 <= r1


def test_all_count_values_at_small_sizes_against_direct_binomial_sums():
    for n in range(1, 14):
        for k in range(1, n + 1):
            tick = v.lower_tick(k, n, g.RATE)
            for p in (tick, tick + 1):
                tail = sum(comb(n, i) * p**i * (v.GRID - p) ** (n - i) for i in range(k, n + 1))
                assert (280 * tail <= v.GRID**n) == (p == tick)


def test_boundary_ranges_against_pointwise_guard():
    # Includes exact equality at the threshold and empty projected intervals.
    bands = [(i, j) for i in range(7) for j in range(i, 7)]
    source = [(max(0, i - 1), min(6, i + 1)) for i in range(7)]
    for a, b in product(bands, repeat=2):
        if a[0] <= b[1]:
            continue
        u, w, r, s = boundary.ranges(
            (a, b), [2 * q[0] for q in source], [2 * q[1] for q in source], 0, 7
        )
        for i, q in enumerate(source):
            out = v.binary_project(q, a, b, 0)
            result = None if out is None else v.decide(*out, F(1, 2))
            assert result == (
                "at_or_below"
                if u <= i < w
                else "inconclusive"
                if w <= i < r
                else "above"
                if r <= i < s
                else None
            )


def test_prespecified_hardware_and_exact_risk():
    study.check_design()
    stats = json.loads((DIR / "archive.json").read_bytes())["groups"]["128/0"]
    assert stats["cases"] == 80 and stats["old_wrong"] == 4 and stats["no_alarm_wrong"] == 2
    assert stats["guard_issued"] == stats["full_issued"] == 56
    assert stats["guard_controls"] < stats["full_controls"] and stats["guard_wrong"] == 0
    bound = json.loads((DIR / "boundary.json").read_bytes())
    assert bound["wrong_given_issued"][0] <= bound["grid"] // 2 <= bound["wrong_given_issued"][1]
    assert bound["omitted"][1] <= 32
    assert sum(F(1, 280) for _ in range(14)) == F(1, 20)


def cli(*args, package=False):
    tool = ["-m", "axiom", "guard"] if package else ["-I", "-S", "standalone/guard.py"]
    return subprocess.run(
        [sys.executable, *tool, DIR / "plan.json", *args], cwd=ROOT, capture_output=True, text=True
    )


@pytest.mark.parametrize("package", [False, True])
def test_replay_against_external_inputs(tmp_path, package):
    path = tmp_path / "report.json"
    args = [DIR / "counts.json", "--assume-model", "--increment", DIR / "increment.json"]
    p = cli(*args, "--out", path, package=package)
    assert p.returncode == 0, p.stderr
    result = json.loads(path.read_bytes())
    assert result == json.loads((DIR / "final.json").read_bytes()) == json.loads(p.stdout)
    assert cli(*args, "--out", path).returncode == 2
    assert cli(*args, "--check", path).returncode == 0
    assert cli(DIR / "counts.json", "--check", path).returncode == 2
    for key, value in (("model_asserted", 1), ("decision", "above"), ("interval", None)):
        path.write_text(json.dumps(dict(result, **{key: value})))
        assert cli(*args, "--check", path).returncode == 2


@pytest.mark.parametrize("bad", ["null", '{"source":1,"source":2}', '{"source":NaN}', "[]", "1.2"])
def test_malformed_increment(bad, tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(bad)
    assert cli(DIR / "counts.json", "--increment", path).returncode == 2
