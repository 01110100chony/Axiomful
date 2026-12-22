"""Portable non-target diagnostics for a verified 4-state symmetric cross plan."""

import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import runpy

V = runpy.run_path(str(Path(__file__).with_name("verify.py")))
require = V["require"]


def directions(cal):
    """Return oriented cofactor vectors or None for a singular system."""
    rows = []
    for j in range(4):
        minor = [r[:j] + r[j + 1 :] for r in cal]
        w = []
        for i in range(4):
            (a, b, c), (d, e, f), (g, h, k) = minor[:i] + minor[i + 1 :]
            w.append(
                (-1) ** (i + j) * (a * (e * k - f * h) - b * (d * k - f * g) + c * (d * h - e * g))
            )
        det = sum(z * r[j] for z, r in zip(w, cal, strict=True))
        if not det:
            return None
        rows.append(w if det > 0 else [-v for v in w])
    return rows


def estimate(c, row, t, ws):
    cal, y = c["cal"], c["y"]
    n = sum(y)
    r = [F(v, sum(col)) for v, col in zip(cal[row], zip(*cal), strict=True)]
    mu = sum(r[:3]) / 3
    residual = F(y[row], n) - t * r[3] - (1 - t) * mu
    if ws is None:
        return None, (1 - t) * mu, F(0), residual
    z = []
    for w, col in zip(ws, zip(*cal), strict=True):
        a = sum(v * m for v, m in zip(w, y))
        b = sum(v * m for v, m in zip(w, col))
        z.append(F(max(a, 0) * sum(col), n * b))
    x = [v / sum(z) for v in z]
    leak = sum(a * b for a, b in zip(x[:3], r[:3]))
    return x, leak, leak - (1 - x[3]) * mu, residual


def extremum(w, lo, hi, total, upper):
    """Linear objective on a box intersecting a simplex."""
    left = total - sum(lo)
    require(left >= 0 and all(a <= b for a, b in zip(lo, hi, strict=True)), "empty box")
    result = sum(a * b for a, b in zip(w, lo, strict=True))
    for j in sorted(range(len(w)), key=w.__getitem__, reverse=upper):
        step = min(left, hi[j] - lo[j])
        result += w[j] * step
        left -= step
        if not left:
            break
    require(left == 0, "empty intersection")
    return result


def mass_box(p, ws):
    first = p["initial"]
    grid = first["grid"]
    lower, upper = [0] * 4, [grid] * 4
    a, b = map(F, p["request"]["numerical"]["outer"])
    lower[3], upper[3] = int(a * grid), -((-b * grid) // 1)
    if ws:
        cols = list(zip(zip(*first["R"][0]), zip(*first["R"][1]), strict=True))
        for j, w in enumerate(ws):
            lows = [extremum(w, *col, grid, False) for col in cols]
            highs = [extremum(w, *col, grid, True) for col in cols]
            other_min = min(lows[:j] + lows[j + 1 :])
            other_max = max(highs[:j] + highs[j + 1 :])
            if highs[j] > other_max:
                q = extremum(w, *first["q"], grid, False)
                lower[j] = max(lower[j], grid * (q - other_max) // (highs[j] - other_max))
            if lows[j] > other_min:
                q = extremum(w, *first["q"], grid, True)
                upper[j] = min(upper[j], -((grid * (other_min - q)) // (lows[j] - other_min)))
    return lower, upper


def envelope(p, row, ws):
    first = p["initial"]
    g = first["grid"]
    lo, hi = mass_box(p, ws)
    a, b = lo[3], hi[3]
    left, right = [r[row] for r in first["R"]]
    q0, q1 = [q[row] for q in first["q"]]
    # Both the direct nuisance sum and the observed-row identity must hold.
    low = max(extremum(left[:3] + [0], lo, hi, g, False), q0 * g - b * right[3])
    high = min(extremum(right[:3] + [0], lo, hi, g, True), q1 * g - a * left[3])
    mu0, mu1 = sum(left[:3]), sum(right[:3])
    dl = 3 * q0 * g - max(3 * z * right[3] + (g - z) * mu1 for z in (a, b))
    dh = 3 * q1 * g - min(3 * z * left[3] + (g - z) * mu0 for z in (a, b))
    costs = [[3 * v - sum(c) for v in c] + [0] for c in product(*zip(left[:3], right[:3]))]
    dl = max(dl, min(extremum(w, lo, hi, g, False) for w in costs))
    dh = min(dh, max(extremum(w, lo, hi, g, True) for w in costs))
    require(low <= high and dl <= dh, "inconsistent non-target bounds")
    return [F(low, g * g), F(high, g * g)], [F(dl, 3 * g * g), F(dh, 3 * g * g)]


def diagnostic(p):
    first = p["initial"]
    row = first["region"]["rows"][0]
    c = first["counts"]
    ws = directions(c["cal"])
    x, leak, shift, residual = estimate(c, row, F(p["threshold"]), ws)
    L, D = envelope(p, row, ws)
    return dict(
        row=row,
        masses=list(map(str, x)) if x else None,
        leakage=str(leak),
        shift=str(shift),
        residual=str(residual),
        leakage_bounds=list(map(str, L)),
        shift_bounds=list(map(str, D)),
        sign="positive" if D[0] > 0 else "negative" if D[1] < 0 else "unresolved",
    )


def inspect(p, counts):
    require(p["version"] == "axiom/triage-1", "expected a symmetric triage plan")
    V["verify_plan"](p, counts)
    first = p["initial"]
    require(
        first.get("region", {}).get("mode") == "cross"
        and V["dimensions"](counts) == (4, 4)
        and first["target"] == 3,
        "expected four states, target 3 and cross region",
    )
    d = diagnostic(p)

    def readable(key):
        a, b = map(F, d[key + "_bounds"])
        return dict(
            estimate=round(100 * float(F(d[key])), 4),
            outward=[(a * 10**6 // 1) / 10000, -((-b * 10**6) // 1) / 10000],
        )

    return dict(
        percentage_points={k: readable(k) for k in ("leakage", "shift")},
        plan_sha256=V["digest"](p),
        action=p["request"]["action"],
        **d,
        baseline_alpha=first["alpha"],
        singular=d["masses"] is None,
        scope="Selected row. Bounds cover the non-target contribution and its shift from equal shares on the baseline box event.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--counts", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(V["load"](args.plan), V["load"](args.counts)), indent=2))
    except (KeyError, TypeError, ValueError, IndexError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
