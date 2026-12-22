"""Recompute headline results from the two audited archives using standard Python."""

from fractions import Fraction as F
import json
from pathlib import Path
import runpy
import sys

C = runpy.run_path(str(Path(__file__).with_name("confirm.py")))
U, require = C["U"], C["require"]


def load(folder, filename):
    return json.loads((folder / filename).read_bytes())


def display(effect):
    return [round(float(F(effect[k])) * 100, 3) for k in ("estimate", "low", "high")]


def report(grid, follow):
    rows, audit = U["A"]["read"](grid)
    require(not audit["failures"], "failed initial proof")
    summary = U["summarize"](rows, 0)
    require(summary == load(grid, "summary.json"), "changed initial summary")
    check = load(follow, "audit.json")
    require(not check["failures"], "failed follow-up proof")
    groups = C["read"](follow, check)
    counts = {}
    for key, part in groups.items():
        xs = [U["reward"](s, "measure") - U["reward"](s, "calibrate") for s in part if s["pending"]]
        counts[key] = dict(n=len(xs), wins=xs.count(1), losses=xs.count(-1))
    result = C["contrast"](counts["low"], counts["high"])
    saved = load(follow, "summary.json")
    require(
        saved["inputs"] == C["inputs"]()
        and result == saved["contrast"]
        and all(
            saved["groups"][k][field] == value
            for k, group in counts.items()
            for field, value in group.items()
        ),
        "changed follow-up contrast",
    )
    return dict(
        units="percentage points [estimate, lower, upper]",
        primary_2_over_3=display(summary["primary"]),
        independent_7_over_13_block_16384=display(result),
        pending_pairs=counts,
        weighted_vs_triage=display(summary["comparisons"]["weighted_vs_triage"]),
        promote_weighted=summary["promote_weighted"],
    )


if __name__ == "__main__":
    root = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "results"
    )
    print(json.dumps(report(root / "mixture", root / "mixture-confirmation"), indent=2))
