"""Observable non-target bounds, independent inverse and pre-observation commitments."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import permutations, product

import numpy as np
import pytest

from axiom_portable import leakage
from experiments.observable import audit, check, design as d, fit, lookup, simulate, summarize as u


def test_population_endpoints_and_fixed_grid():
    assert len(d.labels()) * d.CFG["per_shard"] == 9000
    for j, h, i, side in product(range(4), (0, 450, 900), range(2), range(2)):
        n, k, b, share, _, m, t = d.scenario([i, h, j, side, 5])
        r, q, x = d.population(m, t, range(4), h)
        assert n + k == 20480 and b == 16384 and share == h and x[3] == t
        assert x[2] == (1 - t) / 10 and sum(x) == sum(q) == 1
        assert sum(a * z for a, z in zip(x, r[3])) == q[3]


@pytest.mark.parametrize(
    "bad", [[0] * 4, [True, 1, 1, 1, 1], [1, 901, 0, 0, 0], [0, 0, 0, 2, 5], [0, -1, 0, 0, 0]]
)
def test_reject_bad_grid(bad):
    with pytest.raises(ValueError):
        d.scenario(bad)


def test_exact_known_response_and_row_permutation():
    for _, matrix in d.CFG["matrices"]:
        z = [4, 23, 3, 10]
        y = [sum(a * b for a, b in zip(row, z)) for row in matrix]
        for perm in permutations(range(4)):
            cal = [matrix[i] for i in perm]
            c = dict(y=[y[i] for i in perm], cal=cal)
            w = leakage.directions(cal)
            x, L, D, res = leakage.estimate(c, perm.index(3), F(1, 4), w)
            assert x == [F(t, 40) for t in z]
            assert L == F(y[3] - 10 * matrix[3][3], 4000)
            assert D == res == L - F(sum(matrix[3][:3]), 400)
            for j, v in enumerate(w):
                dots = [sum(a * b for a, b in zip(v, col)) for col in zip(*cal)]
                assert dots[j] > 0 and sum(map(abs, dots)) == dots[j]


def test_singular_ambiguity_and_fallback():
    cal = [[60, 10, 10, 35], [20, 20, 10, 20], [10, 10, 70, 10], [10, 60, 10, 35]]
    # The target column is the midpoint of the first two nuisance columns.
    c = dict(cal=cal, y=[35, 20, 10, 35])
    assert leakage.directions(cal) is None
    x, L, D, _ = leakage.estimate(c, 3, F(1, 4), None)
    assert x is None and L == F(1, 5) and D == 0
    p = dict(
        initial=dict(grid=100, q=[c["y"]] * 2, R=[cal] * 2),
        request=dict(numerical=dict(outer=["0", "1"])),
    )
    leak, shift = leakage.envelope(p, 3, None)
    assert leak[0] <= 0 < F(35, 100) <= leak[1]
    assert shift[0] <= 0 < F(1, 12) <= shift[1]


def test_all_simplex_points_and_response_corners_are_enclosed():
    g = 5
    box = [[0, 1, 0, 0], [3, 3, 4, 3]]
    w = [-5, 3, 3, 7]
    feasible = [
        v
        for v in product(range(g + 1), repeat=4)
        if sum(v) == g and all(a <= x <= b for x, a, b in zip(v, *box))
    ]
    vals = [sum(a * b for a, b in zip(v, w)) for v in feasible]
    assert [leakage.extremum(w, *box, g, b) for b in (False, True)] == [min(vals), max(vals)]
    with pytest.raises(ValueError):
        leakage.extremum(w, [0] * 4, [1] * 4, g, True)
    first = dict(grid=g, q=[[0] * 4, [g] * 4], R=[[[0] * 4] * 4, [[g] * 4] * 4])
    first["R"][0] = [box[0]] + [[0] * 4 for _ in range(3)]
    first["R"][1] = [box[1]] + [[g] * 4 for _ in range(3)]
    p = dict(initial=first, request=dict(numerical=dict(outer=["0", "1"])))
    L, D = leakage.envelope(p, 0, None)
    for x, r in product(feasible, product(*zip(*box))):
        a = F(sum(x[j] * r[j] for j in range(3)), g * g)
        b = a - F((g - x[3]) * sum(r[:3]), 3 * g * g)
        assert L[0] <= a <= L[1] and D[0] <= b <= D[1]


@pytest.fixture(scope="module")
def sample():
    rng = np.random.default_rng(np.random.SeedSequence(d.CFG["seed"]).spawn(1)[0])
    for i in range(20):
        r = simulate.trial(rng, i)
        if r["ends"]:
            return r
    pytest.fail("missing pending sample")


def test_verification_is_pinned_and_blind(sample):
    r = sample
    p = r["plan"]
    result = leakage.inspect(p, r["counts"])
    assert result["shift"] == r["scores"]["diagnostic"]["shift"]
    for key in ("leakage", "shift"):
        lo, hi = map(F, result[key + "_bounds"])
        a, b = [F(str(v)) for v in result["percentage_points"][key]["outward"]]
        assert (
            a <= 100 * lo <= 100 * hi <= b
            and 100 * lo - a < F(1, 10000)
            and b - 100 * hi < F(1, 10000)
        )
    assert lookup.inspect(p, r["counts"])["actions"] == r["actions"]
    assert check.validate(r)[0] < 5e-10
    cert, stats = audit.verify_trial(r, r["replica"])
    assert stats["terminals"] == 2
    assert set(cert["truth"]) == {"leakage", "shift"}
    c = deepcopy(r["counts"])
    c["y"][0] += 1
    with pytest.raises(ValueError):
        leakage.inspect(p, c)
    altered = deepcopy(p)
    altered["request"]["numerical"]["outer"] = ["0", "1"]
    with pytest.raises(ValueError):
        leakage.inspect(altered, r["counts"])


@pytest.mark.parametrize("what", ["prediction", "bounds", "state", "action", "share"])
def test_reject_modified_observable_records(sample, what):
    r = deepcopy(sample)
    if what == "prediction":
        r["scores"]["augmented"] += 1
    elif what == "bounds":
        r["scores"]["diagnostic"]["shift_bounds"][0] = "1"
    elif what == "state":
        r["scores"]["diagnostic"]["masses"][0] = "0"
    elif what == "action":
        r["actions"]["base"] = "stop"
    else:
        r["indices"][1] = 901
    with pytest.raises(ValueError):
        audit.verify_trial(r, r["replica"])


def test_regression_penalty_and_intercept():
    # Identical covariates leave only an intercept.
    assert fit.solve([([1000, 1000], 1), ([1000, 1000], 0)], 2) == [500000000000, 0]
    assert set(d.models()) == {"base", "augmented"}
    assert list(map(len, d.models().values())) == [6, 11]
    assert len(d.PAIRS) + 2 + len(u.BANDS) == u.FAMILY == 12


def test_actions_committed_before_any_potential_observation(monkeypatch):
    events = []
    choose = simulate.allocation

    def spy(p):
        events.append("locked")
        return choose(p)

    monkeypatch.setattr(simulate, "allocation", spy)

    class Trace:
        rng = np.random.default_rng(995)
        integers = rng.integers
        permutation = rng.permutation

        def multinomial(self, *args):
            events.append("sample")
            return self.rng.multinomial(*args)

    simulate.trial(Trace(), 0)
    assert events == ["sample"] * 5 + ["locked"] + ["sample"] * 5


@pytest.mark.parametrize(
    "value,expected",
    [("-3/100", "middle"), ("3/100", "middle"), ("31/1000", "high"), ("-31/1000", "low")],
)
def test_band_boundaries(value, expected):
    assert u.band({"scores": {"diagnostic": {"shift": value}}}) == expected
    s = u.summarize([], 0)
    assert s["low_minus_high"] is None and not s["promote_augmented"]


def test_indistinguishable_laws_with_opposite_effects():
    from experiments.observable.exact import witness

    proof = witness()
    assert proof["row"] == 3 and proof["main_law"][3] == "5/16"
    assert [F(c["shift"]) for c in proof["cases"]] == [F(3, 80), -F(1, 80)]


def test_exact_mass_box_implied_by_containing_boxes():
    for j in range(4):
        _, _, _, h, _, matrix, t = d.scenario([0, 23, j, 0, 4])
        R, q, x = d.population(matrix, t, range(4), h)
        grid = 10**7

        def interval(a, sign):
            return max(0, min(grid, int(grid * a) + sign * 71))

        p = dict(
            initial=dict(
                grid=grid,
                R=[[[interval(v, z) for v in row] for row in R] for z in (-1, 1)],
                q=[[interval(v, z) for v in q] for z in (-1, 1)],
            ),
            request=dict(numerical=dict(outer=["0", "1"])),
        )
        ws = leakage.directions(matrix)
        low, high = leakage.mass_box(p, ws)
        assert all(a <= v * grid <= b for a, v, b in zip(low, x, high))
        for i in range(4):
            L, D = leakage.envelope(p, i, ws)
            true = q[i] - t * R[i][3]
            assert L[0] <= true <= L[1]
            assert D[0] <= true - (1 - t) * sum(R[i][:3]) / 3 <= D[1]
