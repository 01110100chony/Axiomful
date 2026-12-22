"""Generate or verify both frozen interleaved challenge replications."""

import argparse
import csv
from fractions import Fraction as F
from io import StringIO
import json

import numpy as np
import scipy

from axiom.boxes import intervals
from . import audit, design as d

OUTPUT = d.HERE.parents[1] / "results" / "interleaved"
EVENTS = ("correct", "wrong", "open", "rejected", "withheld", "empty", "under", "miss", "joint")
PAIRED = ("correct_gain", "correct_loss", "wrong_gain", "wrong_loss")


def masks(outcome, x, route_milli):
    decision, miss, empty, cap, status = outcome.T
    truth = 1 if x > 50 else -1
    under = (status == d.ANALYZED) & (cap < route_milli)
    wrong = decision == -truth
    return dict(
        correct=decision == truth,
        wrong=wrong,
        open=decision == 0,
        rejected=status == d.REJECTED,
        withheld=status == d.WITHHELD,
        empty=empty != 0,
        under=under,
        miss=miss != 0,
        joint=under | (miss != 0) | wrong,
    )


def study_cell(seed, index, profile, x):
    uniforms = d.stream(seed, index, profile, x, d.N)
    samples = {arm: d.sample(profile, x, arm, uniforms) for arm in (d.SPLIT, d.MIXED)}
    samples[d.WITHHOLD] = samples[d.MIXED]
    if profile.get("stress") == "suppression":
        samples[d.UNSAFE] = samples[d.MIXED]
    route_milli = 10 * max(profile["route"])
    rows = []
    all_masks = {}
    evidence = {}
    for arm, (hits, totals) in samples.items():
        output = d.evaluate(hits, totals, x, arm)
        for i in d.P["rational_rows"]:
            expected = audit.rational_outcome(hits[i], totals[i], x, arm)
            d.require(
                tuple(output[i]) == expected,
                f"rational replay {seed}/{profile['id']}/{x}/{arm}/{i}",
            )
        evidence[arm] = dict(counts_sha256=d.digest(hits, totals), outcomes_sha256=d.digest(output))
        replicate_masks = all_masks[arm] = masks(output, x, route_milli)
        cap = sorted(output[output[:, d.STATUS] == d.ANALYZED, d.CAP].tolist())
        supported = "stress" not in profile or (profile["id"] == "phase_aware" and arm == d.MIXED)
        rows.append(
            dict(
                seed=seed,
                profile=profile["id"],
                x_percent=x,
                arm=arm,
                support_satisfied=int(supported and arm in (d.SPLIT, d.MIXED)),
                route_milli=route_milli,
                cap_median_milli=cap[(len(cap) - 1) // 2] if cap else None,
                **{key: int(value.sum()) for key, value in replicate_masks.items()},
            )
        )
    paired = {}
    for key in ("correct", "wrong"):
        split, mixed = all_masks[d.SPLIT][key], all_masks[d.MIXED][key]
        paired[key + "_gain"] = int((mixed & ~split).sum())
        paired[key + "_loss"] = int((split & ~mixed).sum())
    return rows, dict(seed=seed, profile=profile["id"], x_percent=x, **paired), evidence


def limits(rows, paired):
    family = [(rows, EVENTS), (paired, PAIRED)]
    size = sum(len(group) * len(fields) for group, fields in family)
    tail = F(d.P["family_alpha"]) / (2 * size)
    vals = sorted({row[field] for group, fields in family for row in group for field in fields})
    lo, hi = intervals(np.array(vals), d.N, tail, True)
    lut = {
        k: (max(0, int(lower) - 1), min(d.G, int(upper) + 1))
        for k, lower, upper in zip(vals, lo, hi, strict=True)
    }
    for group, fields in family:
        for row in group:
            for key in fields:
                row[key + "_low"], row[key + "_high"] = lut[row[key]]
    for pair in paired:
        for name in ("correct", "wrong"):
            pair[name + "_net_low"] = pair[name + "_gain_low"] - pair[name + "_loss_high"]
            pair[name + "_net_high"] = pair[name + "_gain_high"] - pair[name + "_loss_low"]
    return size, str(tail)


def seed_summary(seed, rows, pairs, fingerprints, profiles):
    idx = {(r["profile"], r["x_percent"], r["arm"]): r for r in rows if r["seed"] == seed}
    selected = [r for r in idx.values() if r["support_satisfied"]]
    supported_ids = {p["id"] for p in profiles if "stress" not in p}
    criteria = {key: F(value) for key, value in d.P["criteria"].items()}

    def get(profile, x, arm, field):
        return idx[profile, x, arm][field]

    def rate(profile, x, arm, field):
        return F(get(profile, x, arm, field), d.G)

    paired = [r for r in pairs if r["seed"] == seed and r["profile"] in supported_ids]
    largest_net = max(abs(r[k]) for r in paired for k in r if "_net_" in k)
    largest_joint = max(r["joint_high"] for r in selected)
    largest_under = max(r["under_high"] for r in selected)

    def arm_evidence(profile, x, arm):
        return fingerprints[f"{seed}/{profile}/{x}"][arm]

    laws = {p["id"]: p for p in profiles}
    left, right = d.IDENTITY
    identity = all(
        d.rates(laws[left[0]], F(left[1], 100), arm)
        == d.rates(laws[right[0]], F(right[1], 100), arm)
        and arm_evidence(*left, arm)["counts_sha256"] == arm_evidence(*right, arm)["counts_sha256"]
        and get(*left, arm, "correct") == get(*right, arm, "wrong")
        and get(*left, arm, "wrong") == get(*right, arm, "correct")
        for arm in (d.SPLIT, d.MIXED)
    )
    passed = dict(
        supported_joint=F(largest_joint, d.G) < criteria["supported_joint_upper_lt"],
        supported_under=F(largest_under, d.G) < criteria["supported_under_upper_lt"],
        supported_pair_margin=F(largest_net, d.G) < criteria["supported_paired_abs_net_lt"],
        supported_design_identity=all(
            arm_evidence(profile, x, d.SPLIT) == arm_evidence(profile, x, d.MIXED)
            for profile in supported_ids
            for x in d.P["standard_x_percent"]
        ),
        biased_60_correct=all(
            rate("biased", 60, arm, "correct_low") > criteria["biased_60_correct_lower_gt"]
            for arm in (d.SPLIT, d.MIXED)
        ),
        phase_aware_50=(
            rate("phase_aware", 50, d.SPLIT, "wrong_low")
            > criteria["phase_aware_50_split_wrong_lower_gt"]
            and rate("phase_aware", 50, d.MIXED, "wrong_high")
            < criteria["phase_aware_50_interleaved_wrong_upper_lt"]
        ),
        silent_failure_50=all(
            rate(profile, 50, d.MIXED, "wrong_low")
            > criteria["cue_100_and_deferred_50_interleaved_wrong_lower_gt"]
            for profile in ("cue_100", "deferred")
        ),
        suppression_50_unsafe=(
            rate("suppression", 50, d.UNSAFE, "wrong_low")
            > criteria["suppression_50_unsafe_wrong_lower_gt"]
        ),
        suppression_strict=all(
            get("suppression", x, arm, "rejected") == d.N
            for x in d.P["stress_x_percent"]
            for arm in (d.SPLIT, d.MIXED)
        ),
        withholding=all(
            row["open"] == d.N and row["rejected"] + row["withheld"] == d.N
            for row in idx.values()
            if row["arm"] == d.WITHHOLD
        ),
        indistinguishable_worlds=identity,
    )
    cases = {
        "biased_60_correct": get("biased", 60, d.MIXED, "correct"),
        "phase_aware_50_split_wrong": get("phase_aware", 50, d.SPLIT, "wrong"),
        "phase_aware_50_interleaved_wrong": get("phase_aware", 50, d.MIXED, "wrong"),
        "phase_aware_60_interleaved_correct": get("phase_aware", 60, d.MIXED, "correct"),
        "cue_50_at_threshold_wrong": get("cue_50", 50, d.MIXED, "wrong"),
        "cue_75_at_threshold_wrong": get("cue_75", 50, d.MIXED, "wrong"),
        "cue_100_at_threshold_wrong": get("cue_100", 50, d.MIXED, "wrong"),
        "deferred_50_interleaved_wrong": get("deferred", 50, d.MIXED, "wrong"),
        "suppression_50_unsafe_wrong": get("suppression", 50, d.UNSAFE, "wrong"),
    }
    return dict(
        seed=seed,
        passed=passed,
        supported_arms=len(selected),
        largest_supported_joint_high=largest_joint,
        largest_supported_under_high=largest_under,
        largest_supported_abs_net_limit=largest_net,
        selected_counts=cases,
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
    d.require(d.frozen_hash() == d.FROZEN, "frozen protocol changed")
    d.require(int(d.TOTALS.sum()) == d.P["total"] == 5120, "wrong event budget")
    profiles = list(d.profiles())
    rows, pairs, fingerprints = [], [], {}
    for seed in d.P["seeds"]:
        for i, profile in enumerate(profiles):
            grid = d.P["stress_x_percent" if "stress" in profile else "standard_x_percent"]
            for x in grid:
                arms, pair, evidence = study_cell(seed, i, profile, x)
                rows.extend(arms)
                pairs.append(pair)
                fingerprints[f"{seed}/{profile['id']}/{x}"] = evidence
    family, tail = limits(rows, pairs)
    summary = dict(
        protocol_sha256=d.FROZEN,
        observations_per_arm=d.P["total"],
        per_probe_role=d.LENGTH,
        replicates_per_cell_per_seed=d.N,
        paired_runs=d.N * len(pairs),
        cells_per_seed=len(pairs) // len(d.P["seeds"]),
        arm_rows=len(rows),
        mc_family_alpha=d.P["family_alpha"],
        mc_family_event_rates=family,
        mc_alpha_per_tail=tail,
        grid=d.G,
        rational_checks=len(rows) * len(d.P["rational_rows"]),
        numpy=np.__version__,
        scipy=scipy.__version__,
        replications=[
            seed_summary(seed, rows, pairs, fingerprints, profiles) for seed in d.P["seeds"]
        ],
    )
    return {
        "summary.json": json_bytes(summary),
        "rates.csv": csv_bytes(rows),
        "paired.csv": csv_bytes(pairs),
        "replay.json": json_bytes(
            dict(
                streams=fingerprints,
                event_emulator={
                    p["id"]: audit.event_snapshot(p, i) for i, p in enumerate(profiles)
                },
            )
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="write the results instead of verifying"
    )
    args = parser.parse_args()
    results = run()
    if args.write:
        OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, content in results.items():
        target = OUTPUT / name
        if args.write:
            target.write_bytes(content)
        else:
            d.require(target.read_bytes() == content, f"replay differed: {target}")
    summary = json.loads(results["summary.json"])
    print(f"{'Wrote' if args.write else 'Replayed'} {summary['paired_runs']:,} paired runs")
    print(f"Checked {summary['rational_checks']:,} rational outcomes")
    for replication in summary["replications"]:
        failures = [name for name, passed in replication["passed"].items() if not passed]
        print(
            replication["seed"],
            f"criteria missed: {', '.join(failures)}" if failures else "all criteria met",
        )


if __name__ == "__main__":
    main()
