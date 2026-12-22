"""Audit proofs, recompute actions and reconstruct the paired outcomes under -I -S."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from fractions import Fraction as F
import gzip
import hashlib
import io
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
V = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
require = V["require"]
ACTIONS = ("measure", "calibrate")
ADAPTIVE = ("resolution", "sensitivity", "probability_only", "protected_balance")
POLICIES = (*ADAPTIVE, *ACTIONS, "pilot")
B = CFG["budget"]
ALPHA = F(CFG["alpha"])


def terminal(counts, inc, action, cost, cap):
    y, cal = counts["y"], counts["cal"]
    budget = CFG["budget"]

    def add(old, block, size):
        V["vector"](block, 4, "increment")
        require(sum(V["integer"](k, budget, "increment") for k in block) == size, "increment total")
        return [a + b for a, b in zip(old, block, strict=True)]

    if action == "measure":
        V["fields"](inc, "y")
        return dict(y=add(y, inc["y"], budget), cal=cal)
    V["fields"](inc, "cal")
    for row in V["vector"](inc["cal"], 4, "cal"):
        V["vector"](row, 4, "cal row")
    cols = [
        add(a, list(b), cap // (4 * cost)) for a, b in zip(zip(*cal), zip(*inc["cal"]), strict=True)
    ]
    return dict(y=y, cal=list(map(list, zip(*cols))))


def failed(obj):
    if type(obj) is dict and "error" in obj:
        V["fields"](obj, "error")
        require(type(obj["error"]) is str and obj["error"], "empty failure")
        return True
    return False


def validate_counts(counts, n, k):
    require(
        V["dimensions"](counts) == (4, 4)
        and sum(counts["y"]) == n
        and all(sum(col) == k // 4 for col in zip(*counts["cal"])),
        "incorrect sampling design",
    )


def minus(total, part):
    def sub(a, b):
        return [x - y for x, y in zip(a, b, strict=True)]

    return dict(
        y=sub(total["y"], part["y"]),
        cal=[sub(a, b) for a, b in zip(total["cal"], part["cal"], strict=True)],
    )


def check(cert, counts, rate, design="two_prefix"):
    limits = V["_verify"](cert, counts, prefix=design == "two_prefix")
    require(
        cert["design"] == design and cert["target"] == CFG["target"] and F(*cert["alpha"]) == rate,
        "wrong analysis",
    )
    return limits


def verify_trial(row, case, i):
    label, _, n, k, truth, threshold, c, h, mode = case
    V["fields"](
        row,
        "cell replica pilot_counts pilot pilot_action counts locked increments fixed protected heldout",
    )
    require(
        row["cell"] == label and type(row["replica"]) is int and row["replica"] == i,
        "replica mismatch",
    )
    t, v = F(threshold), F(truth)
    counts, first = row["counts"], row["pilot_counts"]
    validate_counts(counts, n, k)
    validate_counts(first, n // 16, k // 16)
    remainder = minus(counts, first)
    validate_counts(remainder, n - n // 16, k - k // 16)
    for key in ("increments", "fixed", "protected"):
        V["fields"](row[key], "measure calibrate")
    ends = {a: terminal(counts, row["increments"][a], a, c, h) for a in ACTIONS}
    balance = "measure" if n <= k * c else "calibrate"
    prices = dict(measure=B, calibrate=4 * c * (h // (4 * c)))
    p = row["pilot"]
    fallback = "error" if failed(p) else ""
    choice = balance
    verified = 0
    if not fallback:
        V["fields"](p, "initial points")
        limits = check(p["initial"], first, ALPHA / 2)
        verified += 1
        pilot = V["allocation"](p["initial"], limits, p["points"], t, B // 16, c, h // 16)["action"]
        if pilot == "stop":
            fallback = "decisive"
        else:
            choice = pilot
    require(choice == row["pilot_action"], "pilot changed")
    held = terminal(remainder, row["increments"][choice], choice, c, h)
    version = V["RESOLUTION_VERSIONS"][int(mode == "weighted")]
    rates = V["branch_rates"](counts, ALPHA, c, version)
    actions = dict(measure="measure", calibrate="calibrate", pilot=choice)
    outcomes, protected = {}, {}
    failures = int(failed(p))
    for a in ACTIONS:
        for dest, cert, rate, design in [
            (outcomes, row["fixed"][a], ALPHA, "fixed_multinomial"),
            (protected, row["protected"][a], rates[a], "two_prefix"),
        ]:
            dest[a] = None if failed(cert) else check(cert, ends[a], rate, design)
            failures += int(dest[a] is None)
            verified += int(dest[a] is not None)
    outcomes["pilot"] = (
        None if failed(row["heldout"]) else check(row["heldout"], held, ALPHA, "fresh_after_pilot")
    )
    failures += int(outcomes["pilot"] is None)
    verified += int(outcomes["pilot"] is not None)
    locked = row["locked"]
    scores = {}
    if failed(locked):
        failures += 1
        for key in ADAPTIVE:
            actions[key] = "failed"
            outcomes[key] = None
    else:
        V["fields"](locked, "plan points actions")
        plan = locked["plan"]
        initial = V["verify_plan"](plan, counts)
        require(
            plan["version"] == version
            and plan["budget"] == B
            and plan["calibration_cost"] == c
            and plan["calibration_cap"] == h
            and plan["threshold"] == threshold
            and plan["initial"]["target"] == CFG["target"]
            and F(*plan["alpha"]) == ALPHA,
            "changed design",
        )
        req = plan["request"]
        scores = req["resolution_ticks"]
        verified += 1 + len(scores)
        control = V["allocation"](plan["initial"], initial, locked["points"], t, B, c, h)["action"]
        actions.update(
            resolution=req["action"],
            sensitivity=control,
            probability_only=V["rank_forecasts"](scores, prices, rates, counts, c, False)
            if scores
            else "stop",
            protected_balance=balance if scores else "stop",
        )
        require({name: actions[name] for name in ADAPTIVE} == locked["actions"], "action changed")
        if scores:
            V["check_extension"](plan, ends[actions["resolution"]])
        for name in ADAPTIVE:
            a = actions[name]
            outcomes[name] = initial if a == "stop" else protected[a]

    observed = {
        a: int(V["decide"](*lim, t) != "inconclusive") if lim and scores else ""
        for a, lim in protected.items()
    }
    records = {}
    for name in POLICIES:
        a = actions[name]
        lim = outcomes[name]
        rec = dict(
            replica=i,
            policy=name,
            action=a,
            spend=prices.get(a, 0),
            decision="failed",
            covered="",
            wrong="",
            lower="",
            upper="",
            width="",
            foregone="",
            fallback=fallback if name == "pilot" else "",
        )
        if lim is not None:
            lo, hi = lim
            d = V["decide"](lo, hi, t)
            rec.update(
                decision=d,
                lower=str(lo),
                upper=str(hi),
                width=float(hi - lo),
                covered=int(lo <= v <= hi),
                wrong=int(d != "inconclusive" and (d == "above") != (v > t)),
            )
            if name in ADAPTIVE and scores and "" not in observed.values():
                rec["foregone"] = max(observed.values()) - observed[a]
        for action in ACTIONS:
            rec[action + "_ticks"] = scores.get(action, "") if name == "resolution" else ""
            rec[action + "_resolved"] = observed[action] if name == "resolution" else ""
        records[name] = rec
    return records, verified, failures


def audit_cell(job):
    folder, case = job
    label = case[0]
    data = io.StringIO(newline="")
    records = hashlib.sha256()
    errors = verified = 0
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for i in range(CFG["runs"]):
            line = f.readline(V["MAX_BYTES"] + 1)
            require(0 < len(line) <= V["MAX_BYTES"], "invalid record size")
            records.update(line)
            row = json.loads(
                line,
                object_pairs_hook=V["unique"],
                parse_constant=V["invalid_number"],
                parse_float=V["invalid_number"],
            )
            outcomes, checked, failures = verify_trial(row, case, i)
            verified += checked
            errors += failures
            if i == 0:
                writer = csv.DictWriter(data, fieldnames=list(outcomes["resolution"]))
                writer.writeheader()
            writer.writerows(outcomes.values())
        require(not f.read(1), "extra rows")
    raw = data.getvalue().encode()
    (folder / (label + ".csv.gz")).write_bytes(gzip.compress(raw, mtime=0))
    print(label, "verified", flush=True)
    return label, dict(
        verified=verified,
        failures=errors,
        records_sha256=records.hexdigest(),
        csv_sha256=hashlib.sha256(raw).hexdigest(),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    env = json.loads((args.folder / "environment.json").read_bytes())
    expected = {
        n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()
        for n in ("protocol.json", "PROTOCOL.md")
    }
    require(env["inputs"] == expected, "protocol mismatch")
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        reports = dict(pool.map(audit_cell, [(args.folder, c) for c in CFG["cases"]]))
    report = dict(
        inputs=expected,
        cells=reports,
        verified=sum(c["verified"] for c in reports.values()),
        failures=sum(c["failures"] for c in reports.values()),
        trials=len(reports) * CFG["runs"],
    )
    (args.folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(report["verified"], "proofs verified")


if __name__ == "__main__":
    main()
