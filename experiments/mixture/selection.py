"""Descriptive selection diagnostics for the independent focused sample."""

from fractions import Fraction as F
from pathlib import Path
import json
import runpy
import sys

C = runpy.run_path(str(Path(__file__).with_name("confirm.py")))
U, require = C["U"], C["require"]


def part(rows):
    pending = [r for r in rows if r["pending"]]
    delta = [U["reward"](r, "measure") - U["reward"](r, "calibrate") for r in pending]
    gain = F(sum(delta), len(delta)) if delta else None
    return dict(
        total=len(rows),
        n=len(delta),
        wins=delta.count(1),
        losses=delta.count(-1),
        conditional=str(gain) if delta else None,
        unconditional=str(F(sum(delta), len(rows))) if rows else None,
    )


def decompose(groups, key):
    levels = sorted({key(r) for rows in groups.values() for r in rows})
    cells = {
        k: {level: part([r for r in rows if key(r) == level]) for level in levels}
        for k, rows in groups.items()
    }
    totals = {k: part(rows) for k, rows in groups.items()}
    result = dict(cells=cells, within=None, composition=None)
    if any(not g["n"] for strata in cells.values() for g in strata.values()):
        return result
    within = composition = F(0)
    for level in levels:
        low, high = [cells[m][level] for m in ("low", "high")]
        x, y = F(low["conditional"]), F(high["conditional"])
        p, q = F(low["n"], totals["low"]["n"]), F(high["n"], totals["high"]["n"])
        within += (p + q) * (x - y) / 2
        composition += (p - q) * (x + y) / 2
    require(
        within + composition == F(totals["low"]["conditional"]) - F(totals["high"]["conditional"]),
        "lost contrast",
    )
    return dict(result, within=str(within), composition=str(composition))


def main(folder):
    report = json.loads((folder / "audit.json").read_bytes())
    require(not report["failures"], "failed proofs")
    groups = C["read"](folder, report)

    def margin(r):
        return str(C["CFG"]["margins"][r["indices"][5]]).zfill(3)

    def theta(r):
        return ("+" if r["indices"][4] else "-") + margin(r)

    result = dict(
        totals={k: part(rows) for k, rows in groups.items()},
        by_family=decompose(groups, lambda r: r["family"]),
        by_margin=decompose(groups, margin),
        by_signed_margin=decompose(groups, theta),
        by_family_and_side=decompose(groups, lambda r: r["family"] + theta(r)[0]),
    )
    C["A"]["save"](folder / "selection.json", result)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
