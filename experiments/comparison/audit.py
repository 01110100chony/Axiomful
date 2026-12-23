"""Cross-check the accelerated AXIOM projection against the production core."""

from fractions import Fraction as F

from axiom.boxes import boxes
from axiom.certificate import infer
from axiom.lp import InferenceError
from axiom.model import Sample
from axiom_portable.verify import verify
from . import design as d

ENDPOINT_TOLERANCE = F(d.P["audit_endpoint_tolerance"])


def proof_bands(response, measured):
    """Extract row-zero rates after enforcing the row-one complements."""
    qlo, qhi = measured
    rlo, rhi = response
    streams = [
        ((qlo[0], qhi[0]), (qlo[1], qhi[1])),
        *(((rlo[0][j], rhi[0][j]), (rlo[1][j], rhi[1][j])) for j in range(2)),
    ]
    return tuple(
        (max(int(lo), d.G - int(comp_hi)), min(int(hi), d.G - int(comp_lo)))
        for (lo, hi), (comp_lo, comp_hi) in streams
    )


def check_row(counts, sizes, x=None):
    table = d.count_table(counts, sizes)
    ideal_bands = tuple(
        d.band_table(n, d.AXIOM)[int(k)] for k, n in zip(counts, sizes, strict=True)
    )
    ideal = d.project(*ideal_bands)
    cert = None
    try:
        cert, interval = infer(
            table,
            d.P["target"],
            d.ALPHA,
            precision=d.P["axiom_precision"],
            region=d.P["axiom_region"],
        )
    except InferenceError:
        d.require(ideal is None, f"production inference declined a feasible row: {table}")
        response, measured = boxes(Sample.parse(table, d.P["target"], d.ALPHA))
    else:
        d.require(verify(cert, table) == interval, "production certificate did not reverify")
        d.require(ideal is not None, f"production accepted an empty projection: {table}")
        response, measured = cert["R"], cert["q"]

    bands = proof_bands(response, measured)
    for actual, canonical in zip(bands, ideal_bands, strict=True):
        d.require(
            max(abs(i - j) for i, j in zip(actual, canonical, strict=True))
            <= d.P["audit_rounding_tolerance_ticks"],
            f"production band grid mismatch: {table}",
        )
    sharp = d.project(*bands)
    if cert is None:
        d.require(sharp is None, "production boxes have a feasible projection")
        return False

    d.require(sharp is not None and d.contains(interval, sharp), "production dual bound not outer")
    d.require(
        max(abs(i - j) for i, j in zip(interval, sharp, strict=True)) <= ENDPOINT_TOLERANCE,
        f"production dual gap exceeds tolerance: {table}",
    )
    if not d.near(ideal, d.THRESHOLD, ENDPOINT_TOLERANCE):
        d.require(d.decision(interval) == d.decision(ideal), "production directional mismatch")
    if x is not None and not d.near(ideal, x, ENDPOINT_TOLERANCE):
        d.require(d.covers(interval, x) == d.covers(ideal, x), "production coverage mismatch")
    return True
