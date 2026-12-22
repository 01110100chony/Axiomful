"""Separate violation study. Preserve marginal sampling but couple the three streams."""

from fractions import Fraction as F
from itertools import product, permutations
import json
from pathlib import Path
import sys

import numpy as np

from axiom_portable.verify import region_definition, require
from experiments.regions.exact import tables, weight, min_tail, invalid_selection


def study():
    # Uniform marginals keep every row permutation equally distributed.
    n = 30
    rows = list(tables(n, 4))
    y = np.array(rows)
    weights = np.array([weight(r, (1, 1, 1, 1)) for r in rows], dtype=np.int64)
    require(int(weights.sum()) == 4**n, "wrong mass")
    budget = F(1, 60)
    independent = F(invalid_selection()["fixed"])
    tails = [min_tail(n, k, 1, 4) for k in range(n + 1)]
    rare = np.array([p < budget / 24 for p in tails])
    priority = np.array([p < 3 * budget / 8 for p in tails])
    all_low = rare[y].any(axis=1)
    index = np.arange(len(y))

    def failed(stream, selected):
        return all_low | priority[stream[index, selected]]

    claims = []
    rotations = list(permutations(range(4)))
    for a, b in product(rotations, repeat=2):
        x, z = y[:, a], y[:, b]
        main = failed(y, np.abs(x - z).argmax(axis=1))
        first = failed(x, np.abs(y - z).argmax(axis=1))
        second = failed(z, np.abs(y - x).argmax(axis=1))
        claims.append((int(weights[main].sum()), int(weights[main | first | second].sum()), a, b))
    main, family, a, b = max(claims)
    # Recheck the maximizing design via the public assignment function and scalar fractions.
    check_main = check_family = 0
    for row, w in zip(rows, weights, strict=True):
        x, z = ([row[i] for i in order] for order in (a, b))
        counts = dict(y=list(row), cal=[list(pair) for pair in zip(x, z, strict=True)])
        focus = region_definition(counts, 1, "cross")["rows"]
        bad = [
            any(
                tails[k] < (3 * budget / 8 if i == j else budget / 24) for i, k in enumerate(stream)
            )
            for stream, j in zip((row, x, z), focus, strict=True)
        ]
        check_main += int(w) * bad[0]
        check_family += int(w) * any(bad)
    require((main, family) == (check_main, check_family), "assignment discrepancy")
    return dict(
        n=n,
        tables=len(rows),
        couplings=len(claims),
        stream_budget=str(budget),
        independent_main_miss=str(independent),
        min_main_miss=str(F(min(claims)[0], 4**n)),
        max_main_miss=str(F(main, 4**n)),
        maximizing_orders=[a, b],
        family_miss_at_max=str(F(family, 4**n)),
        max_family_miss=str(F(max(q[1] for q in claims), 4**n)),
    )


if __name__ == "__main__":
    output = study()
    print(output)
    (Path(sys.argv[1]) / "dependence.json").write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf8"
    )
