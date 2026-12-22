"""Exploratory decomposition of predictive instability and physical performance."""

from fractions import Fraction as F
from statistics import fmean
from pathlib import Path
import runpy
import sys

S = runpy.run_path(str(Path(__file__).with_name("summarize.py")))
A = S["A"]


def diagnostics(rows):
    perf = {}
    for key in ("outcomes", "repeat"):
        perf[key] = {}
        for arm in S["ARMS"]:
            obs = [r[key][r["actions"][arm]] for r in rows]
            perf[key][arm] = dict(
                n=len(rows),
                width=fmean(float(F(o["upper"]) - F(o["lower"])) for o in obs),
                correct=sum(o["correct"] for o in obs),
                covered=sum(o["covered"] for o in obs),
                inconclusive=sum(o["decision"] == "inconclusive" for o in obs),
            )
    paired = [
        r for r in rows if r["pending"] and r["scores"]["banks"] and all(r["scores"]["banks"])
    ]
    simulation = {}
    for name, m in (("short", 32), ("long", 256)):

        def gain(r, j):
            w, lost = S["counts"](r, name, j)
            return (w - lost) / m

        x = [gain(r, 0) for r in paired]
        y = [gain(r, 1) for r in paired]
        noise = fmean((a - b) ** 2 / 2 for a, b in zip(x, y, strict=True))
        groups = {}
        for sign, group in (
            ("both_positive", [r for r in paired if min(gain(r, 0), gain(r, 1)) > 0]),
            ("split", [r for r in paired if S["unstable"](r, name)]),
            ("both_nonpositive", [r for r in paired if max(gain(r, 0), gain(r, 1)) <= 0]),
        ):
            if not group:
                continue
            groups[sign] = dict(
                n=len(group),
                predicted=fmean((gain(r, 0) + gain(r, 1)) / 2 for r in group),
                first=sum(S["delta"](r) for r in group),
                repeat=sum(S["delta"](r, "repeat") for r in group),
            )
        simulation[name] = dict(rms_noise=noise**0.5, groups=groups)
    return dict(performance=perf, conditional_simulation=simulation)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    rows, meta = A["read"](folder)
    A["require"](not meta["failures"], "missing endpoints")
    A["save"](folder / "diagnostics.json", diagnostics(rows))
