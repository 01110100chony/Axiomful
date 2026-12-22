"""Model identification, repeat corrections, action isolation and grid consistency."""

from copy import deepcopy
from itertools import permutations
import json
from pathlib import Path
import shutil

import numpy as np
import pytest
from scipy.special import logsumexp
from scipy.stats import t

from experiments.futures import kernel
from experiments.futures.pilot import pack
from experiments.misspecification.catalogue import LIB, R, THETA, grid, posterior, sample
from experiments.misspecification.design import allocation, CFG, S, scenario, population, eligible
from experiments.misspecification.engine import predict, generator
from experiments.misspecification.summarize import critical, errors


@pytest.fixture(scope="module")
def plan():
    return json.loads(Path("examples/futures/override-plan.json").read_bytes())


@pytest.fixture(scope="module")
def simulated(plan):
    if not kernel.LIB.exists() and not shutil.which("gcc"):
        pytest.skip("optional research compiler missing")
    kernel.build()
    return predict(plan, 24, 1)


def test_probabilities_and_grid():
    for i in range(4):
        for side, h, u in [(0, 0, 50), (0, 374, 0), (1, 900, 50), (1, 808, 22)]:
            _, _, _, _, _, _, mat, theta = scenario([1, 2, 2, h, i, side, u])
            _, q, _ = population(mat, theta, [0, 1, 2, 3], h)
            ix = ((u + 51) if side else 50 - u) * 901 + h
            assert THETA[ix] == float(theta)
            assert np.allclose(grid(i)[0][ix], np.array(q, float), rtol=0, atol=3e-16)


def test_catalogue_against_exhaustive_likelihood(plan):
    # Independent full sum over 8,822,592 hypotheses, no pruning.
    base = pack(plan["initial"]["counts"])[[2, 0, 3, 1]]
    cal, indices, cdf = posterior(base)
    theta = np.arange(45, 96) / 1000
    target = np.repeat(np.r_[0.25 - theta, 0.25 + theta], 901)
    h = np.tile(np.arange(901) / 1000, 102)
    x = np.array([(0.9 - h) * (1 - target), h * (1 - target), 0.1 * (1 - target), target])
    evidence = []
    moment = []
    for r in R:
        main = np.log(r @ x)
        for order in permutations(range(4)):
            likelihood = base[:, 0] @ main[list(order)] + np.sum(
                base[:, 1:] * np.log(r[list(order)])
            )
            norm = logsumexp(likelihood)
            evidence.append(norm)
            moment.append(np.exp(likelihood - norm) @ target)
    prob = np.exp(evidence - logsumexp(evidence))
    assert prob[indices].sum() == pytest.approx(1, abs=2e-10)
    direct = np.diff(np.r_[0, cdf]).reshape(len(indices), -1) @ THETA
    assert direct.sum() == pytest.approx(prob @ moment, abs=2e-10)
    assert np.argmax(cal) == np.argmax([np.sum(np.log(r) * base[:, 1:]) for r in LIB])


def test_all_orders_under_symmetric_counts():
    base = np.ones((4, 5), dtype=int)
    post = posterior(base)
    assert len(post[1]) == 96
    # Hit each response interval deterministically. Equal counts do not give
    # equal family likelihoods, and a finite random sample can miss some.
    boundaries = np.r_[0, post[2][len(THETA) - 1 :: len(THETA)]]

    class Midpoints:
        def random(self, n):
            assert n == len(post[1])
            return (boundaries[:-1] + boundaries[1:]) / (2 * boundaries[-1])

    z, t0 = sample(Midpoints(), 96, post)
    np.testing.assert_array_equal(z[:, :, 1:], LIB[post[1]])
    assert len(np.unique(z[:, :, 1:], axis=0)) == 96
    x = np.linalg.solve(z[:, :, 1:], z[:, :, 0, None])[:, :, 0]
    assert np.allclose(x[:, 3], t0) and x.min() > -1e-12
    assert np.allclose(x[:, 2], 0.1 * (1 - t0))


def test_banks_and_decision_isolation(plan, simulated):
    assert eligible(plan)
    scores, a = allocation(plan, simulated, 1)
    assert simulated == predict(plan, 24, 1)
    b = deepcopy(simulated)
    b["banks"][1] = b["banks"][0]
    assert allocation(plan, b, 1)[1] == a
    assert len(scores["draws"]) == 2
    with pytest.raises(ValueError):
        allocation(plan, simulated, 0)
    assert not np.array_equal(
        generator(CFG["repeat_seed"], 0, 0).bytes(64),
        generator(CFG["predict_seed"], 0, 0, 0, 0).bytes(64),
    )


def test_abstain_on_exhaustion(plan, simulated):
    b = deepcopy(simulated)
    b["banks"][0].update(flat=None, current=None, catalogue=None)
    s, a = allocation(plan, b, 1)
    for k in ("flat", "current", "catalogue"):
        assert a[k] == a["triage"] and s["draws"][0][k] == s["draws"][0]["raw"]


def test_bad_forecasts(plan, simulated):
    for name, update in (
        ("flat", dict(ticks=[0] * 4)),
        ("flat", dict(ess=0)),
        ("matched", dict(cells=[1] * 4)),
        ("current", dict(digest="0" * 12)),
    ):
        b = deepcopy(simulated)
        b["banks"][0][name].update(update)
        with pytest.raises(ValueError):
            allocation(plan, b, 1)
    assert S == CFG["scale"]


def test_repeat_noise_correction():
    rng = np.random.default_rng(213)
    f, g = rng.normal(0.2, 0.1, (2, 50000))
    y = rng.binomial(CFG["external"], 0.4, len(f)) / CFG["external"]
    v = y * (1 - y) * CFG["external"] / (CFG["external"] - 1)
    m = errors(f, g, y, v)
    assert m["single"].mean() == pytest.approx(0.05, abs=0.001)
    assert m["residual"].mean() == pytest.approx(0.04, abs=0.001)
    assert m["simulation"].mean() == pytest.approx(0.01, abs=0.001)


@pytest.mark.parametrize("n", [2, 3, 50, 101, 630])
def test_student_inversion(n):
    assert critical(n, 10) == pytest.approx(t.isf(0.0025, n - 1), rel=1e-10)
