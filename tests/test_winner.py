"""Winner estimation, abstention, price transfer, order of observation and inference."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import numpy as np
import pytest

from axiom_portable.verify import load
from experiments.winner import audit, check, design as d, fit, lookup, simulate, summarize as u

ROOT = Path(__file__).resolve().parents[1]


def test_design_has_new_families_and_balanced_budgets():
    assert len(d.labels()) * d.CFG["per_shard"] == 9000
    assert d.CFG["seed"] != d.OLD["CFG"]["seed"]
    for i, z, h, j, side, m in product(range(2), range(3), (0, 900), range(4), range(2), (0, 50)):
        n, k, B, c, share, name, matrix, t = d.scenario([i, z, h, j, side, m])
        assert n + k == 20480 and B // c in (8192, 16384) and c == (2 if z == 2 else 1)
        R, q, x = d.population(matrix, t, range(4), share)
        assert x[3] == t and abs(t - d.T) in (F(45, 1000), F(95, 1000))
        assert sum(q) == sum(x) == 1 and all(sum(col) == 1 for col in zip(*R))
        assert (name, matrix) not in d.OLD["CFG"]["matrices"]


@pytest.mark.parametrize(
    "idx",
    [
        [0] * 5,
        [False, 0, 1, 1, 1, 1],
        [0, 3, 0, 0, 0, 0],
        [1, 1, 901, 0, 0, 1],
        [0, 0, 0, 0, 0, 51],
    ],
)
def test_invalid_design(idx):
    with pytest.raises(ValueError):
        d.scenario(idx)


def test_midrange_limits_and_alternate_feature_derivation():
    p = load(ROOT / "examples/discordance/repeat-measure-plan.json")
    for total, inside in (
        (4 * 10**11 - 1, False),
        (4 * 10**11, True),
        (18 * 10**11 - 1, True),
        (18 * 10**11, False),
    ):
        p["request"]["resolution_ticks"] = dict(measure=total // 2, calibrate=total - total // 2)
        f = d.features(p)
        assert f == check.alternative_features(p)
        assert (f is not None) == inside


def test_guard_and_both_signs_are_evaluated_before_outcomes():
    for default in d.ACTIONS:
        for z, confident in ((0, False), (1, False), (10**9, True), (-(10**9), True)):
            score, a = d.predict([d.S], default, dict(conditional=[z], direct=[-z]))
            assert score["confident"] == confident
            assert a["guarded"] == (a["conditional"] if confident else default)
            assert (a["conditional"] != a["direct"]) == bool(z)
            assert score["measure_ticks"] + d.logistic(-z * d.S) == 10**12


def test_rare_winner_is_a_conditional_label():
    # At this single feature vector, 3 out of 100 trials have an exclusive winner.
    # Two label measurement, one calibration. Direct gain is only 1 percent.
    x = np.ones((100, 1))
    y = np.r_[1, 1, -1, np.zeros(97)]
    b = fit.solve(x, y)
    assert abs(d.logistic(b["conditional"][0] * d.S) / 10**12 - 2 / 3) < 1e-9
    assert b["direct"][0] == d.C // 100
    fewer = fit.solve(x[:3], y[:3])
    assert fewer["conditional"] == b["conditional"]
    assert fewer["direct"][0] > b["direct"][0]


@pytest.fixture(scope="module")
def samples():
    rng = np.random.default_rng(np.random.SeedSequence(d.CFG["seed"]).spawn(1)[0])
    seen = {}
    for i in range(90):
        r = simulate.trial(rng, i)
        typ = (
            r["plan"]["calibration_cost"]
            if r["scores"].get("middle")
            else "outer"
            if r["scores"]
            else "stop"
        )
        seen.setdefault(typ, r)
        if len(seen) == 4:
            return seen
    pytest.fail("missing test plan")


def test_gate_preserves_stops_and_outside_decisions(samples):
    for key in ("outer", "stop"):
        r = samples[key]
        a = r["actions"]
        assert a["conditional"] == a["direct"] == a["guarded"] == a["triage"]
        assert lookup.inspect(r["plan"], r["counts"])["measure_win_if_discordant_percent"] is None


@pytest.mark.parametrize("price", [1, 2])
def test_price_plan_and_repeated_branches(samples, price):
    r = samples[price]
    out = lookup.inspect(r["plan"], r["counts"])
    assert out["actions"] == r["actions"] and out["price_transfer"] == (price == 2)
    assert not set(("family", "margin", "share", "truth", "branches")) & set(out)
    assert check.assignment(r)[1] < 5e-10
    result, stats = audit.verify_trial(r, r["replica"])
    assert result["price"] == price and stats["terminals"] == 4
    for b in r["branches"]:
        assert sum(map(sum, b["increments"]["calibrate"]["cal"])) * price == 16384
    altered = deepcopy(r)
    altered["branches"].reverse()
    changed, _ = audit.verify_trial(altered, r["replica"])
    assert result["outcomes"] == changed["repeat"] and result["actions"] == changed["actions"]


@pytest.mark.parametrize("change", ["branch", "sign", "feature", "price", "decision", "confidence"])
def test_reject_tampered_evidence(samples, change):
    r = deepcopy(samples[2])
    if change == "branch":
        r["branches"][1]["increments"]["calibrate"]["cal"][0][0] += 1
    elif change == "sign":
        r["scores"]["linear"]["conditional"] += 1
    elif change == "feature":
        r["scores"]["features"][0] = 0
    elif change == "price":
        r["indices"][1] = 0
    elif change == "decision":
        r["actions"]["direct"] = "stop"
    else:
        r["scores"]["confident"] = not r["scores"]["confident"]
    with pytest.raises(ValueError):
        audit.verify_trial(r, r["replica"])


def test_future_draws_follow_all_assignments(monkeypatch):
    calls = []
    original = simulate.allocation

    def select(p):
        result = original(p)
        calls.append("lock")
        return result

    monkeypatch.setattr(simulate, "allocation", select)

    class Trace:
        raw = np.random.default_rng(572)
        integers = raw.integers
        permutation = raw.permutation

        def multinomial(self, *args):
            calls.append("draw")
            return self.raw.multinomial(*args)

    r = simulate.trial(Trace(), 0)
    assert calls == ["draw"] * 5 + ["lock"] + ["draw"] * 10
    check.replay(r, np.random.default_rng(572))
    r["branches"][1] = deepcopy(r["branches"][0])
    with pytest.raises(ValueError):
        check.replay(r, np.random.default_rng(572))


def test_empty_cases_and_nonredundancy():
    s = u.summarize([], 0)
    assert not s["promote"] and s["conditional"]["direct"] is None
    assert s["accuracy"]["conditional"] is None and u.FAMILY == 20
    assert min(d.model()["development_changes"].values()) > 0


def test_diagnostic_ranks_and_error_decomposition():
    from experiments.winner import diagnostics as diag

    def case(score, positive):
        return dict(
            scores={"measure_ticks": score},
            outcomes={"measure": {"correct": positive}, "calibrate": {"correct": 1 - positive}},
        )

    assert diag.auc([case(2, 1), case(2, 0), case(1, 0)]) == 0.75
    assert diag.auc([case(2, 1)]) is None
    v = diag.error_components([0.25, 0.5], [0, 1])
    assert v["bias"] == -0.125 and v["centered"] == 0.375**2
    assert v["brier"] == (0.25**2 + 0.5**2) / 2
    assert diag.error_components([], []) is None
    with pytest.raises(ValueError):
        diag.error_components([0.5], [])


def test_weighted_winner_identity_and_repeat_noise():
    def item(x, y):
        def pair(sign):
            return {
                a: dict(correct=int(sign == t), decision="inconclusive" if sign != t else "above")
                for a, t in zip(d.ACTIONS, (1, -1), strict=True)
            }

        return dict(outcomes=pair(x), repeat=pair(y))

    a = [item(1, 1)] * 6 + [item(0, -1)] * 84
    b = [item(-1, 1)] * 8 + [item(0, 0)] * 2
    v = u.observed(a + b)
    assert v["first"] == 14 and v["same_winner"] == 6 and v["opposite"] == 8
    assert v["mean_gain"] == pytest.approx((14 / 100) * (2 * 6 / 14 - 1))
    assert v["squared_gap"] + v["noise"] == pytest.approx(v["mean_discordance"])
    assert v["squared_gap"] < 0  # Preserve sampling noise in this unbiased moment.
