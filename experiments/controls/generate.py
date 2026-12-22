"""Create and verify every binary endpoint needed at the preregistered sample sizes."""

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import numpy as np

from axiom.boxes import intervals
from axiom_portable.controls import GRID, RATES
from axiom_portable.verify import check_box

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())


def digest():
    return hashlib.sha256(
        b"".join(
            (HERE / name).read_bytes().replace(b"\r\n", b"\n")
            for name in ("PROTOCOL.md", "protocol.json")
        )
    ).hexdigest()


def table(n, rate):
    lo, hi = intervals(np.arange(n + 1), n, rate, True)
    pairs = [[int(x), int(y)] for x, y in zip(lo, hi, strict=True)]
    for k, (lower, upper) in enumerate(pairs):
        check_box(k, n, lower, upper, rate)
    return pairs


def maps():
    if RATES != (F(P["main_tail"]), F(P["control_tail"]), F(P["control_tail"])):
        raise ValueError("unregistered spending")
    endpoints = {}
    for d in P["designs"]:
        for size, rate in zip([d["n"], d["h"]], RATES[:2], strict=True):
            print("Checking", size, "trials at rate", rate, flush=True)
            endpoints[str(size)] = table(size, rate)
    return dict(protocol=digest(), grid=GRID, endpoints=endpoints)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    args.folder.mkdir(exist_ok=True, parents=True)
    output = args.folder / "bands.json"
    data = json.dumps(maps(), separators=(",", ":")) + "\n"
    if args.record:
        with output.open("x", encoding="utf8", newline="\n") as f:
            f.write(data)
    elif output.read_text(encoding="utf8") != data:
        raise ValueError("different endpoints")


if __name__ == "__main__":
    main()
