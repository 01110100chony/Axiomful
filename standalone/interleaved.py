"""Verify AXIOM's fixed interleaved challenge from a private plan and an event log."""

import argparse
import csv
from fractions import Fraction as F
import json
from pathlib import Path
import sys

if __package__:
    from . import challenge
else:
    import runpy
    from types import SimpleNamespace

    challenge = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("challenge.py"))))

core = challenge.core
G = challenge.G
VERSION = "axiom/interleaved-1"
PER_ROLE = 320
SOURCE_ROLES = ("Q", "A", "B", "C", "D")
TAG_ROLES = ("TC", "TD", "P")
SOURCE_SIZES = (2496, 416, 416, 416, 416)
TOTALS = dict(zip(SOURCE_ROLES + TAG_ROLES, SOURCE_SIZES + (PER_ROLE,) * 3, strict=True))
OBSERVATIONS = sum(TOTALS.values())
FILES = ("plan", "observed")
PLAN_HEADER = ["event", "role", "precursor"]
VIEW_HEADER = ["event", "visible_role"]
OBSERVED_HEADER = VIEW_HEADER + [
    "prepare_seq",
    "commit_seq",
    "reveal_seq",
    "intervention",
    "force_seq",
    "tag_seq",
    "tag",
    "readout_seq",
    "readout",
]
PRECURSORS = {role: (role,) for role in SOURCE_ROLES} | {
    "TC": ("C",),
    "TD": ("D",),
    "P": ("C", "D"),
}
BITS = ("0", "1")
MAX_SEQUENCE = 2**63 - 1


def visible_role(precursor):
    return precursor if precursor in ("A", "B") else "Q"


def sequence(field, event):
    core.require(
        1 <= len(field) <= 19 and field.isascii() and field.isdecimal() and field[0] != "0",
        f"invalid sequence at event {event}",
    )
    value = int(field)
    core.require(value <= MAX_SEQUENCE, f"sequence out of range at event {event}")
    return value


def check_order(previous, prepare, commit, reveal, force, issued, output, event):
    """Check recorded dependencies using indices from one sequential recorder."""
    prepare, commit, reveal, output = (
        sequence(field, event) for field in (prepare, commit, reveal, output)
    )
    core.require(previous < prepare < commit < reveal < output, f"invalid order at event {event}")
    forced = sequence(force, event) if force else None
    if forced is not None:
        core.require(reveal < forced < output, f"invalid force order at event {event}")
    if issued:
        tag = sequence(issued, event)
        core.require(
            commit < tag < output and tag not in (reveal, forced),
            f"invalid tag order at event {event}",
        )
    return output


def data(plan, observed):
    """Validate all scheduled events and reduce disjoint outcomes to eight counts."""
    private, p = challenge.read(plan, PLAN_HEADER)
    records, o = challenge.read(observed, OBSERVED_HEADER)
    totals = dict.fromkeys(TOTALS, 0)
    counts = dict.fromkeys(SOURCE_ROLES, 0)
    matches = dict.fromkeys(TAG_ROLES, 0)
    previous = 0
    for event in range(1, OBSERVATIONS + 1):
        slot = next(private, None)
        row = next(records, None)
        index = str(event)
        core.require(
            slot and len(slot) == len(PLAN_HEADER) and slot[0] == index,
            f"invalid plan row at event {event}",
        )
        core.require(
            row and len(row) == len(OBSERVED_HEADER) and row[0] == index,
            f"invalid observed row at event {event}",
        )
        _, role, precursor = slot
        core.require(precursor in PRECURSORS.get(role, ()), f"invalid precursor at event {event}")
        _, visible, prepare, commit, reveal, action, force, issued, tag, output, readout = row
        core.require(visible == visible_role(precursor), f"invalid masked role at event {event}")
        core.require(readout in BITS, f"invalid readout at event {event}")
        if role in matches:
            expected = "force" if role == "P" else "probe"
            core.require(
                action == expected and tag in BITS and issued, f"invalid tag at event {event}"
            )
            core.require(bool(force) == (role == "P"), f"invalid force marker at event {event}")
            matches[role] += int(tag == readout)
        else:
            core.require(
                action == "ordinary" and force == issued == tag == "",
                f"invalid ordinary event {event}",
            )
            counts[role] += int(readout == "0")
        previous = check_order(previous, prepare, commit, reveal, force, issued, output, event)
        totals[role] += 1
    core.require(next(private, None) is None and next(records, None) is None, "extra event rows")
    core.require(totals == TOTALS, "invalid role totals")
    return dict(
        version=VERSION,
        per_role=PER_ROLE,
        sha256=[p, o],
        counts=list(counts.values()),
        matches=list(matches.values()),
    )


def inspect(proof, plan, observed, *, assume_commitment=False):
    core.require(type(assume_commitment) is bool, "invalid commitment assumption")
    core.fields(proof, "version per_role sha256 counts matches bands tag_limits")
    core.integer(proof["per_role"], PER_ROLE, "fixed per_role", PER_ROLE)
    actual = data(plan, observed)
    for field, value in actual.items():
        core.require(proof[field] == value, "mismatched " + field)

    bands = core.vector(proof["bands"], len(SOURCE_ROLES), "source bands")
    for count, size, band, rate in zip(
        proof["counts"], SOURCE_SIZES, bands, challenge.SOURCE, strict=True
    ):
        core.integer(count, size, "source count")
        lo, hi = core.vector(band, 2, "source band")
        core.check_box(count, size, lo, hi, rate)

    uc, ud, low = core.vector(proof["tag_limits"], len(TAG_ROLES), "tag limits")
    k = challenge.cap_milli(uc, ud, low)
    for count in proof["matches"]:
        core.integer(count, PER_ROLE, "match count")
    c, d, p = proof["matches"]
    for count, limit, rate in zip(
        (PER_ROLE - c, PER_ROLE - d, p), (G - uc, G - ud, low), challenge.PROBE, strict=True
    ):
        core.require(core.tail_ok(count, PER_ROLE, limit, rate), "invalid one-sided tag bound")

    cap = F(k, 1000)
    interval = challenge.rec.project(bands, cap) if assume_commitment else None
    return dict(
        verified=True,
        observations=OBSERVATIONS,
        challenge_observations=PER_ROLE * len(TAG_ROLES),
        per_role=PER_ROLE,
        matches=actual["matches"],
        tag_limits=proof["tag_limits"],
        grid=G,
        conditional_cap=str(cap),
        tag_informative=k < 1000,
        conditional_cap_error_limit="1/100",
        conditional_joint_error_limit="1/20",
        status=(
            "commitment_required"
            if not assume_commitment
            else ("incompatible" if interval is None else "conditional")
        ),
        decision=challenge.rec.decide(interval),
        interval=None if interval is None else list(map(str, interval)),
        target=0,
        threshold="1/2",
        recorded_order_verified=True,
        commitment_assumed=assume_commitment,
        commitment_verified=False,
        model_verified=False,
        randomization_verified=False,
        sha256=actual["sha256"],
    )


def options(parser):
    for name in FILES:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument(
        "--assume-commitment",
        action="store_true",
        help="Assume irrevocable hidden commitment and the full interleaved sampling model",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    options(parser)
    args = vars(parser.parse_args())
    try:
        proof = core.load(args.pop("proof"))
        report = inspect(proof, **args)
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as exc:
        report = dict(
            verified=False,
            status="rejected",
            decision="inconclusive",
            interval=None,
            conditional_cap=None,
            error=str(exc),
        )
    print(json.dumps(report, sort_keys=True))
    return 0 if report["verified"] else 2


if __name__ == "__main__":
    sys.exit(main())
