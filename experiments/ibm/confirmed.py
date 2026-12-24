"""Report the restriction to verified physical measurement maps, no rematching."""

import argparse
import csv
import hashlib

from .archive import OUT, compare, json_bytes, require
from .run import read_records, report, table
from .transfer import summary

WIRING = "368064212eca68f87a335b5f09ba67118b7f0982dd27dd12d0e702ffa3bba342"


def confirmed(records, rows):
    expected = {(r.path, str(label)): r.chain for r in records for label in (0, 1)}
    maps = {}
    failures = set()
    for row in rows:
        if row["selected"] != "1":
            continue
        j, state = row["path"], row["state"]
        label = expected.pop((j, state))
        require(row["label"] == label, j)
        rounds = int(j.split("/")[1].split("_r")[1])
        layout = label.split("_")
        ok = (
            row["data"].split("_") == layout[::2]
            and row["syndrome"].split("_") == layout[1::2] * rounds
        )
        require(ok == (row["matches_label"] == "1"), j)
        if not ok:
            failures.add(j)
        maps[j, state] = (row["data"], row["syndrome"])
    require(not expected, "missing wire maps")
    different = [r.path for r in records if maps[r.path, "0"] != maps[r.path, "1"]]
    return failures, different


def cases(path):
    with path.open(encoding="ascii", newline="") as f:
        for row in csv.DictReader(f):
            for key in (
                "x_percent",
                "radius_pp",
                "covered",
                "wrong",
                "raw_wrong",
                "inverse_wrong",
                "rejected",
            ):
                if row.get(key):
                    row[key] = int(row[key])
            yield row


def subset():
    path = OUT / "wiring.csv"
    require(hashlib.sha256(path.read_bytes()).hexdigest() == WIRING, "wiring digest")
    records = read_records()
    with path.open(encoding="ascii") as f:
        failed, different = confirmed(records, csv.DictReader(f))
    eligible = {r.path for r in records} - failed
    main = [r for r in cases(OUT / "cases.csv") if {r["path"], r["calibration"]} <= eligible]
    paired = {r["path"] for r in main if r["arm"] == "transfer"}
    extra = [
        r
        for r in cases(OUT / "sensitivity.csv")
        if r["path"] in paired and r["calibration"] in eligible
    ]
    require(
        len(main) == 18 * len(eligible) + 2 * len(paired) and len(paired) == 16, "restricted cohort"
    )
    stats, details = report(main)
    stats.update(
        wiring_sha256=WIRING,
        layout_confirmed=len(eligible),
        excluded=sorted(failed),
        different_command_layouts=sorted(different),
        hardware_shots=sum(4 * r.n for r in records if r.path in eligible),
        exploratory=summary(extra, expected=5 * len(paired)),
        scope="Post hoc restriction to confirmed measurement maps. Original Fisher budgets retained.",
    )
    return {"confirmed.json": json_bytes(stats), "confirmed.csv": table(details)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    compare(subset(), parser.parse_args().write)
