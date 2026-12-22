"""Check a 512-cycle blinded audit. Keep verify.py and temporal.py alongside this file."""

import argparse
import csv
import json
from pathlib import Path
import sys

if __package__:
    from . import temporal as design
else:
    import runpy
    from types import SimpleNamespace

    design = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("temporal.py"))))

core = design.core
VERSION = "axiom/blind-1"
CYCLES = design.CYCLES
WEIGHTS = {"Q": 16, "A": 8, "B": 4, "C": 2, "D": 1}


def visible(role):
    return role if role in ("A", "B") else "Q"


def records(plan, observed):
    return read_cycles(plan, observed, CYCLES)


def read_cycles(plan, observed, cycles):
    private, plan_digest = design.read_csv(plan)
    public, log_digest = design.read_csv(observed)
    codes = []
    for t in range(1, cycles + 1):
        packed = 0
        roles = []
        for j in range(1, 11):
            label = next(private, None)
            row = next(public, None)
            where = f"cycle {t} slot {j}"
            core.require(
                label is not None
                and len(label) == 4
                and label[:2] == [str(t), str(j)]
                and label[2] in WEIGHTS
                and label[3] == "",
                "invalid private plan at " + where,
            )
            role = label[2]
            core.require(
                row is not None
                and len(row) == 4
                and row[:3] == [str(t), str(j), visible(role)]
                and row[3] in ("0", "1"),
                "invalid masked readout at " + where,
            )
            roles.append(role)
            if row[3] == "0":
                packed += WEIGHTS[role]
        core.require(all(roles.count(r) == 1 for r in "ABCD"), "invalid assignment")
        codes.append(packed)
    core.require(next(private, None) is None and next(public, None) is None, "extra rows")
    return codes, plan_digest, log_digest


def scan(codes):
    core.vector(codes, CYCLES, "cycles")
    pos = neg = 1
    bound = 20
    hit = alarm = 0
    # Each of the four control factors is 1, 1/2 or 3/2.
    products = [1] * 4
    threshold = 80
    for t, k in enumerate(codes, 1):
        core.integer(k, 111, "cycle code")
        q, a, b, c, d = k >> 4, (k >> 3) & 1, (k >> 2) & 1, (k >> 1) & 1, k & 1
        s = q - 3 * (c + d)
        pos *= 16 + s
        neg *= 16 - s
        bound *= 16
        core.require(min(pos, neg) < bound, "contradictory directions")
        if not hit and max(pos, neg) >= bound:
            hit = t if pos >= bound else -t
        for j, delta in enumerate((c - a, a - c, d - b, b - d)):
            products[j] *= 2 + delta
        threshold *= 2
        if not alarm and max(products) >= threshold:
            alarm = t
    return hit, alarm


def outcome(hit, alarm, assume_shared):
    core.require(type(assume_shared) is bool, "invalid assumption")
    if alarm:
        return "inconclusive", "control_discrepancy"
    if not assume_shared:
        return "inconclusive", "shared_path_unconfirmed"
    if hit == 0:
        return "inconclusive", "no_crossing"
    return ("above" if hit > 0 else "at_or_below"), "conditional_decision"


def inspect(proof, plan, observed, *, assume_shared=False):
    core.fields(proof, "version plan_sha256 observed_sha256 cycles first_signed alarm_cycle")
    core.require(proof["version"] == VERSION, "unsupported version")
    codes, p, h = records(plan, observed)
    core.require(
        proof["plan_sha256"] == p and proof["observed_sha256"] == h, "plan or readouts changed"
    )
    supplied = core.vector(proof["cycles"], CYCLES, "cycles")
    for value, expected in zip(supplied, codes, strict=True):
        core.require(core.integer(value, 111, "cycle code") == expected, "inconsistent count")
    hit, alarm = scan(codes)
    core.require(
        core.integer(proof["first_signed"], CYCLES, "signal", -CYCLES) == hit
        and core.integer(proof["alarm_cycle"], CYCLES, "alert") == alarm,
        "incorrect times",
    )
    decision, reason = outcome(hit, alarm, assume_shared)
    return dict(
        verified=True,
        observations=5120,
        cycles=CYCLES,
        target=0,
        threshold="1/2",
        conditional_error_limit="1/20",
        null_alarm_limit="1/20",
        alert=bool(alarm),
        alarm_cycle=alarm or None,
        decision=decision,
        reason=reason,
        shared_path_assumed=assume_shared,
        blinding_verified=False,
        physical_model_verified=False,
        randomization_verified=False,
        plan_sha256=p,
        observed_sha256=h,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--observed", type=Path, required=True)
    parser.add_argument(
        "--assume-shared-path",
        action="store_true",
        help="Assume Q, C and D have a shared response with nonnegative contrast.",
    )
    args = parser.parse_args()
    try:
        result = inspect(
            core.load(args.proof), args.plan, args.observed, assume_shared=args.assume_shared_path
        )
        print(json.dumps(result, sort_keys=True))
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as exc:
        print(f"Rejected blind proof: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
