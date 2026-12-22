"""Issue fixed-run evidence for bounded recognition of hidden controls."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from axiom.boxes import intervals
from axiom_portable import recognition as verifier


def certify(plan, observed, *, recognition_max=None):
    codes, key, log = verifier.blind.records(plan, observed)
    counts = verifier.totals(codes)
    lo, hi = intervals(
        np.array(counts), np.array(verifier.SIZES), np.array(verifier.TAILS, dtype=object), True
    )
    bands = [[int(a), int(b)] for a, b in zip(lo, hi, strict=True)]
    proof = dict(
        version=verifier.VERSION, plan_sha256=key, observed_sha256=log, counts=counts, bands=bands
    )
    report = verifier.inspect(proof, plan, observed, recognition_max=recognition_max)
    return proof, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("plan", "observed", "out"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument(
        "--recognition-max",
        help="Assume the stationary mixture model and this external probability bound [0,1]",
    )
    args = parser.parse_args()
    try:
        proof, result = certify(args.plan, args.observed, recognition_max=args.recognition_max)
        with args.out.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(proof, indent=2) + "\n")
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, TypeError, csv.Error, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
