"""Recompute 26 study quantities and verify local stream digests."""

import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
A = U["A"]
require = A["require"]


def report(folder):
    rows, meta = A["read"](folder)
    require(not meta["failures"], "failed proofs")
    s = U["summarize"](rows, 0)
    require(s == json.loads((folder / "summary.json").read_bytes()), "changed summary")
    extra = folder / "diagnostics.json"
    if extra.exists():
        diagnostics = runpy.run_path(str(HERE / "diagnostics.py"))["analyze"](rows)
        require(diagnostics == json.loads(extra.read_bytes()), "changed diagnostics")
    repeat = folder / "reproduction.json"
    if repeat.exists():
        data = json.loads(repeat.read_text(encoding="utf-8-sig"))
        require(
            data["identical_records"] == len(rows)
            and data["sha256"] == {k: v["records_sha256"] for k, v in meta["cells"].items()},
            "changed reproduction",
        )
    keys = (
        "precision_full",
        "unflagged_loss",
        "sensitivity_full",
        "sensitivity_gain_score",
        "false_positive_gain_score",
        "exclusive_high",
        "exclusive_low",
        "gain_triage",
        "gain_score_only",
        "blind",
        "matched",
    )
    return dict(
        subjects=len(rows),
        pending=s["first"]["n"],
        losses=s["first"]["losses"],
        alerts=s["screen"]["full"]["high"]["n"],
        caught=s["screen"]["full"]["high"]["losses"],
        units="percent or percentage points [estimate, simultaneous lower, upper]",
        intervals={k: U["show"](s["intervals"][k]) for k in keys},
        detects_risk=s["screening"],
        additional_detection_over_scores=s["incremental"],
        adopt=s["adopt"],
    )


if __name__ == "__main__":
    print(
        json.dumps(
            report(
                Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "results/uncertainty"
            ),
            indent=2,
        )
    )
