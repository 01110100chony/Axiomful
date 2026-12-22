"""Order matters for acquisition. Under the specified product law the counts suffice."""

import csv
from collections import Counter
from fractions import Fraction as F
from io import StringIO
from itertools import product
from math import comb

import pytest

from experiments.controls.schedule import DESIGNS, HEADER, order, reduce_log, template


def stream(rows):
    file = StringIO()
    csv.writer(file).writerows([HEADER, *rows])
    file.seek(0)
    return file


@pytest.mark.parametrize("d", DESIGNS.values())
def test_registered_acquisition(d):
    n, h = d["n"], d["h"]
    file = StringIO()
    template(file, n, h)
    rows = list(csv.reader(StringIO(file.getvalue())))
    assert rows[0] == HEADER and len(rows) == 5121
    assert rows[1][2] == "state0" and rows[-1][2] == "state1"
    assert Counter(row[2] for row in rows[1:]) == {"state0": h, "unknown": n, "state1": h}
    for row in rows[1:]:
        assert row[3] == ""
        row[3] = "0" if row[2] == "state0" else "1"
    assert reduce_log(stream(rows[1:]), n, h) == {"y": [0, n], "cal": [[h, 0], [0, h]]}


@pytest.mark.parametrize(
    "fault", ["drop", "duplicate", "switch", "wrong_round", "missing", "nonbinary", "extra"]
)
def test_reject_changed_schedule(fault):
    rows = [[*row, 0] for row in order(4, 2)]
    if fault == "drop":
        del rows[2]
    if fault == "duplicate":
        rows[3] = rows[2]
    if fault == "switch":
        rows[0][2] = "unknown"
    if fault == "wrong_round":
        rows[4][1] = 1
    if fault == "missing":
        rows[1][3] = ""
    if fault == "nonbinary":
        rows[0][3] = "0.0"
    if fault == "extra":
        rows.append(rows[-1])
    with pytest.raises(ValueError):
        reduce_log(stream(rows), 4, 2)


def test_all_ordered_paths_match_three_binomial_counts():
    # Two rounds of state 0, two unknowns, state 1. All 256 possible readout traces.
    specs = list(order(4, 2))
    probs = {"state0": F(4, 5), "unknown": F(11, 20), "state1": F(3, 10)}
    paths = Counter()
    for obs in product(range(2), repeat=len(specs)):
        rows = []
        mass = F(1)
        for row, y in zip(specs, obs, strict=True):
            p = probs[row[2]]
            mass *= p if y == 0 else 1 - p
            rows.append([*row, y])
        counts = reduce_log(stream(rows), 4, 2)
        paths[counts["y"][0], *counts["cal"][0]] += mass
    assert sum(paths.values()) == 1 and len(paths) == 5 * 3 * 3
    for hits, mass in paths.items():
        independent = F(1)
        for k, n, name in zip(hits, [4, 2, 2], ["unknown", "state0", "state1"], strict=True):
            p = probs[name]
            independent *= comb(n, k) * p**k * (1 - p) ** (n - k)
        assert mass == independent
