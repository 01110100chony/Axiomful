"""Prepare a fixed split or issue evidence for a delayed-tag recognition study."""

import argparse
import csv
import json
from pathlib import Path
from random import SystemRandom

import numpy as np
from axiom_portable import challenge as v
from .blind import write_plan
from .boxes import intervals


def schedule(plan, view, key, per_role, *, rng=None):
    m = v.cycles(per_role)
    if len({p.resolve() for p in (plan, view, key)}) != 3 or any(
        p.exists() for p in (plan, view, key)
    ):
        raise ValueError("use three distinct unused paths")
    if rng is None:
        rng = SystemRandom()
    with (
        plan.open("x", encoding="utf8", newline="") as priv,
        view.open("x", encoding="utf8", newline="") as mask,
        key.open("x", encoding="utf8", newline="") as batch,
    ):
        write_plan(priv, mask, rng, cycles=m)
        roles = list("CDP" * per_role)
        rng.shuffle(roles)
        writer = csv.writer(batch, lineterminator="\n")
        writer.writerow(["trial", "role"])
        writer.writerows(enumerate(roles, 1))


def certify(plan, observed, key, tags, *, per_role=320, assume_transfer=False):
    proof = v.data(plan, observed, key, tags, per_role)
    m = v.cycles(per_role)
    lo, hi = intervals(
        np.array(proof["counts"] + proof["matches"]),
        np.array([6 * m, m, m, m, m] + [per_role] * 3),
        np.array(v.SOURCE + v.PROBE, dtype=object),
        True,
    )
    proof["bands"] = [[int(lower), int(h)] for lower, h in zip(lo[:5], hi[:5], strict=True)]
    proof["tag_limits"] = [int(hi[5]), int(hi[6]), int(lo[7])]
    report = v.inspect(
        proof, plan, observed, key, tags, per_role=per_role, assume_transfer=assume_transfer
    )
    return proof, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prepare = commands.add_parser("schedule")
    for name in ("plan", "view", "key"):
        prepare.add_argument("--" + name, type=Path, required=True)
    prepare.add_argument("--per-role", type=int, choices=v.SPLITS, default=320)
    check = commands.add_parser("audit")
    v.options(check)
    check.add_argument("--out", type=Path, required=True)
    args = vars(parser.parse_args())
    try:
        if args.pop("action") == "schedule":
            schedule(**args)
        else:
            dest = args.pop("out")
            proof, result = certify(**args)
            with dest.open("x", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(proof, indent=2) + "\n")
            print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, TypeError, csv.Error, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
