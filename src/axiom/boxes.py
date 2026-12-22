"""Clopper-Pearson proposals and outward repair before optimization."""

import numpy as np
from scipy.stats import beta

from axiom_portable.verify import GRID, tail_ok


def repair(k, n, a, rate):
    """Largest admissible endpoint no greater than a, by monotonicity."""
    if tail_ok(k, n, a, rate):
        return a
    lo, hi = 0, a
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if tail_ok(k, n, mid, rate):
            lo = mid
        else:
            hi = mid
    return lo


def intervals(k, n, rate, check):
    # Avoid evaluating invalid beta parameters for observed 0 or n.
    proposal = np.asarray(rate, dtype=float)
    low = np.where(k == 0, 0, beta.ppf(proposal, np.maximum(k, 1), n - k + 1))
    high = np.where(k == n, 1, beta.isf(proposal, k + 1, np.maximum(n - k, 1)))
    if not np.all(np.isfinite(low + high)) or np.any(low < 0) or np.any(high > 1):
        raise ValueError("invalid beta quantile")
    lo = np.floor(low * GRID).astype(np.int64)
    hi = np.ceil(high * GRID).astype(np.int64)
    if check:
        totals = np.broadcast_to(n, k.shape)
        for idx in np.ndindex(k.shape):
            v, t = int(k[idx]), int(totals[idx])
            exact = rate[idx] if proposal.ndim else rate
            lo[idx] = repair(v, t, int(lo[idx]), exact)
            hi[idx] = GRID - repair(t - v, t, GRID - int(hi[idx]), exact)
    return lo, hi


def boxes(sample, *, check=True, region=None):
    m, n = sample.cal.shape
    rate = sample.alpha / (2 * (m * n + m))
    q_rate = cal_rate = rate
    if region is not None:
        half = sample.alpha / (2 * (n + 1))
        rates = np.full((m, n + 1), half / (4 * (m - 1)), dtype=object)
        rates[region["rows"], np.arange(n + 1)] = 3 * half / 4
        q_rate, cal_rate = rates[:, 0], rates[:, 1:]
    return (
        intervals(sample.cal, sample.cal.sum(0), cal_rate, check),
        intervals(sample.y, sample.y.sum(), q_rate, check),
    )
