"""Descriptive, paired timings on archived inputs. No new simulation."""

from collections import Counter
import gzip
import json
from pathlib import Path
import platform
from statistics import fmean, median
import sys
from time import perf_counter_ns

from axiom.adaptive import plan
from axiom.refinement import refine_endpoint
from axiom_portable.verify import digest, require, tail_ok
from .audit import rebuild
from .design import B, CFG, TARGET, THRESHOLD, inputs, labels


def timings(measures):
    return dict(n=len(measures), median_ms=median(measures), mean_ms=fmean(measures))


def benchmark(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    require(audit["inputs"] == inputs() and not audit["failures"], "unverified study")
    policies = ("resolution", "triage")
    times = {name: [] for name in policies}
    refinements = []
    overlaps = Counter()
    for label in labels():
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for j in range(CFG["per_shard"]):
                base = json.loads(f.readline())["baseline"]
                native = base["choices"]["native"]["triage"]["request"]["action"]
                q = base["choices"]["stress"]["triage"]
                if q["candidate"] is not None:
                    side = q["request"]["numerical"]["gate"]
                    first = rebuild(base, "stress", "triage")["initial"]
                    start = perf_counter_ns()
                    dual = refine_endpoint(first, side)
                    refinements.append((perf_counter_ns() - start) / 1e6)
                    require(dual == q["candidate"], "different endpoint candidate")
                    overlaps[native] += 1
                if label != labels()[0] or j >= 200:
                    continue
                counts = base["first"]["counts"]
                if j == 0:
                    for name in policies:
                        plan(counts, TARGET, THRESHOLD, B, policy=name)
                for name in policies if j % 2 == 0 else policies[::-1]:
                    tail_ok.cache_clear()
                    start = perf_counter_ns()
                    result = plan(counts, TARGET, THRESHOLD, B, policy=name)
                    times[name].append((perf_counter_ns() - start) / 1e6)
                    require(
                        digest(result) == digest(rebuild(base, "native", name)),
                        "public API differs from the study",
                    )
    paired = [b - a for a, b in zip(*times.values(), strict=True)]
    report = dict(
        python=platform.python_version(),
        platform=platform.platform(),
        scope="First 200 native baselines, alternating order, fresh tail cache per plan",
        **{name: timings(t) for name, t in times.items()},
        paired_extra=timings(paired),
        stress_endpoint_only=timings(refinements) if refinements else None,
        native_actions_on_stress_attempts=dict(overlaps),
    )
    print(json.dumps(report, indent=2))
    (folder / "timing.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    benchmark(Path(sys.argv[1]))
