"""One endpoint re-solve and optional rational recovery on unchanged boxes."""

from fractions import Fraction

import numpy as np
from scipy.optimize import linprog

from axiom_portable.verify import GRID, bound
from .lp import InferenceError, integer_constraints


def _independent_solution(rows, size):
    """Solve the first full-rank subset of a small integer system exactly."""
    pivots = {}
    for row in rows:
        r = list(map(Fraction, row))
        for j, pivot in pivots.items():
            if r[j]:
                r = [v - r[j] * p for v, p in zip(r, pivot, strict=True)]
        j = next((i for i, v in enumerate(r[:-1]) if v), None)
        if j is None:
            continue
        pivots[j] = [v / r[j] for v in r]
        if len(pivots) == size:
            x = [Fraction(0)] * size
            for i, p in reversed(pivots.items()):
                x[i] = p[-1] - sum(a * b for a, b in zip(p[:-1], x, strict=True))
            return x
    return None


def _recover(G, cost, x, lam):
    # Complementary slackness suggests equal reduced costs on positive cells.
    # Include tied zero cells for degenerate bases. The support is just a guess.
    support = np.flatnonzero(lam > 0)
    reduced = cost + (G / GRID).T @ lam
    active = np.flatnonzero(reduced <= reduced.min() + 1e-8)
    if len(active) <= len(support):
        return None
    rows = (
        [*G[support, j].tolist(), -GRID, -int(cost[j]) * GRID]
        for j in sorted(active, key=lambda k: -x[k])
    )
    solution = _independent_solution(rows, len(support) + 1)
    if solution is None or min(solution[:-1], default=0) < 0:
        return None
    result = [Fraction(0)] * len(lam)
    for idx, value in zip(support, solution[:-1], strict=True):
        result[idx] = value
    return result


def _export(values):
    result = []
    for value in values:
        if max(value.as_integer_ratio()) > 2**128:
            value = Fraction(round(value * 2**96), 2**96)
        if value < 0 or max(value.as_integer_ratio()) > 2**128:
            return None
        result.append(list(value.as_integer_ratio()))
    return result


def refine_endpoint(first, side):
    """Return a proof candidate, never an unchecked solver objective."""
    if side not in ("lower", "upper"):
        raise ValueError("invalid endpoint")
    G, h = integer_constraints(np.asarray(first["R"]), np.asarray(first["q"]))
    m, n = np.shape(first["R"][0])
    sign = 1 if side == "lower" else -1
    cost = sign * np.tile(np.arange(n) == first["target"], m).astype(int)
    result = linprog(
        cost,
        A_ub=G / GRID,
        b_ub=h / GRID,
        A_eq=np.ones((1, m * n)),
        b_eq=[1.0],
        bounds=(0, None),
        method="highs-ds",
        options={"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9},
    )
    if not result.success or not np.isfinite(result.fun) or not np.isfinite(result.x).all():
        raise InferenceError(f"refinement failed: {result.message}")
    if not np.isfinite(result.ineqlin.marginals).all():
        raise InferenceError("nonfinite refinement dual")
    lam = np.maximum(0.0, -result.ineqlin.marginals)
    recovered = _recover(G, cost, result.x, lam)
    candidates = [_export([Fraction(float(v)) for v in lam])]
    if recovered is not None:
        candidates.append(_export(recovered))
    valid = [v for v in candidates if v is not None]
    if not valid:
        raise InferenceError("no exportable refinement dual")
    return max(valid, key=lambda v: bound(first, m, n, sign, v))
