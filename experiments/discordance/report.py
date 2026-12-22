"""Check provenance and recompute discordance and policy contrasts from audited rows."""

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

    def show(x):
        return [round(100 * float(F(x[k])), 3) for k in ("estimate", "low", "high")] if x else None

    g = s["groups"]["all"]
    return dict(
        cases=len(rows),
        pending=g["n"],
        first_pair_discordant=g["first"],
        repeat_same_winner=g["same_winner"],
        repeat_opposite_winner=g["opposite"],
        repeat_tie=g["repeat_tie"],
        units="100 times estimate with simultaneous lower and upper limits",
        rates={k: show(v["rate"]) for k, v in s["groups"].items()},
        high_minus_low=show(s["high_minus_low"]["rate"]),
        mean_squared_conditional_gap=show(g["reproducible"]),
        gated_vs_triage=show(s["policy"]["gated_vs_triage"]),
        promote=s["promote"],
    )


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "results/discordance"
    print(json.dumps(report(root), indent=2))
