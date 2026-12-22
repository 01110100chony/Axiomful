"""Independent floating-point diagnostic for every hypothetical score.

Rebuild the lifted matrices and apply dense matrix products, multinomial
covariances and SciPy's normal CDF. This check never generates a decision.
"""

import gzip
import json
from pathlib import Path
import sys

import numpy as np
from scipy.special import ndtr

from .design import B, CFG, T, TARGET, inputs, labels

# Absolute probability tolerance for an independent binary64 diagnostic.
# Machine arithmetic and a saturated, rounded decimal CDF differ near ties.
ABS_TOL = 1e-8
SCALE = 10**12


def projected(sample, r):
    weights = 2 * sample + 1
    quotient, remainder = np.divmod(weights * r, weights.sum())
    idx = np.argsort(-remainder, kind="stable")[: r - quotient.sum()]
    quotient[idx] += 1
    return sample + quotient


def stream_moments(sample, projected_counts, gradient):
    a = sample + 0.5
    total = a.sum()
    p = a / total
    draws = projected_counts - sample
    r = draws.sum()
    # A constant component contributes zero on the multinomial simplex.
    g = (gradient - gradient[0]) / projected_counts.sum()
    cov = r * (r + total) / (total + 1) * (np.diag(p) - np.outer(p, p))
    return g @ (r * p - draws), g @ cov @ g


def margins(cert):
    low, high = np.array(cert["R"]) / cert["grid"]
    left, right = np.array(cert["q"]) / cert["grid"]
    # Explicit coefficients of G z <= h in outcome-major order.
    m, n = low.shape
    columns = np.tile(np.eye(n), (1, m))
    rows = np.repeat(np.eye(m), n, axis=1)
    masses = np.tile(columns, (m, 1))
    g = np.vstack(
        [
            low.ravel()[:, None] * masses - np.eye(m * n),
            np.eye(m * n) - high.ravel()[:, None] * masses,
            -rows,
            rows,
        ]
    )
    h = np.r_[np.zeros(2 * m * n), -left, right]
    rat = np.asarray(cert["dual"], dtype=float)
    lam = rat[:, :, 0] / rat[:, :, 1]
    objective = np.stack([columns[TARGET], -columns[TARGET]])
    bound = np.min(objective + lam @ g, axis=1) - lam @ h
    return np.maximum(bound, [0.0, -1.0]) + [-float(T), float(T)], lam


def probability(y, cal, bundle, action):
    cert = bundle["projection"]
    new_y = np.asarray(cert["counts"]["y"])
    new_cal = np.asarray(cert["counts"]["cal"])
    measure = action == "measure"
    expected_y = projected(y, B) if measure else y
    expected_cal = cal if measure else np.column_stack([projected(col, B // 4) for col in cal.T])
    if not np.array_equal(new_y, expected_y) or not np.array_equal(new_cal, expected_cal):
        raise ValueError("projected frequencies changed")
    margins_, dual = margins(cert)
    scores = []
    for side, (d, lam) in enumerate(zip(margins_, dual)):
        if measure:
            shift, variance = stream_moments(y, new_y, lam[32:36] - lam[36:40])
        else:
            matrix = np.asarray(bundle["points"][side], dtype=float)
            mass = matrix.sum(0) / matrix.sum()
            gradient = (lam[:16] - lam[16:32]).reshape(4, 4) * mass
            shift, variance = np.sum(
                [stream_moments(old, new, g) for old, new, g in zip(cal.T, new_cal.T, gradient.T)],
                axis=0,
            )
        if variance < 0:
            raise ValueError("negative covariance contraction")
        adjusted = d + shift
        scores.append(
            ndtr(adjusted / np.sqrt(variance))
            if variance
            else float(adjusted >= 0 if side else adjusted > 0)
        )
    return min(1.0, sum(scores))


def check_trial(row):
    a, d = row["subject"], row["donor"]
    errors = []
    reversals = ties = 0
    for arm, item in row["choices"].items():
        if "error" in item:
            raise ValueError("cannot check a failed score")
        y = np.asarray((a if arm in ("own", "main") else d)["y"])
        cal = np.asarray((a if arm in ("own", "cal") else d)["cal"])
        p = {}
        for action in ("measure", "calibrate"):
            p[action] = probability(y, cal, item["forecasts"][action], action)
            errors.append(abs(p[action] - item["ticks"][action] / SCALE))
        diff = p["measure"] - p["calibrate"]
        if abs(diff) <= 2 * ABS_TOL:
            ties += 1
        elif (diff > 0) != (item["action"] == "measure"):
            reversals += 1
    return errors, ties, reversals


def check(folder):
    env = json.loads((folder / "environment.json").read_bytes())
    if env["inputs"] != inputs():
        raise ValueError("wrong design")
    errors = []
    ties = reversals = 0
    for label in labels():
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for _ in range(CFG["per_shard"]):
                values, t, r = check_trial(json.loads(f.readline()))
                errors.extend(values)
                ties += t
                reversals += r
            if f.read(1):
                raise ValueError("unexpected records")
    result = dict(
        scores=len(errors),
        tolerance=ABS_TOL,
        max_abs_difference=float(max(errors)),
        within_twice_tolerance=ties,
        reversals_outside_tolerance=reversals,
    )
    print(result)
    if max(errors) > ABS_TOL or reversals:
        raise ValueError("independent floating-point score diagnostic failed")
    (folder / "score-check.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
