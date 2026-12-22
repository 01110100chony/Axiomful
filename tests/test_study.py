import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from axiom.lp import InferenceError
from axiom_portable.verify import verify

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "experiments/protocol.json").read_bytes())


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "experiments"))
    import run

    return run


@pytest.mark.parametrize("index", [0, 1, 2])
def test_original_first_paired_trial(index, study):
    case, t, values = CFG["cases"][index]
    truth = values[1] if index == 0 else values[0]
    rng = np.random.default_rng(np.random.SeedSequence(76241).spawn(3)[index])
    rows = list(
        study.trial(
            rng, study.response(case), study.truth_vector(case, truth), CFG, case, truth, t, 0
        )
    )
    replay = ROOT / "results/replication/reproducao.csv"
    digest = "26b19c8ec17a6eaa674580b54e532305f02e50d2edaf1f3645bba30978a9bf73"
    assert hashlib.sha256(replay.read_bytes()).hexdigest() == digest
    pilot = ROOT / "reference/original/validacao.csv"
    if pilot.exists():
        assert pilot.read_bytes() == replay.read_bytes()
    with replay.open(newline="") as f:
        reference = {
            r["metodo"]: r
            for r in csv.DictReader(f)
            if r["cenario"] == case and r["replica"] == "0"
        }
    assert len(reference) == 4
    assert len(rows) == 5
    assert len({tuple(c["counts"]["y"]) for r, c in rows}) == 1
    for row, c in rows:
        assert sum(row[f"n{i}"] for i in range(4)) == 8192
        assert row["used"] == (8192 if row["policy"] == "uniforme" else 7168)
        lo, hi = verify(c)
        assert row["width"] == float(hi - lo)
        if row["policy"] in reference:
            ref = reference[row["policy"]]
            assert all(row[f"n{i}"] == float(ref[f"n{i}"]) for i in range(4))
            assert abs(row["width"] - float(ref["w64"])) < 3e-12
    assert rows[3][1]["counts"] == next(
        c["counts"] for r, c in rows if r["policy"] == rows[3][0]["chosen"]
    )
    pilot = np.array(rows[0][1]["counts"]["cal"]) - np.array(rows[-1][1]["counts"]["cal"])
    assert np.all(pilot >= 0) and np.all(pilot.sum(0) == 256)


def test_planning_failure(monkeypatch, study):
    import policies

    def fail(*args):
        raise InferenceError("unavailable")

    monkeypatch.setattr(policies, "planning_lp", fail)
    case, t, values = CFG["cases"][0]
    truth = values[0]
    rows = dict(
        (r["policy"], (r, c))
        for r, c in study.trial(
            np.random.default_rng(123),
            study.response(case),
            study.truth_vector(case, truth),
            CFG,
            case,
            truth,
            t,
            0,
        )
    )
    for name in ("dual", "previsao"):
        r, c = rows[name]
        assert c is None and r["error"] and not r["decision"] and not r["width"]
    assert rows["uniforme"][1] and rows["uniforme_com_descarte"][1] and rows["Neyman_local"][1]


def test_paired_by_key(study):
    from summarize import paired

    assert paired({1: 2, 2: 3, 3: 4}, {2: 1, 1: 0}) == [2, 2, 0, 2, 2]
