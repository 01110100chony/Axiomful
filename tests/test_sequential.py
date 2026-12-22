"""Exact first crossing, admission of ordered prefixes and synthetic calibration."""

from copy import deepcopy
import csv
import io
import json
from math import prod
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys

import numpy as np
import pytest

from axiom.sequential import checkpoint
from axiom.temporal import write_schedule
from axiom_portable import sequential as v
from experiments.sequential import audit, design as d
from experiments.sequential.examples import fixtures

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/sequential"
PLAN = EX / "plan.csv"
FOLDER = ROOT / "results/sequential"


@pytest.mark.parametrize(
    ("name", "n", "answer"),
    [
        ("before", 205, None),
        ("ramp", 206, "above"),
        ("alternating", 165, "at_or_below"),
        ("phase_up", 512, "inconclusive"),
    ],
)
def test_portable_and_installed(tmp_path, name, n, answer):
    path = EX / (name + ".csv")
    saved = EX / (name + ".json")
    proof, info = checkpoint(PLAN, path)
    assert proof == json.loads(saved.read_bytes())
    assert (info["cycles"], info["observations"], info["decision"]) == (n, 10 * n, answer)
    assert (info["action"], info["next_cycle"]) == (
        ("continue", 206) if answer is None else ("stop", None)
    )
    assert not info["physical_model_verified"] and not info["randomization_verified"]
    for file in ["verify.py", "temporal.py", "sequential.py"]:
        shutil.copyfile(ROOT / "standalone" / file, tmp_path / file)
    run = [
        sys.executable,
        "-I",
        "-S",
        "sequential.py",
        str(saved),
        "--schedule",
        str(PLAN),
        "--observed",
        str(path),
    ]
    proc = subprocess.run(run, cwd=tmp_path, capture_output=True, check=True)
    assert json.loads(proc.stdout) == info
    run[-1] = str(PLAN)
    assert subprocess.run(run, cwd=tmp_path, capture_output=True).returncode == 2


def test_fixtures_are_reproducible():
    for name, data in fixtures():
        assert data == (EX / name).read_bytes()


@pytest.mark.parametrize(
    "fault",
    [
        "score",
        "bool",
        "order",
        "decision",
        "product",
        "truncated",
        "version",
        "hash",
        "plan",
        "extra",
        "float",
    ],
)
def test_tampering(fault):
    proof = deepcopy(json.loads((EX / "ramp.json").read_bytes()))
    scores = proof["scores"]
    if fault == "score":
        scores[0] += 1
    if fault == "bool":
        scores[scores.index(1)] = True
    if fault == "order":
        scores.reverse()
    if fault == "decision":
        proof["decision"] = "above"
    if fault == "product":
        proof["numerators"].reverse()
    if fault == "truncated":
        scores.pop()
    if fault == "version":
        proof["version"] = "axiom/temporal-1"
    if fault == "hash":
        proof["observed_sha256"] = "0" * 64
    if fault == "plan":
        proof["schedule_sha256"] = "0" * 64
    if fault == "extra":
        scores.append(0)
    if fault == "float":
        scores[0] = float(scores[0])
    with pytest.raises(ValueError):
        v.inspect(proof, PLAN, EX / "ramp.csv")


@pytest.mark.parametrize(
    "fault",
    [
        "partial",
        "after",
        "duplicate",
        "reorder",
        "role",
        "header",
        "data",
        "late_plan",
        "short_plan",
        "size",
        "changed_plan",
    ],
)
def test_reject_bad_data(tmp_path, fault):
    planned = PLAN.read_bytes().splitlines(keepends=True)
    actual = (EX / "ramp.csv").read_bytes().splitlines(keepends=True)
    if fault == "partial":
        actual.pop()
    if fault == "after":
        actual = (ROOT / "examples/temporal/ramp.csv").read_bytes().splitlines(keepends=True)
    if fault == "duplicate":
        actual[2] = actual[1]
    if fault == "reorder":
        actual[1], actual[2] = actual[2], actual[1]
    if fault == "role":
        actual[1] = b"1,1,X,0\n"
    if fault == "header":
        actual[0] = b"wrong\n"
    if fault == "data":
        actual[-1] = actual[-1][:-2] + b"00\n"
    if fault == "late_plan":
        planned[-1] = b"512,10,X,\n"
    if fault == "short_plan":
        planned.pop()
    if fault == "size":
        actual.append(b"x" * 262144)
    if fault == "changed_plan":
        planned = [line.replace(b"\n", b"\r\n") for line in planned]
    schedule = tmp_path / "plan.csv"
    observed = tmp_path / "seen.csv"
    schedule.write_bytes(b"".join(planned))
    observed.write_bytes(b"".join(actual))
    if fault != "changed_plan":
        with pytest.raises(ValueError):
            checkpoint(schedule, observed)
    with pytest.raises(ValueError):
        v.inspect(json.loads((EX / "ramp.json").read_bytes()), schedule, observed)


def test_schedule_and_empty_prefix(tmp_path):
    stream = io.StringIO()
    write_schedule(stream, Random(875))
    rows = list(csv.reader(io.StringIO(stream.getvalue())))
    assert len(rows) == 5121
    schedule, obs = tmp_path / "plan", tmp_path / "obs"
    schedule.write_bytes(stream.getvalue().encode())
    obs.write_bytes(b"cycle,slot,role,readout\n")
    proof, info = checkpoint(schedule, obs)
    assert proof["scores"] == [] and info["next_cycle"] == 1 and info["decision"] is None
    assert proof["numerators"] == ["1", "1"]


def test_first_crossing_requires_order_and_is_irreversible():
    a = [8] * 8 + [-8] * 504
    b = list(reversed(a))
    assert sorted(a) == sorted(b)
    assert v.scan(a)[:2] == (8, "above")
    assert v.scan(b)[:2] == (8, "at_or_below")
    assert audit.direct(a) == (8, 1, -1)
    assert v.scan(a[:7])[:2] == (7, None)
    assert v.scan(a[:8]) == v.scan(a)
    assert v.scan([0] * 504 + [8] * 8)[:2] == (512, "above")
    assert v.scan([0] * 505 + [8] * 7)[:2] == (512, "inconclusive")
    assert v.scan([0] * 511)[:2] == (511, None)


def test_prefix_comparison_against_integers():
    rng = np.random.default_rng(4201)
    paths = rng.integers(-8, 9, size=(96, 512), dtype=np.int8)
    paths[:3] = np.array([[8] * 8 + [-8] * 504, [-8] * 8 + [8] * 504, [0] * 512])
    for sign in (-1, 1):
        actual, _ = d.hits(paths, sign)
        for seq, passed in zip(paths.tolist(), actual, strict=True):
            num = 1
            for i, score in enumerate(seq, 1):
                num *= 16 + sign * score
                assert passed[i - 1] == (num >= 20 * 16**i)
    seq, fixed, times, _ = d.evaluate(paths)
    assert list(zip(times, seq, fixed, strict=True)) == [audit.direct(path) for path in paths]
    for x in (8, 15, 16, 17, 20, 24):
        assert d.log_floor(x) == (x**d.SCALE).bit_length() - 1
    hits = 0
    for record in json.loads((FOLDER / "replay.json").read_bytes()).values():
        sample = np.array(record["scores"], dtype=np.int8)
        seq, fixed, times, count = d.evaluate(sample)
        assert times.tolist() == record["cycles"] and seq.tolist() == record["seq"]
        assert fixed.tolist() == record["fixed"]
        hits += count
    assert hits > 0


def test_feedback_is_predictable_and_anticipation_mimics_stable():
    paths = d.generate(4, 50, size=40)
    raw = np.random.Generator(np.random.PCG64DXSM(np.random.SeedSequence([d.P["seed"], 4, 50])))
    grid = raw.integers(d.BINS, size=paths.shape)
    controls = [audit.law(d.P["profiles"][4], 50, i) for i in (0, 1)]
    for path, u in zip(paths, grid, strict=True):
        last = 0
        for score, r in zip(path, u, strict=True):
            edges = controls[int(last > 0)]
            assert score == int(np.count_nonzero(edges <= r)) - 8
            last = score
    assert np.array_equal(
        audit.law(d.P["profiles"][-1], 50, 0), audit.law(d.P["profiles"][0], 55, 0)
    )


def test_saved_results_and_rare_reversal():
    assert audit.audit(FOLDER) == json.loads((FOLDER / "audit.json").read_bytes())
    summary = json.loads((FOLDER / "summary.json").read_bytes())
    assert summary["success"] and summary["paths"] == 1376256
    assert summary["ramp"]["gain"] == 107 and summary["worst_valid"]["seq_wrong"] == 1173
    check = json.loads((FOLDER / "crosscheck.json").read_bytes())
    assert check["paths"] == summary["paths"] and len(check["reversals"]) == 1
    rev = check["reversals"][0]
    assert rev["profile"] == "feedback" and rev["x"] == 45
    t, u, w = audit.direct(rev["scores"])
    assert (t, u, w) == (rev["cycles"], 1, -1)
    assert prod(16 + s for s in rev["scores"][:t]) >= 20 * 16**t
    assert prod(16 - s for s in rev["scores"]) >= 20 * 16**512


def test_comparison_svg():
    from xml.etree import ElementTree
    from experiments.sequential.plot import render

    text = render(FOLDER)
    assert text.encode() == (FOLDER / "comparison.svg").read_bytes()
    assert ElementTree.fromstring(text).tag == "{http://www.w3.org/2000/svg}svg"
    assert "70.91%" in text and "99.997%" in text
