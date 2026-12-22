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
        and p["calibration_cost"] == 1
        and p["initial"]["target"] == 3
        and F(p["threshold"]) == D["T"]
        and F(*p["alpha"]) == D["ALPHA"],
        "plan outside discordance study design",
    )
    scores, actions = D["allocation"](p)
    cell = None
    if scores:
        bin_id, key = D["cell"](p)
        b = D["model"]()["bins"][bin_id]
        cell = dict(pending=b["n"], discordant=b["discordant"], conditional_wins=b["groups"][key])
    result = dict(
        verified_plan=V["digest"](p),
        main=n,
        calibration=k,
        ratio=str(F(n, k)),
        historical_counts=cell,
        original_action=actions["triage"],
        decision=V["decide"](*limits, D["T"]),
        budget=p["budget"],
        forecast=scores.get("forecast"),
        discordance_percent=round(100 * float(F(scores["forecast"]["discordance"])), 3)
        if scores
        else None,
        measure_win_given_discordance_percent=round(
            100 * float(F(scores["forecast"]["measure_given_discordance"])), 3
        )
        if scores
        else None,
        actions=actions,
        scope="Experimental scores only. The original triage request remains binding.",
    )
    return result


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
