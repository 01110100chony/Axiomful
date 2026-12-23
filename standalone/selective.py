"""Verify selective-risk designs and release fixed binary decisions (stdlib only)."""

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import verify as v
else:
    import runpy
    from types import SimpleNamespace

    v = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("verify.py"))))

G = v.GRID
DIRECTIONS = ("at_or_below", "above")
ABSTAIN = "inconclusive"
HEADER = "case,y,a,b,truth"
SHARED = "mode population target threshold totals risk"
VALIDATION = "validation"
SEPARATED = "separated"


def probability(value, name):
    p = v.decimal(value)
    v.require(0 < p < 1 and (p * G).denominator == 1, f"invalid {name} or off grid")
    return p


def validate(plan):
    """The plan fixes every threshold, denominator and risk allowance in advance."""
    v.require(type(plan) is dict and plan.get("mode") in (VALIDATION, SEPARATED), "invalid plan")
    cohort = plan["mode"] == VALIDATION
    extensions = " cases alpha delta" if cohort else " contrast margin min_correct"
    v.fields(plan, SHARED + extensions)
    name = plan["population"]
    v.require(
        type(name) is str and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", name),
        "invalid population",
    )
    v.integer(plan["target"], 1, "target")
    for total in v.vector(plan["totals"], 3, "totals"):
        v.integer(total, v.MAX_COUNT, "sample size", 1)
    t = probability(plan["threshold"], "threshold")
    v.require(probability(plan["risk"], "risk") < F(1, 2), "risk must be below one half")
    if cohort:
        v.integer(plan["cases"], v.MAX_COUNT, "cases", 1)
        v.require(probability(plan["alpha"], "alpha") >= F(1, 10**9), "alpha too small")
        probability(plan["delta"], "delta")
    else:
        v.require(
            probability(plan["margin"], "margin") <= min(t, 1 - t), "margin excludes one side"
        )
        probability(plan["contrast"], "contrast")
        probability(plan["min_correct"], "min_correct")


def read_counts(plan, counts):
    v.require(v.dimensions(counts) == (2, 2), "expected fixed binary counts")
    streams = [counts["y"], *zip(*counts["cal"])]
    v.require([sum(c) for c in streams] == plan["totals"], "sample sizes differ from plan")
    return tuple(c[0] for c in streams)


def raw_decision(plan, row):
    """Evaluate the unfiltered fixed binary procedure on already checked counts."""
    rate = F(plan["alpha"]) / 6
    bands = [v.binary_band(k, n, rate) for k, n in zip(row, plan["totals"], strict=True)]
    interval = v.binary_project(*bands, plan["target"])
    return ABSTAIN if interval is None else v.decide(*interval, F(plan["threshold"]))


def eligible(n, errors, risk, tail):
    # Use successes rather than failures. n=0 and k=0 can never pass.
    v.integer(n, v.MAX_COUNT, "direction count")
    v.integer(errors, n, "errors")
    v.require(0 < risk < 1 and 0 < tail < 1 and (risk * G).denominator == 1, "test parameters")
    return errors < n and v.tail_ok(n - errors, n, G - int(G * risk), tail)


def direction_report(n, wrong, unresolved, risk, tail):
    errors = wrong + unresolved
    # The reflected lower limit on the known match probability yields an upper
    # limit on risk. At zero support leave the ratio undefined.
    upper = G - v.lower_tick(n - errors, n, tail) if n else None
    enabled = eligible(n, errors, risk, tail)
    v.require(enabled == (upper is not None and upper <= G * risk), "inconsistent risk test")
    return dict(released=n, wrong=wrong, unresolved=unresolved, upper_ticks=upper, enabled=enabled)


def read_line(stream, digest):
    raw = stream.readline(128)
    v.require(0 < len(raw) < 128, "missing or long validation row")
    digest.update(raw)
    return raw.decode("ascii").removesuffix("\n").removesuffix("\r")


def validation_audit(plan, path):
    totals = {key: [0, 0, 0] for key in DIRECTIONS}
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        v.require(read_line(f, digest) == HEADER, "validation header")
        for i in range(1, plan["cases"] + 1):
            fields = read_line(f, digest).split(",")
            v.require(
                len(fields) == 5 and fields[0] == str(i), "invalid case index or column count"
            )
            truth = fields[4]
            v.require(truth in (*DIRECTIONS, "unresolved"), "invalid reference")
            values = fields[1:4]
            v.require(all(re.fullmatch("0|[1-9][0-9]{0,4}", k) for k in values), "invalid count")
            row = [
                v.integer(int(k), n, "validation count")
                for k, n in zip(values, plan["totals"], strict=True)
            ]
            key = raw_decision(plan, row)
            if key != ABSTAIN:
                counts = totals[key]
                counts[0] += 1
                if truth == "unresolved":
                    counts[2] += 1
                elif truth != key:
                    counts[1] += 1
        v.require(not f.read(1), "unexpected validation rows")
    risk, tail = F(plan["risk"]), F(plan["delta"]) / 2
    reports = {k: direction_report(*c, risk, tail) for k, c in totals.items()}
    return dict(
        validation_sha256=digest.hexdigest(),
        tail=str(tail),
        abstained=plan["cases"] - sum(c[0] for c in totals.values()),
        directions=reports,
    )


def majorant(z):
    """Upper grid tick for exp(-z) via exp(z) >= (1+z/256)^256."""
    v.require(z >= 0, "negative exponent magnitude")
    a, b = z.as_integer_ratio()
    num, den = G * (256 * b) ** 256, (256 * b + a) ** 256
    return (num + den - 1) // den


def ordered(plan, triple):
    y, a, b = triple
    return (y, b, a) if plan["target"] else (y, a, b)


def contrast_design(plan):
    n, m, other = ordered(plan, plan["totals"])
    t, risk, floor = (F(plan[k]) for k in ("threshold", "risk", "min_correct"))
    kappa = F(plan["contrast"])
    gap = kappa * F(plan["margin"])
    variance = F(1, n) + t * t / m + (1 - t) ** 2 / other
    orientation = majorant(2 * kappa**2 / (F(1, m) + F(1, other)))
    for step in range(100):
        h = step * gap / 100
        low = majorant(2 * (gap - h) ** 2 / variance)
        high = majorant(2 * (gap + h) ** 2 / variance)
        lower = G - orientation - low
        upper = orientation + high
        if lower < floor * G:
            break
        if (1 - risk) * upper <= risk * lower:
            return dict(
                enabled=True,
                step=step,
                cutoff=str(h),
                orientation_ticks=orientation,
                miss_ticks=low,
                reversal_ticks=high,
                correct_lower_ticks=lower,
                wrong_upper_ticks=upper,
                selective_upper=str(F(upper, upper + lower)),
            )
    return dict(enabled=False, reason="no_certified_cutoff")


def contrast_decision(plan, row, cutoff):
    y, a, b = ordered(plan, (F(k, n) for k, n in zip(row, plan["totals"], strict=True)))
    t = F(plan["threshold"])
    diff = y - t * a - (1 - t) * b
    if a == b or abs(diff) <= cutoff:
        return ABSTAIN
    return DIRECTIONS[int((a > b) == (diff > 0))]


def certify(plan, validation=None):
    validate(plan)
    cohort = plan["mode"] == VALIDATION
    v.require(cohort == (validation is not None), "provide validation only for the validation mode")
    evidence = validation_audit(plan, validation) if cohort else contrast_design(plan)
    return dict(
        version="axiom/selective", plan=plan, plan_sha256=v.digest(plan), grid=G, evidence=evidence
    )


def check(plan, certificate, validation=None):
    rebuilt = certify(plan, validation)
    # Canonical bytes also distinguish booleans from the integers zero and one.
    v.require(v.digest(certificate) == v.digest(rebuilt), "certificate differs from replay")
    return rebuilt


def apply(plan, certificate, counts, validation=None, *, assume=None):
    """Only re-derived evidence can authorize a direction. Assumptions remain external."""
    evidence = check(plan, certificate, validation)["evidence"]
    row = read_counts(plan, counts)
    cohort = plan["mode"] == VALIDATION
    needed = "population" if cohort else "separation"
    v.require(assume in (None, needed), "assumption does not match plan")
    status, decision = "assumptions_required", ABSTAIN
    if assume is not None:
        if cohort:
            raw = raw_decision(plan, row)
            if raw == ABSTAIN:
                status = "raw_abstention"
            elif evidence["directions"][raw]["enabled"]:
                status, decision = "issued", raw
            else:
                status = "direction_not_certified"
        elif evidence["enabled"]:
            decision = contrast_decision(plan, row, F(evidence["cutoff"]))
            status = "contrast_abstention" if decision == ABSTAIN else "issued"
        else:
            status = "design_not_certified"
    return dict(
        plan_sha256=v.digest(plan),
        certificate_sha256=v.digest(certificate),
        counts_sha256=v.digest(counts),
        population=plan["population"],
        mode=plan["mode"],
        target=plan["target"],
        threshold=plan["threshold"],
        risk=plan["risk"],
        delta=plan.get("delta"),
        required=needed,
        assumed=assume is not None,
        assumptions_verified=False,
        status=status,
        decision=decision,
    )


def commands(parser):
    modes = parser.add_subparsers(dest="operation", required=True)
    for name in ("certify", "check", "apply"):
        sub = modes.add_parser(name)
        sub.add_argument("plan", type=Path)
        sub.add_argument("--validation", type=Path)
        if name == "certify":
            sub.add_argument("--out", type=Path, required=True, help="new certificate file")
        else:
            sub.add_argument("--certificate", type=Path, required=True)
        if name == "apply":
            sub.add_argument("--counts", type=Path, required=True)
            group = sub.add_mutually_exclusive_group()
            for assumption in ("population", "separation"):
                group.add_argument(
                    "--assume-" + assumption, action="store_const", dest="assume", const=assumption
                )


def execute(args):
    plan = v.load(args.plan)
    if args.operation == "certify":
        result = certify(plan, args.validation)
        payload = json.dumps(result, indent=2) + "\n"
        with args.out.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(payload)
    else:
        certificate = v.load(args.certificate)
        if args.operation == "check":
            result = check(plan, certificate, args.validation)
        else:
            result = apply(
                plan, certificate, v.load(args.counts), args.validation, assume=args.assume
            )
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands(parser)
    try:
        execute(parser.parse_args())
    except (ValueError, OSError, RecursionError) as exc:
        print(f"selective verification failed: {exc}", file=sys.stderr)
        sys.exit(2)
