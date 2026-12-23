"""Independent enumeration of event probabilities and checks on paired records."""

import csv
from fractions import Fraction as F
from itertools import combinations_with_replacement, product
import json
from math import comb

import pytest

from experiments.binary import exact, run
from experiments.comparison import design as d, run as old


def test_range_boundaries_including_half_open_and_empty():
    # Include flat, reversed and point responses and source bands tangent at 1/2.
    all_bands = list(combinations_with_replacement(range(5), 2))
    for a, b, x in product(all_bands, all_bands, (0, 25, 50, 75, 100)):
        for width in range(5):
            source = [(i, i + width) for i in range(5 - width)]
            slices = exact.ranges(exact.source_lookup(source), a, b, x)
            for i, q in enumerate(source):
                bounds = d.project(q, a, b)
                expected = (
                    bounds is not None,
                    d.covers(bounds, F(x, 100)),
                    bounds is not None and bounds[0] <= F(1, 2),
                    bounds is not None and bounds[1] > F(1, 2),
                )
                assert tuple(start <= i < end for start, end in slices) == expected


@pytest.mark.parametrize(
    "a,b,x", [(0, 100, 50), (50, 50, 75), (90, 15, 25), (100, 0, 100), (15, 70, 0)]
)
def test_exact_sums_against_naive_product_law(a, b, x):
    n, m = 16, 13
    profile = {"response_percent": [a, b]}
    allocation = {"main": n, "per_state": m}
    got = exact.cell(profile, allocation, x)
    u, c, p = (dict.fromkeys(fields, F(0)) for fields in (old.EVENTS, old.EVENTS, old.PAIRED))

    def pmf(k, size, p):
        return comb(size, k) * p**k * (1 - p) ** (size - k)

    ta, tb, tx = F(a, 100), F(b, 100), F(x, 100)
    tq = tx * ta + (1 - tx) * tb
    for y, first, second in product(range(n + 1), range(m + 1), range(m + 1)):
        mass = pmf(y, n, tq) * pmf(first, m, ta) * pmf(second, m, tb)
        intervals = d.paired_intervals((y, first, second), (n, m, m))
        masks = [old.mask(interval, tx, 1 if tx > F(1, 2) else -1) for interval in intervals]
        for event, before, after in zip(old.EVENTS, *masks, strict=True):
            if before:
                u[event] += mass
            if after:
                c[event] += mass
            if before != after:
                p[event + ("_gain" if after else "_loss")] += mass
    assert got == (u, c, p)
    if a == b:
        assert u["unavailable"] < c["unavailable"] and p["abstain_gain"] > 0


def read_csv(name):
    with (run.OUT / name).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def test_frozen_production_comparison():
    summary = json.loads((run.OUT / "summary.json").read_bytes())
    assert summary["protocol_sha256"] == run.FROZEN == run.frozen_hash()
    assert summary["original_sha256"] == d.FROZEN == d.frozen_hash()
    assert summary["grid_checks"] == run.check_grids() == 803
    edges = run.check_edges()
    assert len(edges) == summary["edge_checks"] == 20
    assert sum(e["interval"][0] < 0 for e in edges) == summary["edge_rejections"] == 4
    archived = json.loads((old.OUT / "replay.json").read_bytes())["cells"]
    replay = json.loads((run.OUT / "replay.json").read_bytes())["cells"]
    assert len(replay) == 2 * len(archived) == 100
    for before, after, fresh in zip(archived, replay[:50], replay[50:], strict=True):
        assert before["counts_sha256"] == after["counts_sha256"] != fresh["counts_sha256"]
        assert after["uniform_sha256"] == before["intervals"][d.AXIOM]
        assert after["binary_sha256"] == before["intervals"][d.REFERENCE]
    assert [r["seed"] for r in summary["replications"]] == list(run.SEEDS)
    for rep in summary["replications"]:
        assert rep["paired_runs"] == 204800 and rep["mc"]["estimates"] == 1150
        assert all(rep["passed"].values())
    assert summary["replications"][1]["strong_thin_75_correct_net"][0] > 0


def test_event_rates_pairing_and_outward_rounding():
    rates, paired, totals = [read_csv(p) for p in ("rates.csv", "paired.csv", "exact.csv")]
    assert len(rates) == 2 * len(paired) == 2 * len(totals) == 200

    def key(r):
        return (r["profile"], r["allocation"], r["x_percent"])

    exact_rows = {(key(r), r["method"]): r for r in totals}
    assert len(exact_rows) == 100
    assert len({(r["seed"], key(r)) for r in paired}) == 100
    for u, b, p in zip(rates[::2], rates[1::2], paired, strict=True):
        assert key(u) == key(b) == key(p)
        assert u["seed"] == b["seed"] == p["seed"]
        assert (u["method"], b["method"]) == run.MODES
        assert int(b["width_sum"]) - int(u["width_sum"]) == int(p["width_difference_sum"]) <= 0
        for event in old.EVENTS:
            assert int(b[event]) - int(u[event]) == int(p[event + "_gain"]) - int(
                p[event + "_loss"]
            )
        for r in (u, b):
            assert sum(int(r[k]) for k in ("abstain", "correct", "wrong")) == d.N
            row = exact_rows[key(r), r["method"]]
            for event in old.EVENTS:
                low, high = int(row[event + "_floor"]), int(row[event + "_ceil"])
                assert high - low in (0, 1)
                assert int(r[event + "_low"]) <= low <= high <= int(r[event + "_high"])
    for row in read_csv("exact_paired.csv"):
        assert int(row["covered_gain_ceil"]) == int(row["unavailable_loss_ceil"]) == 0
        for event in old.PAIRED:
            assert int(row[event + "_ceil"]) - int(row[event + "_floor"]) in (0, 1)
    assert json.loads((run.OUT / "crosscheck.json").read_bytes()) == {
        "checked": 2500,
        "outside": [],
        "grid": d.G,
    }


def test_offline_view_links_model_ticks_to_paired_counts():
    from experiments.binary import explore

    data = explore.data()
    assert len(data["cells"]) == 50
    assert data["seeds"] == list(run.SEEDS)
    focus = next(
        row
        for row in data["cells"]
        if (row["budget"], row["profile"], row["x"]) == (32, "strong", 75)
    )
    assert [arm[0] for arm in focus["limits"]] == [
        [4657943745, 4657943746],
        [6278364236, 6278364237],
    ]
    assert [row[0][:2] for row in focus["observed"]] == [[1874, 2557], [1896, 2558]]
    page = explore.render()
    assert "__AXIOM_BENCHMARK__" not in page
    assert json.dumps(data, separators=(",", ":")) in page
