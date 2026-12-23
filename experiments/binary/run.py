"""Paired production replay and one additional seed for binary complement inference."""

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import numpy as np

from axiom.binary import band
from axiom.certificate import infer
from axiom.lp import InferenceError
from axiom_portable.verify import BINARY, verify
from experiments.comparison import design as d, run as old

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "results" / "binary"
FROZEN = "8639bd094d3f8912620a461013c0221e995a90232a319cb1736fc3d091696c80"
SEEDS = (1820369443, 3764910201)
MODES = ("uniform_projection", "binary")


def frozen_hash():
    return hashlib.sha256((HERE / "PROTOCOL.md").read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def sample(seed, i, j, x):
    """Same indexing and exact CDF cuts as the frozen comparison, with explicit seed."""
    a, b = d.P["profiles"][i]["response_percent"]
    budget = d.P["allocations"][j]
    sizes = (budget["main"], budget["per_state"], budget["per_state"])
    rates = (x * a + (100 - x) * b, 100 * a, 100 * b)
    gen = np.random.PCG64DXSM(np.random.SeedSequence([seed, i, j, x]))
    words = (gen.random_raw((d.N, 3)) >> 11).astype(np.int64)
    return np.column_stack(
        [
            np.searchsorted(d.edges(n, p), u, side="right")
            for n, p, u in zip(sizes, rates, words.T, strict=True)
        ]
    ), sizes


def production(counts, sizes, target, reference):
    table = d.count_table(counts, sizes)
    if reference is not None and target:
        reference = 1 - reference[1], 1 - reference[0]
    try:
        proof, bounds = infer(table, target, d.ALPHA)
    except InferenceError as exc:
        if reference is not None or "infeasible binary projection" not in str(exc):
            raise
        return None
    d.require(proof["version"] == BINARY, "default did not use complement inference")
    d.require(verify(proof, table) == bounds == reference, f"production mismatch at {table}")
    return bounds


def check_grids():
    tested = 0
    for n in (32, 256, 512):
        for k, ref in enumerate(d.band_table(n, d.REFERENCE)):
            d.require(band(k, n, d.ALPHA / 6) == ref, f"grid mismatch at {k}/{n}")
            tested += 1
    return tested


def check_edges():
    sizes = d.P["audit_edge_totals"]
    results = []
    for counts in d.P["audit_edge_counts"]:
        _, reference = d.paired_intervals(counts, sizes)
        for target in (0, 1):
            value = production(counts, sizes, target, reference)
            results.append(dict(counts=counts, target=target, interval=old.endpoint_row(value)))
    return results


def cell(seed, i, j, x, archive=None):
    counts, sizes = sample(seed, i, j, x)
    truth = 1 if F(x, 100) > d.THRESHOLD else -1
    masks = np.empty((2, d.N, len(old.EVENTS)), dtype=bool)
    widths = [0, 0]
    endpoints = ([], [])
    for row, observed in enumerate(counts):
        uniform, reference = d.paired_intervals(observed, sizes)
        actual = production(observed, sizes, 0, reference)
        d.require(d.contains(uniform, actual), "corrected interval outside uniform projection")
        for arm, value in enumerate((uniform, actual)):
            masks[arm, row] = old.mask(value, F(x, 100), truth)
            widths[arm] += d.width_ticks(value)
            endpoints[arm].append(old.endpoint_row(value))
    base = dict(
        seed=seed,
        profile=d.P["profiles"][i]["id"],
        allocation=d.P["allocations"][j]["id"],
        x_percent=x,
    )
    replay = dict(
        **base,
        counts_sha256=old.fingerprint(counts),
        uniform_sha256=old.fingerprint(endpoints[0]),
        binary_sha256=old.fingerprint(endpoints[1]),
    )
    if archive is not None:
        d.require(all(archive[k] == v for k, v in base.items() if k != "seed"), "changed cell")
        d.require(replay["counts_sha256"] == archive["counts_sha256"], "changed counts")
        d.require(replay["uniform_sha256"] == archive["intervals"][d.AXIOM], "uniform replay")
        d.require(replay["binary_sha256"] == archive["intervals"][d.REFERENCE], "reference replay")
    rates = []
    for method, outcomes, width in zip(MODES, masks, widths, strict=True):
        totals = dict(zip(old.EVENTS, map(int, outcomes.sum(axis=0)), strict=True))
        rates.append(dict(**base, method=method, **totals, width_sum=width))
    pair = base.copy()
    for name, a, b in zip(old.EVENTS, masks[0].T, masks[1].T, strict=True):
        pair[name + "_gain"] = int((b & ~a).sum())
        pair[name + "_loss"] = int((a & ~b).sum())
    pair["width_difference_sum"] = widths[1] - widths[0]
    return rates, pair, replay


def summarize(seed, rates, pairs):
    mc = old.limits(rates, pairs)
    d.require(mc["estimates"] == 1150, "unexpected analysis family")
    criteria = {k: F(v) for k, v in d.P["criteria"].items()}
    lower = min(row["covered_low"] for row in rates)
    singular = min(row["abstain_low"] for row in rates if row["profile"] == "singular")
    strong = min(
        row["correct_low"]
        for row in rates
        if (row["profile"], row["allocation"], row["x_percent"]) == ("strong", "balanced", 75)
    )
    focus = next(
        row
        for row in pairs
        if (row["profile"], row["allocation"], row["x_percent"]) == ("strong", "thin", 75)
    )
    passed = dict(
        coverage=F(lower, d.G) > criteria["each_method_coverage_lower_gt"],
        singular_abstention=F(singular, d.G) > criteria["singular_abstain_lower_gt"],
        strong_direction=F(strong, d.G) > criteria["strong_balanced_75_correct_lower_gt"],
    )
    if seed == SEEDS[1]:
        passed["replicated_correct_gain"] = focus["correct_net_low"] > 0
    return dict(
        seed=seed,
        paired_runs=len(pairs) * d.N,
        mc=mc,
        passed=passed,
        minimum_coverage_lower=lower,
        minimum_singular_abstention_lower=singular,
        minimum_strong_balanced_75_lower=strong,
        strong_thin_75_correct_net=[focus[k] for k in ("correct_net_low", "correct_net_high")],
        totals={
            m: {key: sum(r[key] for r in rates if r["method"] == m) for key in old.EVENTS}
            for m in MODES
        },
        changes={key: sum(row[key] for row in pairs) for key in old.PAIRED},
    )


def run():
    d.require(
        frozen_hash() == FROZEN and d.frozen_hash() == d.FROZEN and d.P["seed"] == SEEDS[0],
        "protocol changed",
    )
    grids = check_grids()
    edges = check_edges()
    archived = json.loads((old.OUT / "replay.json").read_bytes())["cells"]
    rates, pairs, replays, summaries = [], [], [], []
    for seed in SEEDS:
        rows, changes = [], []
        for i in range(len(d.P["profiles"])):
            for j in range(len(d.P["allocations"])):
                for x in d.P["x_percent"]:
                    archive = archived[len(changes)] if seed == SEEDS[0] else None
                    arms, pair, replay = cell(seed, i, j, x, archive)
                    rows.extend(arms)
                    changes.append(pair)
                    replays.append(replay)
        d.require(len(changes) == len(archived) == 50, "incomplete experiment")
        result = summarize(seed, rows, changes)
        summaries.append(result)
        print(f"{seed}: {result['paired_runs']:,} production comparisons matched", flush=True)
        rates.extend(rows)
        pairs.extend(changes)
    summary = dict(
        protocol_sha256=FROZEN,
        original_sha256=d.FROZEN,
        grid=d.G,
        replicates=d.N,
        grid_checks=grids,
        edge_checks=len(edges),
        edge_rejections=sum(e["interval"][0] < 0 for e in edges),
        replications=summaries,
    )
    return {
        "summary.json": old.json_bytes(summary),
        "rates.csv": old.csv_bytes(rates),
        "paired.csv": old.csv_bytes(pairs),
        "replay.json": old.json_bytes(dict(cells=replays, edges=edges)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    outputs = run()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
    for name, data in outputs.items():
        if args.write:
            (OUT / name).write_bytes(data)
        else:
            d.require((OUT / name).read_bytes() == data, f"replay differs: {name}")
    for rep in json.loads(outputs["summary.json"])["replications"]:
        print(rep["seed"], rep["passed"])


if __name__ == "__main__":
    main()
