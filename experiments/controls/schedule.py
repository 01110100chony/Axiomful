"""Create the prespecified shared-path order or reduce one complete labelled run to counts."""

import argparse
import csv
import json
from pathlib import Path

CONFIG = json.loads(Path(__file__).with_name("protocol.json").read_bytes())
DESIGNS = {d["name"]: d for d in CONFIG["designs"]}
HEADER = ["draw", "round", "source", "readout"]


def order(n, h):
    if type(n) is not int or type(h) is not int or h <= 0 or n <= 0 or n % h:
        raise ValueError("requires equal positive integer blocks")
    width = n // h
    for block in range(h):
        first = block * (width + 2) + 1
        yield first, block + 1, "state0"
        for offset in range(1, width + 1):
            yield first + offset, block + 1, "unknown"
        yield first + width + 1, block + 1, "state1"


def template(file, n, h):
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(HEADER)
    for row in order(n, h):
        writer.writerow([*row, ""])


def reduce_log(file, n, h):
    reader = csv.reader(file, strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("invalid header")
    counts = {"y": [0, 0], "cal": [[0, 0], [0, 0]]}
    for idx, block, source in order(n, h):
        row = next(reader, None)
        if not row or len(row) != 4 or row[:3] != [str(idx), str(block), source]:
            raise ValueError(f"wrong or missing observation at draw {idx}")
        if row[3] not in ("0", "1"):
            raise ValueError(f"expected binary readout at draw {idx}")
        outcome = int(row[3])
        if source == "unknown":
            counts["y"][outcome] += 1
        else:
            counts["cal"][outcome][int(source == "state1")] += 1
    if next(reader, None) is not None:
        raise ValueError("extra observation")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", choices=DESIGNS, required=True)
    parser.add_argument(
        "--observed", type=Path, help="completed CSV to reduce, omit for a blank schedule"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    design = DESIGNS[args.design]
    n, h = design["n"], design["h"]
    try:
        if args.observed is None:
            with args.out.open("x", encoding="utf8", newline="") as f:
                template(f, n, h)
        else:
            with args.observed.open(encoding="utf-8-sig", newline="") as f:
                counts = reduce_log(f, n, h)
            with args.out.open("x", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(counts, indent=2) + "\n")
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
