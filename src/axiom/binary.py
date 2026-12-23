"""Exact fixed-sample inference for two true states and two readout categories."""

from functools import lru_cache

from axiom_portable.verify import BINARY, GRID, digest, tail_ok, verify
from .lp import InferenceError


@lru_cache(maxsize=8192)
def lower_tick(k, n, rate):
    """Largest grid tick whose one-sided test passes, including equality."""
    if k == 0:
        return 0
    safe, unsafe = 0, GRID
    while unsafe - safe > 1:
        tick = (safe + unsafe) // 2
        if tail_ok(k, n, tick, rate):
            safe = tick
        else:
            unsafe = tick
    return safe


def band(k, n, rate):
    return lower_tick(k, n, rate), GRID - lower_tick(n - k, n, rate)


def issue(sample):
    counts = sample.counts()
    rate = sample.alpha / 6
    q, a, b = [band(k, k + other, rate) for k, other in (counts["y"], *zip(*counts["cal"]))]
    cert = dict(
        version=BINARY,
        counts=counts,
        sha256=digest(counts),
        target=sample.target,
        alpha=list(sample.alpha.as_integer_ratio()),
        design="fixed_multinomial",
        grid=GRID,
        q=[[q[0], GRID - q[1]], [q[1], GRID - q[0]]],
        R=[
            [[a[0], b[0]], [GRID - a[1], GRID - b[1]]],
            [[a[1], b[1]], [GRID - a[0], GRID - b[0]]],
        ],
    )
    try:
        return cert, verify(cert)
    except ValueError as exc:
        raise InferenceError(f"binary certificate rejected: {exc}") from exc
