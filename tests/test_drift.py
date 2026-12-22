"""Finite drift experiment, including cases absent from the three saved maps."""

from collections import Counter
import csv
from fractions import Fraction as F
import hashlib
import json
from math import comb
from pathlib import Path

import pytest

from experiments.drift import audit, evaluate as ev, generate

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/drift"


@pytest.mark.parametrize("q", [F(0), F(1), F(1, 2), F(2, 7), F(49, 100), F(1, 997)])
def test_integer_weights(q):
    a, b = q.numerator, q.denominator - q.numerator
    for n in [0, 1, 2, 13, 80]:
        assert ev.masses(n, q) == [comb(n, j) * a**j * b ** (n - j) for j in range(n + 1)]


def test_guard_edges_and_invalid_inputs():
    assert ev.decision(None, ev.GUARD) == "failure"
    assert ev.decision(["21/40", "1"], ev.GUARD) == "inconclusive"
    assert ev.decision(["0", "19/40"], ev.GUARD) == "at_or_below"
    assert ev.decision(["0.52500000000000000001", "1"], ev.GUARD) == "above"
    assert ev.decision(["0", "0.47500000000000000001"], ev.GUARD) == "inconclusive"
    assert ev.decision(["1/2", "1/2"], 0) == "at_or_below"
    for pair, r in [(["3/4", "1/4"], 0), (["0", "2"], 0), (["0", "1"], 1), (["0", "1"], -1)]:
        with pytest.raises(ValueError):
            ev.decision(pair, r)
    for n, p in [(-1, F(0)), (True, F(0)), (7, F(-1)), (3, F(4, 3))]:
        with pytest.raises(ValueError):
            ev.masses(n, p)


def test_guard_sound_on_exact_intervals():
    for j in range(101):
        for k in range(6):
            for dest in [F(0), F(1, 3), F(1)]:
                x, delta = F(j, 100), F(k, 100)
                q = (1 - delta) * x + delta * dest
                verdict = ev.decision([q, q], ev.GUARD)
                if (x > ev.THRESHOLD) != (q > ev.THRESHOLD):
                    assert verdict == "inconclusive"
                if verdict == "above":
                    assert x > ev.THRESHOLD
                if verdict == "at_or_below":
                    assert x <= ev.THRESHOLD


def toy():
    return {
        "design": {"main": 5, "budget": 3},
        "actions": ["failure", "measure", "calibrate", "refine", "measure", "stop"],
        "direct": {"2": None, "3": ["0", "1"], "5": ["1", "1"]},
        "pooled": dict(
            zip(
                map(str, range(1, 8)),
                [
                    ["0", "0"],
                    ["0", "0.49"],
                    None,
                    ["0", "1"],
                    ["0.51", "1"],
                    ["1", "1"],
                    ["1", "1"],
                ],
                strict=True,
            )
        ),
        "errors": [["initial", 0], ["calibrate", 2], ["measure", 3]],
    }


@pytest.mark.parametrize("rho", [F(0), ev.GUARD])
def test_compressed_integration_matches_each_path(rho):
    doc = toy()
    a, b = ev.masses(5, F(2, 3)), ev.masses(3, F(2, 5))
    counts, spent, total = ev.integrate(ev.build_map(doc, rho), a, b)
    expected, actions = Counter(), Counter()
    for k, u in enumerate(a):
        actions[doc["actions"][k]] += u
        for j, v in enumerate(b):
            if doc["actions"][k] == "measure":
                pair = doc["pooled"][str(k + j)]
            else:
                pair = doc["direct"].get(str(k))
            expected[ev.decision(pair, rho)] += u * v
    assert counts == expected and spent == actions
    assert counts["failure"] > 0 and sum(counts.values()) == total == 3**5 * 5**3


@pytest.mark.parametrize("fault", ["missing", "extra", "key", "failure", "action", "direct"])
def test_corrupt_map_rejected(fault):
    doc = toy()
    if fault == "missing":
        del doc["pooled"]["6"]
    if fault == "extra":
        doc["pooled"]["8"] = ["1", "1"]
    if fault == "key":
        doc["direct"]["05"] = ["0", "0"]
    if fault == "failure":
        doc["errors"].clear()
    if fault == "action":
        doc["actions"][0] = "retry"
    if fault == "direct":
        del doc["direct"]["5"]
    with pytest.raises(ValueError):
        ev.build_map(doc, 0)


def test_reject_changed_protocol(tmp_path):
    doc = json.loads((RESULTS / "small.json").read_bytes())
    doc["design"]["per_state"] += 1
    (tmp_path / "small.json").write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="protocol mismatch"):
        ev.evaluate(tmp_path)


def test_recompute_probabilities_independently():
    summary = json.loads((RESULTS / "summary.json").read_bytes())
    assert summary["protocol"] == generate.protocol_hash() == ev.protocol_hash()
    assert summary["scenarios"] == 279
    assert summary["first"]["large/50/0/error"] == [[2, "0.017117647839"], [3, "0.061190127509"]]
    with (RESULTS / "risks.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == summary["scenarios"]
    for design in ev.P["designs"]:
        name = design["id"]
        raw = (RESULTS / (name + ".json")).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(raw).hexdigest() == summary["maps"][name]["sha256"]
        doc = json.loads(raw)
        assert (
            doc["protocol"] == ev.protocol_hash() and doc["design"] == design and not doc["errors"]
        )
        subset = [r for r in rows if r["design"] == name]
        assert audit.compare(doc, subset) <= audit.TOL
        clean = next(r for r in subset if r["x_percent"] == "52" and r["drift_percent"] == "0")
        mixed = next(
            r
            for r in subset
            if r["x_percent"] == "50" and r["drift_percent"] == "4" and r["destination"] == "0"
        )
        assert mixed["q"] == clean["q"] == "13/25"
        for k in ["measure", "calibrate", "stop", "inconclusive", "guard_inconclusive"]:
            assert clean[k] == mixed[k]
        for prefix in ["", "guard_"]:
            assert clean[prefix + "correct"] == mixed[prefix + "error"]
            assert clean[prefix + "error"] == mixed[prefix + "correct"]


def test_figure_rebuilt_from_primary_rows():
    from xml.etree import ElementTree
    from experiments.drift.plot import render

    svg = render(RESULTS)
    assert svg == (RESULTS / "risk.svg").read_text(encoding="utf8")
    assert ElementTree.fromstring(svg).tag == "{http://www.w3.org/2000/svg}svg"
    assert "6.12%" in svg and "5.89%" in svg
