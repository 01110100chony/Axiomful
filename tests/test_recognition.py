"""Exact mixtures, cap semantics, evidence binding and simulation audit."""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys

import pytest

from axiom.recognition import certify
from axiom_portable import recognition as v
from experiments.recognition import audit, design
from experiments.recognition.examples import fixtures

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/recognition"
PLAN = EX / "plan.csv"
DATA = ROOT / "results/recognition"
G = v.GRID


def point(p):
    return [G * p // 100] * 2


@pytest.mark.parametrize(
    ("name", "cap", "answer", "alert"),
    [
        ("recovery", "0.25", "above", True),
        ("recovery", "0.5", "inconclusive", True),
        ("down", "0.75", "at_or_below", True),
        ("partial", "0.75", "inconclusive", False),
        ("recognized", "1", "inconclusive", False),
        ("asymmetric", "0.75", "inconclusive", True),
    ],
)
def test_installed_and_portable(tmp_path, name, cap, answer, alert):
    obs = EX / (name + ".csv")
    evidence = EX / (name + ".json")
    saved = json.loads(evidence.read_bytes())
    proof, info = certify(PLAN, obs, recognition_max=cap)
    assert proof == saved
    assert info["control_alert"] is alert and info["decision"] == answer
    assert (
        info["verified"] and not info["model_verified"] and not info["recognition_bound_verified"]
    )
    assert "recognition_max" not in proof
    no_cap = v.inspect(proof, PLAN, obs)
    assert no_cap["status"] == "bound_required" and no_cap["interval"] is None
    assert no_cap["decision"] == "inconclusive"
    for file in ["blind.py", "verify.py", "temporal.py", "recognition.py"]:
        shutil.copyfile(ROOT / "standalone" / file, tmp_path / file)
    cmd = [
        sys.executable,
        "-I",
        "-S",
        "recognition.py",
        str(evidence),
        "--plan",
        str(PLAN),
        "--observed",
        str(obs),
    ]
    for result in (no_cap, info):
        output = subprocess.run(cmd, cwd=tmp_path, check=True, capture_output=True)
        assert json.loads(output.stdout) == result
        cmd.extend(["--recognition-max", cap])


def test_exact_pair_and_separate_recognition():
    # The two worlds from the preceding study occur at opposite endpoints.
    boxes = [point(55), point(100), point(0), point(100), [G // 40] * 2]
    assert v.project(boxes, F(0)) == (F(7, 13), F(7, 13))
    assert v.project(boxes, F(3, 4)) == (F(1, 2), F(7, 13))
    assert v.decide(v.project(boxes, F(3, 4))) == "inconclusive"
    # At R = 1 hidden C can be entirely recognized. For every x take
    # u = v = 11/20, rC = 1 and rD = 21/22. These recreate every observed rate.
    u = w = F(11, 20)
    assert u + F(1) * (1 - u) == 1 and w * (1 - F(21, 22)) == F(1, 40)
    assert v.project(boxes, F(1)) == (0, 1)
    # A disjoint visible interval can still constrain the latent rate at R = 1.
    assert v.expand((F(1, 40), F(1, 40)), (F(0), F(0)), F(1)) == (F(1, 40), F(1))
    assert v.project([point(55), point(100), point(0), point(100), point(0)], F(1)) == (0, 1)


def test_threshold_constant_reversed_and_infeasible():
    a, b = point(100), point(0)
    for k, answer in [(-1, "at_or_below"), (0, "at_or_below"), (1, "above")]:
        r = v.project([[G // 2 + k] * 2, a, b, a, b], F(0))
        assert r == (F(G // 2 + k, G),) * 2 and v.decide(r) == answer
    assert v.project([point(35), b, a, b, a], F(0)) == (F(65, 100),) * 2
    assert v.project([point(35), b, a, point(35), point(35)], F(0)) == (0, 1)
    assert v.project([point(80), b, a, point(25), point(25)], F(0)) is None
    assert v.decide(None) == "inconclusive"
    assert v.project([point(40), a, b, point(60), point(50)], F(0)) is None


@pytest.mark.parametrize(
    "bad", ["-1", "1.001", ".5", "5e-1", "NaN", "1/2", "0,25", "", True, 0.5, "0." + "1" * 81]
)
def test_invalid_bound(bad):
    data = json.loads((EX / "partial.json").read_bytes())
    with pytest.raises(ValueError):
        v.inspect(data, PLAN, EX / "partial.csv", recognition_max=bad)


@pytest.mark.parametrize(
    "fault",
    [
        "assumption",
        "count",
        "tail",
        "inverted",
        "float",
        "bool",
        "grid",
        "plan",
        "log",
        "slots",
        "version",
        "other",
        "truncated",
    ],
)
def test_untrusted_evidence(fault):
    original = json.loads((EX / "partial.json").read_bytes())
    p = deepcopy(original)
    observed = EX / "partial.csv"
    if fault == "assumption":
        p["recognition_max"] = "0"
    if fault == "count":
        p["counts"][0] += 1
    if fault == "tail":
        p["bands"][0] = [G // 2, G // 2]
    if fault == "inverted":
        p["bands"][0].reverse()
    if fault == "float":
        p["bands"][0][0] = float(p["bands"][0][0])
    if fault == "bool":
        p["counts"][2] = False
    if fault == "grid":
        p["bands"][1][1] = G + 1
    if fault == "plan":
        p["plan_sha256"] = "0" * 64
    if fault == "log":
        p["observed_sha256"] = "0" * 64
    if fault == "slots":
        observed = PLAN
    if fault == "version":
        p["version"] = "axiom/blind-1"
    if fault == "other":
        observed = EX / "recognized.csv"
    if fault == "truncated":
        del p["bands"][-1]
    with pytest.raises(ValueError):
        v.inspect(p, PLAN, observed, recognition_max="0.25")


def test_randomized_envelopes_against_independent_clipping():
    source = Random(88005)
    for _ in range(700):
        boxes = [sorted(source.choices(range(101), k=2)) for _ in range(5)]
        boxes = [[i * (G // 100), j * (G // 100)] for i, j in boxes]
        last = None
        for cap in [0, 1, 25, 75, 99, 100]:
            interval = v.project(boxes, F(cap, 100))
            alt = audit.clip(boxes, cap, 50)
            if last is not None:
                assert interval is not None and interval[0] <= last[0] <= last[1] <= interval[1]
            if interval is None:
                assert alt is None
            else:
                assert interval == (F(alt[0], alt[1]), F(alt[2], alt[3]))
                assert (interval[0] <= F(1, 2) <= interval[1]) != alt[5]
            last = interval


def test_exact_physical_witnesses():
    rng = Random(2700)
    for _ in range(800):
        x, a, b, u, w, c, d = [F(rng.randint(0, 100), 100) for i in range(7)]
        p = [x * u + (1 - x) * w, a, b, (1 - c) * u + c * a, (1 - d) * w + d * b]
        assert all((v0 * G).denominator == 1 for v0 in p)
        rates = [[int(v0 * G)] * 2 for v0 in p]
        claimed = v.project(rates, max(c, d))
        assert claimed is not None and claimed[0] <= x <= claimed[1]


def test_saved_study_and_examples():
    for name, raw in fixtures():
        assert raw == (EX / name).read_bytes()
    assert audit.audit(DATA) == json.loads((DATA / "audit.json").read_bytes())
    stored = json.loads((DATA / "summary.json").read_bytes())
    assert stored["protocol"] == design.digest() and stored["success"]
    assert stored["valid_cells"] == 180 and stored["false_cap_wrong"] == 8159
    full = json.loads((DATA / "crosscheck.json").read_bytes())
    assert full["intervals"] == 2359296 and full["nested_pairs"] == 1966080


def test_svg():
    from xml.etree import ElementTree
    from experiments.recognition.plot import render

    text = render(DATA)
    assert text.encode() == (DATA / "comparison.svg").read_bytes()
    assert ElementTree.fromstring(text).tag == "{http://www.w3.org/2000/svg}svg"
    assert "97.85%" in text and "71.89%" in text


def test_sensitivity_and_widths():
    import csv
    from experiments.recognition.sensitivity import records, render

    assert render().encode() == (DATA / "sensitivity.html").read_bytes()
    demos = records()
    assert len(demos) == 5
    for example in demos:
        assert len(example["curve"]) == 101
        last = None
        for lft, rgt, a, b, decision in example["curve"]:
            x, y = F(a), F(b)
            assert lft <= x * 10000 < lft + 1 and rgt - 1 < y * 10000 <= rgt
            assert decision == v.decide((x, y))
            if last:
                assert x <= last[0] <= last[1] <= y
            last = x, y
    assert demos[0]["curve"][47][-1] == "above"
    assert demos[0]["curve"][48][-1] == "inconclusive"
    with (DATA / "widths.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 288
    for i in range(0, len(rows), 6):
        last = 0
        for r in rows[i : i + 6]:
            a, b = int(r["mean_low"]), int(r["mean_high"])
            assert last <= a <= b <= G and b - a <= 2
            assert int(r["compatible"]) == design.R
            last = a
