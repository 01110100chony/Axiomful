"""Regenerate or verify the frozen binary AXIOM comparison."""

import argparse
import csv
from decimal import Decimal, ROUND_CEILING, localcontext
from fractions import Fraction as F
import hashlib
from io import StringIO
import json

import numpy as np
import scipy

from axiom.boxes import intervals
from axiom_portable.verify import tail_ok
from . import audit, design as d

OUT = d.HERE.parents[1] / "results" / "comparison"
EVENTS = ("covered", "unavailable", "abstain", "correct", "wrong")
PAIRED = tuple(f"{event}_{change}" for event in EVENTS for change in ("gain", "loss"))


def mask(interval, x, truth):
    direction = d.decision(interval)
    return (
        d.covers(interval, x),
        interval is None,
        direction == 0,
        direction == truth,
        direction == -truth,
    )


def endpoint_row(interval):
    if interval is None:
        return (-1, 1, -1, 1)
    lo, hi = interval
    return lo.numerator, lo.denominator, hi.numerator, hi.denominator


def fingerprint(values):
    return hashlib.sha256(np.array(values, dtype="<i8").tobytes()).hexdigest()


def cell(profile_index, allocation_index, x_percent):
    counts, sizes = d.sample(profile_index, allocation_index, x_percent)
    x = F(x_percent, 100)
    truth = 1 if x > d.THRESHOLD else -1
    selected = {i: audit.check_row(counts[i], sizes, x) for i in d.P["audit_rows"]}
    comparable = ([], [])
    endpoint_rows = ([], [])
    widths = np.empty((2, d.N), dtype=np.int64)
    near_threshold = near_truth = 0
    for index, observed in enumerate(counts):
        axiom, reference = d.paired_intervals(observed, sizes)
        d.require(d.contains(axiom, reference), "binary reference is outside the uniform region")
        for method, interval in enumerate((axiom, reference)):
            comparable[method].append(mask(interval, x, truth))
            endpoint_rows[method].append(endpoint_row(interval))
            widths[method, index] = d.width_ticks(interval)
        near_threshold += d.near(axiom, d.THRESHOLD, audit.ENDPOINT_TOLERANCE)
        near_truth += d.near(axiom, x, audit.ENDPOINT_TOLERANCE)

    base = dict(
        profile=d.P["profiles"][profile_index]["id"],
        allocation=d.P["allocations"][allocation_index]["id"],
        x_percent=x_percent,
    )
    outcomes = np.array(comparable, dtype=bool)
    left, right = outcomes
    rates = [
        dict(
            **base,
            method=method,
            **dict(zip(EVENTS, map(int, outcomes[i].sum(axis=0)), strict=True)),
            width_sum=int(widths[i].sum()),
        )
        for i, method in enumerate(d.MODES)
    ]
    pair = dict(
        **base,
        **{f"{k}_gain": int(v.sum()) for k, v in zip(EVENTS, (right & ~left).T, strict=True)},
        **{f"{k}_loss": int(v.sum()) for k, v in zip(EVENTS, (left & ~right).T, strict=True)},
        width_difference_sum=int((widths[1] - widths[0]).sum()),
        axiom_threshold_near_endpoint=near_threshold,
        axiom_truth_near_endpoint=near_truth,
    )
    replay = dict(
        **base,
        counts_sha256=fingerprint(counts),
        intervals={k: fingerprint(v) for k, v in zip(d.MODES, endpoint_rows, strict=True)},
        audited_counts={str(i): counts[i].tolist() for i in selected},
        production_certified=sum(selected.values()),
        production_declined=len(selected) - sum(selected.values()),
    )
    return rates, pair, replay


def tick_radius(tail, length):
    with localcontext() as ctx:
        ctx.prec = 50
        log = (Decimal(tail.denominator) / Decimal(tail.numerator)).ln()
        radius = length * (log / (2 * d.N)).sqrt()
        return int((radius * d.G).to_integral_value(rounding=ROUND_CEILING)) + 3


def mean_limits(row, field, summed, radius, lo, hi):
    row[field] = round(F(summed, d.N))
    row[field + "_low"] = max(lo, summed // d.N - radius)
    row[field + "_high"] = min(hi, -(-summed // d.N) + radius)


def limits(rates, pairs):
    groups = ((rates, EVENTS), (pairs, PAIRED))
    event_family = sum(len(rows) * len(fields) for rows, fields in groups)
    width_family = len(rates) + len(pairs)
    family = event_family + width_family
    tail = F(d.P["family_alpha"]) / (2 * family)
    counts = sorted({row[k] for rows, fields in groups for row in rows for k in fields})
    lower, upper = intervals(np.array(counts), d.N, tail, True)
    lut = {}
    for k, lo, hi in zip(counts, lower, upper, strict=True):
        lo = d.canonical_lower(k, d.N, int(lo), tail, tail_ok)
        complement = d.canonical_lower(d.N - k, d.N, d.G - int(hi), tail, tail_ok)
        lut[k] = max(0, lo - 1), min(d.G, d.G - complement + 1)
    for rows, fields in groups:
        for row in rows:
            for key in fields:
                row[key + "_low"], row[key + "_high"] = lut[row[key]]
    width_radius = tick_radius(tail, 1)
    paired_radius = tick_radius(tail, 2)
    for row in rates:
        mean_limits(row, "width", row["width_sum"], width_radius, 0, d.G)
    for row in pairs:
        for key in EVENTS:
            row[key + "_net_low"] = row[key + "_gain_low"] - row[key + "_loss_high"]
            row[key + "_net_high"] = row[key + "_gain_high"] - row[key + "_loss_low"]
        mean_limits(row, "width_difference", row["width_difference_sum"], paired_radius, -d.G, d.G)
    return dict(
        event_rates=event_family, width_means=width_family, estimates=family, tail=str(tail)
    )


def summarize(rates, pairs, replays, edges, mc):
    criteria = {key: F(v) for key, v in d.P["criteria"].items()}
    minimum_coverage = min(row["covered_low"] for row in rates)
    singular = min(row["abstain_low"] for row in rates if row["profile"] == "singular")
    strong = min(
        row["correct_low"]
        for row in rates
        if (row["profile"], row["allocation"], row["x_percent"]) == ("strong", "balanced", 75)
    )
    sampled_certified = sum(row["production_certified"] for row in replays)
    selected = {}
    for row in rates:
        if row["x_percent"] not in (50, 75):
            continue
        key = "/".join(
            map(str, (row["profile"], row["allocation"], row["x_percent"], row["method"]))
        )
        selected[key] = {k: row[k] for k in (*EVENTS, "width")}
    return dict(
        freeze_sha256=d.FROZEN,
        seed=d.P["seed"],
        alpha=d.P["alpha"],
        grid=d.G,
        cells=len(pairs),
        replicates_per_cell=d.N,
        paired_runs=d.N * len(pairs),
        numpy=np.__version__,
        scipy=scipy.__version__,
        mc=mc,
        passed=dict(
            coverage=F(minimum_coverage, d.G) > criteria["each_method_coverage_lower_gt"],
            strong_direction=F(strong, d.G) > criteria["strong_balanced_75_correct_lower_gt"],
            singular_abstention=F(singular, d.G) > criteria["singular_abstain_lower_gt"],
            nesting=True,
            production_audit=True,
        ),
        smallest_coverage_lower=minimum_coverage,
        smallest_singular_abstention_lower=singular,
        smallest_strong_direction_lower=strong,
        counts_near_threshold=sum(row["axiom_threshold_near_endpoint"] for row in pairs),
        counts_near_truth=sum(row["axiom_truth_near_endpoint"] for row in pairs),
        production_audit=dict(
            sampled_certified=sampled_certified,
            sampled_declined=len(pairs) * len(d.P["audit_rows"]) - sampled_certified,
            edge_certified=sum(edges),
            edge_declined=len(edges) - sum(edges),
        ),
        selected=selected,
    )


def csv_bytes(rows):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def json_bytes(data):
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()


def run():
    d.require(d.frozen_hash() == d.FROZEN, "frozen comparison protocol changed")
    rates, pairs, replays = [], [], []
    for i in range(len(d.P["profiles"])):
        for j in range(len(d.P["allocations"])):
            for x in d.P["x_percent"]:
                rows, pair, replay = cell(i, j, x)
                rates.extend(rows)
                pairs.append(pair)
                replays.append(replay)
    edges = [audit.check_row(k, d.P["audit_edge_totals"]) for k in d.P["audit_edge_counts"]]
    mc = limits(rates, pairs)
    return {
        "summary.json": json_bytes(summarize(rates, pairs, replays, edges, mc)),
        "rates.csv": csv_bytes(rates),
        "paired.csv": csv_bytes(pairs),
        "replay.json": json_bytes(dict(cells=replays, certified_edge_cases=edges)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the saved results")
    args = parser.parse_args()
    outputs = run()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        path = OUT / name
        if args.write:
            path.write_bytes(content)
        else:
            d.require(path.read_bytes() == content, f"replay differs: {path}")
    summary = json.loads(outputs["summary.json"])
    failures = [key for key, passed in summary["passed"].items() if not passed]
    print(f"{'Wrote' if args.write else 'Replayed'} {summary['paired_runs']:,} paired runs")
    print("Missed criteria: " + ", ".join(failures) if failures else "All frozen criteria met.")


if __name__ == "__main__":
    main()
