"""Research controls. The verified triage action remains binding."""

import argparse
import json
from pathlib import Path
from .audit import inspect as validate
from .engine import predict
from .design import allocation, CFG, V, S


def inspect(p, c, shard, index):
    validate(p, c, p["calibration_cost"], p["budget"])
    if not (
        type(shard) is type(index) is int
        and 0 <= shard < CFG["shards"]
        and 0 <= index < CFG["per_shard"]
    ):
        raise ValueError("invalid stream key")
    internal = predict(p, shard, index)
    scores, actions = allocation(p, internal, index)
    report = dict(
        plan_sha256=V["digest"](p),
        binding=actions["triage"],
        shard=shard,
        replica=index,
        eligible=internal is not None,
        scope="Design-informed synthetic controls only. Do not override the plan.",
    )
    if scores:
        report.update(
            models={
                k: dict(
                    gain_percent=[100 * b[k][0] / S for b in scores["draws"]],
                    loss_percent=scores["draws"][0][k][1] * 100 / S,
                    action=actions.get(k, actions["triage"]),
                )
                for k in scores["draws"][0]
            },
            worlds=[CFG["worlds"]] * 2
            + ([CFG["reference"]] * 2 if len(scores["draws"]) == 4 else []),
            exhausted=[[k for k, x in b.items() if x is None] for b in internal["banks"]],
        )
    return report


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("plan", type=Path)
    a.add_argument("--counts", type=Path, required=True)
    a.add_argument("--shard", type=int, required=True)
    a.add_argument("--replica", type=int, required=True)
    args = a.parse_args()
    try:
        print(
            json.dumps(
                inspect(V["load"](args.plan), V["load"](args.counts), args.shard, args.replica),
                indent=2,
            )
        )
    except (ValueError, KeyError, IndexError, TypeError, RuntimeError, OSError) as exc:
        a.error(str(exc))
