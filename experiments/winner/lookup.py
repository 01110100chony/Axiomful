"""Compare baseline assignments for a verified plan. No action is changed."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
D, A, CFG = U["D"], U["A"], U["CFG"]
V, require = A["V"], A["require"]


def inspect(p, c):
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
        and p["calibration_cost"] in CFG["costs"]
        and p["initial"]["target"] == 3
        and F(p["threshold"]) == D["T"]
        and F(*p["alpha"]) == D["ALPHA"],
        "plan outside winner study design",
    )
    scores, actions = D["allocation"](p)
    q = scores.get("measure_ticks")
    return dict(
        verified_plan=V["digest"](p),
        original_action=actions["triage"],
        decision=V["decide"](*limits, D["T"]),
        main=n,
        calibration=k,
        price=p["calibration_cost"],
        budget=p["budget"],
        middle=scores.get("middle", False),
        measure_win_if_discordant_percent=None if q is None else round(q / 10**10, 3),
        calibration_win_if_discordant_percent=None
        if q is None
        else round((10**12 - q) / 10**10, 3),
        direct_gain_pp=None if q is None else round(scores["linear"]["direct"] / 10**11, 3),
        strong_forecast=scores.get("confident"),
        actions=actions,
        scope="Historical estimate conditional on one exclusive winner. Only the original triage plan is binding.",
        price_transfer=p["calibration_cost"] != 1,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("--counts", type=Path, required=True)
    args = p.parse_args()
    try:
        result = inspect(V["load"](args.plan), V["load"](args.counts))
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
