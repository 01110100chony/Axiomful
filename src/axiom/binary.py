"""Exact fixed-sample inference for two true states and two readout categories."""

from axiom_portable.verify import (
    BINARY,
    GRID,
    binary_band as band,
    digest,
    lower_tick as lower_tick,
    verify,
)
from .lp import InferenceError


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
