"""Check the portable-to-Lean bridge independently of a Lean installation."""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = runpy.run_path(str(ROOT / "scripts/formal.py"))
AUDIT = runpy.run_path(str(ROOT / "scripts/check_formal.py"))
EX = ROOT / "examples"
V = BRIDGE["V"]


def test_reprojection_and_thresholds():
    text, index = BRIDGE["fixtures"]()
    assert (ROOT / "formal/Axiom/Examples.lean").read_bytes() == text.encode()
    assert json.loads((ROOT / "results/formal/fixtures.json").read_bytes()) == index
    assert {tuple(z["shape"]) for z in index.values()} == {(4, 4), (2, 2), (2, 3), (3, 2)}
    assert [v for t, v in index["Pilot"]["cases"]] == [
        "above",
        "inconclusive",
        "at_or_below",
        "inconclusive",
        "at_or_below",
    ]
    assert index["Pilot"]["cases"][-2][0] == index["Pilot"]["lower"]
    assert index["Pilot"]["cases"][-1][0] == index["Pilot"]["upper"]


@pytest.mark.parametrize(
    "name", list(json.loads((ROOT / "results/formal/fixtures.json").read_bytes()))
)
def test_scaled_constraints_and_support(name):
    index = json.loads((ROOT / "results/formal/fixtures.json").read_bytes())[name]
    data = V["load"](ROOT / index["source"])
    proof = data.get("final", data)
    if data["version"] in V["ALL_PLANS"]:
        proof = BRIDGE["completed_prefix"](data, index)
    before = deepcopy(proof)
    model = BRIDGE["integer_data"](proof, index)
    middle = BRIDGE["support"](proof)
    assert proof == before
    m, n, d = model["m"], model["n"], proof["grid"]
    for j in range(n):
        assert sum(row[j] for row in middle) == d
        for i in range(m):
            assert 0 <= proof["R"][0][i][j] <= middle[i][j] <= proof["R"][1][i][j] <= d
    # Form actual constraint residuals at every simplex vertex. This uses
    # neither the portable column-shift formula nor the Lean expression.
    for k, (side, sign, key) in enumerate([("plus", 1, "k"), ("minus", -1, "r")]):
        a, b, c, e = model[side]
        flat = [x for block in (a, b) for row in block for x in row] + c + e
        assert [F(x, model["denom"]) for x in flat] == [F(*q) for q in proof["dual"][k]]
        vals = []
        for i in range(m):
            for j in range(n):
                cost = sign * model["scale"] * int(j == proof["target"])
                low, high = proof["R"]
                left, right = proof["q"]
                for h in range(m):
                    measured = d * int(h == i)
                    cost += c[h] * (left[h] - measured) + e[h] * (measured - right[h])
                    for t in range(n):
                        mass = int(t == j)
                        cell = measured * mass
                        cost += a[h][t] * (low[h][t] * mass - cell) + b[h][t] * (
                            cell - high[h][t] * mass
                        )
                vals.append(cost)
        assert min(vals) == model[key]


@pytest.mark.parametrize("fault", ["sign", "mass", "box", "hash", "zero", "target"])
def test_invalid_certificates_never_exported(tmp_path, fault):
    data = V["load"](EX / "certificate.json")
    if fault == "sign":
        data["dual"][0][0] = [-1, 1]
    if fault == "zero":
        data["dual"][1][0] = [1, 0]
    if fault == "mass":
        data["witness"] = [[0] * 4 for _ in range(4)]
    if fault == "hash":
        data["counts"]["y"][0] += 1
    if fault == "box":
        data["R"][0][0][0] = data["grid"]
    if fault == "target":
        data["target"] = True
    bad = tmp_path / "corrupt.json"
    bad.write_text(json.dumps(data))
    out = tmp_path / "Failed.lean"
    p = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            str(ROOT / "scripts/formal.py"),
            str(bad),
            "--counts",
            str(EX / "counts.json"),
            "--threshold",
            "0.45",
            "--out",
            str(out),
        ],
        capture_output=True,
    )
    assert p.returncode == 2 and not out.exists()


def test_positive_scale_and_external_plan_required():
    with pytest.raises(ValueError):
        BRIDGE["checked"](EX / "futures/override-result.json")
    with pytest.raises(ValueError):
        BRIDGE["checked"](
            EX / "futures/override-plan.json",
            counts=EX / "futures/override-counts.json",
            threshold="0.25",
        )
    cert, info = BRIDGE["checked"](
        EX / "certificate.json", counts=EX / "counts.json", threshold="0.45"
    )
    with pytest.raises(ValueError):
        BRIDGE["integer_data"](cert, dict(info, upper="1"))
    with pytest.raises(ValueError):
        BRIDGE["term"]("x\n#eval evil", cert, info)


def test_inventory_covers_project_theorems():
    # Project convention: named theorems in explicit namespaces, one header per line.
    names = set()
    for source in (ROOT / "formal/Axiom").glob("*.lean"):
        stack = []
        for line in source.read_text(encoding="utf8").splitlines():
            if line.startswith("namespace "):
                stack.append(line.split()[1])
            if line.startswith("end "):
                assert stack.pop() == line.split()[1]
            assert not line.startswith("example ")
            if match := re.match(r"^(?:@\[\w+\] )?(?:theorem|lemma) ([\w.]+)", line):
                names.add(".".join([*stack, match[1]]))
        assert not stack
    assert "Axiom.Certificate.sound" in names
    assert "Axiom.false_decision_bound" in names
    assert "Axiom.Adversarial.reject_impossible_column" in names
    assert "Axiom.Binomial.fixed_design" in names
    assert "Axiom.Binomial.grid_iff" in names
    assert "Axiom.Binomial.sweep_correct" in names
    assert "Axiom.Adaptive.adaptive_risk" in names
    assert "Axiom.Adaptive.simultaneous" in names
    assert "Axiom.Adaptive.allocation_eq" in names
    assert "Axiom.Adaptive.tighten_valid" in names
    assert "Axiom.Adaptive.Controls.naive_reuse" in names
    assert "Axiom.Generator.iid_count" in names
    assert "Axiom.Generator.design_law" in names
    assert "Axiom.Generator.stationary_risk" in names
    assert "Axiom.Generator.mixed_readout" in names
    assert "Axiom.Generator.guarded_risk" in names
    assert "Axiom.Generator.common_law_limit" in names
    assert "Axiom.Generator.protocol_pair" in names
    assert "Axiom.Generator.guarded_limit" in names
    assert "Axiom.Paired.matched_pair" in names
    assert "Axiom.Paired.projection" in names
    assert "Axiom.Paired.lower_cut" in names
    assert "Axiom.Paired.upper_cut" in names
    assert "Axiom.Paired.shared_risk" in names
    assert "Axiom.Paired.loss_risk" in names
    assert "Axiom.Paired.fixed_risk" in names
    assert "Axiom.Paired.generated_risk" in names
    assert "Axiom.Temporal.directional_risk" in names
    assert "Axiom.Temporal.randomized_risk" in names
    assert "Axiom.Temporal.mean_score" in names
    assert "Axiom.Temporal.integer_cut" in names
    assert "Axiom.Temporal.exclusive" in names
    assert "Axiom.Temporal.phase_counterexample" in names
    assert "Axiom.Epochs.combined_risk" in names
    assert "Axiom.Temporal.Phase.locked_failure" in names
    assert "Axiom.Sequential.uniform_crossing" in names
    assert "Axiom.Sequential.first_crossed" in names
    assert "Axiom.Sequential.conditional_sign" in names
    assert "Axiom.Sequential.randomized_stopping" in names
    assert "Axiom.Sequential.scan_first" in names
    assert "Axiom.Sequential.integer_stopping" in names
    assert "Axiom.Sequential.Anticipation.anticipating_failure" in names
    assert "Axiom.Blind.original_pair" in names
    assert "Axiom.Blind.recognized_pair" in names
    assert "Axiom.Blind.partial_pair" in names
    assert "Axiom.Blind.decision_limit" in names
    assert "Axiom.Blind.signal_mean" in names
    assert "Axiom.Blind.released_risk" in names
    assert "Axiom.Blind.false_alarm" in names
    assert "Axiom.Blind.watch_correct" in names
    assert "Axiom.Blind.integer_alarm" in names
    assert "Axiom.Recognition.reach_sound" in names
    assert "Axiom.Recognition.reach_complete" in names
    assert "Axiom.Recognition.sharp" in names
    assert "Axiom.Recognition.nested" in names
    assert "Axiom.Recognition.valid_report" in names
    assert "Axiom.Recognition.on_coverage" in names
    assert "Axiom.Recognition.simultaneous" in names
    lines = [f"'{k}' does not depend on any axioms" for k in sorted(names)]
    assert AUDIT["dependencies"]("\n".join(lines)) == dict.fromkeys(names, [])
    for error in ("sorryAx", "Lean.ofReduceBool", "unverified"):
        line = f"'{sorted(names)[0]}' depends on axioms: [propext, {error}]"
        with pytest.raises(RuntimeError, match="unexpected dependencies"):
            AUDIT["dependencies"]("\n".join([line, *lines[1:]]))
    for text in ("", "\n".join(lines[1:])):
        with pytest.raises(RuntimeError):
            AUDIT["dependencies"](text)
