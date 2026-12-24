"""Finite record audits, posterior projection and reference integrity."""

from copy import deepcopy
import csv
from fractions import Fraction as F
from itertools import product
import json
from math import comb
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

from axiom_portable import verification as a, verify as v
from experiments.verification.run import exhaustive, optical

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/verification"
RECORD = dict(
    readouts="010001",
    calibration=[[9, 10], [2, 10]],
    per_readout=1,
    threshold="0.5",
    tolerance="0.05",
)


def example(record=None, mask="110000", values="01----"):
    record = deepcopy(record or RECORD)
    request = dict(mask=mask, record_sha256=v.digest(record))
    labels = dict(request_sha256=v.digest(request), commands=values)
    return record, request, labels


def test_finite_coverage_and_discrete_endpoints():
    exact = exhaustive()
    assert exact == v.load(DATA / "exact.json")
    assert F(exact["worst"]) <= 2 * a.TAIL
    assert 14 * a.TAIL == F(1, 20)
    for N in range(13):
        for m in range(N + 1):
            for k in range(m + 1):
                feasible = []
                for K in range(N + 1):
                    counts = [comb(K, j) * comb(N - K, m - j) for j in range(m + 1)]
                    if min(sum(counts[k:]), sum(counts[: k + 1])) * 280 > sum(counts):
                        feasible.append(K)
                assert a.population(N, m, k) == (min(feasible), max(feasible))


def test_tail_equality_is_rejected():
    assert a.population(280, 1, 1) == (2, 280)
    assert a.population(280, 1, 0) == (0, 278)
    assert a.population(280, 1, 0, 1) == (0, 280)


@pytest.mark.parametrize(
    "bad", [(2, 3, 1, 0), (8, 2, 2, 1), (True, 1, 1, 0), (8, 1, -1, 0), (32769, 2, 0, 0)]
)
def test_invalid_population(bad):
    with pytest.raises(ValueError):
        a.population(*bad)


def test_all_possible_completions_are_covered():
    for N in (1, 8, 30, 360):
        for m in range(1, min(N, 9) + 1):
            for k in range(m + 1):
                for u in range(m - k + 1):
                    for f, args in ((a.population, (N, m)), (a.binomial, (m,))):
                        lo, hi = f(*args, k, u)
                        complete = [f(*args, x) for x in range(k, k + u + 1)]
                        assert lo == min(b[0] for b in complete)
                        assert hi == max(b[1] for b in complete)


@pytest.mark.parametrize("q", [(F(0), F(0)), (F(1), F(1)), (F(3, 8), F(7, 8))])
def test_sharp_rate_and_prevalence_bounds_with_shared_weights(q):
    r = (F(1, 4), F(4, 5))
    s = (F(1, 8), F(2, 3))
    cal = [(F(7, 8), F(1)), (F(0), F(1, 3))]
    x, rates, signed, gap = a.contrast(q, r, s, cal)
    corners = []
    for y, z, b in product(q, r, s):
        p = y * z + (1 - y) * b
        corners.append((p, y * z / p, y * (1 - z) / (1 - p)))
    for band, values in zip((x, *rates), zip(*corners, strict=True), strict=True):
        assert band == (min(values), max(values))
    for (_, u, w), c, d in product(corners, *cal):
        for i, j in enumerate((u - c, w - d)):
            assert signed[i][0] <= j <= signed[i][1]
        assert gap[0] <= max(abs(u - c), abs(w - d)) <= gap[1]


def test_missing_stratum_allows_zero_gap_when_both_commands_present():
    record = dict(RECORD, readouts="0000", per_readout=4, calibration=[[2, 2], [3, 3]])
    output = a.evaluate(*example(record, "1111", "1010"), assume_random_audit=True, assume_iid=True)
    assert output["finite"]["max_gap"] == ["0", "0"]
    assert output["finite"]["decision"] == "at_or_below"
    assert output["process"]["command_given_readout"][1] == ["0", "1"]


@pytest.mark.parametrize("value", ["0000", "1111", "????", "???0"])
def test_absent_command_or_missing_labels(value):
    record = dict(RECORD, readouts="0101", per_readout=3)
    output = a.evaluate(*example(record, "1111", value), assume_random_audit=True, assume_iid=True)
    for key in ("finite", "process"):
        assert output[key]["status"] == "unsupported"
        assert output[key]["max_gap"] is None
        assert output[key]["signed"] is None
        assert output[key]["acquisition"] is None


def test_unweighted_positive_fraction_can_mislead():
    stats = optical()
    assert stats == v.load(DATA / "optical.json")
    for design in stats["designs"][:2]:
        assert design["stats"]["naive_wrong"] == "1"
        assert design["stats"]["inconclusive"] == "1"
    assert stats["designs"][2]["stats"]["at_or_below"] == "1"


def test_only_explicit_assumptions_enable_the_correct_target():
    base = example()
    result = a.evaluate(*base)
    assert result["finite"] is None and result["process"] is None
    with pytest.raises(ValueError):
        a.evaluate(*base, assume_iid=True)
    with pytest.raises(ValueError):
        a.evaluate(*base, assume_random_audit=1)
    asserted = a.evaluate(*base, assume_random_audit=True)
    assert asserted["finite"] and asserted["process"] is None
    assert not asserted["assumptions_verified"]


def test_materiality_at_equality_and_both_directions():
    d = F(1, 20)
    assert a.status((0, d), d) == "within"
    assert a.status((d, d + 1), d) == "unresolved"
    assert a.status((2 * d, 1), d) == "exceeded"


@pytest.mark.parametrize(
    "key,value",
    [
        ("readouts", ""),
        ("readouts", "023"),
        ("readouts", "0" * 32769),
        ("readouts", {}),
        ("tolerance", 0),
        ("threshold", "1.1"),
        ("per_readout", True),
        ("per_readout", 0),
        ("calibration", [[2, 1], [0, 5]]),
        ("calibration", [[0, 0], [2, 2]]),
        ("calibration", [[0, 2]]),
        ("extra", 1),
    ],
)
def test_record_contract(key, value):
    with pytest.raises(ValueError):
        a.draw(dict(RECORD, **{key: value}))


@pytest.mark.parametrize(
    "mask,values",
    [
        ("110000", "0-----"),
        ("110000", "0?1---"),
        ("110000", "0x----"),
        ("111000", "010---"),
        ("101000", "0-0---"),
        ("110000", "0?"),
        ("11----", "01----"),
        (None, "01----"),
    ],
)
def test_mask_and_labels_contract(mask, values):
    with pytest.raises(ValueError):
        a.evaluate(*example(mask=mask, values=values))


def test_no_reference_from_a_different_draw_or_plan():
    record, request, labels = example()
    with pytest.raises(ValueError, match="record mismatch"):
        a.evaluate(dict(record, tolerance="0.2"), request, labels)
    with pytest.raises(ValueError, match="request mismatch"):
        a.evaluate(record, dict(request, mask="011000"), labels)


def cli(*args, package=False):
    cmd = ["-m", "axiom", "verification"] if package else ["-I", "-S", "standalone/verification.py"]
    return subprocess.run([sys.executable, *cmd, *args], cwd=ROOT, text=True, capture_output=True)


@pytest.mark.parametrize("package", [True, False])
def test_draw_replay_and_tampering(tmp_path, package):
    record, request, labels, expected = [
        DATA / (s + ".json") for s in ("record", "request", "labels", "report")
    ]
    path = tmp_path / "draw.json"
    proc = cli("draw", record, "--out", path, package=package)
    assert proc.returncode == 0, proc.stderr
    mask = v.load(path)["mask"]
    assert mask.count("1") == 512
    assert cli("draw", record, "--out", path).returncode == 2
    inputs = ["audit", record, request, labels]
    result = cli(*inputs, "--assume-random-audit", "--check", expected, package=package)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == v.load(expected)
    assert cli(*inputs, "--check", expected).returncode == 2
    assert cli(*inputs, "--assume-iid").returncode == 2
    bad = v.load(expected)
    bad["finite"]["decision"] = "above"
    path.write_text(json.dumps(bad))
    assert cli(*inputs, "--assume-random-audit", "--check", path).returncode == 2


def test_twin_and_protected_arms():
    cells = v.load(DATA / "models.json")["cells"]
    assert len(cells) == 42
    for row in cells:
        if row["arm"] != "falsified":
            assert row["criterion"] and row["limits"]["joint_failure"][1] <= v.GRID // 20
        else:
            assert row["criterion"] is None and row["stats"]["joint_failure"] == 2048
        if row["arm"] == "hidden":
            twin = next(
                z
                for z in cells
                if z["arm"] == "twin" and z["h"] == row["h"] and z["seed"] == row["seed"]
            )
            assert row["locked"] == twin["locked"] and row["streams"] != twin["streams"]


def test_reference_sheet_binding(tmp_path):
    lookup = runpy.run_path(str(ROOT / "scripts/verification_labels.py"))["lookup"]
    record, request, labels = example(values="0?----")
    header, one, two = lookup(record, request)
    assert one == [v.digest(request), 1, ""] and two == [v.digest(request), 2, ""]
    path = tmp_path / "sheet.csv"

    def save(*rows):
        with path.open("w", newline="") as f:
            csv.writer(f).writerows([header, *rows])

    for rows in [(one, two), (one,), (two, one), (one, one), ([v.digest(record), 1, "0"], two)]:
        save(*rows)
        with pytest.raises(ValueError):
            lookup(record, request, path)
    one[-1] = "0"
    two[-1] = "?"
    save(one, two)
    assert lookup(record, request, path) == labels
    for rows in [
        (two, one),
        (one, one),
        (one,),
        (one, two, two),
        ([v.digest(record), 1, "0"], two),
    ]:
        save(*rows)
        with pytest.raises(ValueError):
            lookup(record, request, path)


def test_exact_detection_near_tolerance_and_display():
    from experiments.verification.explorer import assemble

    rows = v.load(DATA / "power.json")
    assert sum(p["paths"] for x in rows for p in x["plans"]) == 8197
    assert all(F(p["wrong"]) <= F(p["missed"]) <= F(1, 70) for x in rows for p in x["plans"])
    case = next(row for row in rows if "pittsburgh" in row["snapshot"])
    assert case["first_90"] == 2048
    assert F(case["plans"][1]["detected"]) < F(1, 100)
    page = assemble()
    assert "AUDIT_DATA" not in page and case["snapshot"] in page
