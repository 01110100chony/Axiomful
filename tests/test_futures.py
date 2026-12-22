"""Independent LP comparisons and adversarial tests for conditional rollouts."""

from copy import deepcopy
import gzip
import json
from pathlib import Path
import shutil

import numpy as np
import pytest
from scipy.stats import binom
from axiom.lp import solve, InferenceError
from axiom_portable.verify import GRID as G
from experiments.futures import kernel
from experiments.futures.design import (
    allocation,
    eligible,
    guard,
    decode,
    CFG,
    scenario,
    population,
)
from experiments.futures.engine import draw, predict, bounds
from experiments.futures.lookup import inspect
from experiments.futures.summarize import effect


@pytest.fixture(scope="module")
def compiled():
    if not kernel.LIB.exists() and not shutil.which("gcc"):
        pytest.skip("optional local forecast compiler missing")
    kernel.build()
    return kernel.classify


@pytest.fixture(scope="module")
def baseline():
    with gzip.open(Path("results/uncertainty/part_00.jsonl.gz")) as f:
        for line in f:
            r = json.loads(line)
            if eligible(r["plan"]):
                return r["plan"]
    raise AssertionError("no benchmark plan")


def identity(t):
    q = np.array([G - t, 0, 0, t], dtype=np.int64)
    z = np.column_stack((q, np.eye(4, dtype=np.int64) * G))
    return np.stack((z, z))


def test_threshold_boundary_and_empty(compiled):
    t = G // 4
    eq = identity(t)
    wide = eq.copy()
    wide[0, 0, 0] -= 1
    wide[1, 3, 0] += 1
    impossible = eq.copy()
    impossible[:, :, 1:] = np.array([[G] * 4, [0] * 4, [0] * 4, [0] * 4])
    empty = eq.copy()
    empty[:, 0, 0] += 1
    boxes = np.stack([identity(t - 1), eq, identity(t + 1), wide, impossible, empty])
    assert compiled(boxes).tolist() == [2, 2, 1, 0, 3, 3]
    with pytest.raises(ValueError):
        compiled(boxes.astype(float))
    with pytest.raises(ValueError):
        compiled(boxes[:, :, :3])
    boxes[0, 0, 1, 1] = -1
    with pytest.raises(ValueError):
        compiled(boxes)


def test_full_transport_lp_agrees(compiled):
    rng = np.random.default_rng(15046)
    cases = []
    for i in range(144):
        R = rng.dirichlet(np.ones(4), size=4).T
        q = R @ rng.dirichlet(np.ones(4)) if i % 3 else rng.dirichlet(np.ones(4))
        mid = np.column_stack((q, R))
        scale = (0.002, 0.018, 0.11)[i % 3]
        low = np.maximum(0, mid - scale * rng.random(mid.shape))
        high = np.minimum(1, mid + scale * rng.random(mid.shape))
        cases.append((np.stack((low, high)) * G).astype(np.int64))
    codes = compiled(np.stack(cases))
    assert set(codes) == {0, 1, 2, 3}
    for box, code in zip(cases, codes, strict=True):
        try:
            sol = solve(tuple(box[:, :, 1:]), tuple(box[:, :, 0]), 3)
        except InferenceError as exc:
            assert "status 2:" in str(exc) and code == 3
        else:
            assert min(abs(sol.lower - 0.25), abs(sol.upper - 0.25)) > 1e-7
            assert code == (1 if sol.lower > 0.25 else 2 if sol.upper <= 0.25 else 0)


def test_direction_cutoff():
    for n in range(257):
        k = int(binom.isf(0.025, n, 0.5))
        for w in range(max(0, k - 1), min(n, k + 2) + 1):
            assert guard(w, n - w) == (binom.sf(w - 1, n, 0.5) <= 0.025)
    assert not guard(5, 0) and guard(6, 0) and not guard(0, 0)


def test_insufficient_and_invalid(baseline):
    empty = dict(chunks=CFG["chunks"], accepted=255, codes="")
    a = baseline["request"]["action"]
    scores, act = allocation(baseline, [empty, empty])
    assert scores["banks"] == [None, None] and act["guarded"] == act["long"] == a
    for bad in [
        dict(empty, chunks=1),
        dict(empty, accepted=256),
        dict(empty, accepted=256, codes="20" * 256),
        dict(empty, codes="00"),
    ]:
        with pytest.raises(ValueError):
            decode(bad)
    with pytest.raises(ValueError):
        allocation(baseline, [])
    assert predict({"error": "failed"}, 0, 0) == []


def test_paired_design_and_separation(baseline, compiled):
    p = deepcopy(baseline)
    info, x, blocks = draw(p, 17, 8, 0)
    assert len(x) == 256 and np.all((0 <= x) & (x <= 1))
    assert info["accepted"] >= len(x)
    old = p["initial"]["counts"]
    assert np.all(blocks[:256, :, 1:] == old["cal"])
    assert np.all(blocks[256:, :, 0] == old["y"])
    assert np.all(blocks[:256, :, 0].sum(axis=1) == sum(old["y"]) + p["budget"])
    with pytest.raises(ValueError):
        bounds(blocks, p["initial"]["region"]["rows"])
    batches = predict(p, 17, 8)
    assert batches[0] != batches[1] and p == baseline
    assert batches == predict(p, 17, 8)
    assert batches != predict(p, 17, 9)
    assert allocation(p, batches)[1] == allocation(p, [batches[0], batches[0]])[1]


def test_gate_and_input_binding(baseline):
    q = deepcopy(baseline)
    a, b = q["request"]["resolution_ticks"]
    q["request"]["resolution_ticks"].update({a: 0, b: 0})
    assert not eligible(q) and predict(q, 0, 0) == []
    c = deepcopy(q["initial"]["counts"])
    c["y"][0] += 1
    with pytest.raises(ValueError):
        inspect(baseline, c)
    with pytest.raises(ValueError):
        inspect(q, q["initial"]["counts"])


def test_grid_and_empty_interval():
    for i in range(4):
        for h in (0, 900):
            _, _, _, _, _, _, mat, t = scenario([1, 2, 2, h, i, 1, 50])
            _, q, x = population(mat, t, [1, 3, 2, 0], h)
            assert sum(q) == sum(x) == 1
    assert effect([], "long", "triage") is None
    row = dict(
        actions={"triage": "measure", "long": "measure"}, outcomes={"measure": {"correct": 1}}
    )
    e = effect([row] * 50, "long", "triage")
    from fractions import Fraction

    assert Fraction(e["low"]) < 0 < Fraction(e["high"])
