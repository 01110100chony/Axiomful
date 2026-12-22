"""Fixed-horizon temporal product checker. Keep verify.py beside this file."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from math import prod

if __package__:
    from . import verify as core
else:
    import runpy
    from types import SimpleNamespace

    core = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("verify.py"))))

VERSION = "axiom/temporal-1"
CYCLES = 512
SLOTS = 10
LIMIT = 20
DEN = 16
HEADER = ["cycle", "slot", "role", "readout"]
ROLES = ("A", "B", "Q")


def read_csv(path):
    with Path(path).open("rb") as f:
        raw = f.read(256 * 1024 + 1)
    core.require(len(raw) <= 256 * 1024, "CSV exceeds size limit")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    core.require(next(reader, None) == HEADER, "invalid header")
    return reader, hashlib.sha256(raw).hexdigest()


def reduce_records(schedule, observed):
    planned, plan_digest = read_csv(schedule)
    actual, log_digest = read_csv(observed)
    histogram = [0] * 17
    for block in range(1, CYCLES + 1):
        roles = []
        s = 0
        for slot in range(1, SLOTS + 1):
            expected = next(planned, None)
            row = next(actual, None)
            where = f"cycle {block} slot {slot}"
            core.require(
                expected is not None
                and len(expected) == 4
                and expected[:2] == [str(block), str(slot)]
                and expected[2] in ROLES
                and expected[3] == "",
                "invalid schedule at " + where,
            )
            core.require(
                row is not None
                and len(row) == 4
                and row[:3] == expected[:3]
                and row[3] in ("0", "1"),
                "invalid observation at " + where,
            )
            roles.append(row[2])
            if row[3] == "0":
                s += 1 if row[2] == "Q" else -4
        core.require(roles.count("A") == roles.count("B") == 1, "invalid cycle allocation")
        histogram[s + 8] += 1
    core.require(next(planned, None) is None and next(actual, None) is None, "extra rows")
    return histogram, plan_digest, log_digest


def numerators(histogram):
    core.vector(histogram, 17, "scores")
    core.require(
        sum(core.integer(v, CYCLES, "multiplicity") for v in histogram) == CYCLES,
        "wrong cycle total",
    )
    return [prod((DEN + sign * (i - 8)) ** v for i, v in enumerate(histogram)) for sign in (1, -1)]


def decide(positive, negative):
    limit = LIMIT * DEN**CYCLES
    core.require(min(positive, negative) < limit, "contradictory products")
    if positive >= limit:
        return "above"
    if negative >= limit:
        return "at_or_below"
    return "inconclusive"


def inspect(proof, schedule, observed):
    core.fields(proof, "version schedule_sha256 observed_sha256 histogram numerators")
    core.require(proof["version"] == VERSION, "unsupported version")
    h, plan, log = reduce_records(schedule, observed)
    core.require(
        proof["schedule_sha256"] == plan and proof["observed_sha256"] == log,
        "schedule or observations changed",
    )
    values = numerators(proof["histogram"])
    core.require(
        proof["histogram"] == h and proof["numerators"] == list(map(str, values)),
        "incorrect scores or products",
    )
    return dict(
        verified=True,
        cycles=CYCLES,
        target=0,
        threshold="1/2",
        alpha="1/20",
        decision=decide(*values),
        schedule_sha256=plan,
        observed_sha256=log,
        randomization_verified=False,
        physical_model_verified=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--schedule", type=Path, required=True)
    parser.add_argument("--observed", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(
            json.dumps(inspect(core.load(args.proof), args.schedule, args.observed), sort_keys=True)
        )
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as exc:
        print(f"Rejected temporal proof: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
