"""Adversarial inputs, statistical boundaries and interoperability of selective controls."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import json
from math import comb
from pathlib import Path
import subprocess
import sys

import pytest

from axiom.certificate import infer
from axiom.sizing import size
from axiom_portable import selective as s, verify as v
from experiments.comparison.design import count_table

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/selective"
V = EX / "validation"
S = EX / "separated"
P = v.load(V / "plan.json")
Q = v.load(S / "plan.json")
DATA = v.load(S / "counts.json")
YES = (368, 32, 4)
NO = (144, 32, 4)
HOLD = (256, 32, 4)
EMPTY = (0, 32, 32)


def log(tmp_path, rows):
    content = [s.HEADER] + [
        f"{i},{y},{a},{b},{truth}" for i, ((y, a, b), truth) in enumerate(rows, 1)
    ]
    path = tmp_path / "validation.csv"
    path.write_bytes(("\n".join(content) + "\n").encode())
    return dict(P, cases=len(rows)), path


def test_counts_and_unresolved_labels_are_not_discarded(tmp_path):
    rows = (
        [(YES, "above")] * 72
        + [(NO, "at_or_below")] * 71
        + [(NO, "unresolved"), (EMPTY, "above"), (HOLD, "above")]
    )
    plan, path = log(tmp_path, rows)
    proof = s.certify(plan, path)
    evidence = proof["evidence"]
    yes = evidence["directions"]["above"]
    no = evidence["directions"]["at_or_below"]
    assert evidence["abstained"] == 2 and yes["released"] == no["released"] == 72
    assert no["unresolved"] == 1 and not no["enabled"]
    assert yes["enabled"] and yes["upper_ticks"] <= s.G // 20 < no["upper_ticks"]
    for row, status, direction in [
        (YES, "issued", "above"),
        (NO, "direction_not_certified", s.ABSTAIN),
        (EMPTY, "raw_abstention", s.ABSTAIN),
        (HOLD, "raw_abstention", s.ABSTAIN),
    ]:
        counts = count_table(row, plan["totals"])
        assert s.apply(plan, proof, counts, path)["decision"] == s.ABSTAIN
        report = s.apply(plan, proof, counts, path, assume="population")
        assert report["status"] == status and report["decision"] == direction
        assert report["assumed"] and not report["assumptions_verified"]


def test_undefined_denominator_and_all_wrong(tmp_path):
    plan, path = log(tmp_path, [(YES, "at_or_below")] * 256)
    evidence = s.certify(plan, path)["evidence"]["directions"]
    assert evidence["at_or_below"]["upper_ticks"] is None
    assert evidence["above"]["upper_ticks"] == s.G
    assert not any(r["enabled"] for r in evidence.values())


@pytest.mark.parametrize(
    "n,k,expected",
    [
        (0, 0, False),
        (71, 0, False),
        (72, 0, True),
        (109, 1, False),
        (110, 1, True),
        (141, 2, False),
        (142, 2, True),
    ],
)
def test_inclusive_cutoffs(n, k, expected):
    assert s.eligible(n, k, F(1, 20), F(1, 40)) is expected
    assert s.direction_report(n, k, 0, F(1, 20), F(1, 40))["enabled"] is expected


def test_exact_equality_and_discrete_size():
    # P(0 errors at 1/4 in three releases) = 27/64 exactly.
    assert s.eligible(3, 0, F(1, 4), F(27, 64))
    assert not s.eligible(3, 0, F(1, 4), F(27, 64) - F(1, 10**10))
    for n in range(1, 41):
        for a, b in ((1, 20), (3, 8)):
            probabilities = [F(comb(n, k) * a**k * (b - a) ** (n - k), b**n) for k in range(n + 1)]
            accepted = [s.eligible(n, k, F(a, b), F(1, 40)) for k in range(n + 1)]
            assert accepted == [sum(probabilities[: k + 1]) <= F(1, 40) for k in range(n + 1)]
            assert sum(p for p, good in zip(probabilities, accepted, strict=True) if good) <= F(
                1, 40
            )


@pytest.mark.parametrize(
    "change",
    [
        {"mode": "other"},
        {"cases": False},
        {"target": True},
        {"target": 2},
        {"population": " "},
        {"totals": [512, 0, 3]},
        {"totals": [512, 32]},
        {"totals": [512, 32, True]},
        {"alpha": "0.0000000001"},
        {"risk": 0.1},
        {"risk": "0.5"},
        {"risk": "0.00000000001"},
        {"threshold": "1"},
        {"threshold": "0"},
        {"delta": "1"},
        {"unknown": "attack"},
    ],
)
def test_reject_invalid_validation_plan(change):
    with pytest.raises(ValueError):
        s.validate(P | change)


@pytest.mark.parametrize(
    "change",
    [
        {"margin": "0.6"},
        {"min_correct": "0"},
        {"contrast": "0"},
        {"threshold": "0.16"},
        {"alpha": "0.05"},
        {"delta": None},
    ],
)
def test_reject_invalid_separation_plan(change):
    with pytest.raises(ValueError):
        s.certify(Q | change)


@pytest.mark.parametrize(
    "line",
    [
        b"",
        b"1,1,1,1,above\n1,2,2,2,above\n",
        b"0,1,1,1,above",
        b"1,1,1,1,",
        b"1,513,1,1,above",
        b"1,-1,1,1,above",
        b"1,01,1,1,above",
        b'1,1,1,1,"above"',
        b"1,1,1,1,maybe",
        b"1,1,1,1,above,1",
        b"1,1,1,1,\xff",
        b"3" * 129,
    ],
)
def test_reject_missing_extra_or_malformed_cases(tmp_path, line):
    path = tmp_path / "validation.csv"
    path.write_bytes(s.HEADER.encode() + b"\n" + line)
    with pytest.raises(ValueError):
        s.certify(dict(P, cases=1), path)


def test_external_records_plan_and_certificate_pinning(tmp_path):
    plan, path = log(tmp_path, [(YES, "above")] * 80)
    proof = s.certify(plan, path)
    report = s.apply(plan, proof, DATA, path, assume="population")
    assert report["decision"] == "above"
    with pytest.raises(ValueError, match="assumption"):
        s.apply(plan, proof, DATA, path, assume="separation")
    for alternate in [
        plan | {"threshold": "0.55"},
        plan | {"population": "other-site"},
        plan | {"target": 1},
    ]:
        with pytest.raises(ValueError, match="replay"):
            s.apply(alternate, proof, DATA, path, assume="population")
    for value in (False, 1):
        bad = deepcopy(proof)
        bad["evidence"]["directions"]["above"]["enabled"] = value
        with pytest.raises(ValueError, match="replay"):
            s.check(plan, bad, path)
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="replay"):
        s.apply(plan, proof, DATA, path, assume="population")
    with pytest.raises(ValueError):
        s.certify(plan)
    with pytest.raises(ValueError):
        s.certify(Q, path)


def test_pointwise_premises_and_no_feasible_cutoff():
    cert = s.certify(Q)
    assert cert == v.load(S / "certificate.json")
    assert s.apply(Q, cert, DATA)["decision"] == s.ABSTAIN
    assert s.apply(Q, cert, DATA, assume="separation")["decision"] == "above"
    small = Q | {"margin": "0.01"}
    no = s.certify(small)
    assert not no["evidence"]["enabled"]
    assert s.apply(small, no, DATA, assume="separation")["status"] == "design_not_certified"
    for c in (dict(DATA, y=[1, 1]), dict(DATA, cal=[[32, 4], [0, 27]]), dict(DATA, y=[512, 0, 0])):
        with pytest.raises(ValueError):
            s.apply(Q, cert, c, assume="separation")
    with pytest.raises(ValueError):
        s.check(Q, dict(cert, evidence=dict(cert["evidence"], step=0)))


def test_symmetry_of_both_targets_and_noncentral_thresholds():
    for row in [(190, 91, 8), (47, 84, 11), (154, 11, 78)]:
        params = dict(threshold="0.37", totals=[220, 100, 97])
        p = Q | params
        alternate = p | dict(threshold="0.63", target=1)
        data = count_table(row, p["totals"])
        cert, bounds = infer(data, 0)
        assert v.verify(cert) == bounds
        assert s.raw_decision(P | params, row) == v.decide(*bounds, F(37, 100))
        assert s.contrast_design(p) == s.contrast_design(alternate)
        first = s.apply(p, s.certify(p), data, assume="separation")
        second = s.apply(alternate, s.certify(alternate), data, assume="separation")
        assert {first["decision"], second["decision"]} == set(s.DIRECTIONS)


def test_ties_abstain_and_reversing_the_detector_is_allowed():
    t = {**Q, "totals": [100, 100, 100]}
    for y, a, b in [(50, 90, 10), (20, 80, 80), (53, 80, 20), (47, 20, 80)]:
        assert s.contrast_decision(t, (y, a, b), F(3, 100)) == s.ABSTAIN
    for y, a, b in product([0, 15, 85, 100], repeat=3):
        assert s.contrast_decision(t, (y, a, b), F(0)) == s.contrast_decision(
            t, (100 - y, 100 - a, 100 - b), F(0)
        )


def test_planning_handles_insufficient_support_and_no_pass():
    assert [size(P, k)["required_per_direction"] for k in range(3)] == [72, 110, 142]
    assert not size(P | {"cases": 143})["could_fit_both"]
    assert size(P | {"risk": "0.0000000001"})["required_per_direction"] is None
    with pytest.raises(ValueError):
        size(Q, 1)
    assert size(Q)["minimum_added"] == 0
    no = size(Q | {"margin": "0.00001"})
    assert not no["choices"] and no["minimum_added"] is None


@pytest.mark.parametrize(
    "start,best,cost",
    [
        ([64, 16, 16], "combined", 84),
        ([512, 16, 16], "calibrate", 16),
        ([32, 256, 256], "measure", 16),
    ],
)
def test_planning_minimal_along_each_path(start, best, cost):
    plan = Q | {"totals": start}
    result = size(plan)
    assert result["choices"] == [best] and result["minimum_added"] == cost
    for key, rates in [("measure", (1, 0, 0)), ("calibrate", (0, 1, 1)), ("combined", (2, 1, 1))]:
        outcome = result["routes"][key]
        if outcome:
            end = outcome["totals"]
            assert s.contrast_design(plan | {"totals": end})["enabled"]
            prev = [n - j for n, j in zip(end, rates, strict=True)]
            assert not s.contrast_design(plan | {"totals": prev})["enabled"]


@pytest.mark.parametrize("folder,assume", [(S, "separation"), (V, "population")])
def test_portable_cli_roundtrip_and_no_overwrite(folder, assume, tmp_path):
    base = [sys.executable, "-I", "-S", str(ROOT / "standalone/selective.py")]
    args = [str(folder / "plan.json")]
    if folder == V:
        args.extend(["--validation", str(folder / "validation.csv")])
    path = tmp_path / "new.json"
    create = [*base, "certify", *args, "--out", str(path)]
    proof = json.loads(subprocess.check_output(create, cwd=tmp_path))
    assert proof == v.load(folder / "certificate.json")
    original = path.read_bytes()
    assert subprocess.run(create, cwd=tmp_path, capture_output=True).returncode == 2
    assert original == path.read_bytes()
    args += ["--certificate", str(path)]
    assert json.loads(subprocess.check_output([*base, "check", *args], cwd=tmp_path)) == proof
    run = [*base, "apply", *args, "--counts", str(folder / "counts.json")]
    assert json.loads(subprocess.check_output(run, cwd=tmp_path))["decision"] == s.ABSTAIN
    assert (
        json.loads(subprocess.check_output(run + ["--assume-" + assume], cwd=tmp_path))["decision"]
        == "above"
    )
