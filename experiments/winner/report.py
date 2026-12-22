"""Check provenance and recompute conditional and operational contrasts from audited rows."""

from fractions import Fraction as F
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
A = U["A"]
require = A["require"]


def report(folder):
    rows, audit = A["read"](folder)
    require(not audit["failures"], "failed proof")
    s = U["summarize"](rows, 0)
    require(s == json.loads((folder / "summary.json").read_bytes()), "summary changed")
    repeat = folder / "reproduction.json"
    if repeat.exists():
        data = json.loads(repeat.read_text(encoding="utf-8-sig"))
        require(
            data["identical_records"] == len(rows)
            and data["sha256"] == {k: c["records_sha256"] for k, c in audit["cells"].items()},
            "reproduction manifest changed",
        )
    extra = folder / "diagnostics.json"
    if extra.exists():
        diag = runpy.run_path(str(HERE / "diagnostics.py"))["analyze"](rows)
        require(diag == json.loads(extra.read_bytes()), "diagnostics changed")
        for key in ("price_1", "price_2", "all"):
            group = s["middle"] if key == "all" else s["strata"][key]["middle"]
            for name, parts in diag[key]["probability_errors"].items():
                if parts:
                    require(
                        abs(parts["brier"] - group["predictions"]["brier"][name]) < 1e-14,
                        "wrong probability decomposition",
                    )

    def show(x):
        return [round(100 * float(F(x[k])), 3) for k in ("estimate", "low", "high")] if x else None

    return dict(
        cases=len(rows),
        pending=s["pending"]["n"],
        middle=s["middle"]["n"],
        exclusive_winners=s["middle"]["first"],
        repeat_exclusive=s["middle"]["second"],
        units="percent or percentage points [estimate, simultaneous lower, upper]",
        winner_accuracy={k: show(v) for k, v in s["accuracy"].items()},
        winner_gain_over_direct=show(s["conditional"]["direct"]),
        winner_gain_over_triage_by_calibration_price={k: show(v) for k, v in s["price"].items()},
        all_pending_gain_over_triage=show(s["operational"]["triage"]),
        adopt=s["promote"],
    )


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "results/winner"
    print(json.dumps(report(root), indent=2))
