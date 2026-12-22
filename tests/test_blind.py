"""Masked assignments, independent assumptions, timing and identifiability."""

from copy import deepcopy
import csv
from fractions import Fraction as F
import io
import json
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys

import numpy as np
import pytest

from axiom.blind import audit, write_plan
from axiom_portable import blind as v
from experiments.blind import audit as check, design as d
from experiments.blind.examples import fixtures

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/blind"
PLAN = EX / "plan.csv"
FOLDER = ROOT / "results/blind"


@pytest.mark.parametrize(
    ("name", "hit", "alert", "decision"),
    [
        ("ambiguous", 213, 0, "above"),
        ("selective", 0, 135, "inconclusive"),
        ("partial", 351, 432, "inconclusive"),
        ("boundary", 0, 0, "inconclusive"),
    ],
)
def test_portable(tmp_path, name, hit, alert, decision):
    obs = EX / (name + ".csv")
    proof, report = audit(PLAN, obs)
    assert proof == json.loads((EX / (name + ".json")).read_bytes())
    assert (proof["first_signed"], proof["alarm_cycle"]) == (hit, alert)
    assert report["decision"] == "inconclusive" and report["alert"] == bool(alert)
    assert not report["shared_path_assumed"]
    assert not any(report[x + "_verified"] for x in ["blinding", "randomization", "physical_model"])
    supported, result = audit(PLAN, obs, assume_shared=True)
    assert proof == supported and result["decision"] == decision
    assert result["reason"] == (
        "control_discrepancy" if alert else "conditional_decision" if hit else "no_crossing"
    )
    for file in ["blind.py", "verify.py", "temporal.py"]:
        shutil.copyfile(ROOT / "standalone" / file, tmp_path / file)
    cmd = [
        sys.executable,
        "-I",
        "-S",
        "blind.py",
        str(EX / (name + ".json")),
        "--plan",
        str(PLAN),
        "--observed",
        str(obs),
    ]
    for expected in (report, result):
        got = subprocess.run(cmd, cwd=tmp_path, capture_output=True, check=True)
        assert json.loads(got.stdout) == expected
        cmd.append("--assume-shared-path")


def test_generated_files_and_mask():
    for name, raw in fixtures():
        assert raw == (EX / name).read_bytes()
    key, view = io.StringIO(), io.StringIO()
    write_plan(key, view, Random(612))
    a, b = [list(csv.reader(io.StringIO(f.getvalue())))[1:] for f in (key, view)]
    assert len(a) == len(b) == 5120
    for t in range(512):
        group = slice(10 * t, 10 * (t + 1))
        assert sorted(r[2] for r in a[group]) == list("ABCDQQQQQQ")
        assert sorted(r[2] for r in b[group]) == list("ABQQQQQQQQ")
    for p, r in zip(a, b, strict=True):
        assert p[:2] == r[:2] and p[3] == r[3] == ""
        assert r[2] == (p[2] if p[2] in ("A", "B") else "Q")


@pytest.mark.parametrize(
    "fault",
    [
        "alert",
        "signal",
        "dropped",
        "boolean",
        "plan",
        "log",
        "version",
        "support",
        "count",
        "codes",
        "assume",
    ],
)
def test_proof_tampering(fault):
    proof = deepcopy(json.loads((EX / "partial.json").read_bytes()))
    if fault == "alert":
        proof["alarm_cycle"] = 0
    if fault == "signal":
        proof["first_signed"] *= -1
    if fault == "dropped":
        proof["cycles"].pop()
    if fault == "boolean":
        proof["cycles"][0] = True
    if fault == "plan":
        proof["plan_sha256"] = "0" * 64
    if fault == "log":
        proof["observed_sha256"] = "1" * 64
    if fault == "version":
        proof["version"] = "axiom/sequential-1"
    if fault == "support":
        proof["assume_shared"] = True
    if fault == "count":
        proof["cycles"][0] = 112
    if fault == "codes":
        proof["cycles"].reverse()
    with pytest.raises(ValueError):
        v.inspect(proof, PLAN, EX / "partial.csv", assume_shared=1 if fault == "assume" else True)


@pytest.mark.parametrize(
    "fault",
    [
        "reveal",
        "order",
        "binary",
        "short",
        "extra",
        "excess",
        "unmask",
        "incomplete",
        "injected",
        "rekey",
    ],
)
def test_inputs(tmp_path, fault):
    private = list(csv.reader(io.StringIO(PLAN.read_text())))
    log = list(csv.reader(io.StringIO((EX / "ambiguous.csv").read_text())))
    j = next(i for i, row in enumerate(private) if row[2] == "C")
    if fault == "reveal":
        log[j][2] = "C"
    if fault == "order":
        log[5], log[6] = log[6], log[5]
    if fault == "binary":
        log[-1][3] = "01"
    if fault == "short":
        log.pop()
    if fault == "extra":
        log.append(log[-1])
    if fault == "excess":
        log[-1][0] = "a" * 262145
    if fault == "unmask":
        private[j][2] = "Q"
    if fault == "incomplete":
        private.pop()
    if fault == "injected":
        private[-1][3] = "0"
    if fault == "rekey":
        k = next(i for i, row in enumerate(private) if row[2] == "D")
        private[j][2], private[k][2] = "D", "C"
    a, b = tmp_path / "private.csv", tmp_path / "masked.csv"
    for path, rows in ((a, private), (b, log)):
        with path.open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
    if fault != "rekey":
        with pytest.raises(ValueError):
            audit(a, b)
    with pytest.raises(ValueError):
        v.inspect(json.loads((EX / "ambiguous.json").read_bytes()), a, b)


@pytest.mark.parametrize("bit", [1, 2, 4, 8])
def test_anytime_alarm_and_cancellation(bit):
    base = 3 * 16 + 10
    assert v.scan([base] * 502 + [base ^ bit] * 10)[1] == 0
    assert v.scan([base] * 501 + [base ^ bit] * 11)[1] == 512
    assert v.scan([base ^ bit] * 11 + [base ^ (15 - bit)] * 501)[1] == 11
    assert v.outcome(20, 512, True)[0] == "inconclusive"
    assert v.outcome(-10, 0, False)[0] == "inconclusive"
    assert v.outcome(-10, 0, True)[0] == "at_or_below"


def test_exact_limits_and_differential():
    for n, k in enumerate(d.minimum_favorable().tolist()):
        assert 3 ** (k - 1) < 80 * 2**n <= 3**k
    for pid in range(9):
        data = d.paths(pid, 50, 12)
        result, _ = d.compare(data)
        for i, path in enumerate(data.tolist()):
            reference = check.exact(path)
            for k, values in result.items():
                assert values[i] == reference[k]
            codes = [16 * q + 8 * a + 4 * b + 2 * c + w for q, a, b, c, w, _ in path]
            assert v.scan(codes) == (
                reference["candidate"] * reference["candidate_cycles"],
                reference["alarm"],
            )


def test_mimics_and_partial_recognition():
    assert d.probabilities(d.P["profiles"][0], 55, 0) == d.probabilities(d.P["profiles"][8], 50, 0)
    q, a, b, c, w = check.physical(7, 50, 0)[0]
    assert (q, a, b, c, w) == (F(11, 20), 1, 0, 1, F(1, 40))
    assert F(7, 13) * c + F(6, 13) * w == q and (c + w) / 2 != q
    assert np.isclose(check.predicted(7), 0.7339346654, rtol=0, atol=1e-10)
    assert check.rational_stress()["partial_wrong_floor_12"] == 221754528250


def test_study_replay():
    report = check.audit(FOLDER)
    assert report == json.loads((FOLDER / "audit.json").read_bytes())
    assert report["outside"] == [] and report["mc_bounds"] == 630
    cross = json.loads((FOLDER / "crosscheck.json").read_bytes())
    assert cross["pairs"] == 737280 and cross["dyadic_prefixes"] == 3019898880
    summary = json.loads((FOLDER / "summary.json").read_bytes())
    assert summary["success"] and summary["recognized_wrong"] == 16371
    assert summary["protocol"] == d.digest()


def test_plot():
    from xml.etree import ElementTree
    from experiments.blind.plot import render

    svg = render(FOLDER)
    assert (FOLDER / "comparison.svg").read_bytes() == svg.encode()
    assert ElementTree.fromstring(svg).tag == "{http://www.w3.org/2000/svg}svg"
    assert "25.73%" in svg and "99.92%" in svg
