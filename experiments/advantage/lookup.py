"""Match an already verified triage plan to the held-out synthetic cohort. Read only."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
A, D, CFG = U["A"], U["D"], U["CFG"]
V = A["V"]
require = V["require"]


def inspect(p, counts, root):
    require(p["version"] == "axiom/triage-1", "expected symmetric triage plan")
    limits = V["verify_plan"](p, counts)
    c = p["initial"]["counts"]
    n, k = sum(c["y"]), sum(map(sum, c["cal"]))
    require(
        p["initial"].get("region", {}).get("mode") == CFG["region"]
        and p["initial"]["target"] == CFG["target"]
        and F(*p["alpha"]) == D["ALPHA"]
        and F(p["threshold"]) == D["T"]
        and p["calibration_cost"] == 1
        and p["calibration_cap"] == p["budget"]
        and p["budget"] in CFG["budgets"]
        and [n, k] in CFG["sizes"]
        and V["dimensions"](c) == (4, 4)
        and all(sum(col) == k // 4 for col in zip(*c["cal"])),
        "plan outside study design",
    )
    action = p["request"]["action"]
    base = dict(
        verified_plan=V["digest"](p),
        original_action=action,
        decision=V["decide"](*limits, D["T"]),
        main=n,
        calibration=k,
        budget=p["budget"],
    )
    if action not in D["ACTIONS"]:
        return dict(**base, cohort=None)
    model = A["bound_model"](root / "validation", root / "development")
    rows, audit = A["read"](root / "validation", "validation", model)
    require(not audit["failures"], "failed validation proof")
    f, actions = D["allocation"](p, model)
    group = f["group"]
    matched = [r for r in rows if r["pending"] and r["baseline"]["group"] == group]
    e = U["effect"](matched, "measure", "calibrate")
    cohort = dict(group=group, n=len(matched), advantage=U["direction"](e))
    if e:
        cohort.update(
            measure_only=e["wins"],
            calibrate_only=e["losses"],
            gain_pp=round(100 * e["estimate"], 4),
            simultaneous_95_pp=[round(100 * float(F(e[key])), 4) for key in ("low", "high")],
        )
    return dict(
        **base,
        contrast=f["contrast"],
        cohort=cohort,
        experimental_action=actions["learned"],
        experimental_score=f["estimate"],
        scope="Descriptive synthetic cohort. The interval concerns average paired gain. The original plan stays binding.",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("--counts", type=Path, required=True)
    p.add_argument("--root", type=Path, default=HERE.parents[1] / "results/advantage")
    args = p.parse_args()
    try:
        result = inspect(V["load"](args.plan), V["load"](args.counts), args.root)
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
