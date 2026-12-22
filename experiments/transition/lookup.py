"""Show the pooled empirical transition for a verified plan. No action is changed."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
D, A, CFG = U["D"], U["A"], U["CFG"]
V, require = A["V"], A["require"]


def inspect(p, c, folder):
    require(p["version"] == "axiom/triage-1", "expected symmetric triage")
    limits = V["verify_plan"](p, c)
    n, k = sum(c["y"]), sum(map(sum, c["cal"]))
    require(
        p["initial"].get("region", {}).get("mode") == "cross"
        and V["dimensions"](c) == (4, 4)
        and n in CFG["main"]
        and n + k == CFG["total"]
        and all(sum(col) == k // 4 for col in zip(*c["cal"]))
        and p["budget"] == p["calibration_cap"] == CFG["budget"]
        and p["calibration_cost"] == 1
        and p["initial"]["target"] == 3
        and F(p["threshold"]) == D["T"]
        and F(*p["alpha"]) == D["ALPHA"],
        "plan outside transition design",
    )
    scores, actions = D["allocation"](p)
    result = dict(
        verified_plan=V["digest"](p),
        main=n,
        calibration=k,
        ratio=str(F(n, k)),
        original_action=actions["triage"],
        decision=V["decide"](*limits, D["T"]),
        cohort=None,
    )
    if not scores:
        return result
    rows, report = A["read"](folder)
    require(not report["failures"], "failed proof in archive")
    # Conditioning on the generator's latent family or geometry would leak information.
    e = U["effect"]([r for r in rows if r["pending"] and r["main"] == n], "measure", "calibrate")
    cohort = dict(panel="pooled", advantage=U["direction"](e))
    if e:
        cohort.update(
            n=e["n"],
            measure_only=e["wins"],
            calibrate_only=e["losses"],
            gain_pp=round(100 * e["estimate"], 4),
            simultaneous_95_pp=[round(100 * float(F(e[x])), 4) for x in ("low", "high")],
        )
    return dict(
        result,
        cohort=cohort,
        row_action=actions["row"],
        full_action=actions["full"],
        scope="Synthetic average for a sampled ratio. The original plan remains binding.",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("--counts", type=Path, required=True)
    p.add_argument("--folder", type=Path, default=HERE.parents[1] / "results/transition")
    args = p.parse_args()
    try:
        result = inspect(V["load"](args.plan), V["load"](args.counts), args.folder)
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
