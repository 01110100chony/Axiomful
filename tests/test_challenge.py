"""Calibrated challenge, nonidentification, raw replay, adverse evidence and strict budgets."""

from copy import deepcopy
import csv
from fractions import Fraction as F
import json
from math import ceil
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys

import pytest

from axiom.challenge import certify, schedule
from axiom_portable import challenge as v
from experiments.challenge import audit, design as d, examples
from experiments.challenge.run import summary

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/challenge"
OUT = ROOT / "results/challenge"
G = v.G


def paths(folder):
    return [folder / (name + ".csv") for name in v.FILES]


def proof(folder):
    return json.loads((folder / "proof.json").read_bytes())


@pytest.mark.parametrize(
    "case,k,decision",
    [
        ("up", 233, "inconclusive"),
        ("quarter", 427, "inconclusive"),
        ("down", 478, "at_or_below"),
        ("asymmetric", 1000, "inconclusive"),
        ("aware", 195, "above"),
        ("weak", 1000, "inconclusive"),
    ],
)
def test_issuer_and_isolated_check(tmp_path, case, k, decision):
    folder = EX / case
    args = paths(folder)
    saved = proof(folder)
    actual, base = certify(*args)
    assert actual == saved and "assume_transfer" not in saved
    assert base["interval"] is None and base["decision"] == "inconclusive"
    assert base["status"] == "transfer_required"
    info = v.inspect(saved, *args, assume_transfer=True)
    assert info["verified"] and info["tag_informative"] == (k < 1000)
    assert not any(info[field + "_verified"] for field in ("randomization", "model", "transfer"))
    assert info["decision"] == decision and F(info["conditional_cap"]) == F(k, 1000)
    assert info["source_cycles"] * 10 + info["challenge_observations"] == 5120
    assert info["conditional_joint_error_limit"] == "1/20"
    if case == "aware":
        assert F(info["interval"][0]) > F(1, 2) and examples.CASES[case] == 50
    for name in ("challenge", "recognition", "blind", "temporal", "verify"):
        shutil.copy(ROOT / "standalone" / (name + ".py"), tmp_path)
    cmd = [sys.executable, "-I", "-S", "challenge.py", str(folder / "proof.json")]
    for name, f in zip(v.FILES, args, strict=True):
        cmd += ["--" + name, str(f)]
    assert json.loads(subprocess.check_output(cmd, cwd=tmp_path)) == base
    assert json.loads(subprocess.check_output(cmd + ["--assume-transfer"], cwd=tmp_path)) == info


@pytest.mark.parametrize("n", v.SPLITS)
def test_complete_split(tmp_path, n):
    report = examples.bench(tmp_path, 1, 60, n)
    assert 10 * report["source_cycles"] + 3 * n == 5120
    assert v.inspect(proof(tmp_path), *paths(tmp_path), per_role=n, assume_transfer=True) == report
    with pytest.raises(ValueError):
        v.inspect(proof(tmp_path), *paths(tmp_path), per_role=100 if n != 100 else 320)
    with pytest.raises(ValueError):
        schedule(tmp_path / "plan.csv", tmp_path / "new.csv", tmp_path / "key.csv", n)


@pytest.mark.parametrize(
    "key",
    [
        "version",
        "counts",
        "matches",
        "sha256",
        "extra",
        "per_role",
        "narrow",
        "bool",
        "positive",
        "upper_c",
        "upper_d",
    ],
)
def test_forgery_rejected(key):
    folder = EX / "down"
    fake = deepcopy(proof(folder))
    if key == "narrow":
        fake["bands"][0] = [G // 2] * 2
    elif key == "bool":
        fake["tag_limits"][2] = True
    elif key == "positive":
        fake["tag_limits"][2] = G
    elif key.startswith("upper"):
        fake["tag_limits"][int(key == "upper_d")] = 0
    elif key in ("counts", "matches", "sha256"):
        fake[key][0] = None
    else:
        fake[key] = True
    with pytest.raises(ValueError):
        v.inspect(fake, *paths(folder))


@pytest.mark.parametrize("n", [0, 319, 321, True, 320.0, "320", None])
def test_invalid_per_role(n):
    with pytest.raises(ValueError):
        v.cycles(n)


@pytest.mark.parametrize("index", range(4))
@pytest.mark.parametrize("mod", ["append", "delete", "wrong_slot", "exchange", "overlong"])
def test_raw_bindings(tmp_path, index, mod):
    folder = EX / "down"
    args = paths(folder)
    content = args[index].read_bytes()
    if mod == "append":
        content += content.splitlines(keepends=True)[1]
    elif mod == "delete":
        content = b"".join(content.splitlines(keepends=True)[:-1])
    elif mod == "wrong_slot":
        content = content.replace(b"\n1,", b"\n2,", 1)
    elif mod == "exchange":
        content = paths(EX / "up")[index].read_bytes()
    else:
        content = b"0" * (256 * 1024 + 1)
    bad = tmp_path / "changed.csv"
    bad.write_bytes(content)
    args[index] = bad
    with pytest.raises(ValueError):
        v.inspect(proof(folder), *args, assume_transfer=True)


def test_calibration_strictly_external():
    folder = EX / "down"
    with pytest.raises(ValueError):
        v.inspect(proof(folder), *paths(folder), assume_transfer="true")
    bad = proof(folder)
    bad["assume_transfer"] = True
    with pytest.raises(ValueError):
        v.inspect(bad, *paths(folder))


@pytest.mark.parametrize(
    "args,expected",
    [
        ((G // 2, G // 2, G), 0),
        ((G // 2 + 1, G // 2, G), 1),
        ((G // 2, G // 2 + 1, G), 1),
        ((G // 2 - 1, G // 2, G), 1000),
        ((G // 2, G // 2, G // 2), 1000),
        ((G, G, G), 1000),
        ((3 * G // 4, G // 2, G), 500),
        ((3 * G // 4, G // 2, 3 * G // 4 - 1), 1000),
    ],
)
def test_exact_boundary(args, expected):
    assert v.cap_milli(*args) == expected


def test_rate_inequality_and_rounding():
    rng = Random(80383)
    for _ in range(5000):
        # Exact decimal probabilities with imperfect positive controls and unequal roles.
        r, s = [rng.randrange(101) for _ in range(2)]
        h, j = rng.randint(r, 100), rng.randint(s, 100)
        low = rng.randint(51, 100)
        u = G // 2 + h * (rng.randint(low, 100) - 50) * (G // 10000)
        w = G // 2 + j * (rng.randint(low, 100) - 50) * (G // 10000)
        k = v.cap_milli(u, w, low * (G // 100))
        assert 10 * max(r, s) <= k <= 1000
        assert k == min(1000, ceil(F(1000 * (max(u, w) - G // 2), low * (G // 100) - G // 2)))
    assert sum(v.SOURCE) * 2 + sum(v.PROBE) == F(1, 20)
    assert sum(v.PROBE) == F(1, 100)


def test_indistinguishable_and_suppression():
    clean, aware = d.P["profiles"][0], d.P["profiles"][8]
    assert d.rates(clean, 55) == d.rates(aware, 50)
    assert d.supported(clean) and not d.supported(aware)
    assert not d.supported(d.P["profiles"][9])
    assert d.digest() == d.FROZEN


def test_paired_replay():
    audit.verify(OUT)
    with (OUT / "risks.csv").open() as f:
        rows = [
            {k: (int(y) if y else None) if k not in ("profile", "arm") else y for k, y in r.items()}
            for r in csv.DictReader(f)
        ]
    assert summary(rows) == json.loads((OUT / "summary.json").read_bytes())
    examples.fixtures(EX)
    saved = json.loads((OUT / "replay.json").read_bytes())
    tab = json.loads((OUT / "bands.json").read_bytes())
    risks = {
        (r["profile"], r["x"], r["arm"]): {
            k: "" if val is None else str(val) for k, val in r.items()
        }
        for r in rows
    }
    for pid, x in [(1, 60), (8, 50)]:
        name = d.P["profiles"][pid]["id"]
        audit.check_cell(pid, x, saved[f"{name}/{x}"], tab, risks, True)


def test_offline_explorer_and_exact_results():
    from experiments.challenge import exact, explorer

    assert (OUT / "explorer.html").read_bytes() == explorer.render(OUT).encode()
    saved = exact.integrate(OUT)
    assert (OUT / "exact_under.csv").read_bytes() == saved.encode()
    cells = list(csv.DictReader(saved.splitlines()))
    assert len(cells) == 40 and all(int(r["mc_contain"]) == 5 for r in cells)


@pytest.mark.parametrize("plugin", [True, False])
def test_exact_risk_against_direct_sum(plugin):
    from itertools import product
    from math import comb
    from experiments.challenge import exact

    n = 6
    rates = [5500, 6800, 8700]
    tab = d.cp_table(n, F(1, 10))
    top = list(range(n + 1)) if plugin else [b for a, b in tab]
    bottom = list(range(n + 1)) if plugin else [a for a, b in tab]

    def mass(i, j):
        p = F(rates[j], 10000)
        return comb(n, i) * p**i * (1 - p) ** (n - i)

    for truth in [0, 250, 501, 750, 999, 1000]:
        total = F(0)
        for c, b, p in product(range(n + 1), repeat=3):
            if plugin:
                k = (
                    1000
                    if 2 * p <= n
                    else min(1000, max(0, ceil(F(1000 * (2 * max(c, b) - n), 2 * p - n))))
                )
            else:
                k = v.cap_milli(top[c], top[b], bottom[p])
            if k < truth:
                total += mass(c, 0) * mass(b, 1) * mass(p, 2)
        assert exact.probability(top, bottom, n if plugin else G, rates, truth, plugin) == total
