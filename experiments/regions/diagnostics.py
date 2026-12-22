"""Descriptive decomposition and timed public API replay on archived subjects."""

from collections import Counter
import gzip
import json
from pathlib import Path
from statistics import fmean, median
import sys
from time import perf_counter_ns

from axiom.adaptive import plan, finish
from axiom_portable.verify import digest, require, tail_ok
from .design import ARMS, B, THRESHOLD, TARGET, labels
from .summarize import read_verified


def diagnostics(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    require(not audit["failures"], "missing arms")
    rows = read_verified(folder, audit)
    actions = Counter()
    wins = Counter()
    losses = Counter()
    aligned = [0] * 5
    for row in rows:
        a, b = (row["results"][arm] for arm in ("uniform", "cross"))
        transition = a["action"] + " to " + b["action"]
        actions[transition] += 1
        wins[transition] += int(a["correct"] < b["correct"])
        losses[transition] += int(a["correct"] > b["correct"])
        for i, chosen in enumerate(b["rows"]):
            aligned[i] += int(chosen == (0 if row["swap"] else 3))
    report = dict(
        transitions={
            k: dict(subjects=v, wins=wins[k], losses=losses[k]) for k, v in actions.items()
        },
        aligned_with_mapped_row=aligned,
    )
    (folder / "transitions.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(report)


def benchmark(folder, n=120):
    times = {k: [] for k in ARMS}
    finished = 0
    with gzip.open(folder / (labels()[0] + ".jsonl.gz"), "rb") as f:
        for j in range(n):
            record = json.loads(f.readline())
            counts = record["counts"]
            if j == 0:
                for arm in ARMS:
                    plan(
                        counts,
                        TARGET,
                        THRESHOLD,
                        B,
                        policy="triage",
                        region=arm,
                        focus_row=3 if arm == "focus" else None,
                    )
            shift = j % 3
            for arm in ARMS[shift:] + ARMS[:shift]:
                tail_ok.cache_clear()
                start = perf_counter_ns()
                p = plan(
                    counts,
                    TARGET,
                    THRESHOLD,
                    B,
                    policy="triage",
                    region=arm,
                    focus_row=3 if arm == "focus" else None,
                )
                times[arm].append((perf_counter_ns() - start) / 1e6)
                require(digest(p) == digest(record["plans"][arm]), "different public API plan")
                if p["request"]["spend"]:
                    proof, _ = finish(p, record["increments"][p["request"]["action"]])
                    require(
                        digest(proof["final"]) == digest(record["finals"][arm]),
                        "different terminal proof",
                    )
                    finished += 1
    report = dict(
        n=n,
        plans=n * len(ARMS),
        terminals=finished,
        planning_ms={name: dict(mean=fmean(v), median=median(v)) for name, v in times.items()},
    )
    (folder / "timing.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(report)


if __name__ == "__main__":
    diagnostics(Path(sys.argv[1]))
    benchmark(Path(sys.argv[1]))
