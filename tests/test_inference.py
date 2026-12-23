from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from axiom.certificate import infer
from axiom.legacy import adapt
from axiom import lp
from axiom_portable.verify import decide, decimal, display, load, verify

ROOT = Path(__file__).resolve().parents[1]
COUNTS = load(ROOT / "examples/counts.json")
LIMITS = (F(594020759578359097, 1342177280000000000), F(8506922757415531, 16777216000000000))


def test_example():
    saved = load(ROOT / "examples/certificate.json")
    assert COUNTS == saved["counts"]
    assert verify(saved, COUNTS) == LIMITS
    original = {**saved["counts"], **{k: saved[k] for k in ("R", "q", "dual")}}
    pilot = ROOT / "reference/original/exemplo.json"
    if pilot.exists():
        assert load(pilot) == original
    proof, limits = infer(COUNTS, 3)
    assert limits == LIMITS == verify(proof, COUNTS)
    assert adapt(original)[1] == LIMITS
    assert [display(limits[0]), display(limits[1], True)] == ["0.442579", "0.507053"]
    assert verify(infer(COUNTS, 3, precision=64)[0]) == infer(COUNTS, 3, precision=64)[1]


@pytest.mark.parametrize(
    "counts,target",
    [
        ({"y": [40, 60], "cal": [[90, 10], [10, 90]]}, 0),
        ({"y": [15, 40, 45], "cal": [[30, 0], [70, 10], [0, 90]]}, 1),
        ({"y": [10, 90], "cal": [[90, 30, 0], [10, 70, 100]]}, 2),
        ({"y": [0, 500], "cal": [[0, 0], [500, 500]]}, 1),
    ],
)
def test_rectangular(counts, target):
    cert, (lower, upper) = infer(counts, target, F(1, 10))
    assert verify(cert, counts) == (lower, upper)
    assert 0 <= lower <= upper <= 1
    solution = lp.solve(np.array(cert["R"]), np.array(cert["q"]), target)
    assert float(lower) <= solution.lower + 1e-8
    assert float(upper) >= solution.upper - 1e-8
    assert solution.lower - float(lower) < 1e-5 and float(upper) - solution.upper < 1e-5


def test_boundaries():
    a, b = F(1, 4), F(3, 4)
    assert decide(a, b, decimal("0.25")) == "inconclusive"
    assert decide(a, b, decimal("0.75")) == "at_or_below"
    assert decide(a, b, decimal("0.24999999999999999999")) == "above"
    assert decide(a, b, decimal("0.74999999999999999999")) == "inconclusive"
    assert decide(a, a, a) == "at_or_below"
    assert decide(*LIMITS, decimal("0.442579")) == "above"


@pytest.mark.parametrize(
    "threshold", ["1.1", "NaN", "-1", "1e-5", "Infinity", " 0.5", "0." + "1" * 81]
)
def test_invalid_threshold(threshold):
    with pytest.raises(ValueError):
        decimal(threshold)


@pytest.mark.parametrize(
    "alpha", [0, 0.05, True, "0", "1", "0.0000000001", "NaN", "1e999", F(1, 2**129)]
)
def test_invalid_alpha(alpha):
    with pytest.raises(ValueError):
        infer(COUNTS, 3, alpha)


@pytest.mark.parametrize("target", [-1, 4, True, 1.0, None])
def test_invalid_target(target):
    with pytest.raises(ValueError):
        infer(COUNTS, target)


@pytest.mark.parametrize("bad", [False, 1.5, -1, float("nan"), float("inf"), 32768, None, "3"])
def test_invalid_counts(bad):
    with pytest.raises(ValueError):
        infer({"y": [bad, 1], "cal": [[1, 0], [0, 1]]}, 0)


@pytest.mark.parametrize(
    "data",
    [
        {"y": [0, 0], "cal": [[1, 0], [0, 1]]},
        {"y": [1, 0], "cal": [[1, 0], [0, 0]]},
        {"y": [1, 0], "cal": [[1, 0], [0]]},
        {"y": [1, 0], "cal": [[True, 1], [1, 0]]},
        {"y": [1, 0], "cal": [[1, 2]]},
        {**COUNTS, "truth": 0},
    ],
)
def test_schema(data):
    with pytest.raises(ValueError):
        infer(data, 0)


def test_solver_failure(monkeypatch):
    monkeypatch.setattr(
        lp, "linprog", lambda *a, **kw: SimpleNamespace(success=False, status=1, message="limit")
    )
    with pytest.raises(lp.InferenceError, match="limit"):
        infer(COUNTS, 3)


def test_empty_set():
    with pytest.raises(lp.InferenceError, match="status 2"):
        infer({"cal": [[1000, 1000], [0, 0]], "y": [0, 1000]}, 1, region="uniform")


def test_empty_cli_has_no_scientific_output(tmp_path):
    src, out = tmp_path / "bad.json", tmp_path / "certificate.json"
    src.write_text('{"cal":[[1000,1000],[0,0]],"y":[0,1000]}')
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "axiom",
            "infer",
            str(src),
            "--target",
            "1",
            "--region",
            "uniform",
            "--out",
            str(out),
        ],
        capture_output=True,
    )
    assert result.returncode == 3 and b"HiGHS" in result.stderr
    assert not result.stdout and not out.exists()


def test_reference_counterexample():
    result = json.loads(
        subprocess.check_output([sys.executable, str(ROOT / "scripts/counterexample.py")])
    )
    assert result["legacy_checker_ran"] == (ROOT / "reference/Unfold_Axiom_Piloto.zip").exists()
    assert result["legacy_limits"] == ["49/50", "1"]
    assert "infeasible" in result["adapter_rejection"].lower()
    assert "infeasible" in result["checker_rejection"]


def test_isolated_cli(tmp_path):
    cert = tmp_path / "new" / "proof.json"
    cmd = [
        sys.executable,
        "-m",
        "axiom",
        "infer",
        str(ROOT / "examples/counts.json"),
        "--target",
        "3",
        "--out",
        str(cert),
    ]
    subprocess.run(cmd, check=True, cwd=tmp_path)
    copy = tmp_path / "check.py"
    copy.write_bytes((ROOT / "standalone/verify.py").read_bytes())
    base = [
        sys.executable,
        "-I",
        "-S",
        str(copy),
        str(cert),
        "--counts",
        str(ROOT / "examples/counts.json"),
    ]
    for t, want in [("0.44", "above"), ("0.45", "inconclusive"), ("0.51", "at_or_below")]:
        out = subprocess.check_output(base + ["--threshold", t], cwd=tmp_path)
        assert json.loads(out)["decision"] == want
    cert.write_text("{}")
    result = subprocess.run(base, capture_output=True)
    assert result.returncode == 2 and not result.stdout
    assert subprocess.run(cmd, capture_output=True).returncode == 2
    assert cert.read_text() == "{}"
