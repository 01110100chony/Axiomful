"""Validation at the public inference boundary."""

from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from axiom_portable.verify import decimal, dimensions, integer


@dataclass(frozen=True)
class Sample:
    y: np.ndarray
    cal: np.ndarray
    target: int
    alpha: Fraction

    @classmethod
    def parse(cls, counts, target, alpha):
        _, n = dimensions(counts)
        integer(target, n - 1, "target")
        rate = decimal(alpha) if isinstance(alpha, str) else alpha
        if (
            type(rate) is not Fraction
            or not Fraction(1, 10**9) <= rate < 1
            or rate.denominator > 2**128
        ):
            raise ValueError("expected exact alpha in [1e-9,1) with denominator <= 2**128")
        return cls(
            np.array(counts["y"], dtype=np.int64),
            np.array(counts["cal"], dtype=np.int64),
            target,
            rate,
        )

    def counts(self):
        return {"y": self.y.tolist(), "cal": self.cal.tolist()}
