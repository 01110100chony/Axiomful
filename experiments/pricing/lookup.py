"""Inspect pre-acquisition recommendations on the same baseline at three exact prices."""

import argparse
import json
from pathlib import Path
import runpy

A = runpy.run_path(str(Path(__file__).with_name("audit.py")))
V = A["V"]


def inspect(plans, counts):
    V["fields"](plans, " ".join(A["PRICES"]))
    result = {}
    ref = plans[A["PRICES"][0]]
    for price in A["PRICES"]:
        plan = plans[price]
        _, data = A["inspect"](plan, counts)
        A["require"](
            plan["calibration_cost"] == price
            and all(
                V["digest"](plan[k]) == V["digest"](ref[k])
                for k in ("initial", "candidate", "points")
            ),
            "unmatched plan",
        )
        result[price] = dict(
            plan_sha256=V["digest"](plan),
            calibration_observations=A["D"]["blocks"](price),
            binding_action=plan["request"]["action"],
            middle=data["middle"],
            actions=data["actions"],
            predicted_measure_percent_if_exclusive={
                k: round(v / 10**10, 3) for k, v in data["probabilities"].items()
            },
        )
    return dict(
        budget=A["B"],
        scope="Only the chosen price's original triage request is binding. Forecasts condition on a unique winner.",
        prices=result,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plans", type=Path)
    parser.add_argument("--counts", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(V["load"](args.plans), V["load"](args.counts)), indent=2))
    except (ValueError, KeyError, TypeError, OSError, IndexError) as exc:
        parser.error(str(exc))
