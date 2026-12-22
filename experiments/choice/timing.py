"""Time matched pending plans and compare public output to the archived proofs."""

import gzip
import json
from pathlib import Path
from statistics import fmean, median
import sys
from time import perf_counter_ns

from axiom.adaptive import finish, plan
from axiom_portable.verify import digest, require, tail_ok
from .audit import reference_plan
from .design import B, TARGET, THRESHOLD, SUITES, labels


def pending(folder, suite, limit):
    count = 0
    for label in labels():
        if not label.startswith(suite + "_"):
            continue
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for line in f:
                r = json.loads(line)
                if r["ends"]:
                    yield r
                    count += 1
                    if count == limit:
                        return
    raise ValueError("too few pending plans")


def benchmark(folder, per_suite=60):
    arms = ["triage", "adjusted"]
    timings = {a: [] for a in arms}
    for suite in SUITES:
        for j, r in enumerate(pending(folder, suite, per_suite)):

            def make(a):
                return plan(r["counts"], TARGET, THRESHOLD, B, policy=a, region="cross")

            if j == 0:
                for a in arms:
                    make(a)
            for a in arms if j % 2 == 0 else reversed(arms):
                tail_ok.cache_clear()
                start = perf_counter_ns()
                p = make(a)
                timings[a].append((perf_counter_ns() - start) / 1e6)
                expected = r["plan"] if a == "adjusted" else reference_plan(r["plan"])
                require(digest(p) == digest(expected), "planner output differs")
                action = p["request"]["action"]
                cert, _ = finish(p, r["increments"][action])
                require(
                    digest(cert["final"]) == digest(r["ends"][action]), "terminal output differs"
                )
    report = dict(
        pending_per_suite=per_suite,
        plans_and_terminals=sum(map(len, timings.values())),
        planning_ms={a: dict(mean=fmean(t), median=median(t)) for a, t in timings.items()},
    )
    (folder / "timing.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(report)


if __name__ == "__main__":
    benchmark(Path(sys.argv[1]))
