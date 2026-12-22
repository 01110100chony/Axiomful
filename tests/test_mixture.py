"""Regression tests for design, pre-observation decisions and audited transitions."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import permutations, product

import numpy as np
import pytest

from experiments.mixture import (
    selection,
    audit,
    check,
    confirm,
    design as d,
    exact,
    lookup,
    simulate,
    summarize as u,
)


def test_population_grid_and_exact_ambiguity():
    e = exact.mechanism()
    assert len(d.labels()) * d.CFG["per_shard"] == 12600
    assert len(e) == 4
    for name, matrix in d.CFG["matrices"]:
        report = e[name]
        assert F(report["implied_theta"]["low"]) > d.T > F(report["implied_theta"]["high"])
        for order in permutations(range(4)):
            r, q = d.population(matrix, d.T, order, "low")
            other, p = d.population(matrix, d.T, order, "high")
            assert r == other and sum(p) == sum(q) == 1
            j = order.index(3)
            assert p[j] - q[j] == F(3, 4) * F(17, 20) * (r[j][1] - r[j][0])
    for idx in product(*(range(len(a)) for a in d.GRID)):
        n, k, b, _, _, _, theta = d.scenario(list(idx))
        assert n + k == 20480 and k % 4 == b % 4 == 0 and 0 < theta < 1 and theta != d.T


@pytest.mark.parametrize(
    "idx",
    [[1] * 5, [3, 0, 0, 0, 0, 0], [0, False, 0, 0, 0, 0], [0, 0, -1, 0, 0, 0], [0, 0, 0, 4, 0, 0]],
)
def test_invalid_indices(idx):
    with pytest.raises(ValueError):
        d.scenario(idx)


def test_inverse_recovers_known_masses_and_handles_boundaries():
    for _, matrix in d.CFG["matrices"]:
        z = [27, 2, 1, 10]
        y = [sum(x * a for x, a in zip(z, row)) for row in matrix]
        for order in permutations(range(4)):
            c = dict(cal=[matrix[i] for i in order], y=[y[i] for i in order])
            assert d.masses(c) == [F(a, sum(z)) for a in z]
    cal = [[9, 1, 0, 0], [1, 9, 0, 0], [0, 0, 10, 0], [0, 0, 0, 10]]
    assert d.masses(dict(cal=cal, y=[10, 0, 0, 10])) == [F(9, 17), 0, 0, F(8, 17)]
    assert d.masses(dict(cal=[[1] * 4] * 4, y=[10] * 4)) is None


@pytest.fixture(scope="module")
def pending():
    rng = np.random.default_rng(np.random.SeedSequence(d.CFG["seed"]).spawn(1)[0])
    for i in range(30):
        r = simulate.trial(rng, i)
        if r["ends"]:
            return r
    pytest.fail("no pending example")


def test_full_replay_and_blind_plan(pending):
    r = pending
    _, stats = audit.verify_trial(r, r["replica"])
    assert stats["terminals"] == 2
    assert check.check_assignment(r) < 5e-10
    result = lookup.inspect(r["plan"], r["counts"])
    assert result["actions"] == r["actions"] and "mixture" not in result
    assert result["scores"] == r["scores"]
    p = deepcopy(r["plan"])
    p["initial"]["counts"]["cal"] = [[100] * 4] * 4
    s, a = d.allocation(p)
    assert s["weighted"] is None and a["weighted"] == a["triage"]


@pytest.mark.parametrize("key", ["score", "budget", "action", "block", "weights"])
def test_reject_tampering(pending, key):
    r = deepcopy(pending)
    if key == "score":
        r["scores"]["weighted"][0] = "-1"
    elif key == "budget":
        r["indices"][1] ^= 1
    elif key == "action":
        r["actions"]["weighted"] = "stop"
    elif key == "weights":
        r["scores"]["masses"].reverse()
    else:
        r["increments"]["measure"]["y"][0] += 1
    with pytest.raises(ValueError):
        audit.verify_trial(r, r["replica"])


def test_commit_precedes_future_draws(monkeypatch):
    locked = []
    choose = simulate.allocation

    def traced(p):
        locked.append(True)
        return choose(p)

    monkeypatch.setattr(simulate, "allocation", traced)

    class Trace:
        raw = np.random.default_rng(17)
        integers = raw.integers
        permutation = raw.permutation
        calls = 0

        def multinomial(self, *args, **kwargs):
            assert bool(locked) == (self.calls >= 5)
            self.calls += 1
            return self.raw.multinomial(*args, **kwargs)

    rng = Trace()
    simulate.trial(rng, 0)
    assert rng.calls == 10


def test_simultaneous_contrast_and_no_claim_for_empty():
    assert len(d.PAIRS) + 21 == u.FAMILY == 30
    a = u.U["paired"](25, 3, 100, 30)
    b = u.U["paired"](1, 18, 100, 30)
    diff = u.difference(a, b)
    assert F(diff["low"]) == F(a["low"]) - F(b["high"])
    assert F(diff["high"]) == F(a["high"]) - F(b["low"])
    assert u.difference(a, None) is None
    s = u.summarize([], 0)
    assert s["primary"] is None and not s["promote_weighted"]
    assert all(p["bracket"]["status"] == "missing_side" for p in s["panels"].values())
    assert u.direction(u.U["paired"](0, 0, 30, 30)) == "unresolved"


def test_focused_interval_outward_symmetry_and_zero_counts():
    from decimal import Decimal, localcontext

    with localcontext() as ctx:
        ctx.prec = 60
        for value in [F(1, 2), F(4, 5), F(6, 5), F(9999, 10000), F(2)]:
            bound = confirm.log_lower(value)
            error = (Decimal(value.numerator) / value.denominator).ln() - Decimal(
                bound.numerator
            ) / bound.denominator
            assert 0 <= error < Decimal("1e-15")
    a = dict(wins=140, losses=21, n=900)
    b = dict(wins=50, losses=59, n=1350)
    e = confirm.contrast(a, b)
    reverse = confirm.contrast(b, a)
    assert F(e["high"]) == -F(reverse["low"])
    assert 0 < F(e["low"]) < F(e["estimate"]) < F(e["high"])
    assert confirm.contrast(dict(wins=0, losses=0, n=0), a) is None
    with pytest.raises(ValueError):
        confirm.contrast(dict(wins=2, losses=2, n=3), a)


def test_focused_branch_uses_new_stream_and_fixes_only_declared_indices():
    assert len(confirm.labels()) == 20 and confirm.C["seed"] != d.CFG["seed"]
    fixed = (0, 1, 2)
    r = simulate.trial(np.random.default_rng(12345), 0, fixed=fixed)
    assert r["indices"][:3] == list(fixed)
    assert check.replay(np.random.default_rng(12345), r, fixed=fixed)[1:3] == ("high", 16384)
    assert audit.verify_trial(r, 0)[0]["main"] == 7168


def test_product_test_level_by_exact_enumeration():
    # Sum the probability of rejecting a true difference in a small Bernoulli model.
    from math import comb

    n = 25
    px, py = F(2, 5), F(3, 5)

    def probability(p):
        return [comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(n + 1)]

    probs = probability(px), probability(py)
    # The upper and lower boundaries depend only on the net signed count
    # when every outcome is +1 or -1.
    intervals = {}
    rejected = F(0)
    for i, j in product(range(n + 1), repeat=2):
        if i - j not in intervals:
            intervals[i - j] = confirm.contrast(
                dict(wins=i, losses=n - i, n=n), dict(wins=j, losses=n - j, n=n)
            )
        e = intervals[i - j]
        if not F(e["low"]) <= 2 * (px - py) <= F(e["high"]):
            rejected += probs[0][i] * probs[1][j]
    assert 0 < rejected <= F(1, 20)


def test_selection_keeps_unsupported_cells_empty():
    def row(k, m, c):
        return dict(
            k=k,
            pending=True,
            actions=dict(measure="m", calibrate="c"),
            outcomes=dict(m=dict(correct=m), c=dict(correct=c)),
        )

    groups = dict(low=[row("E", 1, 0), row("E", 0, 1), row("F", 1, 0)], high=[row("E", 0, 0)])

    def key(r):
        return r["k"]

    assert selection.decompose(groups, key)["within"] is None
    groups["high"].append(row("F", 0, 1))
    d = selection.decompose(groups, key)
    assert F(d["within"]) + F(d["composition"]) == F(5, 6)
