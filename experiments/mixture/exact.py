"""Rational diagnostic of population leakage and local variance, outside the tests."""

from fractions import Fraction as F
from itertools import product
from pathlib import Path
import runpy
import sys

A = runpy.run_path(str(Path(__file__).with_name("audit.py")))
D, require = A["D"], A["require"]
CFG = D["CFG"]


def variance(w, p):
    mean = sum(a * b for a, b in zip(w, p, strict=True))
    return sum((a - mean) ** 2 * b for a, b in zip(w, p, strict=True))


def mechanism():
    output = {}
    for name, matrix in CFG["matrices"]:
        w = D["legacy"]["cofactors"](matrix)
        det = sum(a * b[3] for a, b in zip(w, matrix, strict=True))
        require(det != 0, "singular response")
        v = [F(100 * a, det) for a in w]
        r, _ = D["population"](matrix, F(1, 4), range(4), "equal")
        require(
            [sum(a * b for a, b in zip(v, c)) for c in zip(*r)] == [0, 0, 0, 1], "wrong inverse"
        )
        leakage = {
            k: sum(a * b for a, b in zip(r[3][:3], m)) / sum(m) for k, m in CFG["mixtures"].items()
        }
        c = r[3][3]
        target = F(1, 4)
        q3 = target * c + (1 - target) * (leakage["low"] + leakage["high"]) / 2
        roots = {k: (q3 - e) / (c - e) for k, e in leakage.items()}
        require(0 < roots["high"] < target < roots["low"] < 1, "no ambiguity")
        for k, t in roots.items():
            require(D["population"](matrix, t, range(4), k)[1][3] == q3, "different marginal")
        scenarios = []
        for side, m in product((-1, 1), CFG["margins"]):
            theta = target + side * F(m, 1000)
            data = {}
            for mix, mass in CFG["mixtures"].items():
                _, q = D["population"](matrix, theta, range(4), mix)
                x = [(1 - theta) * a / sum(mass) for a in mass] + [theta]
                main = variance(v, q)
                cal = 4 * sum(z**2 * variance(v, col) for z, col in zip(x, zip(*r), strict=True))
                factors = {}
                for n, b in product(CFG["main"], CFG["budgets"]):
                    k = CFG["total"] - n
                    factors[f"{n}_{b}"] = str(main * k * (k + b) / (cal * n * (n + b)))
                data[mix] = dict(
                    row=str(q[3]), main=str(main), calibration=str(cal), ratio_of_reductions=factors
                )
            diff = F(data["high"]["row"]) - F(data["low"]["row"])
            require(diff == (1 - theta) * F(17, 20) * (r[3][1] - r[3][0]) > 0, "wrong shift")
            scenarios.append(dict(theta=str(theta), shift=str(diff), populations=data))
        output[name] = dict(
            inverse_row=list(map(str, v)),
            leakage={k: str(e) for k, e in leakage.items()},
            common_row=str(q3),
            implied_theta={k: str(t) for k, t in roots.items()},
            scenarios=scenarios,
        )
    return output


if __name__ == "__main__":
    A["save"](Path(sys.argv[1]) / "exact.json", mechanism())
