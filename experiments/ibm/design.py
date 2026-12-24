"""Fixed estimands and exact diagnostics for the archived IBM experiment."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction as F
from math import comb, isqrt
from random import Random

from axiom_portable import verify as v
from .archive import require

THRESHOLD = F(1, 2)
MIXTURES = (25, 50, 55, 75)


@dataclass(frozen=True)
class Snapshot:
    path: str
    basis: str
    chain: str
    zero: str
    one: str

    @property
    def n(self):
        return len(self.zero) // 2

    @property
    def backend(self):
        return self.path.split("/")[0]

    def rng(self, stream):
        return Random(f"axiom-ibm-1/{self.path}/{stream}")

    def split(self, permute):
        counts, source = [], []
        for state, vector in enumerate((self.zero, self.one)):
            if permute:
                order = list(range(len(vector)))
                self.rng(state).shuffle(order)
                vector = "".join(vector[j] for j in order)
            counts.append(vector[: self.n].count("0"))
            source.append(vector[self.n :])
        return (*counts, self.n), source

    def selectors(self):
        rng = self.rng("mix")
        return [rng.randrange(100) for _ in range(self.n)]


def match(records):
    groups = defaultdict(list)
    for row in records:
        group = row.path.rsplit("/", 1)[0], row.basis, row.chain
        groups[group].append(row)
    pairs = {}
    for jobs in groups.values():
        if len(jobs) > 1:
            jobs.sort(key=lambda j: int(j.path.rsplit("_", 1)[1]))
            for i, job in enumerate(jobs):
                pairs[job.path] = jobs[i - 1]
    return pairs


def mix(source, selectors, percent):
    # Pair by source position only. No shot is taken from both inputs.
    k = y = 0
    for z, o, u in zip(*source, selectors, strict=True):
        k += u < percent
        y += (z if u < percent else o) == "0"
    return y, k


def fisher(a, m, b, n):
    """Two-sided conditional tail using integer hypergeometric weights."""
    require(0 <= a <= m and 0 <= b <= n and min(m, n) > 0, "invalid counts")
    if 2 * (a + b) > m + n:
        a, b = m - a, n - b
    k = a + b
    low, high = max(0, k - n), min(k, m)
    observed = comb(m, a) * comb(n, b)
    weight = comb(m, low) * comb(n, k - low)
    tail = total = 0
    for j in range(low, high + 1):
        if weight <= observed:
            tail += weight
        total += weight
        weight = weight * (m - j) * (k - j) // ((j + 1) * (n - k + j + 1))
    return F(tail, total)


def decimal(value):
    with localcontext() as ctx:
        ctx.prec = 12
        return str(Decimal(value.numerator) / Decimal(value.denominator))


def archive_band(k, n, penalty):
    # Smallest grid radius r with 2*n*r^2 >= penalty. No floating point.
    ticks = isqrt((penalty * v.GRID**2 - 1) // (2 * n)) + 1
    radius = F(ticks, v.GRID)
    return max(0, F(k, n) - radius), min(1, F(k, n) + radius)


def archive_interval(y, n, cal, penalty):
    a, b, m = cal
    return v.binary_project(
        archive_band(y, n, penalty), archive_band(a, m, penalty), archive_band(b, m, penalty), 0
    )


def inversion(y, n, cal):
    a, b, m = cal
    if a == b:
        return None
    return min(F(1), max(F(0), F(m * y - n * b, n * (a - b))))


def metrics(bounds, truth):
    if bounds is None:
        return dict(low="", high="", verdict="refused", covered=0, wrong=0)
    low, high = bounds
    verdict = v.decide(low, high, THRESHOLD)
    wrong = verdict != "inconclusive" and (verdict == "above") != (truth > THRESHOLD)
    return dict(
        low=str(low),
        high=str(high),
        verdict=verdict,
        covered=int(low <= truth <= high),
        wrong=int(wrong),
    )
