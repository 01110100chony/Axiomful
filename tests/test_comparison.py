"""Focused checks for the frozen binary comparison and its real inference audit."""

import csv
from fractions import Fraction as F
import json
from math import comb
import sys

import numpy as np
import pytest

from axiom.__main__ import main as axiom_main
from axiom_portable.verify import verify
from experiments.comparison import audit, design as d, run


def test_frozen_design_and_shared_binary_counts():
    assert d.frozen_hash() == d.FROZEN
    assert d.AXIOM_TAIL == F(1, 240)
    assert d.REFERENCE_TAIL == F(1, 120)
    counts, sizes = d.sample(0, 1, 75)
    assert counts.shape == (d.N, 3)
    assert sizes == (512, 32, 32)
    np.testing.assert_array_equal(counts, d.sample(0, 1, 75)[0])
    for row in counts[:10]:
        table = d.count_table(row, sizes)
        assert sum(table["y"]) == sizes[0]
        assert list(map(sum, zip(*table["cal"]))) == list(sizes[1:])
        assert [table["y"][0], *table["cal"][0]] == row.tolist()


def test_independent_binomial_tail_matches_direct_polynomial():
    n = 12
    rate = d.REFERENCE_TAIL
    for numerator in (1, 3, 5, 8, 9):
        p = F(numerator, 10)
        for k in range(n + 1):
            exact = sum(comb(n, j) * p**j * (1 - p) ** (n - j) for j in range(k, n + 1))
            assert d.reference_tail_ok(k, n, int(p * d.G), rate) == (exact <= rate)


def test_reference_grid_endpoints_and_nesting():
    n = 32
    axiom = d.band_table(n, d.AXIOM)
    reference = d.band_table(n, d.REFERENCE)
    for k, (lo, hi) in enumerate(reference):
        assert axiom[k][0] <= lo <= hi <= axiom[k][1]
        for count, endpoint in ((k, lo), (n - k, d.G - hi)):
            assert d.reference_tail_ok(count, n, endpoint, d.REFERENCE_TAIL)
            assert not d.reference_tail_ok(count, n, endpoint + 1, d.REFERENCE_TAIL)
    assert reference[0][0] == 0 and reference[n][1] == d.G


@pytest.mark.parametrize(
    "q,a,b,expected",
    [
        ((4, 6), (10, 10), (0, 0), (F(2, 5), F(3, 5))),
        ((7, 9), (0, 0), (10, 10), (F(1, 10), F(3, 10))),
        ((3, 3), (3, 3), (3, 3), (F(0), F(1))),
        ((4, 5), (3, 3), (3, 3), None),
        ((4, 5), (10, 10), (0, 0), (F(2, 5), F(1, 2))),
        ((5, 5), (10, 10), (0, 0), (F(1, 2), F(1, 2))),
    ],
)
def test_binary_projection(q, a, b, expected):
    assert d.project(q, a, b) == expected


def test_decision_and_width_conventions():
    assert d.decision((F(1, 2), F(1))) == 0
    assert d.decision((F(0), F(1, 2))) == -1
    assert d.decision((F(51, 100), F(1))) == 1
    assert d.decision(None) == 0
    assert not d.covers(None, F(1, 2))
    assert d.width_ticks(None) == d.G
    assert d.width_ticks((F(0), F(1, 3))) == 3333333333


def test_real_infer_and_infeasible_audit(tmp_path, monkeypatch, capsys):
    counts, sizes = (384, 230, 25), (512, 256, 256)
    raw = d.count_table(counts, sizes)
    source = tmp_path / "counts.json"
    target = tmp_path / "proof.json"
    source.write_text(json.dumps(raw), encoding="utf8")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "axiom",
            "infer",
            str(source),
            "--target",
            "0",
            "--alpha",
            "0.05",
            "--region",
            "uniform",
            "--out",
            str(target),
        ],
    )
    assert axiom_main() == 0
    assert json.loads(capsys.readouterr().out)["path"] == str(target)
    bounds = verify(json.loads(target.read_bytes()), raw)
    ideal = d.paired_intervals(counts, sizes)[0]
    assert d.contains(bounds, ideal)
    assert d.decision(bounds) == 1
    assert audit.check_row(counts, sizes, F(3, 4))
    assert not audit.check_row((0, 32, 32), (32, 32, 32))


def test_saved_family_and_paired_arithmetic():
    meta = json.loads((run.OUT / "summary.json").read_bytes())
    assert meta["freeze_sha256"] == d.FROZEN
    assert meta["paired_runs"] == meta["cells"] * d.N
    mc = meta["mc"]
    assert 2 * mc["estimates"] * F(mc["tail"]) == F(d.P["family_alpha"])
    with (run.OUT / "rates.csv").open(newline="", encoding="utf8") as stream:
        rates = list(csv.DictReader(stream))
    with (run.OUT / "paired.csv").open(newline="", encoding="utf8") as stream:
        pairs = list(csv.DictReader(stream))
    assert mc["event_rates"] == len(rates) * len(run.EVENTS) + len(pairs) * len(run.PAIRED)
    assert mc["width_means"] == len(rates) + len(pairs)
    for i, pair in enumerate(pairs):
        axiom, reference = rates[2 * i : 2 * i + 2]
        assert (axiom["method"], reference["method"]) == d.MODES
        for event in run.EVENTS:
            assert int(reference[event]) - int(axiom[event]) == (
                int(pair[event + "_gain"]) - int(pair[event + "_loss"])
            )
        assert int(reference["width_sum"]) - int(axiom["width_sum"]) == int(
            pair["width_difference_sum"]
        )
