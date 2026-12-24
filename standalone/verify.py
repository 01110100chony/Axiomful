"""Portable AXIOM v1 checker. Copy this single file and run Python -I -S."""

import argparse
import hashlib
import json
import re
import sys
from fractions import Fraction
from decimal import Context, Decimal, localcontext, ROUND_HALF_EVEN
from functools import lru_cache
from math import comb, isqrt
from pathlib import Path

GRID = 10**10
MAX_BYTES = 256 * 1024
MAX_COUNT = 32768
MAX_DIM = 8


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, upper, name, lower=0):
    require(type(value) is int and lower <= value <= upper, f"invalid {name}")
    return value


def vector(obj, length, name):
    require(type(obj) is list and len(obj) == length, f"invalid {name} length")
    return obj


def fields(obj, names):
    require(type(obj) is dict and obj.keys() == set(names.split()), f"expected fields {names}")


def ratio(pair):
    a, b = vector(pair, 2, "rational")
    return Fraction(integer(a, 2**128, "numerator"), integer(b, 2**128, "denominator", 1))


def decimal(text):
    require(
        type(text) is str and re.fullmatch(r"(?:0|1)(?:\.[0-9]{1,80})?", text),
        "expected decimal probability in [0,1]",
    )
    x = Fraction(text)
    require(x <= 1, "probability above one")
    return x


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate key")
    return obj


def invalid_number(token):
    raise ValueError("expected JSON integers only")


def load(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "file too large")
    return json.loads(
        data.decode("utf8"),
        object_pairs_hook=unique,
        parse_float=invalid_number,
        parse_constant=invalid_number,
    )


def digest(counts):
    return hashlib.sha256(
        json.dumps(counts, sort_keys=True, separators=(",", ":")).encode("utf8")
    ).hexdigest()


def dimensions(counts):
    fields(counts, "cal y")
    y, cal = counts["y"], counts["cal"]
    require(type(y) is list and 2 <= len(y) <= MAX_DIM, "invalid outcomes")
    m = len(y)
    vector(cal, m, "cal")
    require(type(cal[0]) is list and 2 <= len(cal[0]) <= MAX_DIM, "invalid states")
    n = len(cal[0])
    for row in cal:
        vector(row, n, "cal row")
    for sample in (y, *zip(*cal)):
        integer(sum(integer(k, MAX_COUNT, "count") for k in sample), MAX_COUNT, "total", 1)
    return m, n


def exact_tail(k, n, a, rate):
    # Rare ambiguity at equality. Sum the shorter side in units of GRID**(-n).
    if k <= n - k + 1:
        return 1 - _sum(n - k + 1, n, GRID - a) <= rate
    return _sum(k, n, a) <= rate


def _sum(k, n, a):
    b = GRID - a
    term = comb(n, k) * a**k * b ** (n - k)
    total = term
    for j in range(k, n):
        term = term * (n - j) * a // ((j + 1) * b)
        total += term
    return Fraction(total, GRID**n)


@lru_cache(maxsize=32768)
def tail_ok(k, n, a, rate):
    """Check P_a(X>=k) <= rate, with the CP endpoint convention at k=0."""
    if a == 0:
        return True
    if k == 0 or a == GRID:
        return False
    # Normalize the binomial mode to 2**112. Bound both sums by directed
    # integer recurrence. Moving away from the mode, weights never increase.
    b = GRID - a
    mode = (n + 1) * a // GRID
    scale = 1 << 112
    total_lo = total_hi = scale
    tail_lo = tail_hi = scale if mode >= k else 0
    for step, count, num, den in ((1, n - mode, a, b), (-1, mode, b, a)):
        lo = hi = scale
        for r in range(1, count + 1):
            t = (count - r + 1) * num
            s = (n - count + r) * den
            lo = lo * t // s
            hi = (hi * t + s - 1) // s
            total_lo += lo
            total_hi += hi
            if mode + step * r >= k:
                tail_lo += lo
                tail_hi += hi
            if hi <= 1 << 24:
                remainder = (count - r) * hi
                total_hi += remainder
                tail_hi += remainder
                break
    if tail_hi * rate.denominator <= total_lo * rate.numerator:
        return True
    if tail_lo * rate.denominator > total_hi * rate.numerator:
        return False
    return exact_tail(k, n, a, rate)


def check_box(k, total, low, high, rate):
    integer(low, GRID, "box lower")
    integer(high, GRID, "box upper", low)
    require(
        tail_ok(k, total, low, rate) and tail_ok(total - k, total, GRID - high, rate),
        "binomial box too narrow",
    )


def region_definition(counts, target, mode, focus_row=None):
    """Select each stream's row without looking at that stream's observations."""
    require(mode in ("uniform", "focus", "cross"), "unsupported confidence region")
    require(mode == "focus" or focus_row is None, "focus row requires focus region")
    if mode == "uniform":
        return None
    m, n = dimensions(counts)
    integer(target, n - 1, "target")
    if mode == "focus":
        return dict(mode=mode, rows=[integer(focus_row, m - 1, "focus row")] * (n + 1))

    def probabilities(col):
        total = sum(col)
        return [Fraction(k, total) for k in col]

    def contrast(a, b):
        return max(range(m), key=lambda i: abs(a[i] - b[i]))

    q = probabilities(counts["y"])
    cols = [probabilities(col) for col in zip(*counts["cal"])]
    selected = cols[target]
    others = [sum(col[i] for j, col in enumerate(cols) if j != target) / (n - 1) for i in range(m)]
    rows = [contrast(selected, others)] + [contrast(selected, q)] * n
    rows[target + 1] = contrast(q, others)
    return dict(mode=mode, rows=rows)


def validate_region(region, counts, target, frozen):
    fields(region, "mode rows")
    m, n = dimensions(counts)
    rows = vector(region["rows"], n + 1, "region rows")
    for i in rows:
        integer(i, m - 1, "region row")
    require(region["mode"] in ("focus", "cross"), "unsupported region mode")
    expected = (
        frozen
        if frozen is not None
        else region_definition(
            counts, target, region["mode"], rows[0] if region["mode"] == "focus" else None
        )
    )
    require(region == expected, "wrong or changed confidence region")


def check_primal(data, m, n, rate):
    low, high = vector(data["R"], 2, "R")
    left, right = vector(data["q"], 2, "q")
    z = data["witness"]
    for mat in (low, high, z):
        for row in vector(mat, m, "matrix"):
            vector(row, n, "matrix row")
    for v in (left, right):
        vector(v, m, "q row")
    for row in z:
        for v in row:
            integer(v, 10**15, "witness mass")
    x = list(map(sum, zip(*z)))
    mass = integer(sum(x), 10**15, "witness total", 1)
    y, cal = data["counts"]["y"], data["counts"]["cal"]
    totals = list(map(sum, zip(*cal)))
    rows = data["region"]["rows"] if "region" in data else None
    if rows is not None:
        main_rate, other_rate = 3 * m * rate / 4, m * rate / (4 * (m - 1))
    for i in range(m):
        qrate = rate if rows is None else (main_rate if i == rows[0] else other_rate)
        check_box(y[i], sum(y), left[i], right[i], qrate)
        require(
            left[i] * mass <= GRID * sum(z[i]) <= right[i] * mass, "infeasible measured marginal"
        )
        for j in range(n):
            lower, upper = low[i][j], high[i][j]
            rrate = rate if rows is None else (main_rate if i == rows[j + 1] else other_rate)
            check_box(cal[i][j], totals[j], lower, upper, rrate)
            require(lower * x[j] <= GRID * z[i][j] <= upper * x[j], "infeasible response")
    # Even unused columns must admit a stochastic response.
    for lower, upper in zip(zip(*low), zip(*high)):
        require(sum(lower) <= GRID <= sum(upper), "empty response column")


def bound(data, m, n, sign, multipliers):
    size = m * n
    a = [ratio(v) for v in vector(multipliers, 2 * (size + m), "dual")]
    low, high = data["R"]
    left, right = data["q"]
    values = []
    for j in range(n):
        shift = (
            sum(a[i * n + j] * low[i][j] - a[size + i * n + j] * high[i][j] for i in range(m))
            / GRID
        )
        for i in range(m):
            t = i * n + j
            values.append(
                sign * int(j == data["target"])
                + shift
                - a[t]
                + a[size + t]
                - a[2 * size + i]
                + a[2 * size + m + i]
            )
    offset = (
        sum(a[2 * size + i] * left[i] - a[2 * size + m + i] * right[i] for i in range(m)) / GRID
    )
    return min(values) + offset


def _verify(data, external=None, *, prefix=False, frozen=None):
    regional = type(data) is dict and "region" in data
    fields(
        data,
        "version counts sha256 target alpha grid design R q dual witness"
        + (" region" if regional else ""),
    )
    expected = "axiom/prefix-1" if prefix else "axiom/1"
    if regional:
        expected = "axiom/region-prefix-1" if prefix else "axiom/region-1"
    require(data["version"] == expected, "unsupported version")
    require(frozen is None or regional, "missing frozen region")
    integer(data["grid"], GRID, "grid", GRID)
    designs = ("two_prefix",) if prefix else ("fixed_multinomial", "fresh_after_pilot")
    require(data["design"] in designs, "unsupported design")
    counts = data["counts"]
    m, n = dimensions(counts)
    require(data["sha256"] == digest(counts), "counts hash mismatch")
    if external is not None:
        dimensions(external)
        require(counts == external, "external counts mismatch")
    integer(data["target"], n - 1, "target")
    if regional:
        require(data["design"] != "fresh_after_pilot", "region needs fixed streams")
        validate_region(data["region"], counts, data["target"], frozen)
    alpha = ratio(data["alpha"])
    require(Fraction(1, 10**9) <= alpha < 1, "invalid alpha")
    check_primal(data, m, n, alpha / (2 * (m * n + m)))
    plus, minus = vector(data["dual"], 2, "dual pair")
    lower = max(Fraction(0), bound(data, m, n, 1, plus))
    upper = min(Fraction(1), -bound(data, m, n, -1, minus))
    require(lower <= upper, "inconsistent bounds")
    return lower, upper


BINARY = "axiom/binary"


@lru_cache(maxsize=8192)
def lower_tick(k, n, rate):
    """Greatest passing grid tick for binary inference and selective audits."""
    if k == 0:
        return 0
    safe, unsafe = 0, GRID
    while unsafe - safe > 1:
        tick = (safe + unsafe) // 2
        if tail_ok(k, n, tick, rate):
            safe = tick
        else:
            unsafe = tick
    return safe


def binary_band(k, n, rate):
    return lower_tick(k, n, rate), GRID - lower_tick(n - k, n, rate)


def binary_project(q, a, b, target):
    """Sharp projection of three row-zero grid bands. No division by a fixed contrast."""
    left, right = Fraction(0), Fraction(1)
    # The possible mixture at x must overlap q. Keep both inequalities even
    # if the calibration bands overlap or the instrument reverses the labels.
    for slope, rhs in ((a[0] - b[0], q[1] - b[0]), (b[1] - a[1], b[1] - q[0])):
        if slope == 0:
            if rhs < 0:
                return None
        elif slope > 0:
            right = min(right, Fraction(rhs, slope))
        else:
            left = max(left, Fraction(rhs, slope))
    if right < left:
        return None
    return (1 - right, 1 - left) if target else (left, right)


def binary_bands(data):
    """Validate all shapes and both rows before using integer arithmetic."""
    lo, hi = vector(data["q"], 2, "q")
    low, high = vector(data["R"], 2, "R")
    for row in (lo, hi, *vector(low, 2, "R lower"), *vector(high, 2, "R upper")):
        for tick in vector(row, 2, "binary row"):
            integer(tick, GRID, "binary endpoint")
    bands = []
    for lower, upper in [(lo, hi), *zip(zip(*low), zip(*high))]:
        require(lower[1] == GRID - upper[0] and upper[1] == GRID - lower[0], "wrong complement")
        bands.append((lower[0], upper[0]))
    return bands


def verify_binary(data, external=None):
    fields(data, "version counts sha256 target alpha grid design R q")
    require(data["version"] == BINARY and data["design"] == "fixed_multinomial", "binary design")
    integer(data["grid"], GRID, "grid", GRID)
    target = integer(data["target"], 1, "target")
    counts = data["counts"]
    require(dimensions(counts) == (2, 2), "expected two outcomes and two states")
    require(data["sha256"] == digest(counts), "counts hash mismatch")
    if external is not None:
        dimensions(external)
        require(counts == external, "external counts mismatch")
    alpha = ratio(data["alpha"])
    require(Fraction(1, 10**9) <= alpha < 1, "invalid alpha")
    bands = binary_bands(data)
    rate = alpha / 6
    for (k, other), (lower, upper) in zip([counts["y"], *zip(*counts["cal"])], bands, strict=True):
        n = k + other
        check_box(k, n, lower, upper, rate)
        # Pin the canonical grid so the same counts cannot silently get wider bands.
        require(
            lower < GRID
            and upper > 0
            and not tail_ok(k, n, lower + 1, rate)
            and not tail_ok(other, n, GRID - upper + 1, rate),
            "noncanonical binary band",
        )
    interval = binary_project(*bands, target)
    require(interval is not None, "infeasible binary projection")
    return interval


def verify(data, external=None):
    """Fixed or fresh-pilot proof. Adaptive prefixes require their full envelope."""
    if type(data) is dict and data.get("version") == BINARY:
        return verify_binary(data, external)
    return _verify(data, external)


def decide(lower, upper, threshold):
    if lower > threshold:
        return "above"
    if upper <= threshold:
        return "at_or_below"
    return "inconclusive"


RATIO_TRIAGE = "axiom/triage-ratio-1"


def unit_cost(value, version):
    if version != RATIO_TRIAGE:
        return integer(value, MAX_COUNT, "calibration cost", 1)
    require(type(value) is str and 3 <= len(value) <= 32, "expected a price ratio")
    parts = value.split("/")
    require(
        len(parts) == 2 and all(t.isascii() and t.isdigit() for t in parts), "invalid price ratio"
    )
    a, b = map(int, parts)
    require(0 < a <= MAX_COUNT and 1 < b <= MAX_COUNT, "invalid price terms")
    cost = Fraction(a, b)
    require(str(cost) == value, "price ratio must be reduced and nonintegral")
    return cost


def menu(counts, budget, calibration_cost, cap=None, *, version=None):
    """Both possible sample sizes are fixed before the first draw."""
    _, n = dimensions(counts)
    integer(budget, MAX_COUNT, "budget", 1)
    calibration_cost = unit_cost(calibration_cost, version)
    cap = budget if cap is None else integer(cap, budget, "calibration cap", 1)
    each = cap // (calibration_cost * n)
    if version == RATIO_TRIAGE:
        require(each * n * calibration_cost == budget, "ratio triage requires exact full spending")
    require(each > 0, "budget cannot calibrate every state")
    require(sum(counts["y"]) + budget <= MAX_COUNT, "main prefix too large")
    require(
        all(sum(col) + each <= MAX_COUNT for col in zip(*counts["cal"])),
        "calibration prefix too large",
    )
    return each


def _contraction(total, extra):
    scale = 10**12
    return Fraction(scale - isqrt(scale**2 * total // (total + extra)), scale)


def _edge(k, total, low, high, minus, plus):
    frequency = Fraction(k, total)
    return minus * (frequency - Fraction(low, GRID)) + plus * (Fraction(high, GRID) - frequency)


def allocation(cert, limits, points, threshold, budget, cost, cap=None):
    """Pure integer/rational policy, called only after validating the initial proof."""
    counts = cert["counts"]
    each = menu(counts, budget, cost, cap)
    m, n = dimensions(counts)
    y, cal = counts["y"], counts["cal"]
    totals = list(map(sum, zip(*cal)))
    rate = ratio(cert["alpha"]) / (2 * (m * n + m))
    masses = []
    for z in vector(points, 2, "endpoint witnesses"):
        check_primal(dict(cert, witness=z), m, n, rate)
        total = sum(map(sum, z))
        masses.append([Fraction(sum(col), total) for col in zip(*z)])
    j = cert["target"]
    a, b = masses[0][j], masses[1][j]
    lo, hi = limits
    require(lo <= a <= b <= hi, "invalid inner interval")
    gap = (a - lo) + (hi - b)
    main = sum(y)
    gain_m = gain_c = 0
    endpoint = "none"
    if decide(lo, hi, threshold) != "inconclusive":
        action, reason = "stop", "decisive"
    else:
        side = int(hi - threshold <= threshold - lo)
        endpoint = ("lower", "upper")[side]
        lam = list(map(ratio, cert["dual"][side]))
        low, high = cert["R"]
        left, right = cert["q"]
        size = m * n
        score_m = _contraction(main, budget) * sum(
            _edge(y[i], main, left[i], right[i], lam[2 * size + i], lam[2 * size + m + i])
            for i in range(m)
        )
        score_c = sum(
            masses[side][j]
            * _contraction(totals[j], each)
            * sum(
                _edge(
                    cal[i][j],
                    totals[j],
                    low[i][j],
                    high[i][j],
                    lam[i * n + j],
                    lam[size + i * n + j],
                )
                for i in range(m)
            )
            for j in range(n)
        )
        gain_m = score_m * 10**15 // 1
        gain_c = score_c * 10**15 // 1
        if gap > Fraction(1, 10000) or gain_m == gain_c:
            reason = "loose_witness" if gap > Fraction(1, 10000) else "tie"
            action = "measure" if main <= cost * sum(totals) else "calibrate"
        else:
            reason = "sensitivity"
            action = "measure" if gain_m > gain_c else "calibrate"
    add_m = budget if action == "measure" else 0
    add_c = each if action == "calibrate" else 0
    spend = add_m + n * add_c * cost
    return dict(
        action=action,
        reason=reason,
        endpoint=endpoint,
        measure_score=gain_m,
        calibrate_score=gain_c,
        main_draws=add_m,
        per_state=add_c,
        spend=spend,
        unspent=budget - spend,
    )


PLAN_VERSIONS = ("axiom/plan-1", "axiom/plan-weighted-1")
RESOLUTION_VERSIONS = ("axiom/resolution-1", "axiom/resolution-weighted-1")
CONTRAST_VERSIONS = ("axiom/contrast-1", "axiom/contrast-weighted-1")
TRIAGE_VERSIONS = ("axiom/triage-1", "axiom/triage-weighted-1", RATIO_TRIAGE)
ADJUSTED_VERSIONS = ("axiom/adjusted-1", "axiom/adjusted-weighted-1")
POLICIES = {
    "sensitivity": PLAN_VERSIONS,
    "resolution": RESOLUTION_VERSIONS,
    "contrast": CONTRAST_VERSIONS,
    "triage": TRIAGE_VERSIONS,
    "adjusted": ADJUSTED_VERSIONS,
}
ALL_PLANS = tuple(v for versions in POLICIES.values() for v in versions)
WEIGHTED_PLANS = tuple(versions[1] for versions in POLICIES.values())
PROB_SCALE = 10**12


def branch_rates(counts, alpha, cost, version):
    """Compute both allocations from design totals, never from cell frequencies."""
    require(version in ALL_PLANS, "unsupported plan")
    cost = unit_cost(cost, version)
    main = sum(counts["y"])
    cal = cost * sum(map(sum, counts["cal"]))
    weight = Fraction(1, 2)
    if version in WEIGHTED_PLANS and 2 * min(main, cal) <= max(main, cal):
        weight = Fraction(49 if main < cal else 1, 50)
    rates = {"measure": alpha * weight, "calibrate": alpha * (1 - weight)}
    require(
        all(Fraction(1, 10**9) <= v < 1 and v.denominator <= 2**128 for v in rates.values()),
        "unsupported prefix alpha",
    )
    return rates


def contrast_scores(cal, main, target, threshold, budget, each):
    """Estimate radius contractions from calibration frequencies alone."""
    totals = list(map(sum, zip(*cal)))
    n = len(totals)
    weights = [(1 - threshold) / (n - 1)] * n
    weights[target] = threshold
    p = [[Fraction(2 * k + 1, 2 * s + 2) for k, s in zip(row, totals, strict=True)] for row in cal]

    def separation(i):
        return abs(n * p[i][target] - sum(p[i]))  # common factor n-1

    def radius(prob, s, extra):
        variance = prob * (1 - prob) / s
        root = isqrt(PROB_SCALE**2 * variance.numerator // variance.denominator)
        return _contraction(s, extra) * Fraction(root, PROB_SCALE)

    row = max(range(len(p)), key=separation)
    q = sum(w * v for w, v in zip(weights, p[row]))
    gain_m = radius(q, main, budget)
    gain_c = sum(w * radius(v, s, each) for w, v, s in zip(weights, p[row], totals))
    return row, gain_m, gain_c


def contrast_request(initial, limits, threshold, budget, cost):
    counts = initial["counts"]
    each = menu(counts, budget, cost)
    cal, main = counts["cal"], sum(counts["y"])
    row = None
    gain_m = gain_c = Fraction(0)
    action, reason = "stop", "decisive"
    if decide(*limits, threshold) == "inconclusive":
        row, gain_m, gain_c = contrast_scores(cal, main, initial["target"], threshold, budget, each)
        if gain_m == gain_c:
            action = "measure" if main <= cost * sum(map(sum, cal)) else "calibrate"
            reason = "tie"
        else:
            action = "measure" if gain_m > gain_c else "calibrate"
            reason = "contrast"
    draws = budget if action == "measure" else 0
    per = each if action == "calibrate" else 0
    spend = draws + len(cal[0]) * cost * per
    return dict(
        action=action,
        reason=reason,
        row=row,
        measure_score=list(gain_m.as_integer_ratio()),
        calibrate_score=list(gain_c.as_integer_ratio()),
        main_draws=draws,
        per_state=per,
        spend=spend,
        unspent=budget - spend,
    )


def projected_block(sample, extra):
    """Deterministic largest-remainder projection from smoothed frequencies."""
    weights = [2 * x + 1 for x in sample]
    div = sum(weights)
    shares = [divmod(x * extra, div) for x in weights]
    sizes = [a for a, b in shares]
    for i in sorted(range(len(sample)), key=lambda i: -shares[i][1])[: extra - sum(sizes)]:
        sizes[i] += 1
    return [v + k for v, k in zip(sample, sizes)]


def project_counts(counts, action, budget, each):
    if action == "measure":
        return dict(y=projected_block(counts["y"], budget), cal=counts["cal"])
    require(action == "calibrate", "unknown projection")
    cols = [projected_block(col, each) for col in zip(*counts["cal"])]
    return dict(y=counts["y"], cal=list(map(list, zip(*cols))))


def shift_moments(sample, projected, gradient):
    """Conditional mean correction and variance of g' (future frequency - projection)."""
    s = sum(sample)
    final = sum(projected)
    r = final - s
    concentration = Fraction(2 * s + len(sample), 2)
    p = [Fraction(2 * x + 1, 2 * s + len(sample)) for x in sample]
    avg = sum(x * g for x, g in zip(p, gradient))
    correction = (
        r * avg - sum((b - a) * g for a, b, g in zip(sample, projected, gradient))
    ) / final
    variance = sum(x * (g - avg) ** 2 for x, g in zip(p, gradient))
    return correction, variance * r * (concentration + r) / ((concentration + 1) * final**2)


def normal_ticks(distance, variance, inclusive):
    """Approximate Phi(distance / sd) on a deterministic grid. Exact point-mass convention."""
    if not variance:
        return PROB_SCALE * int(distance > 0 or (inclusive and distance == 0))
    if distance**2 >= 81 * variance:
        return PROB_SCALE * int(distance > 0)
    with localcontext(Context(prec=60, rounding=ROUND_HALF_EVEN)):
        z = (Decimal(distance.numerator) / distance.denominator) / (
            Decimal(variance.numerator) / variance.denominator
        ).sqrt()
        z2 = z * z
        term = total = Decimal(1)
        # Integral of the standard normal density from zero to z.
        for j in range(1, 161):
            term = term * z2 / (2 * j + 1)
            total += term
            if term < Decimal("1e-50"):
                break
        density = Decimal("0.39894228040143267793994605993438186847585863116493") * (-z2 / 2).exp()
        return int(((Decimal("0.5") + z * density * total) * PROB_SCALE).to_integral_value())


def margin_gradient(dual, m, masses, column=None):
    """Derivative for a common shift of both bounds of each category."""
    n = len(masses)
    size = m * n
    if column is None:
        return [dual[2 * size + i] - dual[2 * size + m + i] for i in range(m)]
    return [masses[column] * (dual[i * n + column] - dual[size + i * n + column]) for i in range(m)]


def forecast_details(initial, bundle, action, target, rate, threshold, expected, region=None):
    fields(bundle, "projection points")
    cert = bundle["projection"]
    require(
        type(cert) is dict
        and cert.get("version") == ("axiom/region-projection-1" if region else "axiom/projection-1")
        and cert.get("region") == region
        and cert.get("design") == "hypothetical",
        "wrong forecast tag",
    )
    limits = _verify(
        dict(
            cert,
            version="axiom/region-prefix-1" if region else "axiom/prefix-1",
            design="two_prefix",
        ),
        expected,
        prefix=True,
        frozen=region,
    )
    require(
        cert["target"] == target and ratio(cert["alpha"]) == rate, "wrong projection parameters"
    )
    m, n = dimensions(initial)
    values = []
    ticks = []
    for side, z in enumerate(vector(bundle["points"], 2, "projected points")):
        check_primal(dict(cert, witness=z), m, n, rate / (2 * (m * n + m)))
        total = sum(map(sum, z))
        masses = [Fraction(sum(col), total) for col in zip(*z)]
        values.append(masses[target])
        dual = list(map(ratio, cert["dual"][side]))
        # Work in signed margins L-t and t-U. Both use the lower-bound dual directly.
        margin = limits[0] - threshold if side == 0 else threshold - limits[1]
        var = Fraction(0)
        if action == "measure":
            gradient = margin_gradient(dual, m, masses)
            delta, var = shift_moments(initial["y"], expected["y"], gradient)
            margin += delta
        else:
            for j, (col, new) in enumerate(zip(zip(*initial["cal"]), zip(*expected["cal"]))):
                gradient = margin_gradient(dual, m, masses, j)
                delta, v = shift_moments(col, new, gradient)
                margin += delta
                var += v
        ticks.append(normal_ticks(margin, var, side == 1))
    require(limits[0] <= values[0] <= values[1] <= limits[1], "invalid forecast points")
    return min(PROB_SCALE, sum(ticks)), limits[1] - limits[0]


def forecast_ticks(initial, bundle, action, target, rate, threshold, expected, region=None):
    return forecast_details(initial, bundle, action, target, rate, threshold, expected, region)[0]


def rank_forecasts(scores, prices, rates, counts, cost, per_cost=True):
    main = sum(counts["y"])
    balance = "measure" if main <= cost * sum(map(sum, counts["cal"])) else "calibrate"

    def priority(a):
        return (
            Fraction(scores[a], prices[a] if per_cost else 1),
            -prices[a],
            rates[a],
            a == balance,
        )

    return max(("measure", "calibrate"), key=priority)


def _projected_scores(counts, target, t, forecasts, rates, budget, each, cost, region):
    """Check both hypothetical blocks and score an already pending choice."""
    fields(forecasts, "measure calibrate")
    prices = {"measure": budget, "calibrate": each * len(counts["cal"][0]) * cost}
    scores, widths = {}, {}
    for name, rate in rates.items():
        expected = project_counts(counts, name, budget, each)
        scores[name], widths[name] = forecast_details(
            counts, forecasts[name], name, target, rate, t, expected, region
        )
    return scores, rank_forecasts(scores, prices, rates, counts, cost), widths


def score_continuation(counts, target, t, forecasts, rates, budget, each, cost, region=None):
    return _projected_scores(counts, target, t, forecasts, rates, budget, each, cost, region)[:2]


def adjusted_choice(scores, widths, limits, reference):
    """Frozen development rule for equal-cost blocks. Score is not a probability."""
    size = limits[1] - limits[0]
    require(size > 0, "zero initial width")
    m, c = scores["measure"], scores["calibrate"]
    w = round(PROB_SCALE * (widths["calibrate"] - widths["measure"]) / size)
    score = 20 * (m - c) + 40 * w - 2 * (m + c - PROB_SCALE)
    return ("measure" if score >= 0 else "calibrate"), dict(
        reference_action=reference, relative_width_ticks=w, signed_score=score
    )


def resolution_request(plan, limits):
    first = plan["initial"]
    counts = first["counts"]
    cost, budget = plan["calibration_cost"], plan["budget"]
    cap = integer(
        plan["calibration_cap"], integer(budget, MAX_COUNT, "budget", 1), "calibration cap", 1
    )
    each = menu(counts, budget, cost, cap, version=plan["version"])
    alpha = ratio(plan["alpha"])
    rates = branch_rates(counts, alpha, cost, plan["version"])
    cost = unit_cost(cost, plan["version"])
    require(alpha < 1 and ratio(first["alpha"]) == min(rates.values()), "wrong initial alpha")
    t = decimal(plan["threshold"])
    n = len(counts["cal"][0])
    prices = {"measure": budget, "calibrate": int(each * n * cost)}
    adjusted = plan["version"] in ADJUSTED_VERSIONS
    if adjusted:
        require(first.get("region", {}).get("mode") == "cross", "adjusted requires cross region")
        require(prices["measure"] == prices["calibrate"], "adjusted requires equal block spending")
    scores = {}
    if decide(*limits, t) != "inconclusive":
        fields(plan["forecasts"], "")
        action = "stop"
    else:
        scores, action, widths = _projected_scores(
            counts,
            first["target"],
            t,
            plan["forecasts"],
            rates,
            budget,
            each,
            cost,
            first.get("region"),
        )
        if adjusted:
            action, detail = adjusted_choice(scores, widths, limits, action)
    spend = prices.get(action, 0)
    request = dict(
        action=action,
        reason="decisive" if not scores else "resolution_per_cost",
        resolution_ticks=scores,
        probability_scale=PROB_SCALE,
        prices=prices,
        main_draws=budget if action == "measure" else 0,
        per_state=each if action == "calibrate" else 0,
        spend=spend,
        unspent=budget - spend,
    )
    if adjusted and scores:
        request.update(reason="adjusted_forecast", adjustment=detail)
    return request


def verify_resolution(plan, external=None):
    fields(
        plan,
        "version initial forecasts alpha threshold budget calibration_cost calibration_cap request",
    )
    limits = _verify(plan["initial"], external, prefix=True)
    require("region" not in plan["initial"], "region requires triage")
    require(
        digest(resolution_request(plan, limits)) == digest(plan["request"]),
        "forecast action mismatch",
    )
    return limits


def refinement_gate(first, limits, points, t):
    """The only side that could still decide on the very same confidence boxes."""
    m, n = dimensions(first["counts"])
    rate = ratio(first["alpha"]) / (2 * (m * n + m))
    masses = []
    for z in vector(points, 2, "endpoint witnesses"):
        check_primal(dict(first, witness=z), m, n, rate)
        masses.append(Fraction(sum(row[first["target"]] for row in z), sum(map(sum, z))))
    a, b = masses
    lo, hi = limits
    require(lo <= a <= b <= hi, "invalid inner interval")
    if decide(lo, hi, t) != "inconclusive":
        gate = "decisive"
    elif a <= t < b:
        gate = "straddles"
    else:
        gate = "lower" if t < a else "upper"
    return dict(
        gate=gate, inner=[str(a), str(b)], outer=[str(lo), str(hi)], gap=str((a - lo) + (hi - b))
    )


def refined_limits(first, limits, diagnostic, candidate):
    """Only a multiplier vector may change. Intersect two valid outer bounds."""
    gate = diagnostic["gate"]
    if gate in ("decisive", "straddles"):
        require(candidate is None, "unexpected refinement")
        return limits
    m, n = dimensions(first["counts"])
    lo, hi = limits
    if gate == "lower":
        lo = max(lo, bound(first, m, n, 1, candidate))
    else:
        hi = min(hi, -bound(first, m, n, -1, candidate))
    a, b = map(Fraction, diagnostic["inner"])
    require(lo <= a <= b <= hi, "inconsistent refinement")
    return lo, hi


def triage_request(plan, limits, diagnostic):
    request = resolution_request(plan, limits)
    attempted = diagnostic["gate"] in ("lower", "upper")
    if attempted and request["action"] == "stop":
        request.update(action="refine", reason="decisive_after_refinement")
    request["numerical"] = dict(**diagnostic, attempted=attempted, after=list(map(str, limits)))
    return request


def verify_triage(plan, external=None):
    fields(
        plan,
        "version initial points candidate forecasts alpha threshold budget "
        "calibration_cost calibration_cap request",
    )
    first = plan["initial"]
    before = _verify(first, external, prefix=True)
    diagnostic = refinement_gate(first, before, plan["points"], decimal(plan["threshold"]))
    limits = refined_limits(first, before, diagnostic, plan["candidate"])
    require(
        digest(triage_request(plan, limits, diagnostic)) == digest(plan["request"]),
        "triage action mismatch",
    )
    return limits


def verify_plan(plan, external=None):
    if type(plan) is dict and plan.get("version") in TRIAGE_VERSIONS + ADJUSTED_VERSIONS:
        return verify_triage(plan, external)
    if type(plan) is dict and plan.get("version") in RESOLUTION_VERSIONS:
        return verify_resolution(plan, external)
    contrast = type(plan) is dict and plan.get("version") in CONTRAST_VERSIONS
    fields(
        plan,
        "version initial alpha threshold budget calibration_cost request"
        + ("" if contrast else " points"),
    )
    first = plan["initial"]
    limits = _verify(first, external, prefix=True)
    require("region" not in first, "region requires triage")
    alpha = ratio(plan["alpha"])
    rates = branch_rates(first["counts"], alpha, plan["calibration_cost"], plan["version"])
    require(alpha < 1 and min(rates.values()) == ratio(first["alpha"]), "wrong simultaneous alpha")
    args = decimal(plan["threshold"]), plan["budget"], plan["calibration_cost"]
    request = (
        contrast_request(first, limits, *args)
        if contrast
        else allocation(first, limits, plan["points"], *args)
    )
    require(digest(request) == digest(plan["request"]), "plan does not match policy")
    return limits


def check_extension(plan, counts):
    first = plan["initial"]["counts"]
    req = plan["request"]
    require(req["action"] in ("measure", "calibrate"), "already decided at baseline")
    require(dimensions(first) == dimensions(counts), "extension shape mismatch")
    for old, new, extra in [
        (first["y"], counts["y"], req["main_draws"]),
        *[(x, y, req["per_state"]) for x, y in zip(zip(*first["cal"]), zip(*counts["cal"]))],
    ]:
        require(
            sum(new) - sum(old) == extra and all(v >= u for u, v in zip(old, new)),
            "wrong stream, size or prefix",
        )


def verify_adaptive(data, external=None, pinned=None, initial=None, increment=None):
    fields(data, "version plan plan_sha256 final")
    require(data["version"] == "axiom/adaptive-1", "unsupported adaptive certificate")
    plan = data["plan"]
    verify_plan(plan, initial)
    require(digest(plan) == data["plan_sha256"], "wrong plan digest")
    if pinned is not None:
        require(digest(pinned) == data["plan_sha256"], "external plan mismatch")
    final = data["final"]
    region = plan["initial"].get("region")
    limits = _verify(final, external, prefix=True, frozen=region)
    require(final.get("region") == region, "changed confidence region")
    rates = branch_rates(
        plan["initial"]["counts"], ratio(plan["alpha"]), plan["calibration_cost"], plan["version"]
    )
    check_extension(plan, final["counts"])
    require(
        final["target"] == plan["initial"]["target"]
        and ratio(final["alpha"]) == rates[plan["request"]["action"]],
        "analysis changed",
    )
    if increment is not None:
        start, end = plan["initial"]["counts"], final["counts"]

        def difference(a, b):
            return [v - u for u, v in zip(a, b, strict=True)]

        if plan["request"]["action"] == "measure":
            expected = {"y": difference(start["y"], end["y"])}
        else:
            expected = {
                "cal": [difference(a, b) for a, b in zip(start["cal"], end["cal"], strict=True)]
            }
        require(digest(expected) == digest(increment), "external increment mismatch")
    return limits


def display(value, upper=False):
    units = -((-value) * 10**6 // 1) if upper else value * 10**6 // 1
    return f"{units // 10**6}.{units % 10**6:06d}"


def inspect_proof(data, *, counts=None, threshold=None, pinned=None, initial=None, increment=None):
    """Check and describe any public proof format, including a pending plan."""
    require(type(data) is dict, "expected a JSON object")
    version = data.get("version")
    plan = None
    proof = data
    if version == "axiom/adaptive-1":
        lower, upper = verify_adaptive(data, counts, pinned, initial, increment)
        plan, proof = data["plan"], data["final"]
    else:
        require(pinned is initial is increment is None, "expected a terminal adaptive proof")
        if version in ALL_PLANS:
            lower, upper = verify_plan(data, counts)
            plan, proof = data, data["initial"]
        else:
            lower, upper = verify(data, counts)
    output = dict(
        verified=True,
        feasible=True,
        target=proof["target"],
        alpha=proof["alpha"],
        design=proof["design"],
        counts_matched=counts is not None,
        sha256=proof["sha256"],
        lower=str(lower),
        upper=str(upper),
        outward=[display(lower), display(upper, True)],
    )
    if version == BINARY:
        output["method"] = "binary"
    if "region" in proof:
        output.update(
            region=proof["region"], independent_streams_required=proof["region"]["mode"] == "cross"
        )
    if plan is not None:
        require(
            threshold is None or decimal(threshold) == decimal(plan["threshold"]),
            "threshold changed",
        )
        threshold = plan["threshold"]
        terminal = version == "axiom/adaptive-1" or plan["request"]["action"] in ("stop", "refine")
        output.update(
            alpha=plan["alpha"],
            policy_status="experimental",
            branch_alpha={
                name: list(value.as_integer_ratio())
                for name, value in branch_rates(
                    plan["initial"]["counts"],
                    ratio(plan["alpha"]),
                    plan["calibration_cost"],
                    plan["version"],
                ).items()
            },
            protection="weighted" if plan["version"] in WEIGHTED_PLANS else "symmetric",
            policy=next(k for k, versions in POLICIES.items() if plan["version"] in versions),
            prefix_alpha=proof["alpha"],
            plan_sha256=digest(plan),
            request=plan["request"],
            stage="complete" if terminal else "collect",
            plan_matched=pinned is not None,
            initial_matched=initial is not None,
            increment_matched=increment is not None,
        )
    if threshold is not None:
        output.update(threshold=threshold, decision=decide(lower, upper, decimal(threshold)))
    return output


def commands(parser):
    parser.add_argument("certificate", help="fixed proof, adaptive plan or completed proof")
    parser.add_argument("--counts", help="compare with original count file")
    parser.add_argument("--target", type=int, help="require this zero-based state index")
    parser.add_argument("--alpha", help="require this risk allowance, e.g. 0.05")
    parser.add_argument("--threshold", help="test a strict probability threshold")
    parser.add_argument("--plan", help="external frozen plan for a terminal adaptive proof")
    parser.add_argument("--initial-counts")
    parser.add_argument("--increment")


def execute(args):
    def optional(path):
        if path is None:
            return None
        obj = load(path)
        require(type(obj) is dict, "invalid external input")
        return obj

    output = inspect_proof(
        load(args.certificate),
        counts=optional(args.counts),
        threshold=args.threshold,
        pinned=optional(args.plan),
        initial=optional(args.initial_counts),
        increment=optional(args.increment),
    )
    if args.target is not None:
        require(output["target"] == args.target, "unexpected target")
    if args.alpha is not None:
        require(ratio(output["alpha"]) == decimal(args.alpha), "unexpected risk allowance")
    print(json.dumps(output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands(parser)
    try:
        execute(parser.parse_args())
    except (ValueError, OSError, RecursionError) as e:
        print(f"verification error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
