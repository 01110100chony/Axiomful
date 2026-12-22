"""Exact prices, precommitment, paired inference and adversarial proof checks."""

from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import pytest
from axiom.adaptive import finish, plan
from axiom_portable import verify as v
from experiments.pricing import design as d, simulate, audit, summarize as u

ROOT = Path(__file__).resolve().parents[1]
BASE = v.load(ROOT / "examples/winner/transfer-counts.json")


def priced(cost, **kw):
    return plan(
        BASE, 3, "0.25", 16384, calibration_cost=cost, policy="triage", region="cross", **kw
    )


@pytest.mark.parametrize(
    "cost",
    [
        "2/1",
        "2/2",
        "16/12",
        "1/0",
        "04/3",
        "4.0/3",
        " 4/3",
        "4/03",
        "\uff14/3",
        "1/9",
        "5/3",
        "1",
        "1/2/3",
        False,
        1.25,
        ["4", "3"],
        "0/3",
        "1/" + ("9" * 35),
    ],
)
def test_malformed_or_unaffordable(cost):
    with pytest.raises(ValueError):
        priced(cost)


@pytest.mark.parametrize("price,size", list(zip(d.PRICES, [15360, 12288, 10240], strict=True)))
def test_price_plan_and_final(price, size):
    p = priced(price)
    assert d.blocks(price) == size and size * F(price) == 16384
    assert p == simulate.plans(BASE)[price]
    req = p["request"]
    assert req["prices"] == dict.fromkeys(d.ACTIONS, 16384)
    assert req["spend"] == 16384 and req["unspent"] == 0
    assert p["version"] == v.RATIO_TRIAGE
    assert v.inspect_proof(p, counts=BASE)["policy"] == "triage"
    cert = p["forecasts"][req["action"]]["projection"]
    old = BASE
    if req["action"] == "measure":
        inc = dict(y=[x - y for x, y in zip(cert["counts"]["y"], old["y"], strict=True)])
    else:
        inc = dict(
            cal=[
                [x - y for x, y in zip(a, b, strict=True)]
                for a, b in zip(cert["counts"]["cal"], old["cal"], strict=True)
            ]
        )
        assert sum(map(sum, inc["cal"])) == size
    result, _ = finish(p, inc)
    assert v.inspect_proof(result, initial=old, pinned=p, increment=inc)["verified"]
    for k, x in (
        ("version", "axiom/triage-1"),
        ("calibration_cost", 1),
        ("calibration_cost", "8/3"),
        ("calibration_cap", 12000),
    ):
        with pytest.raises(ValueError):
            v.verify_plan(dict(p, **{k: x}), old)
    with pytest.raises(ValueError):
        v.verify_plan(dict(priced(1), calibration_cost=price), old)


def test_unsupported_menu_and_costs():
    with pytest.raises(ValueError):
        priced("4/3", protection="weighted")
    with pytest.raises(ValueError):
        priced("4/3", calibration_cap=15000)
    with pytest.raises(ValueError):
        plan(BASE, 3, "0.25", 16384, calibration_cost="4/3", policy="resolution")
    assert v.menu(BASE, 8192, "2/3", version=v.RATIO_TRIAGE) == 3072
    assert v.menu(BASE, 16384, "1/3", version=v.RATIO_TRIAGE) == 12288
    assert v.menu(BASE, 8192, 3) == 682
    assert priced(2)["version"] == "axiom/triage-1"


@pytest.fixture(scope="module")
def trial():
    rng = np.random.default_rng(6134)
    for i in range(20):
        r = simulate.trial(rng, i)
        if r["pairs"][0]["ends"]:
            return r
    pytest.fail("missing pending test fixture")


def test_independent_price_gate_and_order(monkeypatch):
    events = []
    original = simulate.allocate

    def record(p):
        events.append("lock")
        return original(p)

    monkeypatch.setattr(simulate, "allocate", record)

    class Trace:
        g = np.random.default_rng(212)
        integers = g.integers
        permutation = g.permutation

        def multinomial(self, *args):
            events.append("draw")
            return self.g.multinomial(*args)

    simulate.trial(Trace(), 0)
    assert events == ["draw"] * 5 + ["lock"] * 3 + ["draw"] * 26


@pytest.mark.parametrize(
    "change",
    ["price", "plan", "forecast", "chunk", "measure", "order", "proof", "policy", "replica"],
)
def test_paired_archive_rejects_corruption(trial, change):
    r = deepcopy(trial)
    p = "4/3"
    pair = r["pairs"][1]
    if change == "price":
        r["plans"][p]["calibration_cost"] = "8/5"
    if change == "plan":
        r["plans"][p] = r["plans"]["8/5"]
    if change == "forecast":
        r["choices"][p]["probabilities"]["price"] += 1
    if change == "chunk":
        pair["chunks"][p][0][0] += 1
    if change == "measure":
        pair["measure"][0] += 1
    if change == "order":
        r["order"] = [0] * 4
    if change == "proof":
        pair["ends"][p] = pair["ends"]["8/5"]
    if change == "policy":
        r["choices"][p]["actions"]["price"] = "stop"
    if change == "replica":
        r["replica"] = False
    with pytest.raises(ValueError):
        audit.verify_trial(r, trial["replica"])


def test_no_pooling_or_double_count(trial):
    s, counts = audit.verify_trial(trial, trial["replica"])
    assert counts["verified"] == 13 and counts["terminals"] == 8
    result = u.summarize([s], 0)
    assert all(e["n"] == 1 for e in result["mixture"].values())
    assert result["spend_each_policy_at_each_price"] == 16384
    assert u.summarize([], 0)["mixture"]["case"] is None
    assert not u.summarize([], 0)["adopt"]
    assert u.auc([(1, 0), (1, 1), (0, 0)]) == 0.75
    assert u.auc([(1, 1)]) is None
    assert u.K == 33


def test_price_only_is_case_independent_and_there_is_no_lookup_of_truth():
    for p, x in simulate.plans(BASE).items():
        a = d.allocate(x)
        assert a["actions"]["price"] == ("calibrate" if p == "16/15" else "measure")
        assert (
            a["probabilities"]["price"]
            == d.predict(p, dict(measure=0, calibrate=0), None, d.model()["coefficients"])[
                "probabilities"
            ]["price"]
        )
    assert d.raw(dict(measure=0, calibrate=0)) == F(1, 2)
    assert d.raw(dict(measure=d.S, calibrate=d.S)) == F(1, 2)
    assert d.logit_ticks(1) == -d.logit_ticks(0)
    assert min(d.model()["development_changes"].values()) > 0


def test_paired_rng_and_independent_reconstruction():
    from experiments.pricing import check

    r = simulate.trial(np.random.default_rng(381), 0)
    check.replay(r, np.random.default_rng(381))
    for p in d.PRICES:
        if r["plans"][p]["forecasts"]:
            check.assignment(r["plans"][p], r["choices"][p])
    r["pairs"][1] = deepcopy(r["pairs"][0])
    with pytest.raises(ValueError):
        check.replay(r, np.random.default_rng(381))


def test_lookup_requires_matched_external_counts(trial):
    from experiments.pricing.lookup import inspect

    result = inspect(trial["plans"], trial["counts"])
    assert list(result["prices"]) == d.PRICES
    assert not set(result).intersection({"truth", "margin", "pairs", "indices"})
    bad = deepcopy(trial["counts"])
    bad["y"][0] += 1
    bad["y"][1] -= 1
    with pytest.raises(ValueError):
        inspect(trial["plans"], bad)
    with pytest.raises(ValueError):
        inspect(dict(trial["plans"], unexpected={}), trial["counts"])


def test_mean_simultaneous_interval_and_paired_price_direction():
    e = [u.paired(w, lost, 10, 33) for w, lost in [(2, 0), (0, 3), (3, 1)]]
    result = u.average(e)
    assert result["estimate"] == pytest.approx(1 / 30)
    assert F(result["low"]) == sum(F(v["low"]) for v in e) / 3
    with pytest.raises(ValueError):
        u.average([e[0], dict(e[1], n=11)])
    r = {
        "pending": True,
        "choices": {p: {"actions": {"calibrate": "calibrate"}} for p in d.PRICES},
        "pairs": [{p: {"correct": int(p == "16/15")} for p in d.PRICES}],
    }
    assert u.effect([r], "16/15", "calibrate", "calibrate", "8/5")["estimate"] == 1
    assert u.effect([r], "8/5", "calibrate", "calibrate", "16/15")["estimate"] == -1
