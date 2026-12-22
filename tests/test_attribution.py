from copy import deepcopy
from fractions import Fraction as F
import gzip
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from axiom.adaptive import finish, plan
from axiom.lp import InferenceError
from axiom_portable import verify as v
from experiments.attribution import audit, check, simulate, summarize as s, verify_scores
from experiments.attribution.design import ARMS, B, CFG, T, inputs, sources

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/attribution"


@pytest.fixture(scope="module")
def trials():
    with gzip.open(DATA / "part_00.jsonl.gz") as f:
        return [audit.parse(f.readline()) for _ in range(5)]


def generator():
    seed = np.random.SeedSequence(CFG["seed"]).spawn(1)[0]
    return np.random.Generator(np.random.PCG64(seed))


def test_new_streams_and_roles(trials):
    rng = generator()
    for r in trials:
        check.check_stream(rng, r)
    assert simulate.trial(generator(), 0) == trials[0]
    swapped = dict(trials[0], subject=trials[0]["donor"], donor=trials[0]["subject"])
    with pytest.raises(ValueError):
        check.check_stream(generator(), swapped)
    assert set(inputs()) == {"protocol.json", "PROTOCOL.md"}


def test_donor_stop_does_not_veto_a_pending_subject(trials):
    row = trials[0]
    records, stats = audit.verify_trial(row, 0)
    assert stats["pending"] == 1 and stats["matched"] == 0 and stats["verified"] == 12
    assert all(r["spend"] == B for r in records.values())
    d = plan(row["donor"], 3, CFG["threshold"], B, policy="resolution")
    assert d["request"]["action"] == "stop"
    assert row["choices"]["donor"]["action"] != "stop"
    assert all(arm in row["choices"] for arm in ARMS)


def test_stop_has_no_scoring_path(trials):
    row = trials[1]
    records, stats = audit.verify_trial(row, 1)
    assert stats["pending"] == 0 and stats["verified"] == 1
    assert row["choices"] == row["ends"] == {} and row["reference"] is None
    assert all(r["action"] == "stop" and r["spend"] == 0 for r in records.values())
    with pytest.raises(ValueError):
        audit.verify_trial(dict(row, choices=trials[0]["choices"]), 1)


def test_regular_policy_and_all_score_sources(trials):
    r = trials[3]
    subject, donor = r["subject"], r["donor"]
    cases = sources(subject, donor)
    assert cases["main"] == dict(y=subject["y"], cal=donor["cal"])
    assert cases["cal"] == dict(y=donor["y"], cal=subject["cal"])
    for name, table in cases.items():
        assert simulate.score(table) == r["choices"][name]
    p = plan(subject, 3, CFG["threshold"], B, policy="resolution")
    req = p["request"]
    own = r["choices"]["own"]
    assert p["initial"] == r["initial"] and own["forecasts"] == p["forecasts"]
    assert req["resolution_ticks"] == own["ticks"] and req["action"] == own["action"]
    assert audit.verify_trial(r, 3)[1]["matched"] == 1
    block = r["increments"][req["action"]]
    final, limits = finish(p, block)
    assert final["final"] == r["ends"][req["action"]]
    assert v.verify_adaptive(final, pinned=p, initial=subject, increment=block) == limits
    with pytest.raises(ValueError):
        v.verify_adaptive(final, initial=donor)
    with pytest.raises(ValueError):
        v.verify(own["forecasts"]["measure"]["projection"])


@pytest.mark.parametrize(
    "kind",
    [
        "source",
        "scores",
        "action",
        "subject",
        "donor",
        "increment",
        "terminal",
        "projection",
        "rate",
        "mask",
    ],
)
def test_reject_tampered_record(trials, kind):
    r = deepcopy(trials[0])
    if kind == "source":
        r["choices"]["main"] = r["choices"]["cal"]
    elif kind == "scores":
        r["choices"]["donor"]["ticks"]["calibrate"] += 1
    elif kind == "action":
        r["choices"]["own"]["action"] = "stop"
    elif kind in ("subject", "donor"):
        r[kind]["y"][0] += 1
    elif kind == "increment":
        r["increments"]["calibrate"]["cal"][0][0] += 1
    elif kind == "terminal":
        r["ends"]["measure"] = r["reference"]
    elif kind == "projection":
        r["ends"]["calibrate"] = r["choices"]["cal"]["forecasts"]["calibrate"]["projection"]
    elif kind == "rate":
        r["ends"]["calibrate"]["alpha"] = [1, 20]
    elif kind == "mask":
        r["reference"] = r["initial"]
    with pytest.raises(ValueError):
        audit.verify_trial(r, 0)


def test_fallback_is_visible_and_suppresses_conclusions(trials, monkeypatch):
    def fail(*args):
        raise InferenceError("projected LP rejected")

    monkeypatch.setattr(simulate, "_projected_forecasts", fail)
    r = deepcopy(trials[0])
    r["choices"]["main"] = simulate.score(r["subject"])
    outcomes, stats = audit.verify_trial(r, 0)
    assert stats["failures"] == stats["fallbacks"] == 1
    assert outcomes["main"]["action"] == "measure" and outcomes["main"]["fallback"] == 1
    assert s.conclusions({}, False) == {"status": "suppressed"}
    r["choices"]["main"]["action"] = "calibrate"
    with pytest.raises(ValueError):
        audit.verify_trial(r, 0)


def test_scientific_failure_never_becomes_a_fallback(trials):
    r = deepcopy(trials[0])
    a = r["choices"]["own"]["action"]
    r["ends"][a] = {"error": "infeasible"}
    outcomes, stats = audit.verify_trial(r, 0)
    assert stats["failures"] == 1 and stats["fallbacks"] == 0
    assert outcomes["own"]["decision"] == "failed" and outcomes["own"]["correct"] == ""


def test_factorial_identities_over_every_binary_pattern():
    for values in product((0, 1), repeat=4):
        y = dict(zip(ARMS, values))
        d = s.components(y)
        m, c = d["main_average"], d["cal_average"]
        assert m + c == y["own"] - y["donor"]
        assert m - c == y["main"] - y["cal"]
        assert d["interaction"] == y["own"] - y["main"] - y["cal"] + y["donor"]
        diffs = {k: F(y[a] - y[b]) for k, (a, b) in s.PAIRS.items()}
        exact = s.enclosures({k: (x, x) for k, x in diffs.items()})
        assert all(exact[k] == (x, x) for k, x in d.items())
        wide = s.enclosures({k: (x - F(1, 7), x + F(1, 13)) for k, x in diffs.items()})
        assert all(wide[k][0] <= x <= wide[k][1] for k, x in d.items())


def test_covariance_and_both_paths():
    # The two marginal effects cancel in every unit. Treating the two
    # estimates as independent would spuriously give positive uncertainty.
    rows = [
        {k: dict(correct=x, decision="ok") for k, x in zip(ARMS, pattern)}
        for pattern in ((1, 0, 0, 1), (0, 1, 1, 0))
    ]
    derived, _ = s.attribute(rows, {k: (F(-1), F(1)) for k in s.PAIRS})
    assert derived[0]["mcse"] == derived[1]["mcse"] == 0
    assert derived[2]["mcse"] == pytest.approx(2)
    bounds = dict.fromkeys(
        [*s.PAIRS, "replication", "main_average", "cal_average", "interaction"], (F(0), F(0))
    )
    bounds["main_last"] = (F(0), F(1, 50))
    verdict = s.conclusions(bounds, True)
    assert verdict["dispensable"] == dict(main=False, cal=True)
    assert not s.verdict((F(1, 50), F(1)))["practical"]
    bounds["interaction"] = (F(2), F(1))
    assert s.conclusions(bounds, True)["status"] == "suppressed"


@pytest.mark.parametrize(
    "wins,losses,n", [(0, 0, 8000), (100, 0, 100), (29, 71, 100), (6, 49, 777)]
)
def test_simultaneous_bounds_vs_beta(wins, losses, n):
    lo, hi = s.S["difference_bounds"](wins, losses, n, 7)
    left, right = check.bounds(wins, losses, n, 0.05 / 28)
    assert -1e-14 <= left - float(lo) < 2.01e-10 and -1e-14 <= float(hi) - right < 2.01e-10


def test_examples_and_portable_audit():
    folder = ROOT / "examples/attribution"
    for key, info in v.load(folder / "index.json").items():
        cmd = [
            sys.executable,
            "-I",
            "-S",
            ROOT / "experiments/attribution/audit.py",
            DATA,
            "--record",
            info["shard"],
            str(info["replica"]),
        ]
        report = json.loads(subprocess.check_output(cmd))
        other = "cal" if key == "main" else "main"
        assert report["arms"]["own"]["action"] != report["arms"][other]["action"]
        assert report["arms"]["own"]["decision"] == info["decision"]
        assert v.inspect_proof(
            v.load(folder / f"{key}-result.json"),
            initial=v.load(folder / f"{key}-counts.json"),
            pinned=v.load(folder / f"{key}-plan.json"),
            increment=v.load(folder / f"{key}-increment.json"),
        )["verified"]


def test_backward_compatibility_with_archived_v03():
    baseline = v.load(ROOT / "examples/counts.json")
    locked = plan(
        baseline, 3, "0.45", 8192, policy="resolution", calibration_cost=4, protection="weighted"
    )
    assert locked == v.load(ROOT / "examples/resolution/plan.json")
    assert v.decimal(CFG["threshold"]) == T


def test_dense_diagnostic_checks_every_projected_block(trials):
    errors, near, reversals = verify_scores.check_trial(trials[3])
    assert len(errors) == 8 and max(errors) < 1e-8 and not reversals
    assert 0 <= near <= 4
    assert verify_scores.check_trial(trials[1]) == ([], 0, 0)
    bad = deepcopy(trials[3])
    bad["choices"]["main"]["forecasts"]["measure"]["projection"]["counts"]["y"][0] += 1
    with pytest.raises(ValueError, match="projected frequencies"):
        verify_scores.check_trial(bad)


def test_review_counts_and_required_masks():
    rows, report = s.read(DATA)
    assert len(rows) == CFG["shards"] * CFG["per_shard"]
    assert report["projections"] == 8 * report["pending"] - 2 * report["fallbacks"]
    assert report["verified"] == len(rows) + 3 * report["pending"] + report["projections"]
    for unit in rows:
        assert not unit["own"]["matched"] or unit["own"]["pending"]
        assert len({r["spend"] for r in unit.values()}) == 1
        for action in ("measure", "calibrate", "stop"):
            assert len({r["decision"] for r in unit.values() if r["action"] == action}) <= 1
