"""Reconcile all saved adaptive plans and results with the Lean budget and prefix functions."""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
V = runpy.run_path(str(ROOT / "standalone/verify.py"))
ACTIONS = ("stop", "refine", "measure", "calibrate")


def inventory():
    plans, results, sources = {}, [], {}
    for path in sorted((ROOT / "examples").rglob("*.json"), key=lambda p: p.as_posix()):
        data = json.loads(path.read_bytes())
        version = data.get("version") if isinstance(data, dict) else None
        if version not in V["ALL_PLANS"] and version != "axiom/adaptive-1":
            continue
        data = V["load"](path)
        key = V["digest"](data)
        sources[path.relative_to(ROOT).as_posix()] = key
        if version == "axiom/adaptive-1":
            results.append(data)
        else:
            V["verify_plan"](data)
            plans[key] = data
    for data in results:
        V["verify_adaptive"](data, pinned=plans[data["plan_sha256"]])
    return plans, results, sources


def actual_rates(cert):
    """Observe the actual arguments to check_box in a private copy of the portable verifier."""
    primal = V["check_primal"]
    namespace = primal.__globals__
    original = namespace["check_box"]
    trace = []

    def capture(k, n, lo, hi, rate):
        trace.append((n, rate))
        original(k, n, lo, hi, rate)

    m, d = V["dimensions"](cert["counts"])
    try:
        namespace["check_box"] = capture
        primal(cert, m, d, Fraction(*cert["alpha"]) / (2 * m * (d + 1)))
    finally:
        namespace["check_box"] = original
    return trace


def rows(plan, final=None):
    first = plan["initial"]
    base, cert = first["counts"], final if final is not None else first
    m, d = V["dimensions"](base)
    cost = Fraction(plan["calibration_cost"])
    action = plan["request"]["action"]
    if final is None and action in ("measure", "calibrate"):
        action = "stop"  # all initial checks use the same level and prefixes
    sizes = [sum(base["y"]), *map(sum, zip(*base["cal"]))]
    main = sizes[0] * cost.denominator
    cal = sum(sizes[1:]) * cost.numerator
    cap = plan.get("calibration_cap", plan["budget"])
    extra = [plan["budget"]] + [cap // (d * cost)] * d
    focus = first.get("region", {}).get("rows")
    weighted = plan["version"] in V["WEIGHTED_PLANS"]
    u, v = plan["alpha"]
    rates = V["branch_rates"](base, Fraction(u, v), plan["calibration_cost"], plan["version"])
    ticks = rates["measure"] * 50 / Fraction(u, v)
    trace = actual_rates(cert)
    if len(trace) != m * (d + 1):
        raise ValueError("missing box checks")
    for i in range(m):
        for s, size in enumerate(sizes):
            case = (
                ACTIONS.index(action),
                int(weighted),
                int(focus is not None),
                m,
                d,
                s,
                focus[s] if focus is not None else 0,
                i,
                u,
                v,
                main,
                cal,
                size,
                extra[s],
            )
            yield case, (ticks, *trace[i * (d + 1) + s])


def compare():
    plans, results, sources = inventory()
    batches = [(p, None) for p in plans.values()]
    batches.extend((r["plan"], r["final"]) for r in results)
    requests = Counter(p["request"]["action"] for p in plans.values())
    regions = Counter(p["initial"].get("region", {}).get("mode", "uniform") for p in plans.values())
    samples = [pair for p, f in batches for pair in rows(p, f)]
    data = "".join(" ".join(map(str, case)) + "\n" for case, _ in samples).encode("ascii")
    proc = subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", "--run", "CheckAdaptive.lean"],
        cwd=ROOT / "formal",
        input=data,
        stdout=subprocess.PIPE,
        check=True,
    )
    outputs = proc.stdout.decode("ascii").splitlines()
    shares = Counter()
    for (case, expected), line in zip(samples, outputs, strict=True):
        ticks, n, u, v = map(int, line.split())
        if (ticks, n, Fraction(u, v)) != expected:
            raise ValueError(
                f"design mismatch at {case}, Lean returned {line}, expected {expected}"
            )
        shares[ticks] += 1
    if set(requests) != set(ACTIONS) or set(regions) != {"uniform", "focus", "cross"}:
        raise ValueError("action or allocation mode missing")
    if set(shares) != {1, 25, 49}:
        raise ValueError("a budget split is missing")
    return {
        "distinct_plans": len(plans),
        "results": len(results),
        "initial_plan_files": len(sources) - len(results),
        "requests": dict(requests),
        "regions": dict(regions),
        "coordinate_checks": len(samples),
        "coordinates_by_measurement_ticks": {str(k): v for k, v in sorted(shares.items())},
        "input_sha256": hashlib.sha256(data).hexdigest(),
        "output_sha256": hashlib.sha256(("\n".join(outputs) + "\n").encode("ascii")).hexdigest(),
        "source_sha256_canonical": sources,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    result = compare()
    dest = ROOT / "results/formal/adaptive.json"
    if args.record:
        dest.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    elif json.loads(dest.read_bytes()) != result:
        raise ValueError("adaptive comparison inventory differs")
    print(
        f"{result['coordinate_checks']} matched coordinate checks on "
        f"{result['distinct_plans']} distinct plans and {result['results']} results"
    )


if __name__ == "__main__":
    main()
