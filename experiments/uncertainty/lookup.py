"""Forecast an avoidable triage loss using a verified baseline only."""

import argparse
from pathlib import Path
import runpy
import json

A = runpy.run_path(str(Path(__file__).with_name("audit.py")))
V, D = A["V"], A["D"]


def inspect(p, c):
    limits = A["inspect"](p, c, p["calibration_cost"], p["budget"])
    scores, actions = D["allocation"](p)
    report = dict(
        plan_sha256=V["digest"](p),
        binding_action=actions["triage"],
        budget=p["budget"],
        price=p["calibration_cost"],
        baseline_decision=V["decide"](*limits, D["T"]),
        pending=bool(scores),
        actions=actions,
        scope="Synthetic error estimates only. The verified triage action remains binding.",
    )
    if scores:
        s = scores["signal"]
        report.update(
            projected_side="upper" if s["side"] else "lower",
            selected_and_other_sd=[v / 1e12 for v in s["sd"]],
            rank_reversal_proxy=s["reversal"] / 1e12,
            neutral_fallback=s["neutral"],
            estimated_loss_percent=round(scores["risk"]["full"] / 1e10, 4),
            estimated_loss_given_exclusive_percent=round(scores["direction"]["full"] / 1e10, 4),
            alert_threshold_percent=D["model"]()["cut"]["full"] / 1e10,
            alert=scores["flags"]["full"],
            intervention=actions["selective"] != actions["triage"],
            score_only_loss_percent=round(scores["risk"]["score"] / 1e10, 4),
        )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--counts", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(V["load"](args.plan), V["load"](args.counts)), indent=2))
    except (ValueError, KeyError, TypeError, OSError, IndexError) as exc:
        parser.error(str(exc))
