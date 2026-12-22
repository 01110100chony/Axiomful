"""Confirm independent size assignment and the portable transition examples."""

from fractions import Fraction as F
import gzip
import json
from pathlib import Path

import numpy as np
import pytest

from axiom_portable import verify as v
from experiments.transition import audit, check, confirm, design, exact, lookup, simulate, summarize

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/transition"
DATA = ROOT / "results/transition"


def test_exact_sign_is_close_but_negative():
    e = exact.sensitivity()
    result = json.loads((DATA / "summary.json").read_bytes())["panels"]["pooled"]["groups"][3]
    assert result["ratio"] == e["ratio"]
    assert result["effect"]["high"] == e["observed"]["upper"]
    assert F(e["observed"]["left_tail"]) < F(e["cutoff"]) < F(e["hypothetical"]["left_tail"])
    assert F(e["observed"]["upper"]) < 0 < F(e["hypothetical"]["upper"])


@pytest.mark.parametrize("i", [1, 2, 3])
def test_fixed_size_confirmation(i):
    seed = confirm.C["seed"]
    trial = simulate.trial(np.random.default_rng(seed), 0, size_index=i)
    assert trial["indices"][0] == i
    check.replay(np.random.default_rng(seed), trial, size_index=i)
    audit.verify_trial(trial, 0)
    with pytest.raises(ValueError):
        check.replay(np.random.default_rng(seed), trial, size_index=i + 1)
    assert confirm.C["seed"] != design.CFG["seed"]
    assert len(confirm.labels()) == 18


def test_no_change_to_main_generation_after_confirmation_added():
    seed = np.random.SeedSequence(design.CFG["seed"]).spawn(1)[0]
    rng = np.random.Generator(np.random.PCG64(seed))
    with gzip.open(DATA / "part_00.jsonl.gz", "rb") as f:
        for i in range(4):
            assert simulate.trial(rng, i) == json.loads(f.readline())


def test_fresh_error_family_is_separate():
    w, lost, n = 50, 90, 800
    orig = summarize.paired(w, lost, n)
    new = summarize.paired(w, lost, n, confirm.C["family"])
    assert F(orig["low"]) < F(new["low"]) < F(new["high"]) < F(orig["high"])
    lo, hi = check.beta_bounds(w, lost, n, 3)
    assert -1e-14 <= lo - float(F(new["low"])) < 3.01e-10
    assert -1e-14 <= float(F(new["high"])) - hi < 3.01e-10


@pytest.mark.parametrize(
    "case", ["measure", "calibrate", "unresolved", "exception", "full-gain", "full-loss"]
)
def test_pinned_examples(case):
    def load(key):
        return v.load(EX / f"{case}-{key}.json")

    expected = json.loads((EX / "index.json").read_bytes())[case]
    report = v.inspect_proof(
        load("result"), initial=load("counts"), increment=load("increment"), pinned=load("plan")
    )
    assert report["decision"] == expected["decision"]
    assert report["request"]["action"] == expected["original_action"]
    assert design.allocation(load("plan"))[1]["full"] == expected["full_action"]


def test_lookup_cannot_choose_latent_geometry():
    p = v.load(EX / "unresolved-plan.json")
    before = v.digest(p)
    result = lookup.inspect(p, v.load(EX / "unresolved-counts.json"), DATA)
    assert result["verified_plan"] == v.digest(p) == before
    assert result["cohort"]["panel"] == "pooled"
    assert result["cohort"]["n"] == 749 and result["cohort"]["advantage"] == "unresolved"
    assert result["full_action"] != result["original_action"]
