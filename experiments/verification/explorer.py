"""Build the offline Portuguese guide from the recorded rational endpoints."""

import argparse
import csv
from fractions import Fraction as F
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "results/verification"


def assemble():
    with (DATA / "archive.csv").open(encoding="ascii") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for k in (
            "x",
            "gap",
            "delta0",
            "delta1",
            "finite_max_gap_lo",
            "finite_max_gap_hi",
            "finite_prevalence_lo",
            "finite_prevalence_hi",
        ):
            row[k] = float(F(row[k]))
    curves = []
    for case in json.loads((DATA / "power.json").read_bytes()):
        curves.append(
            dict(
                snapshot=case["snapshot"],
                percent=case["percent"],
                plans=[
                    [r["labels"], float(F(r["detected"])), float(F(r["issued"]))]
                    for r in case["plans"]
                ],
            )
        )
    data = json.dumps([rows, curves], separators=(",", ":")).replace("<", r"\u003c")
    return (HERE / "explorer.html").read_text(encoding="utf8").replace("AUDIT_DATA", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    html = assemble()
    with parser.parse_args().output.open("x", encoding="utf8", newline="\n") as f:
        f.write(html)
