"""Regression oracles for the Lean differential test, without a Lean dependency."""

from fractions import Fraction
import json
from math import comb
from pathlib import Path
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1]
T = runpy.run_path(str(ROOT / "scripts/check_tails.py"))
GRID = T["D"]


@pytest.mark.parametrize("n", [1, 12, 32, 33, 64, 129])
def test_polynomial_oracle(n):
    for a, b in [(0, 1), (1, 0), (1, 2), (4, 3), (GRID - 1, 1)]:
        suffix = 0
        for k in range(n, -1, -1):
            suffix += comb(n, k) * a**k * b ** (n - k)
            assert T["numerator"](n, k, a, b) == suffix
        assert suffix == (a + b) ** n


def test_boundary_exception_is_explicit():
    n = 16
    assert T["numerator"](n, 0, 0, GRID) == GRID**n
    assert T["V"]["tail_ok"](0, n, 0, Fraction(1, 100))
    assert not T["V"]["tail_ok"](0, n, 1, Fraction(1, 100))


@pytest.mark.parametrize(
    "name", list(json.loads((ROOT / "results/formal/fixtures.json").read_bytes()))
)
def test_exported_tail_inputs_match_actual_verifier_calls(name, monkeypatch):
    record = json.loads((ROOT / "results/formal/fixtures.json").read_bytes())[name]
    doc = T["V"]["load"](ROOT / record["source"])
    cert = doc.get("final", doc)
    if doc["version"] in T["V"]["ALL_PLANS"]:
        cert = runpy.run_path(str(ROOT / "scripts/formal.py"))["completed_prefix"](doc, record)
    m, d = record["shape"]
    expected = list(T["endpoints"](cert))
    assert len(expected) == 2 * m * (d + 1)
    seen = []
    primal = T["V"]["check_primal"]

    def capture(k, n, a, rate):
        seen.append((n, k, a, rate))
        return True

    monkeypatch.setitem(primal.__globals__, "tail_ok", capture)
    primal(cert, m, d, Fraction(*cert["alpha"]) / (2 * (m * d + m)))
    assert sorted(expected) == sorted(seen)
    assert sum(rate for *_, rate in expected) == Fraction(*cert["alpha"])


def test_equality_and_adjacent_exact_lattice_points():
    n = 4
    a = GRID // 2
    for k, exact in [(2, Fraction(11, 16)), (3, Fraction(5, 16))]:
        assert T["numerator"](n, k, a, a) == exact * GRID**n
        for offset in (-1, 0, 1):
            r = exact + Fraction(offset, GRID**n)
            assert T["V"]["tail_ok"](k, n, a, r) == (offset >= 0)
