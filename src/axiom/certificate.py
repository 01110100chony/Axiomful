"""Build portable proofs, then require the independent checker to accept them."""

from fractions import Fraction

import numpy as np

from axiom_portable.verify import GRID, check_primal, digest, _verify, region_definition
from . import binary
from .boxes import boxes
from .lp import InferenceError, solve, witness
from .model import Sample


def assemble(sample, response, measured, dual, design, *, region=None, frozen=False):
    counts = sample.counts()
    cert = dict(
        version="axiom/1",
        counts=counts,
        sha256=digest(counts),
        alpha=list(sample.alpha.as_integer_ratio()),
        target=sample.target,
        grid=GRID,
        R=[v.tolist() for v in response],
        q=[v.tolist() for v in measured],
        design=design,
        dual=dual,
        witness=witness(response, measured),
    )
    if region is not None:
        cert.update(version="axiom/region-1", region=region)
    try:
        limits = _verify(cert, frozen=region if frozen else None)
    except ValueError as e:
        raise InferenceError(f"candidate rejected: {e}") from e
    return cert, limits


def infer(
    counts,
    target,
    alpha="0.05",
    *,
    precision=32,
    design="fixed_multinomial",
    region=None,
    focus_row=None,
):
    """Default to the complement rule only for a fixed two-by-two sample."""
    sample = Sample.parse(counts, target, alpha)
    if region is None:
        region = (
            "binary" if sample.cal.shape == (2, 2) and design == "fixed_multinomial" else "uniform"
        )
    if region == "binary":
        if sample.cal.shape != (2, 2) or design != "fixed_multinomial":
            raise ValueError("binary inference requires a fixed two-by-two design")
        if focus_row is not None:
            raise ValueError("focus row requires focus region")
        if type(precision) is not int or precision not in (32, 64):
            raise ValueError("invalid precision")
        return binary.issue(sample)
    spec = region_definition(counts, target, region, focus_row)
    cert, limits, _ = _solve_sample(sample, precision, design, spec)
    return cert, limits


def _solve_sample(sample, precision, design, region=None, *, frozen=False):
    if type(precision) is not int or precision not in (32, 64):
        raise ValueError("dual precision must be 32 or 64")
    if design not in ("fixed_multinomial", "fresh_after_pilot"):
        raise ValueError("unsupported design")
    if region is not None and design != "fixed_multinomial":
        raise ValueError("region needs fixed streams")
    response, measured = boxes(sample, region=region)
    result = solve(response, measured, sample.target)
    dtype = np.float32 if precision == 32 else np.float64
    dual = [
        [list(float(v).as_integer_ratio()) for v in lam.astype(dtype)] for lam in result.multipliers
    ]
    cert, limits = assemble(sample, response, measured, dual, design, region=region, frozen=frozen)
    return cert, limits, result.points


def _inside(cert, point, rate):
    """Approach a numerical optimizer from a known feasible point, checking every proposal."""
    center = np.asarray(cert["witness"], dtype=float)
    center /= center.sum()
    for weight in (0.0, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 0.01, 0.1):
        proposal = (1 - weight) * point + weight * center
        z = np.rint(proposal * 10**14).astype(np.int64).tolist()
        try:
            check_primal(dict(cert, witness=z), *point.shape, rate)
        except ValueError:
            continue
        return z
    return cert["witness"]


def infer_with_witnesses(counts, target, alpha="0.05", *, region="uniform", focus_row=None):
    """Fixed-size inference plus two feasible points bracketing an inner target interval."""
    sample = Sample.parse(counts, target, alpha)
    return _with_points(sample, region_definition(counts, target, region, focus_row))


def _with_points(sample, region, *, frozen=False):
    target = sample.target
    cert, limits, points = _solve_sample(sample, 64, "fixed_multinomial", region, frozen=frozen)
    m, n = sample.cal.shape
    rate = sample.alpha / (2 * (m * n + m))
    candidates = [cert["witness"], *(_inside(cert, p, rate) for p in points)]

    def mass(z):
        return Fraction(sum(row[target] for row in z), sum(map(sum, z)))

    return cert, limits, [min(candidates, key=mass), max(candidates, key=mass)]
