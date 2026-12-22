"""Risk targets, independent dispersion, selective action and companion sampling."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import numpy as np
import pytest
from experiments.uncertainty import audit, check, design as d, lookup, simulate, summarize as u


def test_new_price_grid_and_populations():
    for i, j, k, h, m, side, t in product(
        range(2), range(3), range(3), (0, 900), range(4), range(2), (0, 50)
    ):
        n, c, b, p, mix, name, r, theta = d.scenario([i, j, k, h, m, side, t])
        assert n + c == 20480 and b / F(p) == d.size(b, p)
        assert d.size(b, p) % 4 == 0
        R, q, x = d.population(r, theta, range(4), mix)
        assert all(sum(col) == 1 for col in zip(*R)) and sum(q) == sum(x) == 1
    assert d.size(12288, 1) == d.size(16384, "4/3") == 12288
    with pytest.raises(ValueError):
        d.size(12288, "5/3")
    assert d.model()["switches"]["selective"] >= F(d.model()["n"], 100)
    assert d.model()["different"] > 0


@pytest.mark.parametrize(
    "idx", [[False] + [0] * 6, [0] * 6, [0] * 8, [0, 0, 0, 901, 0, 0, 0], [0, 3, 0, 0, 0, 0, 0]]
)
def test_bad_scenario(idx):
    with pytest.raises(ValueError):
        d.scenario(idx)


def test_round_root_exact_ties():
    for k in range(10):
        x = F(2 * k + 1, 2 * d.S) ** 2
        assert d.root_ticks(x) == k + k % 2
        assert d.root_ticks(x - F(1, 10**30)) == k
        assert d.root_ticks(x + F(1, 10**30)) == k + 1


def test_separate_alert_and_intervention_thresholds():
    cut = d.model()["cut"]
    risk = dict(cut)
    risk["full"] = d.S // 10
    scores = dict(risk=risk, direction={"full": d.S // 2 + 1, "score": d.S // 2})
    flags, actions = d.decide({"selected": "measure"}, scores, cut)
    assert (
        not flags["full"]
        and actions["selective"] == "calibrate"
        and actions["score_only"] == "measure"
    )
    risk["full"] -= 1
    assert d.decide({"selected": "measure"}, scores, cut)[1]["selective"] == "measure"
    risk["full"] = cut["full"]
    scores["direction"]["full"] = d.S // 2
    flags, actions = d.decide({"selected": "measure"}, scores, cut)
    assert (
        flags["full"] and actions["flip_alert"] == "calibrate" and actions["selective"] == "measure"
    )


@pytest.fixture(scope="module")
def subjects():
    out = {}
    rng = np.random.default_rng(41609)
    for i in range(150):
        r = simulate.trial(rng, i)
        if not r["scores"]:
            out.setdefault("stop", r)
        elif r["control"]:
            out.setdefault("matched", r)
        else:
            out.setdefault(r["actions"]["triage"], r)
        if len(out) == 4:
            return out
    pytest.fail("did not encounter all expected branches")


def test_stop_and_no_hidden_inputs(subjects):
    r = subjects["stop"]
    report = lookup.inspect(r["plan"], r["counts"])
    assert not report["pending"] and "alert" not in report and not r["scores"]
    assert not set(report) & {"indices", "theta", "branches", "order", "control"}
    for b in r["branches"]:
        assert not b["ends"]
    other = subjects["measure"]
    with pytest.raises(ValueError):
        lookup.inspect(other["plan"], r["counts"])


@pytest.mark.parametrize("key", ["measure", "calibrate", "matched"])
def test_covariance_reconstruction_and_labels(subjects, key):
    r = subjects[key]
    s, stats = audit.verify_trial(r, r["replica"])
    assert stats["verified"] == (12 if key == "matched" else 7)
    check.assignment(r["plan"], s)
    assert s["scores"]["signal"]["top"] >= s["scores"]["signal"]["other"]
    if key == "matched":
        other = r["control"]
        check.assignment(other["plan"], s["control"])
        assert other["plan"]["forecasts"]["calibrate"] == r["plan"]["forecasts"]["calibrate"]
        assert all(sum(b["y"]) == 4096 for b in other["extra"])
    altered = deepcopy(r)
    altered["branches"].reverse()
    if altered["control"]:
        altered["control"]["extra"].reverse()
    repeated, _ = audit.verify_trial(altered, r["replica"])
    assert s["outcomes"] == repeated["repeat"] and repeated["scores"] == s["scores"]


@pytest.mark.parametrize(
    "field",
    [
        "sd",
        "direction",
        "risk",
        "alert",
        "action",
        "missing",
        "extra",
        "terminal",
        "price",
        "chunk",
        "companion",
    ],
)
def test_tampering(subjects, field):
    r = deepcopy(subjects["matched"])
    if field == "sd":
        r["scores"]["signal"]["sd"][0] += 1
    elif field in ("direction", "risk"):
        r["scores"][field]["full"] += 1
    elif field == "alert":
        r["scores"]["flags"]["full"] = not r["scores"]["flags"]["full"]
    elif field == "action":
        r["actions"]["selective"] = "stop"
    elif field == "missing":
        r["control"] = None
    elif field == "extra":
        r["control"]["extra"][1]["y"][0] += 1
    elif field == "terminal":
        r["control"]["extra"][1]["end"] = r["branches"][1]["ends"]["measure"]
    elif field == "price":
        r["plan"]["calibration_cost"] = "4/3"
    elif field == "companion":
        r["control"]["scores"]["risk"]["score"] += 1
    else:
        r["branches"][0]["increments"]["calibrate"]["cal"][0][0] += 1
    with pytest.raises(ValueError):
        audit.verify_trial(r, r["replica"])


def test_lock_before_draws_and_rng_replay(monkeypatch):
    events = []
    old = simulate.allocation

    def choose(p):
        events.append("lock")
        return old(p)

    monkeypatch.setattr(simulate, "allocation", choose)

    class Stream:
        raw = np.random.default_rng(705)
        integers = raw.integers
        permutation = raw.permutation

        def multinomial(self, *args):
            events.append("draw")
            return self.raw.multinomial(*args)

    r = simulate.trial(Stream(), 0)
    k = int(bool(r["control"]))
    assert events == ["draw"] * 5 + ["lock"] * (1 + k) + ["draw"] * (10 + 2 * k)
    check.replay(r, np.random.default_rng(705))
    r["branches"][1] = deepcopy(r["branches"][0])
    with pytest.raises(ValueError):
        check.replay(r, np.random.default_rng(705))


def test_loss_is_not_inconclusive_or_a_tie():
    for m, c in product((0, 1), repeat=2):
        r = dict(
            actions=dict(measure="measure", calibrate="calibrate", triage="measure"),
            outcomes=dict(measure=dict(correct=m), calibrate=dict(correct=c)),
        )
        assert u.delta(r) == c - m
        r["actions"]["triage"] = "calibrate"
        assert u.delta(r) == m - c


def test_empty_and_single_subject(subjects):
    s = u.summarize([], 0)
    assert not any(s[k] for k in ("screening", "incremental", "adopt"))
    assert len(s["intervals"]) == 26 and all(v is None for v in s["intervals"].values())
    assert u.auc([(1, 0), (1, 1), (0, 0)]) == 0.75
    assert u.auc([(1, 0)]) is None
    r = subjects["matched"]
    row = audit.verify_trial(r, r["replica"])[0]
    s = u.summarize([row], 0)
    assert s["first"]["n"] == s["matched"][0]["n"] == 1
    assert s["spend"] == 12288 and len(s["intervals"]) == 26
    assert not u.summarize([row], 1)["adopt"]


def test_repeat_decomposition_including_negative_estimates():
    from experiments.uncertainty.diagnostics import moments

    def outcome(x):
        return {"measure": {"correct": int(x < 0)}, "calibrate": {"correct": int(x > 0)}}

    row = dict(
        actions=dict(triage="measure", measure="measure", calibrate="calibrate"),
        outcomes=outcome(1),
        repeat=outcome(-1),
        scores={"risk": {"full": d.S // 4}},
    )
    m = moments([row])
    assert m["squared_direction"] == -1 and m["direction_noise"] == 2
    assert m["latent_mse"] == -3 / 16 and m["loss_noise"] == 0.5
    assert m["brier"] == 5 / 16 and m["loss_to_win"] == 1
    assert moments([]) is None


def test_active_margin_and_noise_components(subjects):
    for key in ("measure", "calibrate", "matched"):
        p = subjects[key]["plan"]
        for a, side in product(d.ACTIONS, (0, 1)):
            mu, v, rho = d.moments(p, a, side)
            total, m, noise, ratio = check.statistics(p, a, side)
            assert float(mu) == pytest.approx(m, abs=1e-12)
            assert float(v) == pytest.approx(total**2, abs=1e-14)
            assert float(v / (1 + rho)) == pytest.approx(noise**2, abs=1e-14)
            assert float(rho) == pytest.approx(ratio, abs=1e-14)


def test_historical_gate_unchanged():
    from pathlib import Path
    from experiments.pricing import audit as pricing

    root = Path(__file__).resolve().parents[1]
    c = pricing.V["load"](root / "examples/pricing/switch-counts.json")
    p = pricing.V["load"](root / "examples/pricing/switch-plan.json")
    baseline = lookup.inspect(p, c)
    assert baseline["binding_action"] == p["request"]["action"]
    assert baseline["alert"] == (
        baseline["estimated_loss_percent"] >= baseline["alert_threshold_percent"]
    )
