"""Verify a calibrated, delayed-tag challenge and the associated fixed-cost source run."""

import argparse
import csv
from fractions import Fraction as F
import hashlib
import io
import json
from pathlib import Path
import sys

if __package__:
    from . import recognition as rec
else:
    import runpy
    from types import SimpleNamespace

    rec = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("recognition.py"))))

core = rec.core
G = core.GRID
VERSION = "axiom/challenge-1"
SPLITS = (100, 320, 640)
SOURCE = tuple(F(v, 1000) for v in (12, 1, 1, 3, 3))
PROBE = tuple(F(v, 1000) for v in (4, 4, 2))
FILES = ("plan", "observed", "key", "tags")


def cycles(n):
    core.require(type(n) is int and n in SPLITS, "invalid precommitted split")
    return (5120 - 3 * n) // 10


def read(path, header):
    with Path(path).open("rb") as stream:
        raw = stream.read(256 * 1024 + 1)
    core.require(len(raw) <= 256 * 1024, "challenge CSV exceeds size limit")
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    core.require(next(rows, None) == header, "invalid challenge header")
    return rows, hashlib.sha256(raw).hexdigest()


def data(plan, observed, key, tags, n):
    codes, p, h = rec.blind.read_cycles(plan, observed, cycles(n))
    roles, k = read(key, ["trial", "role"])
    log, t = read(tags, ["trial", "tag", "readout"])
    total = dict.fromkeys("CDP", 0)
    hits = dict.fromkeys("CDP", 0)
    for trial in range(1, 3 * n + 1):
        row = next(roles, None)
        out = next(log, None)
        core.require(
            row and len(row) == 2 and row[0] == str(trial) and row[1] in total,
            f"bad challenge role at trial {trial}",
        )
        core.require(
            out
            and len(out) == 3
            and out[0] == str(trial)
            and all(v in ("0", "1") for v in out[1:]),
            f"bad tag pair at trial {trial}",
        )
        total[row[1]] += 1
        hits[row[1]] += int(out[1] == out[2])
    core.require(next(roles, None) is None and next(log, None) is None, "extra challenge rows")
    core.require(set(total.values()) == {n}, "unbalanced challenge")
    return dict(
        version=VERSION,
        per_role=n,
        sha256=[p, h, k, t],
        counts=rec.totals(codes),
        matches=list(hits.values()),
    )


def cap_milli(uc, ud, low):
    """One-sided grid limits on two matches and the positive-control fidelity."""
    for k in (uc, ud, low):
        core.integer(k, G, "tag endpoint")
    if 2 * low <= G or 2 * min(uc, ud) < G:
        return 1000
    den = 2 * low - G
    return min(1000, (1000 * (2 * max(uc, ud) - G) + den - 1) // den)


def inspect(proof, plan, observed, key, tags, *, per_role=320, assume_transfer=False):
    core.require(type(assume_transfer) is bool, "invalid transfer assumption")
    core.fields(proof, "version per_role sha256 counts matches bands tag_limits")
    cycles(proof["per_role"])
    n = per_role
    actual = data(plan, observed, key, tags, n)
    for field, value in actual.items():
        core.require(proof[field] == value, "mismatched " + field)
    m = cycles(n)
    bands = core.vector(proof["bands"], 5, "source bands")
    for count, size, band, rate in zip(
        proof["counts"], [6 * m, m, m, m, m], bands, SOURCE, strict=True
    ):
        core.integer(count, size, "source count")
        lo, hi = core.vector(band, 2, "source band")
        core.check_box(count, size, lo, hi, rate)
    uc, ud, low = core.vector(proof["tag_limits"], 3, "tag limits")
    k = cap_milli(uc, ud, low)
    c, d, p = proof["matches"]
    for v in (c, d, p):
        core.integer(v, n, "match count")
    for count, limit, rate in zip((n - c, n - d, p), (G - uc, G - ud, low), PROBE, strict=True):
        core.require(core.tail_ok(count, n, limit, rate), "invalid one-sided tag bound")
    cap = F(k, 1000)
    interval = rec.project(bands, cap) if assume_transfer else None
    return dict(
        verified=True,
        source_cycles=m,
        observations=5120,
        challenge_observations=3 * n,
        per_role=n,
        matches=proof["matches"],
        tag_limits=proof["tag_limits"],
        grid=G,
        conditional_cap=str(cap),
        tag_informative=k < 1000,
        conditional_cap_error_limit="1/100",
        conditional_joint_error_limit="1/20",
        status="transfer_required"
        if not assume_transfer
        else ("incompatible" if interval is None else "conditional"),
        decision=rec.decide(interval),
        interval=None if interval is None else list(map(str, interval)),
        target=0,
        threshold="1/2",
        transfer_assumed=assume_transfer,
        transfer_verified=False,
        randomization_verified=False,
        model_verified=False,
        sha256=actual["sha256"],
    )


def options(parser):
    parser.add_argument(
        "--per-role",
        type=int,
        choices=SPLITS,
        default=320,
        help="fixed before acquisition, default 320",
    )
    for k in FILES:
        parser.add_argument("--" + k, type=Path, required=True)
    parser.add_argument(
        "--assume-transfer",
        action="store_true",
        help="Assume the calibrated tag, operational transfer and stationary source models",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    options(parser)
    args = vars(parser.parse_args())
    try:
        proof = core.load(args.pop("proof"))
        print(json.dumps(inspect(proof, **args), sort_keys=True))
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as exc:
        print(f"Rejected challenge evidence: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
