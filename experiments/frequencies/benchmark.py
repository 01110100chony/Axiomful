"""Single-process timings for the full, verified public planning API."""

import csv
import gzip
import json
from pathlib import Path
from statistics import median, quantiles
import sys
from time import perf_counter_ns

from axiom.adaptive import plan
from axiom_portable.verify import require, tail_ok
from .design import B, C, CFG, TARGET, labels


def schedule():
    return ["sensitivity", "resolution", "contrast"]


def make(counts, policy):
    return plan(
        counts,
        TARGET,
        CFG["threshold"],
        B,
        calibration_cost=C,
        alpha=CFG["alpha"],
        protection=CFG["protection"],
        policy=policy,
    )


def run(folder):
    timings = []
    for label in labels():
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for i in range(12):
                item = json.loads(f.readline())["subject"]
                counts = item["plan"]["initial"]["counts"]
                order = schedule()
                if not timings:
                    for policy in order:
                        make(counts, policy)
                for j, policy in enumerate(order[i % 3 :] + order[: i % 3]):
                    # No policy inherits cached binomial tail checks from another.
                    tail_ok.cache_clear()
                    start = perf_counter_ns()
                    locked = make(counts, policy)
                    elapsed = perf_counter_ns() - start
                    request = item["plan"]["request"] if policy == "resolution" else item[policy]
                    require(locked["request"] == request, "policy replay changed")
                    timings.append(
                        dict(
                            shard=label,
                            replica=i,
                            order=j,
                            policy=policy,
                            action=request["action"],
                            elapsed_ns=elapsed,
                        )
                    )
    with (folder / "timings.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(timings[0]))
        writer.writeheader()
        writer.writerows(timings)
    results = {}
    for policy in schedule():
        for subset in ("all", "pending", "stop"):
            ms = [
                r["elapsed_ns"] / 1e6
                for r in timings
                if r["policy"] == policy
                and (subset == "all" or (r["action"] == "stop") == (subset == "stop"))
            ]
            if len(ms) > 1:
                results[policy + "_" + subset] = dict(
                    n=len(ms),
                    median_ms=median(ms),
                    p90_ms=quantiles(ms, n=10, method="inclusive")[8],
                )
    (folder / "timings.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
    print(results)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
