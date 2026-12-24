"""Installed CLI and direct comparisons against the raw optical evidence."""

import json
import subprocess
import sys

import pytest

from axiom import analysis
from axiom_portable.verify import load
from experiments.optical import prepare, run

DATA = run.DATA / "full"
PLAN, EVENTS = DATA / "plan.json", DATA / "events.csv"


def issue(folder):
    return analysis.analyze(PLAN, EVENTS, "0", "0.25", saved=folder)


def command(action, folder):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "axiom",
            action,
            str(PLAN),
            "--events",
            str(EVENTS),
            "--state",
            "0",
            "--threshold",
            "0.25",
            "--out" if action == "analyze" else "--from",
            str(folder),
        ],
        text=True,
        capture_output=True,
    )


def test_command_and_offline_proof(tmp_path):
    dest = tmp_path / "fresh"
    first = command("analyze", dest)
    assert first.returncode == 0, first.stderr
    check = command("check", dest)
    assert check.returncode == 0, check.stderr
    report = json.loads(check.stdout)
    assert report == json.loads(first.stdout) == load(dest / "report.json")
    assert report["decision"] == "inconclusive" and report["model_verified"] is False
    old = (dest / "certificate.json").read_bytes()
    assert command("analyze", dest).returncode == 2
    assert old == (dest / "certificate.json").read_bytes()
    portable = subprocess.check_output(
        [
            sys.executable,
            "-I",
            "-S",
            str(prepare.ROOT / "standalone/verify.py"),
            str(dest / "certificate.json"),
            "--counts",
            str(dest / "counts.json"),
            "--threshold",
            "0.25",
        ]
    )
    assert json.loads(portable).items() <= report.items()
    (dest / "report.json").write_text("{}", encoding="utf8")
    failed = command("check", dest)
    assert failed.returncode == 2 and not failed.stdout


@pytest.fixture(scope="module")
def reference():
    return analysis.analyze(PLAN, EVENTS, "0", "0.25")


@pytest.fixture
def saved(tmp_path, reference):
    for name, data in reference.items():
        (tmp_path / name).write_text(json.dumps(data), encoding="utf8")
    return tmp_path


def test_check_is_solver_free(saved, monkeypatch, reference):
    def forbidden(*args, **kwargs):
        raise AssertionError("replay attempted optimization")

    monkeypatch.setattr("axiom.certificate.infer", forbidden)
    assert issue(saved) == reference


@pytest.mark.parametrize(
    "name,field,value",
    [
        ("report", "decision", "above"),
        ("report", "target", False),
        ("report", "events_sha256", "f" * 64),
        ("report", "model_verified", True),
        ("certificate", "version", "axiom/adaptive-1"),
        ("certificate", "target", 3),
        ("counts", "y", [178, 178, 170, 187]),
    ],
)
def test_reject_substitution(saved, name, field, value):
    path = saved / (name + ".json")
    path.write_text(json.dumps(load(path) | {field: value}), encoding="utf8")
    with pytest.raises(ValueError):
        issue(saved)


@pytest.mark.parametrize(
    "state,threshold,alpha",
    [
        ("9", "0.25", "0.05"),
        ("0", "0.26", "0.05"),
        ("0", "0.25", "0.01"),
        ("unknown", "0.25", "0.05"),
        ("0", "1.01", "0.05"),
        ("0", "0.25", "1"),
    ],
)
def test_bind_question(saved, state, threshold, alpha):
    with pytest.raises(ValueError):
        analysis.analyze(PLAN, EVENTS, state, threshold, alpha, saved=saved)


def test_same_counts_different_log(saved):
    path = saved / "equivalent.csv"
    path.write_bytes(EVENTS.read_bytes().replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="saved report"):
        analysis.analyze(PLAN, path, "0", "0.25", saved=saved)
    copy = saved / "plan.json"
    copy.write_bytes(PLAN.read_bytes() + b" ")
    with pytest.raises(ValueError, match="saved report"):
        analysis.analyze(copy, EVENTS, "0", "0.25", saved=saved)


def test_fixed_optical_protocol():
    scores = run.run()
    for score in scores.values():
        assert score["observed_zero"] == "179/713"
        assert score["labelled_zero"] == "178/713"
        assert score["observed_above"] and not score["labelled_above"]
        assert score["decision"] == "inconclusive" and score["contains_labelled_fraction"]
    assert scores["full"]["interval"] == ["0.183372", "0.316412"]
    assert scores["pooled"]["interval"] == ["0.202852", "0.307762"]


def test_prototypes_use_first_80_per_digit_without_leakage():
    rows = [(d, [d] * 64) for _ in range(80) for d in prepare.DIGITS] + [(0, [7] * 64)]
    sums, calibration = prepare.separate(rows)
    assert calibration == [(0, [7] * 64)]
    assert prepare.classify(sums, [7] * 64) == 6
    with pytest.raises(ValueError):
        prepare.separate(rows[:79])


def test_archive_must_match_source(tmp_path):
    path = tmp_path / "other.zip"
    path.write_bytes(b"not the original data")
    with pytest.raises(ValueError, match="pinned source"):
        prepare.derive(path)
