"""Finite design checks for the matched matrices and paired uncertainty calculation."""

from fractions import Fraction as F
from math import comb
from pathlib import Path
import runpy
import sys

U = runpy.run_path(str(Path(__file__).with_name("summarize.py")))
A, D, CFG, require = U["A"], U["D"], U["CFG"], U["require"]


def matched():
    evidence = {}
    for j, (name, _, _) in enumerate(CFG["matrices"]):
        shapes = {}
        for side in range(2):
            for margin in range(len(CFG["margins"])):
                expected = None
                for g, geometry in enumerate(CFG["geometries"]):
                    _, _, _, _, matrix, t = D["scenario"]([0, j, g, side, margin])
                    R, q = D["population"](matrix, t, range(4))
                    z = [r[3] - sum(r[:3]) / 3 for r in R]
                    contrast = max(map(abs, z))
                    w = D["cofactors"](matrix)
                    v = [sum(a * b for a, b in zip(w, col)) for col in zip(*matrix)]
                    require(v[:3] == [0] * 3 and v[-1] != 0, "unidentified population")
                    row = [F(100 * x, v[3]) for x in w]
                    require(sum(x * y for x, y in zip(row, q)) == t, "target direction fails")
                    require(
                        len(set(row[:3])) == 1 if not g else len(set(row[:3])) > 1,
                        "missing geometry change",
                    )
                    invariant = (q, z, [r[3] for r in R])
                    if g:
                        require(expected == invariant, "population mismatch")
                    else:
                        expected = invariant
                    shapes[geometry] = dict(
                        target_inverse_row=list(map(str, row)), determinant=str(F(v[-1], 100**4))
                    )
        evidence[name] = dict(
            contrast=str(contrast), matches=2 * len(CFG["margins"]), geometry=shapes
        )
    return evidence


def finite(n=20, den=10):
    # Exhaust every count pair. Check unconditional joint coverage of one projected gain.
    limits = []
    for w in range(n + 1):
        for loss in range(n - w + 1):
            e = U["paired"](w, loss, n)
            limits.append((w, loss, comb(n, w) * comb(n - w, loss), F(e["low"]), F(e["high"])))
    worst = F(0)
    count = 0
    at = None
    for a in range(den + 1):
        for b in range(den + 1 - a):
            truth = F(a - b, den)
            total = miss = 0
            for w, lost, ways, lo, hi in limits:
                mass = ways * a**w * b**lost * (den - a - b) ** (n - w - lost)
                total += mass
                if not lo <= truth <= hi:
                    miss += mass
            require(total == den**n, "wrong probability mass")
            if F(miss, total) >= worst:
                worst = F(miss, total)
                at = [a, b]
            count += 1
    budget = F(CFG["family_error"]) / CFG["family"]
    require(worst <= budget, "finite coverage discrepancy")
    return dict(
        n=n,
        denominator=den,
        probability_pairs=count,
        count_pairs=len(limits),
        max_miss=str(worst),
        at_numerators=at,
        per_comparison_budget=str(budget),
    )


def ambiguity():
    """Separate, post-design identifiability example with unrestricted nuisance masses."""
    matrix = D["scenario"]([5, 1, 1, 0, 0])[4]
    w = D["cofactors"](matrix)
    det = sum(a * r[3] for a, r in zip(w, matrix))
    examples = []
    for numerators in ([175, 350, 245, 230], [325, 150, 255, 270]):
        x = [F(a, 1000) for a in numerators]
        q = [sum(F(a, 100) * b for a, b in zip(r, x)) for r in matrix]
        recovered = 100 * sum(a * b for a, b in zip(w, q)) / det
        require(
            sum(x) == 1 and sum(q) == 1 and q[3] == F(11, 40) and recovered == x[3],
            "invalid ambiguity example",
        )
        examples.append(dict(x=list(map(str, x)), q=list(map(str, q)), recovered=str(recovered)))
    require(
        examples[0]["q"] != examples[1]["q"]
        and F(examples[0]["recovered"]) < D["T"] < F(examples[1]["recovered"]),
        "opposite sides required",
    )
    return dict(family="B", geometry="tilted", examples=examples)


def sensitivity():
    """Post hoc check on the close pooled 7/9 sign, holding discordances fixed."""
    tail = F(CFG["family_error"]) / (4 * CFG["family"])
    outputs = []
    for wins in (45, 46):
        prob = F(sum(comb(129, i) for i in range(wins + 1)), 2**129)
        e = U["paired"](wins, 129 - wins, 773)
        require((prob < tail) == (F(e["high"]) < 0), "sign mismatch")
        outputs.append(
            dict(wins=wins, losses=129 - wins, left_tail=str(prob), upper=str(F(e["high"])))
        )
    return dict(
        ratio="7/9", post_hoc=True, cutoff=str(tail), observed=outputs[0], hypothetical=outputs[1]
    )


if __name__ == "__main__":
    report = dict(
        matched=matched(), finite=finite(), ambiguity=ambiguity(), sensitivity=sensitivity()
    )
    A["save"](Path(sys.argv[1]) / "exact.json", report)
    print(report["finite"])
