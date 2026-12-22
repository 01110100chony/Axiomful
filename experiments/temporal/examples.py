"""Illustrative ordered runs. Seeds here are for fixture reproduction only."""

import argparse
import csv
import io
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from axiom.temporal import certify, write_schedule
from .design import P, UNIT, rates, require


def fixtures():
    file = io.StringIO()
    write_schedule(file, Random(P["seed"] + 1))
    schedule = file.getvalue()
    samples = {"plan.csv": schedule}
    with TemporaryDirectory() as tmp:
        plan = Path(tmp) / "plan.csv"
        plan.write_text(schedule, encoding="utf8", newline="\n")
        cases = (("ramp", 55), ("phase_up", 50), ("alternating", 45))
        for i, (name, x) in enumerate(cases):
            profile = next(p for p in P["profiles"] if p["id"] == name)
            rng = Random(P["seed"] + 2 + i)
            rows = list(csv.reader(io.StringIO(schedule)))
            for row in rows[1:]:
                cycle, slot, role, _ = row
                p = rates(profile, x, (int(cycle) - 1) // 128)[int(slot) - 1][
                    ("Q", "A", "B").index(role)
                ]
                row[3] = "0" if rng.randrange(UNIT) < p else "1"
            stream = io.StringIO()
            csv.writer(stream, lineterminator="\n").writerows(rows)
            path = Path(tmp) / (name + ".csv")
            samples[path.name] = stream.getvalue()
            path.write_text(stream.getvalue(), encoding="utf8", newline="\n")
            proof, report = certify(plan, path)
            samples[name + ".json"] = json.dumps(proof, indent=2) + "\n"
            print(name, x, report["decision"])
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    for name, data in fixtures().items():
        path = args.folder / name
        if args.record:
            with path.open("x", encoding="utf8", newline="\n") as f:
                f.write(data)
        else:
            require(path.read_bytes() == data.encode(), "fixture differs " + name)


if __name__ == "__main__":
    main()
