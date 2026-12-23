"""One additional block of autonomous acquisition under simultaneous prefix coverage."""

from copy import deepcopy

from axiom_portable.verify import (
    allocation,
    branch_rates,
    contrast_request,
    decide,
    decimal,
    digest,
    dimensions,
    fields,
    integer,
    menu,
    project_counts,
    resolution_request,
    refinement_gate,
    refined_limits,
    triage_request,
    ratio,
    require,
    verify_adaptive,
    verify_plan,
    MAX_COUNT,
    POLICIES,
    RATIO_TRIAGE,
)
from .certificate import infer, infer_with_witnesses, _solve_sample, _with_points
from .model import Sample
from .refinement import refine_endpoint


def _prefix(cert):
    # The numerical LP depends on one prefix. Its statistical interpretation
    # requires the entire predeclared menu, so it cannot travel as a fixed proof.
    version = "axiom/region-prefix-1" if "region" in cert else "axiom/prefix-1"
    return dict(cert, version=version, design="two_prefix")


def _projected_forecasts(counts, target, budget, each, rates, region=None):
    """Construct hypothetical blocks only. No baseline or terminal verdict."""
    forecasts = {}
    for action, rate in rates.items():
        future = project_counts(counts, action, budget, each)
        if region is None:
            cert, _, points = infer_with_witnesses(future, target, rate)
        else:
            cert, _, points = _with_points(
                Sample.parse(future, target, rate), deepcopy(region), frozen=True
            )
        version = "axiom/region-projection-1" if region else "axiom/projection-1"
        projection = dict(cert, version=version, design="hypothetical")
        forecasts[action] = dict(projection=projection, points=points)
    return forecasts


def _resolution(
    initial, limits, threshold, budget, cost, cap, alpha, version, *, points=None, projections=None
):
    counts = initial["counts"]
    each = menu(counts, budget, cost, cap, version=version)
    if points is not None:
        diagnostic = refinement_gate(initial, limits, points, decimal(threshold))
        side = diagnostic["gate"]
        candidate = refine_endpoint(initial, side) if side in ("lower", "upper") else None
        limits = refined_limits(initial, limits, diagnostic, candidate)
    forecasts = {}
    if decide(*limits, decimal(threshold)) == "inconclusive":
        rates = branch_rates(counts, alpha, cost, version)
        forecasts = (
            projections
            if projections is not None
            else _projected_forecasts(
                counts, initial["target"], budget, each, rates, initial.get("region")
            )
        )
    result = dict(
        version=version,
        initial=initial,
        forecasts=forecasts,
        alpha=list(alpha.as_integer_ratio()),
        threshold=threshold,
        budget=budget,
        calibration_cost=cost,
        calibration_cap=cap,
    )
    if points is None:
        result["request"] = resolution_request(result, limits)
    else:
        result.update(points=points, candidate=candidate)
        result["request"] = triage_request(result, limits, diagnostic)
    return result


def plan(
    counts,
    target,
    threshold,
    budget,
    *,
    calibration_cost=1,
    alpha="0.05",
    protection="symmetric",
    policy="sensitivity",
    calibration_cap=None,
    region="uniform",
    focus_row=None,
):
    """Choose once from a fixed baseline, without access to any continuation."""
    sample = Sample.parse(counts, target, alpha)
    require(type(policy) is str and policy in POLICIES, "unsupported policy")
    require(
        policy in ("triage", "adjusted") or (region == "uniform" and focus_row is None),
        "region requires triage or adjusted",
    )
    require(
        policy in ("resolution", "triage", "adjusted") or calibration_cap is None,
        "cap requires resolution policy, triage or adjusted",
    )
    cap = budget if calibration_cap is None else calibration_cap
    require(protection in ("symmetric", "weighted"), "unsupported protection")
    version = POLICIES[policy][int(protection == "weighted")]
    if type(calibration_cost) is str:
        require(policy == "triage" and protection == "symmetric", "ratios require symmetric triage")
        version = RATIO_TRIAGE
    each = menu(counts, budget, calibration_cost, cap, version=version)
    if policy == "adjusted":
        require(region == "cross", "adjusted requires cross region")
        require(
            each * calibration_cost * sample.cal.shape[1] == budget,
            "adjusted requires equal block spending",
        )
    t = decimal(threshold)
    rates = branch_rates(counts, sample.alpha, calibration_cost, version)
    points = None
    if policy in ("sensitivity", "triage", "adjusted"):
        proof, limits, points = infer_with_witnesses(
            counts, target, min(rates.values()), region=region, focus_row=focus_row
        )
    else:
        proof, limits = infer(counts, target, min(rates.values()), precision=64, region="uniform")
    initial = _prefix(proof)
    if policy in ("resolution", "triage", "adjusted"):
        result = _resolution(
            initial,
            limits,
            threshold,
            budget,
            calibration_cost,
            cap,
            sample.alpha,
            version,
            points=points,
        )
        verify_plan(result, counts)
        return result
    result = dict(
        version=version,
        initial=initial,
        alpha=list(sample.alpha.as_integer_ratio()),
        threshold=threshold,
        budget=budget,
        calibration_cost=calibration_cost,
    )
    if policy == "contrast":
        result["request"] = contrast_request(initial, limits, t, budget, calibration_cost)
    else:
        result.update(
            points=points, request=allocation(initial, limits, points, t, budget, calibration_cost)
        )
    verify_plan(result, counts)
    return result


def _add(old, extra, size):
    require(type(extra) is list and len(extra) == len(old), "increment shape")
    total = sum(integer(k, MAX_COUNT, "increment") for k in extra)
    require(total == size, "increment does not match plan")
    return [u + v for u, v in zip(old, extra)]


def extend(locked, increment):
    """Validate the frozen plan and the requested new block before fitting."""
    verify_plan(locked)
    counts = deepcopy(locked["initial"]["counts"])
    req = locked["request"]
    require(req["action"] in ("measure", "calibrate"), "already decided at baseline")
    if req["action"] == "measure":
        fields(increment, "y")
        counts["y"] = _add(counts["y"], increment["y"], req["main_draws"])
    else:
        fields(increment, "cal")
        m, n = dimensions(counts)
        extra = increment["cal"]
        require(
            type(extra) is list
            and len(extra) == m
            and all(type(r) is list and len(r) == n for r in extra),
            "increment shape",
        )
        columns = [
            _add(old, list(new), req["per_state"])
            for old, new in zip(zip(*counts["cal"]), zip(*extra), strict=True)
        ]
        counts["cal"] = list(map(list, zip(*columns)))
    return counts


def finish(locked, increment):
    """Certify the selected terminal prefix. There is no third look."""
    counts = extend(locked, increment)
    first = locked["initial"]
    rates = branch_rates(
        first["counts"], ratio(locked["alpha"]), locked["calibration_cost"], locked["version"]
    )
    sample = Sample.parse(counts, first["target"], rates[locked["request"]["action"]])
    proof, limits, _ = _solve_sample(
        sample, 64, "fixed_multinomial", deepcopy(first.get("region")), frozen=True
    )
    data = dict(
        version="axiom/adaptive-1",
        plan=deepcopy(locked),
        plan_sha256=digest(locked),
        final=_prefix(proof),
    )
    verify_adaptive(data, counts, locked)
    return data, limits
