"""Exact enumerations independent of the production count slices."""

import csv
from decimal import Decimal, localcontext
from fractions import Fraction as F
from itertools import product
import json
from math import comb
import subprocess
import sys

import pytest

from axiom_portable import selective as s
from experiments.selective import law, run


def pmf(n, k, p):
    return comb(n, k) * p**k * (1 - p) ** (n - k)


@pytest.mark.parametrize(
    "t,h", [(F(1, 2), F(0)), (F(1, 3), F(1, 6)), (F(1, 2), F(1, 10)), (F(3, 4), F(1, 2))]
)
@pytest.mark.parametrize(
    "a,b,x",
    [
        (1, 0, 0),
        (0, 1, 1),
        (F(1, 5), F(4, 5), F(1, 3)),
        (F(3, 4), F(3, 4), F(1, 2)),
        (F(1, 2), F(2, 3), F(3, 4)),
    ],
)
def test_direct_law_against_all_counts(t, h, a, b, x):
    n, m, l2 = 6, 4, 3
    q = x * a + (1 - x) * b
    plan = {"threshold": str(t), "target": 0, "totals": [n, m, l2]}
    expected = [F(0), F(0)]
    for y, i, j in product(range(n + 1), range(m + 1), range(l2 + 1)):
        weight = pmf(n, y, q) * pmf(m, i, a) * pmf(l2, j, b)
        key = s.contrast_decision(plan, (y, i, j), h)
        if key != s.ABSTAIN:
            error = (key == "above") != (x > t)
            expected[int(error)] += weight
    assert law.integrate(plan["totals"], t, h, x, a, b) == tuple(expected)


def test_majorant_outward_and_monotone():
    points = [F(k, 100) for k in range(1000)] + [F(k) for k in (15, 20, 25, 32, 64, 256, 32768)]
    with localcontext() as ctx:
        ctx.prec = 100
        previous = s.G
        for z in points:
            computed = s.majorant(z)
            assert 0 < computed <= previous
            assert Decimal(computed) / s.G >= (-Decimal(z.numerator) / z.denominator).exp()
            reference = F(s.G) / (1 + z / 256) ** 256
            assert computed - 1 < reference <= computed
            previous = computed


def test_exact_reference_mass_and_domain_separation():
    with (run.OUT / "grid.csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert (
        len(rows) == 50
        and len({(r["profile"], r["allocation"], r["x_percent"]) for r in rows}) == 50
    )
    eligible = [r for r in rows if r["eligible"] == "1"]
    assert len(eligible) == 8
    for r in rows:
        assert (r in eligible) == (
            r["profile"] in ("strong", "reversed") and r["x_percent"] in ("25", "75")
        )
        if r in eligible:
            assert int(r["risk_ceil"]) <= s.G // 20
        elif r["profile"] == "singular":
            assert int(r["risk_floor"]) == int(r["risk_ceil"]) == s.G // 2
        if r["profile"] == "asymmetric" and r["allocation"] == "thin" and r["x_percent"] == "50":
            assert int(r["binary_risk_floor"]) > s.G * 79 // 100
        for name in ("correct", "wrong", "release", "risk"):
            assert int(r[name + "_ceil"]) - int(r[name + "_floor"]) in (0, 1)
    assert max(int(r["risk_ceil"]) for r in eligible) == 1000


def test_cohort_evidence_including_shift():
    data = json.loads((run.OUT / "summary.json").read_bytes())
    assert data["simulated_cases"] == 32768 and data["qualified"] == 8
    assert data["first_zero_error_n"] == 72 and data["cutoff_sizes"] == 2049
    assert data["protocol_sha256"] == run.PROTOCOL and all(data["passed"].values())
    for seed in run.SEEDS:
        runs = {r["population"]: r for r in data["replications"] if r["seed"] == seed}
        assert set(runs) == set(run.POPULATIONS)
        for row in runs.values():
            a = row["validation"]
            assert sum(v["released"] for v in a["directions"].values()) + a["abstained"] == run.N
            assert row["retained"]["issued"] <= row["raw"]["issued"] <= run.N
            for m in [row["raw"], row["retained"]]:
                if not m["issued"]:
                    assert m["risk"] is None
                else:
                    assert F(m["wrong"], m["issued"]) == F(m["risk"])
        assert runs["optical"]["retained"]["issued"] == run.N
        assert runs["boundary"]["retained"]["issued"] == runs["shifted"]["retained"]["issued"] == 0
        assert F(runs["shifted"]["transferred_clean"]["risk"]) > F(1, 20)


def test_package_cli_selective():
    def call(*args):
        return json.loads(subprocess.check_output([sys.executable, "-m", "axiom", *args]))

    base = run.EX / "separated"
    args = [
        "selective",
        "apply",
        base / "plan.json",
        "--counts",
        base / "counts.json",
        "--certificate",
        base / "certificate.json",
    ]
    assert call(*args)["decision"] == s.ABSTAIN
    assert call(*args, "--assume-separation")["decision"] == "above"
    assert (
        call("size-selective", run.EX / "validation" / "plan.json")["required_per_direction"] == 72
    )
