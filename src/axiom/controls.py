"""Fixed-budget binary paired-control certificates, separate from adaptive acquisition."""

import argparse
import json
from pathlib import Path

import numpy as np

from axiom_portable.controls import RATES, VERSION, MODES, inspect, samples
from axiom_portable.verify import load

from .boxes import intervals


def certify(counts, mode):
    observed = samples(counts)
    boxes = []
    for (k, n), rate in zip(observed, RATES, strict=True):
        lo, hi = intervals(np.array([k]), n, rate, True)
        boxes.append([int(lo[0]), int(hi[0])])
    proof = dict(version=VERSION, mode=mode, counts=counts, boxes=boxes)
    return proof, inspect(proof, counts, mode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts", type=Path)
    parser.add_argument("--mode", required=True, choices=MODES)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        proof, summary = certify(load(args.counts), args.mode)
        with args.out.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(proof, indent=2) + "\n")
    except (ValueError, TypeError, OSError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(summary, sort_keys=True))
    if summary["status"] == "incompatible":
        raise SystemExit(3)


if __name__ == "__main__":
    main()
