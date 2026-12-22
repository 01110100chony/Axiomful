"""Paired-control proofs, known-path counterexample and independent exact integration."""

from collections import Counter
from copy import deepcopy
import csv
from fractions import Fraction as F
import json
from math import comb
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from axiom.controls import certify
from axiom_portable import controls as c
from experiments.controls import audit, evaluate as e, generate

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/controls"
RESULTS = ROOT / "results/controls"
G = c.GRID


def load(name):
    return json.loads((EX / (name + ".json")).read_bytes())


@pytest.mark.parametrize(
    ("name", "verdict"), [("clean", "above"), ("shifted", "inconclusive"), ("below", "at_or_below")]
)
def test_fixture_and_isolated_checker(tmp_path, name, verdict):
    counts = load(name + "-counts")
    proof, summary = certify(counts, "shared")
    assert proof == load(name + "-proof")
    assert summary["decision"] == verdict
    for file in ("controls.py", "verify.py"):
        shutil.copyfile(ROOT / "standalone" / file, tmp_path / file)
    cmd = [
        sys.executable,
        "-I",
        "-S",
        "controls.py",
        str(EX / (name + "-proof.json")),
        "--counts",
        str(EX / (name + "-counts.json")),
        "--mode",
        "shared",
    ]
    result = subprocess.run(cmd, cwd=tmp_path, check=True, capture_output=True)
    assert json.loads(result.stdout) == summary
    cmd[-1] = "fixed"
    rejected = subprocess.run(cmd, cwd=tmp_path, capture_output=True)
    assert rejected.returncode == 2 and b"Rejected" in rejected.stderr


@pytest.mark.parametrize(
    "fault",
    [
        "extra",
        "counts",
        "size",
        "boolean",
        "cal",
        "mode",
        "version",
        "tail",
        "wide",
        "float",
        "order",
        "missing",
    ],
)
def test_corrupt_certificate(fault):
    data = load("clean-proof")
    external = deepcopy(data["counts"])
    if fault == "extra":
        data["answer"] = "above"
    if fault == "counts":
        external["y"] = [2149, 1947]
    if fault == "size":
        data["counts"]["cal"][0][0] += 1
    if fault == "boolean":
        external["cal"][0][1] = False
    if fault == "cal":
        data["counts"]["cal"][1][0] = -1
    if fault == "mode":
        data["mode"] = "fixed"
    if fault == "version":
        data["version"] = "axiom/unknown"
    if fault == "tail":
        data["boxes"][0][0] = data["boxes"][0][1]
    if fault == "wide":
        data["boxes"][1][1] = G + 1
    if fault == "float":
        data["boxes"][2][0] = 0.0
    if fault == "order":
        data["boxes"][0].reverse()
    if fault == "missing":
        del data["boxes"][1]
    with pytest.raises(ValueError):
        c.inspect(data, external, "shared")


def test_no_conclusion_on_unresolved_or_inconsistent_boxes():
    data = load("clean-proof")
    data["boxes"][2] = [0, G]
    info = c.inspect(data, data["counts"], "shared")
    assert info["decision"] == "inconclusive" and info["status"] == "order_unresolved"
    counts = {"y": [0, 4096], "cal": [[410, 102], [102, 410]]}
    _, info = certify(counts, "shared")
    assert info["status"] == "incompatible" and info["decision"] is None
    assert info["interval"] is None


@pytest.mark.parametrize("mode", ["ordinary", "fixed", "shared"])
def test_boundary_conventions(mode):
    delta = G // 40 if mode == "fixed" else 0
    lo, hi = G // 2 - delta, G // 2 + delta

    def decision(left, right):
        return c.interpret([[left, right], [G, G], [0, 0]], mode)["decision"]

    assert decision(hi, G) == "inconclusive"
    assert decision(hi + 1, G) == "above"
    assert decision(0, lo) == "at_or_below"
    assert decision(0, lo + 1) == "inconclusive"


def direct(n, k, p):
    return comb(n, k) * p**k * (1 - p) ** (n - k)


@pytest.mark.parametrize("fixed", [False, True])
@pytest.mark.parametrize(
    "q,a,b",
    [
        (F(1, 2), F(1), F(0)),
        (F(11, 20), F(4, 5), F(3, 10)),
        (F(0), F(1, 2), F(1, 4)),
        (F(1), F(0), F(1)),
    ],
)
def test_integrate_every_triple(q, a, b, fixed):
    # Point intervals stress equalities and incompatibility. The enumeration never uses cutpoints.
    n, h = 8, 4
    main = [[k * G // n, k * G // n] for k in range(n + 1)]
    controls = [[i * G // h, i * G // h] for i in range(h + 1)]
    expected = Counter()
    for k, main_band in enumerate(main):
        for i, za in enumerate(controls):
            for j, zb in enumerate(controls):
                mass = direct(n, k, q) * direct(h, i, a) * direct(h, j, b)
                info = c.interpret([main_band, za, zb], "fixed" if fixed else "shared")
                expected[info["decision"] or "incompatible"] += mass
                if info["status"] == "order_unresolved":
                    expected["order_unresolved"] += mass
                if 1 - i / h + j / h > 0:
                    expected["positive_loss"] += mass
                if F(1) - F(i, h) + F(j, h) != 1 - a + b:
                    expected["loss_miss"] += mass
    actual = e.integrate(n, q, e.coefficients(main, controls, a, b, fixed))
    actual["loss_miss"] = e.loss_miss(controls, a, b, 1 - a + b)
    for key, value in actual.items():
        assert value == expected[key]


def test_band_grid_matches_the_lean_inventory():
    tables, sha = e.read_tables(RESULTS)
    formal = json.loads((ROOT / "results/formal/paired.json").read_bytes())
    assert sha == formal["bands_sha256"]
    assert formal["tests"] == sum(2 * len(pairs) for pairs in tables.values()) == 27148
    assert (
        e.digest()
        == generate.digest()
        == json.loads((RESULTS / "summary.json").read_bytes())["protocol"]
    )
    assert 2 * sum(c.RATES) == F(1, 20)
    assert 2 * sum(c.RATES[1:]) == F(1, 50)


def test_integration_against_independent_inverse():
    with (RESULTS / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    tables, _ = e.read_tables(RESULTS)
    assert len(rows) == 924
    assert audit.compare(tables, rows) <= audit.TOL
    assert all(r["exceeds_alpha"] == "0" for r in rows if r["arm"] == "shared")
    summary = json.loads((RESULTS / "summary.json").read_bytes())
    assert summary["success"] and summary["bypass_exceeds"]
    assert F(summary["correct_gain"]) > F(5, 100)
    cases = {(r["x_percent"], r["arm"]): r for r in summary["primary"]}
    clean, altered, bypass = cases[52, "shared"], cases[50, "shared"], cases[50, "bypass"]
    assert clean["q"] == altered["q"] == bypass["q"] == "13/25"
    assert clean["control_b"] == bypass["control_b"] == "0"
    assert altered["control_b"] == "1/25"
    assert clean["correct"] == bypass["error"] == "0.382310023316"
    assert F(altered["error"]) < F(1, 1000)


@pytest.mark.parametrize("fault", ["decreasing", "protocol", "missing", "negative"])
def test_malformed_map(tmp_path, fault):
    doc = json.loads((RESULTS / "bands.json").read_bytes())
    if fault == "decreasing":
        doc["endpoints"]["512"][1] = [G, G]
    if fault == "protocol":
        doc["protocol"] = "0" * 64
    if fault == "missing":
        del doc["endpoints"]["256"]
    if fault == "negative":
        doc["endpoints"]["4096"][3][0] = -1
    (tmp_path / "bands.json").write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        e.read_tables(tmp_path)


def test_primary_figure():
    from xml.etree import ElementTree
    from experiments.controls.plot import render

    text = render(RESULTS)
    assert text == (RESULTS / "comparison.svg").read_text(encoding="utf8")
    assert ElementTree.fromstring(text).tag == "{http://www.w3.org/2000/svg}svg"
    assert text.count("38.231%") == 5 and "0.049%" in text
