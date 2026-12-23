"""Check binary inference, certification, historical replay, and method boundaries."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
from math import comb
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

from axiom import binary
from axiom.analysis import analyze
from axiom.certificate import infer
from axiom.lp import InferenceError
from axiom_portable import verify as v
from experiments.comparison import design as d

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/binary"
TABLE = v.load(EX / "counts.json")
PROOF = v.load(EX / "certificate.json")
HALF = F(1, 2)


def test_informative_example_and_legacy_baseline(monkeypatch):
    uniform, old = infer(TABLE, 0, region="uniform")
    assert uniform["version"] == "axiom/1" and v.decide(*old, HALF) == "inconclusive"

    def fail(*args, **kwargs):
        raise AssertionError("optimizer called")

    monkeypatch.setattr("axiom.certificate.solve", fail)
    cert, interval = infer(TABLE, 0)
    assert cert == PROOF and cert["version"] == v.BINARY
    assert interval == v.verify(cert, TABLE) == infer(TABLE, 0, region="binary", precision=64)[1]
    assert old[0] < interval[0] < interval[1] < old[1]
    assert v.decide(*interval, HALF) == "above"
    assert v.decide(*interval, interval[0]) == "inconclusive"
    assert v.decide(*interval, interval[1]) == "at_or_below"
    assert v.inspect_proof(cert, counts=TABLE, threshold="0.5")["method"] == "binary"


@pytest.mark.parametrize("size", [1, 2, 7, 12])
@pytest.mark.parametrize("rate", [F(1, 120), F(1, 8), F(1, 6 * 10**9)])
def test_exact_integer_oracle_and_tick_maximality(size, rate):
    def acceptable(k, t):
        if t == 0:
            return True
        mass = sum(comb(size, i) * t**i * (v.GRID - t) ** (size - i) for i in range(k, size + 1))
        return mass * rate.denominator <= v.GRID**size * rate.numerator

    for k in range(size + 1):
        lo, hi = binary.band(k, size, rate)
        assert 0 <= lo <= hi <= v.GRID
        assert (v.GRID - hi, v.GRID - lo) == binary.band(size - k, size, rate)
        assert acceptable(k, lo) and not acceptable(k, lo + 1)


def test_boundary_at_exact_equality():
    assert binary.lower_tick(1, 1, F(1, 8)) == v.GRID // 8


@pytest.mark.parametrize("target", [0, 1])
def test_unequal_totals_and_reversed_response(target):
    table = dict(y=[88, 12], cal=[[1, 330], [48, 2]])
    proof, (lo, hi) = infer(table, target)
    assert (lo, hi) == v.verify(proof)
    assert v.decide(lo, hi, HALF) == ("above" if target else "at_or_below")
    flipped = dict(y=table["y"][::-1], cal=table["cal"][::-1])
    assert infer(flipped, target)[1] == (lo, hi)
    switched = dict(y=table["y"], cal=[r[::-1] for r in table["cal"]])
    assert infer(switched, 1 - target)[1] == (lo, hi)
    assert infer(table, 1 - target)[1] == (1 - hi, 1 - lo)


@pytest.mark.parametrize("target", [0, 1])
def test_unidentified_response_and_empty_projection(target):
    assert infer(dict(y=[10, 10], cal=[[10, 10], [10, 10]]), target)[1] == (0, 1)
    with pytest.raises(InferenceError, match="infeasible binary"):
        infer(dict(y=[0, 32], cal=[[32, 32], [0, 0]]), target)


def test_empty_cli_exports_nothing(tmp_path):
    data = tmp_path / "counts.json"
    dest = tmp_path / "proof.json"
    data.write_text('{"y":[0,32],"cal":[[32,32],[0,0]]}', encoding="utf8")
    run = subprocess.run(
        [sys.executable, "-m", "axiom", "infer", str(data), "--target", "0", "--out", str(dest)],
        capture_output=True,
    )
    assert run.returncode == 3 and b"infeasible binary" in run.stderr
    assert not run.stdout and not dest.exists()


@pytest.mark.parametrize(
    "args",
    [
        {"region": "binary", "design": "fresh_after_pilot"},
        {"region": "binary", "focus_row": 0},
        {"focus_row": 0},
        {"precision": 1},
        {"precision": True},
    ],
)
def test_invalid_method_options(args):
    with pytest.raises(ValueError):
        infer(TABLE, 0, **args)


def test_method_is_selected_from_dimensions_and_design_only():
    assert infer(TABLE, 0, design="fresh_after_pilot")[0]["version"] == "axiom/1"
    for table in (
        dict(y=[40, 60], cal=[[85, 45, 0], [15, 55, 100]]),
        dict(y=[17, 54, 29], cal=[[20, 5], [50, 60], [30, 35]]),
    ):
        assert infer(table, 0)[0]["version"] == "axiom/1"
        with pytest.raises(ValueError, match="two-by-two"):
            infer(table, 0, region="binary")


@pytest.mark.parametrize(
    "path,value",
    [
        (("version",), "axiom/1"),
        (("design",), "two_prefix"),
        (("design",), "fresh_after_pilot"),
        (("alpha",), [1, 10]),
        (("alpha",), [1, 40]),
        (("target",), True),
        (("target",), 2),
        (("q", 0, 0), 1),
        (("R", 1, 1, 1), False),
        (("counts", "y", 1), 145),
        (("grid",), 10),
        (("R", 0), []),
        (("q", 1), None),
        (("q", 1, 1), -1),
        (("witness",), []),
        (("region",), {}),
        (("dual",), []),
        (("sha256",), "0" * 64),
    ],
)
def test_reject_malformed_proofs(path, value):
    copy = deepcopy(PROOF)
    dest = copy
    for k in path[:-1]:
        dest = dest[k]
    dest[path[-1]] = value
    with pytest.raises(ValueError):
        v.verify(copy)


@pytest.mark.parametrize("delta", [-1, 1])
def test_complement_preserving_modification_is_detected(delta):
    cert = deepcopy(PROOF)
    cert["R"][0][0][0] += delta
    cert["R"][1][1][0] -= delta
    with pytest.raises(ValueError, match="noncanonical|too narrow"):
        v.verify(cert)


def test_binary_proof_cannot_become_adaptive_prefix():
    with pytest.raises(ValueError):
        v._verify(PROOF, prefix=True)
    with pytest.raises(ValueError):
        v.inspect_proof(PROOF, pinned={})
    with pytest.raises(ValueError, match="external"):
        v.verify(PROOF, TABLE | dict(y=[367, 145]))


def test_binary_portable_isolated(tmp_path):
    script = tmp_path / "verify.py"
    script.write_bytes((ROOT / "standalone/verify.py").read_bytes())
    out = subprocess.check_output(
        [
            sys.executable,
            "-I",
            "-S",
            str(script),
            str(EX / "certificate.json"),
            "--counts",
            str(EX / "counts.json"),
            "--threshold",
            "0.5",
        ],
        cwd=tmp_path,
    )
    report = json.loads(out)
    assert report["counts_matched"] and report["decision"] == "above"


def test_export_uses_six_tails_and_binary_lean():
    tails = runpy.run_path(str(ROOT / "scripts/check_tails.py"))
    stream = list(tails["endpoints"](PROOF))
    assert len(stream) == 6 and all(r == F(1, 120) for _, _, _, r in stream)
    bridge = runpy.run_path(str(ROOT / "scripts/formal.py"))
    assert bridge["binary_fixture"]() == (ROOT / "formal/Axiom/BinaryExample.lean").read_text(
        encoding="utf8"
    )


@pytest.mark.parametrize("method", [None, "uniform", "binary"])
def test_event_replay_binds_method(tmp_path, method):
    folder = ROOT / "examples/optical/pooled"
    args = folder / "plan.json", folder / "events.csv", "0", "0.25"
    outputs = analyze(*args, region=method)
    assert outputs["report.json"]["outward"] == (
        ["0.202852", "0.307762"] if method == "uniform" else ["0.207304", "0.302412"]
    )
    for name, obj in outputs.items():
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf8")
    assert analyze(*args, saved=tmp_path) == outputs
    with pytest.raises(ValueError, match="method differs"):
        analyze(*args, saved=tmp_path, region="binary" if method == "uniform" else "uniform")


def test_all_small_tables_use_the_correct_probability_budget():
    sizes = 4, 3, 2
    for row in product(*(range(n + 1) for n in sizes)):
        table = d.count_table(row, sizes)
        before, ref = d.paired_intervals(row, sizes)
        after = infer(table, 0)[1]
        assert d.contains(before, after) and after == ref


def test_maximum_supported_size_unequal_streams_and_nondefault_alpha():
    n = v.MAX_COUNT
    data = dict(y=[3 * n // 4, n // 4], cal=[[n - 1, 0], [1, 19]])
    cert, bounds = infer(data, 0, F(1, 37))
    assert cert["alpha"] == [1, 37]
    assert v.verify(cert, data) == bounds
    assert bounds[0] > HALF and bounds[0] < F(3, 4) < bounds[1]
    assert cert["R"][0][0][1] == 0
