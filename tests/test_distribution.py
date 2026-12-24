"""Public CLI compatibility and the boundaries of standalone replay."""

import json
from pathlib import Path
import subprocess
import sys
import tomllib

import pytest

ROOT = Path(__file__).resolve().parents[1]


def cli(cwd, *args, code=0, standalone=False):
    tool = ["-I", "-S", ROOT / "standalone/verify.py"] if standalone else ["-I", "-m", "axiom"]
    process = subprocess.run(
        [sys.executable, "-X", "utf8", *tool, *args], cwd=cwd, encoding="utf8", capture_output=True
    )
    assert process.returncode == code, process.stderr
    if code:
        assert not process.stdout and "Traceback" not in process.stderr
    return process.stdout


def test_metadata_and_entry_points(tmp_path):
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf8"))
    assert cli(tmp_path, "--version").strip() == "axiom " + project["project"]["version"]
    help_text = cli(tmp_path, "--help")
    for name in (
        "demo",
        "infer",
        "verify",
        "analyze",
        "check",
        "events",
        "interleaved",
        "verification",
    ):
        assert name in help_text


def test_demo_outside_checkout_and_three_verdicts(tmp_path):
    output = json.loads(cli(tmp_path, "demo", "--out", "demo"))
    path = tmp_path / "demo"
    assert output == json.loads((path / "report.json").read_bytes())
    assert output["example"] == "synthetic" and output["model_verified"] is False
    assert json.loads((path / "counts.json").read_bytes()) == json.loads(
        (ROOT / "examples/counts.json").read_bytes()
    )
    assert output["outward"] == ["0.442579", "0.507053"]
    cli(tmp_path, "demo", "--out", "demo", code=2)
    for t, expected in (("0.44", "above"), ("0.45", "inconclusive"), ("0.51", "at_or_below")):
        args = [
            "demo/certificate.json",
            "--counts",
            "demo/counts.json",
            "--threshold",
            t,
            "--target",
            "3",
            "--alpha",
            "0.05",
        ]
        result = json.loads(cli(tmp_path, "verify", *args))
        assert result["decision"] == expected
        assert result == json.loads(cli(tmp_path, *args, standalone=True))


@pytest.mark.parametrize(
    "args", [("--alpha", "0.04"), ("--target", "0"), ("--alpha", "nan"), ("--target", "-1")]
)
def test_wrong_question_is_rejected(tmp_path, args):
    proof = ROOT / "examples/certificate.json"
    cli(tmp_path, "verify", proof, *args, code=2)
    cli(tmp_path, proof, *args, standalone=True, code=2)


def test_fixed_direction_replays_and_bad_input_never_writes(tmp_path):
    counts = ROOT / "examples/binary/counts.json"
    args = ["infer", counts, "--target", "0", "--out", "proof.json", "--threshold"]
    cli(tmp_path, *args, "1.01", code=2)
    assert not (tmp_path / "proof.json").exists()
    output = json.loads(cli(tmp_path, *args, "0.5"))
    assert output.pop("path") == "proof.json"
    assert output == json.loads(
        cli(tmp_path, "verify", "proof.json", "--counts", counts, "--threshold", "0.5")
    )
    assert output["counts_matched"] and output["decision"] == "above"


def test_checkers_do_not_import_solver(tmp_path):
    program = """import sys
from axiom.__main__ import main
sys.argv=sys.argv[1:]
assert main()==0
assert not {'numpy','scipy'}.intersection(sys.modules)
"""
    cmd = [sys.executable, "-I", "-c", program, "axiom"]
    subprocess.run(cmd + ["verify", ROOT / "examples/certificate.json"], cwd=tmp_path, check=True)
    folder = ROOT / "examples/optical/pooled"
    args = [
        folder / "plan.json",
        "--events",
        folder / "events.csv",
        "--state",
        "0",
        "--threshold",
        "0.25",
    ]
    cli(tmp_path, "analyze", *args, "--out", "saved")
    subprocess.run(cmd + ["check", *args, "--from", "saved"], cwd=tmp_path, check=True)


def test_import_and_masked_experiment(tmp_path):
    folder = ROOT / "examples/optical/full"
    imported = json.loads(
        cli(
            tmp_path,
            "events",
            "--plan",
            folder / "plan.json",
            "--events",
            folder / "events.csv",
            "--out",
            "counts.json",
        )
    )
    assert imported["states"] == ["0", "6", "8", "9"]
    run = ROOT / "examples/interleaved/down"
    output = json.loads(
        cli(
            tmp_path,
            "interleaved",
            "audit",
            "--plan",
            run / "plan.csv",
            "--observed",
            run / "observed.csv",
            "--out",
            "proof.json",
        )
    )
    assert output["decision"] == "inconclusive"
    assert json.loads((tmp_path / "proof.json").read_bytes()) == json.loads(
        (run / "proof.json").read_bytes()
    )


def test_shortened_assumption_rejected(tmp_path):
    inputs = ROOT / "results/guard"
    cli(tmp_path, "guard", inputs / "plan.json", inputs / "counts.json", "--assume", code=2)
