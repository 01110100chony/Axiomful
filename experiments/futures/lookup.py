"""Predict both one-block outcomes from a verified four-state cross plan."""

import argparse
import json
from pathlib import Path
from .audit import inspect as validate
from .design import allocation, V, T, CFG, ACTIONS
from .engine import predict


def inspect(p, c, shard=0, replica=0):
    limits = validate(p, c, p["calibration_cost"], p["budget"])
    if not (
        type(shard) is type(replica) is int
        and 0 <= shard < CFG["shards"]
        and 0 <= replica < CFG["per_shard"]
    ):
        raise ValueError("invalid internal seed key")
    banks = predict(p, shard, replica)
    primary = banks[0] if banks else None
    report = dict(
        plan_sha256=V["digest"](p),
        binding_action=p["request"]["action"],
        budget=p["budget"],
        price=p["calibration_cost"],
        baseline_decision=V["decide"](*limits, T),
        seed_key=[shard, replica, 0],
        eligible=primary is not None,
        scope="Research only. The verified request remains binding.",
    )
    if primary is None:
        report.update(status="outside_gate" if p["request"]["action"] in ACTIONS else "stopped")
        return report
    scores, actions = allocation(p, banks)
    _, other = allocation(p, banks[::-1])
    report.update(repeat_guarded=other["guarded"], repeat_long=other["long"])
    first = scores["banks"][0]
    report.update(
        raw_risk=scores["raw"] / 1e12, actions=actions, proposals=primary["chunks"] * CFG["worlds"]
    )
    if first is None:
        report.update(status="insufficient_worlds")
        return report
    a = actions["triage"]
    i = 1 + ACTIONS.index(a)
    cells = first["long"]
    report.update(
        status="override" if actions["guarded"] != a else "abstain",
        worlds=sum(cells),
        neither=cells[0],
        measure_only=cells[1],
        calibrate_only=cells[2],
        both=cells[3],
        predicted_loss=cells[3 - i] / sum(cells),
        predicted_win=cells[i] / sum(cells),
        predicted_gain=(cells[3 - i] - cells[i]) / sum(cells),
        empty_regions=first["infeasible"],
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--counts", type=Path, required=True)
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--replica", type=int, default=0)
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                inspect(V["load"](args.plan), V["load"](args.counts), args.shard, args.replica),
                indent=2,
            )
        )
    except (ValueError, KeyError, TypeError, OSError, IndexError, RuntimeError) as exc:
        parser.error(str(exc))
