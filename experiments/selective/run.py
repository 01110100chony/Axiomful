"""Replay the frozen selective-risk study and both portable examples."""

import argparse
from bisect import bisect_right
from fractions import Fraction as F
from functools import cache
import hashlib
from itertools import accumulate
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from axiom.certificate import infer
from axiom.events import read_events
from axiom.lp import InferenceError
from axiom_portable import selective as s, verify as v
from experiments.binary.exact import masses
from experiments.comparison import design as d, run as old
from . import law

HERE = Path(__file__).resolve().parent
OUT = law.ROOT / "results" / "selective"
EX = law.ROOT / "examples" / "selective"
PROTOCOL = "2ea7421f4f75a41b17c68629424282b5fbeb98a328eb5865d17833388f330ccf"
N = 2048
SEEDS = (274133, 630941)
POPULATIONS = ("mixture", "boundary", "optical", "shifted")


def validation_plan(population):
    return dict(
        mode="validation",
        population=population,
        target=0,
        threshold="0.5",
        totals=[512, 32, 32],
        risk="0.05",
        cases=N,
        alpha="0.05",
        delta="0.05",
    )


def optical_parameters():
    folder = law.ROOT / "examples/optical"
    raw, _ = read_events(folder / "pooled/plan.json", folder / "pooled/events.csv")
    held = json.loads((folder / "holdout.json").read_bytes())
    d.require(raw["cal"] == [[293, 1], [3, 898]] and raw["y"] == [179, 534], "optical data changed")
    d.require(
        held[0][0] == 178
        and sum(held[0]) == 179
        and sum(r[0] for r in held) == 178
        and sum(map(sum, held)) == 713,
        "optical gold changed",
    )
    return F(293, 296), F(1, 899), F(178, 178), F(1, 535)


@cache
def cdf(n, p):
    return tuple(accumulate(masses(n, p)))


def sample(rng, population):
    if population == "mixture":
        a, b = (F(z, 100) for z in rng.choice(d.P["profiles"])["response_percent"])
        x = F(rng.choice(d.P["x_percent"]), 100)
        u, w = a, b
    elif population == "boundary":
        a, b, x = F(88, 100), F(32, 100), F(1, 2)
        u, w = a, b
    else:
        a, b, u, w = F(293, 296), F(1, 899), F(1), F(1, 535)
        x = rng.choice([F(1, 4), F(3, 4)])
        if population == "shifted" and rng.randrange(10) == 0:
            u, w = w, u

    def draw(n, p):
        ends = cdf(n, p)
        return bisect_right(ends, rng.randrange(ends[-1]))

    row = (draw(512, x * u + (1 - x) * w), draw(32, a), draw(32, b))
    return row, s.DIRECTIONS[int(x > d.THRESHOLD)]


def cases(rng, plan):
    records = []
    for _ in range(N):
        row, truth = sample(rng, plan["population"])
        raw = s.raw_decision(plan, row)
        counts = d.count_table(row, plan["totals"])
        try:
            cert, bounds = infer(counts, 0)
        except InferenceError as exc:
            if "infeasible binary projection" not in str(exc):
                raise
            expected = s.ABSTAIN
        else:
            d.require(
                cert["version"] == v.BINARY and v.verify(cert, counts) == bounds, "binary proof"
            )
            expected = v.decide(*bounds, d.THRESHOLD)
        d.require(raw == expected, "policy disagrees with production")
        records.append((row, truth, raw))
    return records


def log_bytes(records):
    lines = [s.HEADER]
    for index, ((y, a, b), truth, _) in enumerate(records, 1):
        lines.append(f"{index},{y},{a},{b},{truth}")
    return ("\n".join(lines) + "\n").encode("ascii")


def score(records, policy):
    metrics = {}
    for key in s.DIRECTIONS:
        selected = [truth for _, truth, raw in records if key == raw and policy[key]["enabled"]]
        n = len(selected)
        wrong = sum(truth != key for truth in selected)
        metrics[key] = dict(issued=n, wrong=wrong, risk=str(F(wrong, n)) if n else None)
    issued = sum(m["issued"] for m in metrics.values())
    errors = sum(m["wrong"] for m in metrics.values())
    return dict(
        issued=issued,
        wrong=errors,
        risk=str(F(errors, issued)) if issued else None,
        by_direction=metrics,
    )


def demonstrate(plan, cert, counts, path, assume):
    default = s.apply(plan, cert, counts, path)
    asserted = s.apply(plan, cert, counts, path, assume=assume)
    d.require(
        default["decision"] == s.ABSTAIN and default["status"] == "assumptions_required",
        "unsafe default",
    )
    d.require(
        asserted["decision"] == "above" and not asserted["assumptions_verified"], "example decision"
    )
    return {
        "plan.json": old.json_bytes(plan),
        "certificate.json": old.json_bytes(cert),
        "counts.json": old.json_bytes(counts),
    }


def population_study(files):
    optical_parameters()
    runs = []
    for seed in SEEDS:
        clean = None
        for index, name in enumerate(POPULATIONS):
            plan = validation_plan(name)
            rng = random.Random(seed + 1000000 * index)
            holdout = cases(rng, plan)
            test = cases(rng, plan)
            csv = log_bytes(holdout)
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / "validation.csv"
                path.write_bytes(csv)
                cert = s.certify(plan, path)
                policy = cert["evidence"]["directions"]
                for key, record in policy.items():
                    selected = [truth for _, truth, raw in holdout if raw == key]
                    d.require(
                        record["released"] == len(selected)
                        and record["wrong"] == sum(k != key for k in selected),
                        "audit counts",
                    )
                if name == "optical":
                    clean = policy
                    if seed == SEEDS[0]:
                        # Keep a reproducible first above record for the walkthrough.
                        counts = d.count_table(
                            next(t[0] for t in test if t[2] == "above"), plan["totals"]
                        )
                        items = demonstrate(plan, cert, counts, path, "population")
                        files.update({EX / "validation" / k: v for k, v in items.items()})
                        files[EX / "validation/validation.csv"] = csv
            raw = score(test, {k: {"enabled": True} for k in s.DIRECTIONS})
            result = dict(
                seed=seed,
                population=name,
                validation=cert["evidence"],
                test_sha256=hashlib.sha256(log_bytes(test)).hexdigest(),
                raw=raw,
                retained=score(test, policy),
            )
            if name == "shifted":
                result["transferred_clean"] = score(test, clean)
            runs.append(result)
        print(f"Seed {seed} matched {2 * N * len(POPULATIONS)} production cases", flush=True)
    return runs


def run():
    digest = hashlib.sha256((HERE / "PROTOCOL.md").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    d.require(digest == PROTOCOL and d.frozen_hash() == d.FROZEN, "protocol changed")
    files = {}
    cutoffs = law.cutoff_table()
    grid, designs = law.grid()
    simulations = population_study(files)
    example = designs["thin"]
    counts = v.load(law.ROOT / "examples/binary/counts.json")
    items = demonstrate(example["plan"], example, counts, None, "separation")
    files.update({EX / "separated" / k: v for k, v in items.items()})
    qualified = [r for r in grid if r["eligible"]]
    passed = dict(
        eligible_cells=len(qualified) == 8
        and all(
            r["risk_ceil"] <= law.RISK * d.G and r["correct_floor"] >= d.G // 10 for r in qualified
        ),
        falsified_without_premises=any(
            not r["eligible"] and r["risk_floor"] > law.RISK * d.G for r in grid
        ),
        optical_enabled=all(
            all(p["enabled"] for p in r["validation"]["directions"].values())
            for r in simulations
            if r["population"] == "optical"
        ),
        boundary_shifted_blocked=all(
            not any(p["enabled"] for p in r["validation"]["directions"].values())
            for r in simulations
            if r["population"] in ("boundary", "shifted")
        ),
        transfer_failure=all(
            r["transferred_clean"]["issued"] and F(r["transferred_clean"]["risk"]) > law.RISK
            for r in simulations
            if r["population"] == "shifted"
        ),
    )
    summary = dict(
        protocol_sha256=PROTOCOL,
        baseline_protocol=d.FROZEN,
        passed=passed,
        cutoff_sizes=2049,
        first_zero_error_n=cutoffs[0]["first_n"],
        grid=d.G,
        qualified=len(qualified),
        simulated_cases=len(simulations) * 2 * N,
        cohort_size=N,
        replications=simulations,
        designs=designs,
    )
    files[OUT / "grid.csv"] = old.csv_bytes(grid)
    files[OUT / "cutoffs.csv"] = old.csv_bytes(cutoffs)
    files[OUT / "summary.json"] = old.json_bytes(summary)
    return files, passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    outputs, passed = run()
    for path, data in outputs.items():
        if args.write:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        else:
            d.require(path.read_bytes() == data, f"replay differs at {path}")
    print(passed)
    d.require(all(passed.values()), "study criterion failed")
