"""Numerical candidate generation only. The checker never imports this module."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog

from axiom_portable.verify import GRID


class InferenceError(RuntimeError):
    """No defensible interval could be produced."""


@dataclass
class Solution:
    lower: float
    upper: float
    multipliers: list
    scores: np.ndarray
    points: tuple[np.ndarray, np.ndarray]


def integer_constraints(response, measured):
    low, high = response
    left, right = measured
    m, n = low.shape
    eye = np.eye(m * n, dtype=np.int64)
    columns = np.tile(np.eye(n, dtype=np.int64), (m, 1)).T
    selectors = np.tile(columns, (m, 1))
    rows = np.repeat(np.eye(m, dtype=np.int64), n, axis=1)
    G = np.vstack(
        (
            low.reshape(-1, 1) * selectors - GRID * eye,
            GRID * eye - high.reshape(-1, 1) * selectors,
            -GRID * rows,
            GRID * rows,
        )
    )
    h = np.r_[np.zeros(2 * m * n, dtype=np.int64), -left, right]
    return G, h


def constraints(response, measured):
    G, h = integer_constraints(response, measured)
    return G / GRID, h / GRID


def optimize(cost, G, h, eq):
    result = linprog(
        cost, A_ub=G, b_ub=h, A_eq=eq[None, :], b_eq=[1.0], bounds=(0, None), method="highs"
    )
    if not result.success or not np.isfinite(result.fun) or not np.all(np.isfinite(result.x)):
        raise InferenceError(f"HiGHS status {result.status}: {result.message}")
    return result


def solve(response, measured, target):
    G, h = constraints(response, measured)
    low, high = response
    m, n = low.shape
    cost = np.tile(np.arange(n) == target, m).astype(int)
    ends, multipliers, points = [], [], []
    scores = np.zeros(n)
    for sign in (1, -1):
        res = optimize(sign * cost, G, h, np.ones(m * n))
        lam = np.maximum(0.0, -res.ineqlin.marginals)
        if not np.all(np.isfinite(lam)):
            raise InferenceError("nonfinite dual")
        multipliers.append(lam)
        points.append(res.x.reshape(m, n))
        ends.append(sign * res.fun)
        x = res.x.reshape(m, n).sum(0)
        shadow = lam[: 2 * m * n].reshape(2, m, n).sum(0)
        scores += x * (shadow * ((high - low) / GRID)).sum(0)
    if ends[0] > ends[1] + 1e-8:
        raise InferenceError("inverted numerical optima")
    return Solution(*ends, multipliers, scores, tuple(points))


def witness(response, measured):
    # Maximize common slack for Gz <= h, then round. Only the exact test
    # in verify() can authorize the resulting witness.
    G, h = constraints(response, measured)
    d = G.shape[1]
    res = optimize(np.r_[np.zeros(d), -1.0], np.c_[G, np.ones(len(h))], h, np.r_[np.ones(d), 0.0])
    z = np.rint(res.x[:-1] * 10**14).astype(np.int64)
    return z.reshape(response[0].shape).tolist()
