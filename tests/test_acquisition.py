from fractions import Fraction as F
import gzip
import hashlib
from pathlib import Path
import json
import subprocess
import sys

import numpy as np
import pytest
from scipy.stats import beta

from axiom.certificate import infer, infer_with_witnesses
from axiom.lp import InferenceError
from axiom_portable.verify import verify
from experiments.acquisition import audit, compare, confirm, design, simulate, summarize

ROOT = Path(__file__).resolve().parents[1]


def test_confirmation_is_separate_and_balanced():
    plan = confirm.PLAN
    assert plan["seed"] != design.CFG["seed"]
    assert set(plan["comparators"]) == set(plan["sizes"]) - {"balanced"}
    assert plan["sizes"]["balanced"] == [16384, 16384]
    assert plan["replicates"] == 1600
    batch = next(confirm.blocks())
    rows = [json.loads(line) for line in confirm.simulate_block(batch[:1]).splitlines()]
    streams = [{} for _ in range(5)]
    for row, arm in zip(rows, plan["sizes"], strict=True):
        audit.validate(row, dict(plan, name="confirmation"), 0, arm, streams)
    for stream in streams:
        audit.check_prefixes(stream)
        assert sorted(stream) == (
            [8192, 16384, 24576] if stream is streams[0] else [2048, 4096, 6144]
        )


def test_replay_rejects_any_changed_record(tmp_path):
    a, b = tmp_path / "first", tmp_path / "second"
    for folder in (a, b):
        folder.mkdir()
        (folder / "environment.json").write_text('{"inputs":{}}')
        (folder / "confirmation.jsonl.gz").write_bytes(gzip.compress(b"original"))
    report = dict(
        inputs={},
        verified=1,
        failures=0,
        cells={"confirmation": {"records_sha256": hashlib.sha256(b"original").hexdigest()}},
    )
    (a / "audit.json").write_text(json.dumps(report))
    assert compare.compare(a, b)["identical_records"] == 1
    (b / "confirmation.jsonl.gz").write_bytes(gzip.compress(b"altered"))
    with pytest.raises(ValueError):
        compare.compare(a, b)


def test_recommendation_requires_gain_vs_baseline():
    effects = {
        ("measure", "calibrate"): {"practical": "B"},
        ("base", "calibrate"): {"practical": "unresolved"},
    }
    assert summarize.recommendation(effects) == "no_preference"
    effects["base", "calibrate"]["practical"] = "B"
    assert summarize.recommendation(effects) == "calibrate"


def test_frozen_design():
    cfg = design.CFG
    assert summarize.FAMILY == 30
    assert len(list(design.cells())) == 8
    for cell in design.cells():
        truth = F(cell["truth"])
        thresholds = design.thresholds(cell)
        assert F(cell["origin"]) in thresholds.values()
        assert all(
            0 < t < 1 and abs(truth - t) == F(m) and (truth > t) == (cell["side"] == "above")
            for m, t in thresholds.items()
        )
        R, x = simulate.population(cell)
        assert np.allclose(R.sum(0), 1) and np.isclose(x.sum(), 1)
        assert x[3] == float(truth)
        for arm, (dn, dk) in cfg["arms"].items():
            cost = int(arm[-1]) if "_x" in arm else 1
            assert dn + dk * cost == (0 if arm == "base" else cfg["budget"])
            assert dk % 4 == 0


def test_nested_and_reproducible():
    c = next(design.cells())
    R, x = simulate.population(c)
    sizes = [design.sizes(c, a) for a in design.CFG["arms"]]

    def sample():
        return simulate.draws(np.random.default_rng(719), R, R @ x, sizes)

    y, cal = sample()
    assert (y, cal) == sample()
    audit.check_prefixes(y)
    for k, m in cal.items():
        assert np.all(np.array(m).sum(0) == k // 4)
    for j in range(4):
        audit.check_prefixes({k: np.array(v)[:, j] for k, v in cal.items()})
    with pytest.raises(ValueError):
        audit.prefix({10: [1, 9]}, 10, [2, 8])
    with pytest.raises(ValueError):
        audit.check_prefixes({4: [2, 2], 5: [1, 4]})


@pytest.mark.parametrize(
    "counts,target",
    [
        ({"cal": [[40, 2], [0, 28], [10, 20]], "y": [20, 30, 50]}, 1),
        ({"cal": [[100, 0], [0, 100]], "y": [80, 20]}, 0),
        (json.loads((ROOT / "examples/counts.json").read_bytes()), 3),
    ],
)
def test_certified_numerical_gap(counts, target):
    proof, limits, points = infer_with_witnesses(counts, target)
    assert (
        limits == verify(proof, counts) == infer(counts, target, precision=64, region="uniform")[1]
    )
    a, b = audit.inner(proof, points, limits)
    assert limits[0] <= a < b <= limits[1]
    assert (limits[1] - limits[0]) - (b - a) < F(1, 100000)
    with pytest.raises(ValueError):
        audit.inner(proof, points[::-1], limits)
    points[0][0][0] = -1
    with pytest.raises(ValueError):
        audit.inner(proof, points, limits)


def test_explicit_failure(monkeypatch):
    def fail(*args):
        raise InferenceError("solver failure")

    monkeypatch.setattr(simulate, "infer_with_witnesses", fail)
    counts = json.loads((ROOT / "examples/counts.json").read_bytes())
    assert simulate.record(counts) == {"counts": counts, "error": "solver failure"}


@pytest.mark.parametrize("k", [0, 1, 15, 300, 599, 600])
def test_cp_grid_against_beta(k):
    for family in (1, 30):
        expected = beta.ppf(0.05 / (4 * family), k, 601 - k) if k else 0
        actual = float(summarize.lower_cp(k, 600, family))
        assert -1e-14 <= expected - actual < 1.0001e-10


def test_paired_direction_and_failures():
    base = {j: dict(inconclusive=1, width=0.5, wrong=0) for j in range(600)}
    better = {j: dict(inconclusive=0, width=0.4, wrong=0) for j in reversed(range(600))}
    direct = summarize.paired(base, better, 30)
    reverse = summarize.paired(better, base, 30)
    assert direct["gain"] == 1 and direct["practical"] == "B" and reverse["practical"] == "A"
    assert direct["wins_B"] == 600 and direct["low"] == -reverse["high"]
    tied = summarize.paired(base, base, 30)
    assert tied["low"] < 0 < tied["high"] and tied["support"] == "unresolved"
    better[3]["wrong"] = 1
    assert summarize.paired(base, better, 30)["support"] == "suppressed"
    del better[3]
    assert summarize.paired(base, better, 30)["practical"] == "suppressed"
    assert summarize.paired({}, base, 1)["gain"] is None


def test_strict_inner_boundary():
    row = {0: (F(0), F(1), F(1, 4), F(3, 4))}
    assert summarize.classify(row, F(1, 4), F(1, 2))[0]["both"] == 1
    assert summarize.classify(row, F(3, 4), F(1, 2))[0]["both"] == 0


def test_isolated_analysis_modules(tmp_path):
    for module in ("audit", "summarize"):
        path = ROOT / "experiments/acquisition" / f"{module}.py"
        code = f"import runpy,sys;runpy.run_path({str(path)!r});assert not ({{'numpy','scipy','axiom'}} & sys.modules.keys())"
        subprocess.run([sys.executable, "-I", "-S", "-c", code], cwd=tmp_path, check=True)
