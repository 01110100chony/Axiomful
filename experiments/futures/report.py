"""Recompute the analysis with Python alone and check archived consistency."""

from fractions import Fraction as F
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "summarize.py"))
A = R["A"]
require = A["require"]


def checked(folder):
    rows, meta = A["read"](folder)
    s = R["summarize"](rows, meta)
    require(s == json.loads((folder / "summary.json").read_bytes()), "different summary")
    return s, meta


def main(folder):
    s, meta = checked(folder)
    replay = json.loads((folder / "reproduction.json").read_bytes())
    other = json.loads((folder / "crosscheck.json").read_bytes())
    require(
        replay["identical_records"] == meta["trials"] == other["subjects"]
        and replay["sha256"] == {k: v["records_sha256"] for k, v in meta["cells"].items()}
        and other["certified_inner_endpoints"] == 4 * len(meta["cells"])
        and other["max_interval_difference"] < 5e-10,
        "incomplete replication",
    )
    print(f"{meta['trials']} subjects | {meta['pending']} pending | {s['gated']['n']} simulated")
    print(f"{meta['verified']} verified proofs | {meta['failures']} failures")
    print("Gain over triage in percentage points across pending cases")
    for name, e in [*s["extra"].items(), ("guarded", s["primary"]["triage"])]:
        print(
            f"{name:8s} {100 * e['estimate']:+.3f} [{100 * float(F(e['low'])):+.3f}, {100 * float(F(e['high'])):+.3f}]   {e['wins']} helped / {e['losses']} hurt"
        )
    print("Brier loss inside the gate")
    for name in ("raw", "short", "long"):
        print(name, round(s["prediction"][name]["brier"], 6))
    print("Policy promotion criteria met", s["tests_passed"])


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "results/futures")
