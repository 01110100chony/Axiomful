"""Randomized temporal design, finite laws, decision boundaries and portable records."""

from copy import deepcopy
import csv
from fractions import Fraction as F
import json
from math import comb, prod
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys

import numpy as np
import pytest

from axiom.temporal import certify, write_schedule
from axiom_portable import temporal as v
from experiments.temporal import audit, design as d, run

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/temporal"
PLAN = EX / "plan.csv"
RESULTS = ROOT / "results/temporal"


@pytest.mark.parametrize(
    ("name", "answer"),
    [("alternating", "at_or_below"), ("phase_up", "inconclusive"), ("ramp", "above")],
)
def test_portable_examples(tmp_path, name, answer):
    observed = EX / (name + ".csv")
    proof = EX / (name + ".json")
    data, info = certify(PLAN, observed)
    assert data == json.loads(proof.read_bytes()) and info["decision"] == answer
    for file in ["temporal.py", "verify.py"]:
        shutil.copyfile(ROOT / "standalone" / file, tmp_path / file)
    cmd = [
        sys.executable,
        "-I",
        "-S",
        "temporal.py",
        str(proof),
        "--schedule",
        str(PLAN),
        "--observed",
        str(observed),
    ]
    p = subprocess.run(cmd, cwd=tmp_path, capture_output=True, check=True)
    assert json.loads(p.stdout) == info
    assert not info["randomization_verified"] and not info["physical_model_verified"]
    cmd[-1] = str(EX / ("phase_up.csv" if name == "ramp" else "ramp.csv"))
    assert subprocess.run(cmd, cwd=tmp_path, capture_output=True).returncode == 2


@pytest.mark.parametrize(
    "fault",
    ["extra", "version", "boolean", "negative", "total", "flipped", "digest", "product", "missing"],
)
def test_corrupted_proof(fault):
    data = deepcopy(json.loads((EX / "ramp.json").read_bytes()))
    if fault == "version":
        data["version"] = "axiom/other"
    if fault == "extra":
        data["threshold"] = 1
    if fault == "boolean":
        data["histogram"][0] = False
    if fault == "negative":
        data["histogram"][0] = -1
    if fault == "total":
        data["histogram"][1] += 1
    if fault == "flipped":
        data["histogram"].reverse()
    if fault == "digest":
        data["schedule_sha256"] = "0" * 64
    if fault == "product":
        data["numerators"][1] = "0"
    if fault == "missing":
        del data["observed_sha256"]
    with pytest.raises(ValueError):
        v.inspect(data, PLAN, EX / "ramp.csv")


@pytest.mark.parametrize(
    "fault",
    [
        "dropped",
        "extra",
        "future",
        "swap",
        "role",
        "bit",
        "blank",
        "label",
        "mutated",
        "header",
        "huge",
    ],
)
def test_schedule_integrity(tmp_path, fault):
    plan = PLAN.read_text().splitlines()
    rows = (EX / "ramp.csv").read_text().splitlines()
    if fault == "dropped":
        del rows[7]
    if fault == "extra":
        rows.append(rows[-1])
    if fault == "future":
        plan[3] += "0"
    if fault == "swap":
        rows[5], rows[6] = rows[6], rows[5]
    if fault == "role":
        for i in range(1, 11):
            rows[i] = rows[i].replace("A", "Q")
            plan[i] = plan[i].replace("A", "Q")
    if fault == "bit":
        rows[2] = rows[2][:-1] + "2"
    if fault == "blank":
        rows[80] = rows[80][:-1]
    if fault == "label":
        rows[8] = rows[8].replace("1,8,", "2,8,")
    if fault == "mutated":
        rows[15] = rows[15][:-1] + str(1 - int(rows[15][-1]))
    if fault == "header":
        plan[0] = plan[0].upper()
    if fault == "huge":
        rows.append("x" * 300000)
    paths = [tmp_path / f for f in ("plan.csv", "obs.csv")]
    for file, data in zip(paths, [plan, rows], strict=True):
        file.write_text("\n".join(data) + "\n", newline="\n")
    with pytest.raises(ValueError):
        v.inspect(json.loads((EX / "ramp.json").read_bytes()), *paths)


def test_schedule_reproducibility(tmp_path):
    p = tmp_path / "schedule.csv"
    with p.open("w", newline="") as f:
        write_schedule(f, Random(d.P["seed"] + 1))
    assert p.read_bytes() == PLAN.read_bytes()
    with p.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 5120
    for i in range(0, len(rows), 10):
        assert sorted(z["role"] for z in rows[i : i + 10]) == ["A", "B", *(["Q"] * 8)]


@pytest.mark.parametrize("sign", [-1, 1])
def test_integer_boundary(sign):
    limit = 20 * 16**512

    def rule(n):
        return v.decide(n, 1) if sign == 1 else v.decide(1, n)

    assert rule(limit - 1) == "inconclusive"
    assert rule(limit) == ("above" if sign == 1 else "at_or_below")
    with pytest.raises(ValueError):
        v.decide(limit, limit)


def test_screen_against_uncompressed_integer_products():
    rng = np.random.default_rng(224677)
    sample = rng.multinomial(512, [1 / 36] * 36, size=512)
    # Force a near-crossing and test both sides. Include any interval requiring fallback.
    cases = []
    for score in range(1, 9):
        col = int(np.flatnonzero(d.SCORE == score)[0])
        neg = int(np.flatnonzero(d.SCORE == -score)[0])
        for i in range(513):
            row = np.zeros(36, dtype=np.int64)
            row[col], row[neg] = i, 512 - i
            cases.append(row)
    # At 28 scores of 1 and 11 of 2 the enclosure overlaps the threshold by design.
    for direction in [1, -1]:
        row = np.zeros(36, dtype=np.int64)
        for score, multiplicity in [(0, 473), (1, 28), (2, 11)]:
            row[np.flatnonzero(d.SCORE == direction * score)[0]] = multiplicity
        cases.append(row)
    hist = np.vstack([sample, *cases])
    actual, fallback = d.product_rule(hist)
    for row, value in zip(hist, actual, strict=True):
        values = [
            prod((16 + sign * int(s)) ** int(k) for k, s in zip(row, d.SCORE, strict=True))
            for sign in (1, -1)
        ]
        expected = int(values[0] >= 20 * 16**512) - int(values[1] >= 20 * 16**512)
        assert value == expected
    assert fallback >= 2
    with pytest.raises(ValueError):
        d.product_rule(hist[:1] * 0)


def test_vote_conflict():
    votes = np.array([[1, 1, 0, 0, -1], [0, -1, 2, 0, -1], [0, 1, -1, 0, 0], [1, 0, 0, 0, 0]])
    assert list(d.combine(votes)) == [1, 2, 2, 0, -1]


def test_direct_laws_and_control_counterexample():
    p = next(p for p in d.P["profiles"] if p["id"] == "phase_up")
    rates = d.rates(p, 50, 0)
    for locked in [False, True]:
        nums, den = d.cycle_law(rates, locked)
        assert tuple(nums) == audit.by_slot(rates, locked)
        if locked:
            for (q, a, b), mass in zip(d.OUTCOMES, nums, strict=True):
                desired = F(comb(8, q) * 11**q * 9 ** (8 - q), 20**8) if (a, b) == (1, 0) else F(0)
                assert F(mass, den) == desired
        expectation = F(sum(int(s) * v for s, v in zip(d.SCORE, nums, strict=True)), den)
        assert expectation == (F(2, 5) if locked else F(0))


def test_recheck_saved_study():
    result = audit.audit(RESULTS)
    assert result == json.loads((RESULTS / "audit.json").read_bytes())
    assert result["locked_lower_floor_12"] == 996938180723
    assert result["direct_decisions"] == 540
    assert result["mc_intervals"] == 700
    saved = json.loads((RESULTS / "summary.json").read_bytes())
    assert saved["protocol"] == d.digest()
    assert saved["success"] and saved["ramp"]["wins"] - saved["ramp"]["losses"] == 51474
    assert saved["phase"]["random_product"] == 415 and saved["phase"]["locked_product"] == 65529
    with (RESULTS / "risks.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert all(sum(int(r[m]) for m in run.METRICS) == d.R for r in rows)
    assert saved["largest_random_upper"] < 10**10 // 20


def test_primary_plot():
    from xml.etree import ElementTree
    from experiments.temporal.plot import render

    text = render(RESULTS)
    assert text == (RESULTS / "comparison.svg").read_text(encoding="utf8")
    assert ElementTree.fromstring(text).tag == "{http://www.w3.org/2000/svg}svg"
    assert "0.633%" in text and "99.591%" in text
