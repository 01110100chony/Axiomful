"""Check archived inputs and reproduce the paired price analysis using the standard library."""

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
    require(s == json.loads((folder / "summary.json").read_bytes()), "summary differs")
    repeat = folder / "reproduction.json"
    if repeat.exists():
        check = json.loads(repeat.read_text(encoding="utf-8-sig"))
        require(
            check["identical_records"] == len(rows)
            and check["sha256"] == {k: v["records_sha256"] for k, v in audit["cells"].items()},
            "different rerun",
        )
    show = U["display"]
    per = {}
    for p, g in s["prices"].items():
        m = g["middle"]
        per[p] = dict(
            calibration_draws=A["D"]["blocks"](p),
            measure_gain_pp=show(g["measure_vs_calibrate"]),
            exclusive_in_middle=m["exclusive"],
            hits=m["hits"],
            candidate_gain_vs_triage_pp=show(g["operational"]["triage"]),
            price_term_changes=g["switches"]["case"]["changes"],
        )
    return dict(
        baselines=s["n"],
        pending=s["pending"],
        common_middle=s["common_middle"],
        failures=s["failures"],
        units="percentage points [estimate, simultaneous lower, upper]",
        prices=per,
        equal_mix_candidate_gain_pp={k: show(e) for k, e in s["mixture"].items()},
        calibration_gain_cheaper_minus_dearer_pp={
            k: show(e) for k, e in s["calibration_gain"].items()
        },
        adopt=s["adopt"],
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "results/pricing"
    print(json.dumps(report(folder), indent=2))
