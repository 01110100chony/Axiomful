"""Pre-acquisition sizing for the selective-risk rules. Takes no observations."""

from fractions import Fraction as F

from axiom_portable import selective as s, verify as v


def first_pass(upper, passes):
    """First true integer on a monotone predicate, or None within the limit."""
    if not passes(upper):
        return None
    low, high = -1, upper
    while high - low > 1:
        mid = (low + high) // 2
        if passes(mid):
            high = mid
        else:
            low = mid
    return high


def size(plan, errors=None):
    s.validate(plan)
    common = dict(plan_sha256=v.digest(plan), mode=plan["mode"], before_sampling_only=True)
    if plan["mode"] == s.VALIDATION:
        errors = 0 if errors is None else v.integer(errors, v.MAX_COUNT, "error count")
        risk, tail = F(plan["risk"]), F(plan["delta"]) / 2
        n = first_pass(v.MAX_COUNT, lambda k: k >= errors and s.eligible(k, errors, risk, tail))
        return dict(
            **common,
            errors_including_unresolved=errors,
            required_per_direction=n,
            cohort_size=plan["cases"],
            could_fit_one=n is not None and n <= plan["cases"],
            could_fit_both=n is not None and 2 * n <= plan["cases"],
        )

    v.require(errors is None, "--errors only applies to validation")
    start = plan["totals"]
    if s.contrast_design(plan)["enabled"]:
        return dict(**common, totals=start, minimum_added=0, choices=["current"], routes={})
    routes = {}
    for name, rates in (("measure", (1, 0, 0)), ("calibrate", (0, 1, 1)), ("combined", (2, 1, 1))):
        routes[name] = route(plan, rates)
    costs = [r["added"] for r in routes.values() if r is not None]
    best = min(costs, default=None)
    return dict(
        **common,
        totals=start,
        minimum_added=best,
        choices=[name for name, r in routes.items() if r and r["added"] == best],
        routes=routes,
    )


def route(plan, rates):
    """Larger samples can only improve both bounds at each fixed grid step."""
    start = plan["totals"]
    cap = min((v.MAX_COUNT - n) // r for n, r in zip(start, rates, strict=True) if r)

    def candidate(k):
        return [n + k * r for n, r in zip(start, rates, strict=True)]

    def passes(k):
        return s.contrast_design({**plan, "totals": candidate(k)})["enabled"]

    steps = first_pass(cap, passes)
    if steps is None:
        return None
    return dict(added=steps * sum(rates), totals=candidate(steps))
