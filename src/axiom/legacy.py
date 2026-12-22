"""Import the fixed 4x4 pilot format, retaining the original boxes and dual."""

import numpy as np

from axiom_portable.verify import GRID, fields, integer, vector
from .certificate import assemble
from .model import Sample


def adapt(data):
    fields(data, "y cal R q dual")
    sample = Sample.parse({"y": data["y"], "cal": data["cal"]}, 3, "0.05")
    if sample.cal.shape != (4, 4) or sample.y.sum() != 16384 or any(sample.cal.sum(0) != 2048):
        raise ValueError("expected pilot dimensions and totals")
    response = vector(data["R"], 2, "R")
    measured = vector(data["q"], 2, "q")
    for mat in response:
        vector(mat, 4, "R rows")
    for row in [*measured, *response[0], *response[1]]:
        for v in vector(row, 4, "legacy row"):
            integer(v, GRID, "legacy box")
    return assemble(
        sample, np.asarray(response), np.asarray(measured), data["dual"], "fixed_multinomial"
    )
