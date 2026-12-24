"""Create a reference lookup sheet or bind answers for one locked audit."""

import argparse
import csv
import json
from pathlib import Path
import runpy
import sys

audit = runpy.run_path(str(Path(__file__).resolve().parents[1] / "standalone/verification.py"))
v = audit["v"]
FIELDS = ["request_sha256", "position", "command"]


def lookup(record, request, sheet=None):
    audit["validate"](record)
    v.fields(request, "record_sha256 mask")
    digest = v.digest(request)
    mask = request["mask"]
    v.require(type(mask) is str and len(mask) == len(record["readouts"]), "invalid mask")
    commands = ["?" if x == "1" else "-" for x in mask]

    def verified():
        answer = dict(request_sha256=digest, commands="".join(commands))
        audit["summarize"](record, request, answer)
        return answer

    verified()
    positions = [i for i, c in enumerate(mask, 1) if c == "1"]
    if sheet is None:
        return [FIELDS, *([digest, i, ""] for i in positions)]
    with sheet.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        v.require(next(reader, None) == FIELDS, "invalid header")
        for expected, row in zip(positions, reader, strict=True):
            v.require(
                len(row) == 3 and row[:2] == [digest, str(expected)], "wrong request or position"
            )
            v.require(row[2] in ("0", "1", "?"), "fill each selected command with 0, 1 or ?")
            commands[expected - 1] = row[2]
    return verified()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("request", type=Path)
    parser.add_argument("--filled", type=Path, help="completed reference CSV in original order")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = lookup(v.load(args.record), v.load(args.request), args.filled)
        with args.out.open("x", encoding="utf8", newline="") as target:
            if args.filled is None:
                csv.writer(target, lineterminator="\n").writerows(data)
            else:
                json.dump(data, target, indent=2)
                target.write("\n")
    except (csv.Error, ValueError, OSError, RecursionError) as error:
        print(f"reference: {error}", file=sys.stderr)
        sys.exit(2)
