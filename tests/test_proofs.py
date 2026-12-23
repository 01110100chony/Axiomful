from fractions import Fraction as F
from math import comb
from pathlib import Path

import pytest

from axiom.boxes import repair
from axiom.certificate import infer
from axiom_portable.verify import GRID, MAX_BYTES, digest, load, tail_ok, verify


@pytest.fixture
def cert():
    return infer({"y": [80, 20], "cal": [[99, 1], [1, 99]]}, 1, region="uniform")[0]


def test_tail_oracle():
    # Direct independent sum, including equalities and one rational unit on either side.
    for n in range(1, 13):
        for k in range(1, n + 1):
            for a in (1, GRID // 10, GRID // 2, 8 * GRID // 10, GRID - 1):
                scale = GRID**n
                p = F(
                    sum(comb(n, i) * a**i * (GRID - a) ** (n - i) for i in range(k, n + 1)), scale
                )
                assert tail_ok(k, n, a, p)
                assert not tail_ok(k, n, a, p - F(1, scale))
                assert tail_ok(k, n, a, p + F(1, scale))
    assert tail_ok(0, 3, 0, F(1, 800))
    assert not tail_ok(0, 3, 1, F(1, 800))
    assert not tail_ok(3, 3, GRID, F(1, 800))


def test_repair():
    assert repair(1, 1, GRID // 2, F(1, 800)) == GRID // 800
    assert repair(0, 4, 1, F(1, 800)) == 0


def test_widen_then_resolve(monkeypatch):
    from axiom import boxes

    monkeypatch.setattr(boxes.beta, "ppf", lambda *a: 0.65)
    monkeypatch.setattr(boxes.beta, "isf", lambda *a: 0.35)
    cert, limits = infer({"y": [10, 10], "cal": [[20, 0], [0, 20]]}, 0, region="uniform")
    assert verify(cert) == limits
    assert limits[0] < F(1, 2) < limits[1]


@pytest.mark.parametrize(
    "path,value",
    [
        (["dual", 0, 0, 0], -1),
        (["dual", 0, 0, 1], 0),
        (["dual", 1, 0, 1], True),
        (["dual", 0, 1, 0], 2**129),
        (["dual", 0], []),
        (["R", 0, 0], [0]),
        (["q", 0, 0], 8000000000),
        (["q", 1, 1], 2000000000),
        (["witness"], [[0, 1], [0, 0]]),
        (["witness", 0, 0], False),
        (["counts", "cal", 0, 0], 1),
        (["target"], True),
        (["alpha"], [0, 1]),
        (["design"], "unknown"),
        (["grid"], 1),
        (["version"], "future"),
        (["extra"], 1),
    ],
)
def test_tampering(cert, path, value):
    parent = cert
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = value
    with pytest.raises(ValueError):
        verify(cert)


def test_external(cert):
    other = {"y": [79, 21], "cal": [[99, 1], [1, 99]]}
    with pytest.raises(ValueError, match="external"):
        verify(cert, other)
    assert digest({"cal": other["cal"], "y": other["y"]}) == digest(other)


def test_conservative_dual(cert):
    cert["dual"] = [[[0, 1] for _ in row] for row in cert["dual"]]
    assert verify(cert) == (0, 1)


def test_vacuous_proof_rejected():
    # Disjoint q and all possible responses, but zero duals would still yield [0,1].
    cert, _ = infer({"y": [1000, 0], "cal": [[1000, 1000], [0, 0]]}, 0, region="uniform")
    cert["dual"] = [[[0, 1] for _ in row] for row in cert["dual"]]
    cert["counts"]["y"].reverse()
    cert["sha256"] = digest(cert["counts"])
    for row in cert["q"]:
        row.reverse()
    with pytest.raises(ValueError, match="infeasible"):
        verify(cert)


@pytest.mark.parametrize(
    "raw",
    ['{"a":1,"a":2}', "NaN", "1.2", "Infinity", "0" * (MAX_BYTES + 1)],
    ids=["duplicate", "nan", "decimal", "inf", "oversize"],
)
def test_parse(tmp_path: Path, raw):
    p = tmp_path / "in.json"
    p.write_text(raw)
    with pytest.raises(ValueError):
        load(p)
