"""An exact obstruction to identifying even the sign from all observations."""

from fractions import Fraction as F
import json
from pathlib import Path
import runpy
import sys

L = runpy.run_path(str(Path(__file__).resolve().parents[2] / "standalone/leakage.py"))
require = L["require"]


def witness():
    # Units of 1/200. Column 3 is the midpoint of columns 0 and 1.
    R = [[60, 30, 64, 45], [60, 30, 60, 45], [60, 20, 56, 40], [20, 120, 20, 70]]
    require(
        all(sum(c) == 200 for c in zip(*R)) and all(r[0] + r[1] == 2 * r[3] for r in R),
        "bad matrix",
    )
    i = max(range(4), key=lambda j: abs(3 * R[j][3] - sum(R[j][:3])))
    q = None
    cases = []
    for units in ([15, 15, 6, 4], [3, 3, 6, 28]):
        x = [F(v, 40) for v in units]
        pred = [sum(a * b for a, b in zip(r, x)) / 200 for r in R]
        require(sum(x) == sum(pred) == 1 and (q is None or q == pred), "changed observation law")
        q = pred
        shift = q[i] - x[3] * F(R[i][3], 200) - (1 - x[3]) * F(sum(R[i][:3]), 600)
        cases.append(dict(masses=list(map(str, x)), shift=str(shift)))
    require(
        i == 3 and L["directions"](R) is None and F(cases[0]["shift"]) > 0 > F(cases[1]["shift"]),
        "no reversal",
    )
    return dict(response_units=200, response=R, row=i, main_law=list(map(str, q)), cases=cases)


if __name__ == "__main__":
    data = json.dumps(witness(), indent=2) + "\n"
    (Path(sys.argv[1]) / "exact.json").write_text(data, encoding="utf8", newline="\n")
    print(data)
