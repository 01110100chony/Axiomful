"""Check provenance and recompute estimation and policy contrasts from audited rows."""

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
    e = s["estimates"]["all"]

    def show(t):
        if not t:
            return None
        return [round(float(F(t[k])) * 100, 3) for k in ("estimate", "low", "high")]

    return dict(
        subjects=e["n"],
        shift_mae_pp=100 * e["shift"]["mae"],
        within_two_pp=e["shift"]["accurate"],
        resolved_signs=e["n"] - e["signs"].get("unresolved", 0),
        wrong_signs=e["wrong_sign"],
        pending=s["pending"]["n"],
        units="percentage points [estimate, simultaneous lower, upper]",
        accuracy_vs_zero=show(s["accuracy"]["zero"]),
        augmented_vs_base=show(s["policies"]["augmented_vs_base"]),
        augmented_vs_triage=show(s["policies"]["augmented_vs_triage"]),
        low_minus_high=show(s["low_minus_high"]),
        promote=s["promote_augmented"],
    )


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "results/observable"
    print(json.dumps(report(root), indent=2))
