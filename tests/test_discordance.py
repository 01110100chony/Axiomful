"""Discordance, repeatability, timing and paired validation regressions."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import product

import numpy as np
import pytest

from experiments.discordance import audit, check, design as d, lookup, simulate, summarize as u


def record(m, c, a, b):
    def pair(x, y):
        return {
            k: dict(correct=v, decision="above" if v else "inconclusive")
            for k, v in zip(d.ACTIONS, (x, y))
        }

    return dict(outcomes=pair(m, c), repeat=pair(a, b))


@pytest.mark.parametrize(
    "pm,pc", [(F(1, 2), F(1, 2)), (F(1, 5), F(4, 5)), (F(0), F(1)), (F(1), F(1))]
)
def test_two_repeats_identify_squared_gap(pm, pc):
    d1 = d2 = change = noise = F(0)
    for outcomes in product((0, 1), repeat=4):
        mass = F(1)
        for y, p in zip(outcomes, (pm, pc, pm, pc)):
            mass *= p if y else 1 - p
        r = record(*outcomes)
        x, y = u.sign(r), u.sign(r, "repeat")
        d1 += mass * x * x
        d2 += mass * x * y
        change += mass * x
        noise += mass * F((x - y) ** 2, 2)
    assert d1 == pm + pc - 2 * pm * pc
    assert d2 == (pm - pc) ** 2 and change == pm - pc
    assert noise == pm * (1 - pm) + pc * (1 - pc) == d1 - d2
    if pm == pc == F(1, 2):
        assert d1 == F(1, 2) and not d2


def test_same_baseline_does_not_double_operational_denominator():
    rows = [record(1, 0, 0, 1), record(1, 0, 1, 0), record(0, 0, 0, 1), record(1, 1, 1, 1)]
    g = u.group(rows)
    assert g["rate"]["n"] == 4 and g["first"] == 2 and g["second"] == 3
    assert g["same_winner"] == g["opposite"] == 1 and g["repeat_tie"] == 0
    assert g["noise"] == 5 / 8 and g["squared_gap"] == 0
    assert g["different_decisions"] == 2
    assert u.group([rows[0]])["squared_gap"] == -1
    assert u.group([])["rate"] is None


def test_operational_and_categorical_differences_are_distinct():
    r = record(0, 0, 0, 0)
    r["outcomes"]["measure"]["decision"] = "above"
    assert u.observed([r])["first"] == 0 and u.observed([r])["different_decisions"] == 1


def test_grid_probability_counts_and_historical_tables():
    assert len(d.labels()) * d.CFG["per_shard"] == 7200
    assert len(d.PAIRS) + 10 == u.FAMILY == 17
    for i, j, side, h, m in product(range(2), range(4), range(2), (0, 450, 900), range(7)):
        n, k, b, _, _, mat, t = d.scenario([i, h, j, side, m])
        r, q, x = d.population(mat, t, range(4), h)
        assert sum(x) == sum(q) == 1 and len(r) == 4 and t != F(1, 4)
        assert n + k == 20480 and b == 16384
    model = d.model()
    assert (model["n"], model["discordant"]) == (4820, 678)
    assert sum(b["n"] for b in model["bins"]) == 4820
    assert sum(b["discordant"] for b in model["bins"]) == 678


@pytest.mark.parametrize("i,boundary", list(enumerate([4, 20, 40, 60, 80, 90])))
def test_no_float_ambiguity_at_bin_edge(i, boundary):
    p = {
        "request": {
            "action": "measure",
            "resolution_ticks": dict.fromkeys(d.ACTIONS, boundary * 10**10),
        },
        "initial": {"counts": {"y": [8192]}},
    }
    assert d.cell(p)[0] == check.index(p) == i + 1
    p["request"]["resolution_ticks"]["measure"] -= 1
    assert d.cell(p)[0] == check.index(p) == i


def test_sparse_bin_uses_tie_fallback():
    p = {
        "initial": {"counts": {"y": [8192]}},
        "request": {
            "action": "measure",
            "resolution_ticks": {"measure": 10**12, "calibrate": 10**12},
        },
    }
    f = d.predict(p)
    assert f["measure_given_discordance"] == "1/2"
    assert f["gated"] == f["unrestricted"] == "measure"
    assert f["expected_gain"] == "0"


@pytest.fixture(scope="module")
def pending():
    rng = np.random.default_rng(np.random.SeedSequence(d.CFG["seed"]).spawn(1)[0])
    for i in range(20):
        r = simulate.trial(rng, i)
        if r["branches"][0]["ends"]:
            return r
    pytest.fail("no pending trial")


def test_forecast_available_without_either_future_or_truth(pending):
    s, stats = audit.verify_trial(pending, pending["replica"])
    assert stats["terminals"] == 4
    report = lookup.inspect(pending["plan"], pending["counts"])
    assert report["calibration"] == 20480 - sum(pending["counts"]["y"])
    assert report["forecast"] == s["scores"]["forecast"]
    assert report["actions"] == s["actions"]
    assert not set(("family", "margin", "share", "branches", "truth")) & report.keys()
    temp = deepcopy(pending)
    temp["branches"].reverse()
    other, _ = audit.verify_trial(temp, temp["replica"])
    assert s["outcomes"] == other["repeat"] and s["actions"] == other["actions"]


@pytest.mark.parametrize("key", ["score", "action", "repeat", "first", "missing", "proof"])
def test_reject_record_tampering(pending, key):
    r = deepcopy(pending)
    if key == "score":
        r["scores"]["forecast"]["discordance"] = "1"
    elif key == "action":
        r["actions"]["gated"] = "stop"
    elif key in ("repeat", "first"):
        r["branches"][int(key == "repeat")]["increments"]["measure"]["y"][0] += 1
    elif key == "proof":
        r["branches"][1]["ends"]["calibrate"]["counts"]["cal"][0][0] += 1
    else:
        r["branches"].pop()
    with pytest.raises(ValueError):
        audit.verify_trial(r, r["replica"])


def test_commit_before_both_pairs_and_replay(monkeypatch):
    events = []
    original = simulate.allocation

    def spy(p):
        result = original(p)
        events.append("lock")
        return result

    monkeypatch.setattr(simulate, "allocation", spy)

    class Trace:
        raw = np.random.default_rng(1234)
        integers = raw.integers
        permutation = raw.permutation

        def multinomial(self, *args):
            events.append("draw")
            return self.raw.multinomial(*args)

    r = simulate.trial(Trace(), 0)
    assert events == ["draw"] * 5 + ["lock"] + ["draw"] * 10
    check.replay(r, np.random.default_rng(1234))
    r["branches"][1] = deepcopy(r["branches"][0])
    with pytest.raises(ValueError):
        check.replay(r, np.random.default_rng(1234))


def test_auc_with_ties_and_no_positive_class():
    rows = []
    for y in (1, 0, 0, 1):
        r = record(y, 0, 0, 0)
        r["scores"] = dict(forecast=dict(discordance="1/2"), ticks=dict.fromkeys(d.ACTIONS, 0))
        rows.append(r)
    assert u.ranking(rows)["auc"] == 0.5
    assert u.ranking(rows[1:3])["auc"] is None
    result = u.summarize([], 0)
    assert result["high_minus_low"]["rate"] is None and not result["promote"]


def test_identical_single_pair_distributions_can_hide_different_mechanisms():
    from experiments.discordance.exact import witness, enumerate_law

    data = witness()
    assert (
        data["chance"]["first_pair"]
        == data["deterministic_mixture"]["first_pair"]
        == dict.fromkeys(("00", "01", "10", "11"), "1/4")
    )
    assert (
        data["chance"]["squared_gap"] == "0"
        and data["deterministic_mixture"]["squared_gap"] == "1/2"
    )
    with pytest.raises(ValueError):
        enumerate_law([(F(1, 2), F(1), F(1))])


def test_gate_is_redundant_on_this_frozen_model():
    from experiments.discordance.diagnostics import cells

    choices = cells()
    assert len({(c["main"], c["bin"], c["triage"]) for c in choices}) == 28
    assert all(c["gated"] == c["unrestricted"] for c in choices)
    assert sum(c["gated"] != c["triage"] for c in choices) == 3
    assert all(c["risk"] == "high" for c in choices if c["gated"] != c["triage"])
