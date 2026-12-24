"""Exploratory transfer near the threshold, separately from the primary protocol."""

import argparse
from fractions import Fraction as F
import hashlib
from pathlib import Path

from axiom_portable import verify as v
from .archive import compare, json_bytes, require
from .design import match, mix, metrics
from .run import binary, describe, read_records, table

PLAN = "51fc79a58c1187aee5c3b0b99cdfe910b2aad85337e9d14a3eb073b064b2734c"


def widen(band, delta):
    return max(0, band[0] - delta), min(v.GRID, band[1] + delta)


def minimum(q, a, b, x):
    """Minimum common grid widening compatible with x, allowing saturation."""

    def feasible(h):
        left, u = widen(a, h)
        r, s = widen(b, h)
        return x * left + (1 - x) * r <= q[1] and x * u + (1 - x) * s >= q[0]

    lo, hi = -1, v.GRID
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if feasible(mid):
            hi = mid
        else:
            lo = mid
    return hi


def study(records):
    pairs = match(records)
    for job in records:
        if job.path not in pairs:
            continue
        source = job.split(False)[1]
        selectors = job.selectors()
        for pct in (25, 45, 50, 55, 75):
            y, k = mix(source, selectors, pct)
            x = F(pct, 100)
            for arm, other in (("same", job), ("other", pairs[job.path])):
                cal = other.split(False)[0]
                i, j, m = cal
                _, reference = binary(y, job.n, cal)
                q, a, b = (
                    v.binary_band(count, n, F(1, 120)) for count, n in ((y, job.n), (i, m), (j, m))
                )
                require(v.binary_project(q, a, b, 0) == reference, "unwidened projection")
                needed = minimum(q, a, b, x)
                for pp in (0,) if arm == "same" else (0, 5, 10):
                    h = pp * v.GRID // 100
                    iv = v.binary_project(q, widen(a, h), widen(b, h), 0)
                    result = metrics(iv, x)
                    require(result["covered"] == (needed <= h), "sensitivity")
                    yield dict(
                        path=job.path,
                        calibration=other.path,
                        arm=arm,
                        radius_pp=pp,
                        x_percent=pct,
                        n=job.n,
                        y=y,
                        chosen_zero=k,
                        m=m,
                        a=i,
                        b=j,
                        needed_ticks=needed,
                        **result,
                    )


def summary(rows, expected=90):
    data = {}
    for arm, pp in (("same", 0), ("other", 0), ("other", 5), ("other", 10)):
        part = [r for r in rows if (r["arm"], r["radius_pp"]) == (arm, pp)]
        require(len(part) == expected, "incomplete exploratory group")
        # Reuse only the common interval metrics, without baseline fields.
        data[f"{arm}_{pp}"] = describe(part, interval_only=True)
    return dict(plan_sha256=PLAN, results=data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    require(
        hashlib.sha256(Path(__file__).with_name("TRANSFER.md").read_bytes()).hexdigest() == PLAN,
        "transfer plan digest",
    )
    rows = list(study(read_records()))
    totals = summary(rows)
    # Post hoc teaching example from a wrong transferred direction.
    witness = {}
    for row in rows:
        if (row["path"], row["x_percent"], row["radius_pp"]) != ("ibm_kingston/d9_r9/job_4", 45, 0):
            continue
        proof, _ = binary(row["y"], row["n"], (row["a"], row["b"], row["m"]))
        name = row["arm"]
        witness[name + "_counts.json"] = json_bytes(proof["counts"])
        witness[name + "_proof.json"] = json_bytes(proof)
    require(len(witness) == 4, "paired example")
    compare(
        {"sensitivity.csv": table(rows), "sensitivity.json": json_bytes(totals), **witness},
        args.write,
    )
    print(totals)


if __name__ == "__main__":
    main()
