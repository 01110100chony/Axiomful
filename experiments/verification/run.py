"""Replay the fixed records and the prespecified verification experiments."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
import hashlib
from itertools import product
import json
from math import comb
from pathlib import Path
from random import Random

from axiom_portable import verification as a, verify as v
from experiments.ibm.archive import ROOT, csv_bytes, json_bytes, require
from experiments.ibm.run import read_records
from experiments.optical.run import pool
from .models import BUDGETS, D, T, simulate

OUT = ROOT / "results/verification"
PROTOCOL = "399c5a08471fd79d27b945989551909440afac4b40017888b5b0b2780e1450ef"


def selected(stream, commands, snapshot, pct, h):
    mask = ["0"] * len(stream)
    labels = ["-"] * len(stream)
    for y in "01":
        indices = [i for i, c in enumerate(stream) if c == y]
        Random(f"verification-1/{snapshot}/{pct}/{y}").shuffle(indices)
        for i in indices[:h]:
            mask[i] = "1"
            labels[i] = commands[i]
    return "".join(mask), "".join(labels)


def truth(y, n, counts, cal):
    r, s = counts
    x = F(r + s, n)
    rates = (F(r, r + s), F(y - r, n - r - s))
    delta = tuple(k - F(*b) for k, b in zip(rates, cal, strict=True))
    return x, rates, delta, max(map(abs, delta))


def missed(result, actual):
    x, rates, delta, gap = actual

    def miss(b, p):
        return not F(b[0]) <= p <= F(b[1])

    return miss(result["prevalence"], x) or (
        result["max_gap"] is not None
        and (
            miss(result["max_gap"], gap)
            or any(
                miss(b, p)
                for key, values in (("acquisition", rates), ("signed", delta))
                for b, p in zip(result[key], values, strict=True)
            )
        )
    )


def benchmark():
    jobs = {job.path: job for job in read_records()}
    with (ROOT / "results/guard/archive.csv").open(encoding="ascii") as f:
        previous = [r for r in csv.DictReader(f) if r["pilot"] == "128" and r["gap"] == "0"]
    require(len(previous) == 80, "expected matched cases")
    demo = {}
    rows = []
    totals = defaultdict(Counter)
    for prior in previous:
        key = prior["snapshot"]
        pct = int(prior["x_percent"])
        job = jobs[key]
        old = jobs[prior["history"]]
        (u, w, n), src = job.split(False)
        (j, k, m), _ = old.split(False)
        cmd = "".join("0" if z < pct else "1" for z in job.selectors())
        stream = "".join(src[int(c)][i] for i, c in enumerate(cmd))
        y = stream.count("0")
        require(
            [y, n, m, j, k, u, w]
            == [int(prior[z]) for z in ("y", "n", "m", "a", "b")]
            + [int(prior["c"]) + int(prior["e"]), int(prior["d"]) + int(prior["f"])],
            "source mismatch",
        )
        counts = [sum(c == "0" and z == r for c, z in zip(cmd, stream, strict=True)) for r in "01"]
        for ref, cal in (("local", [[u, n], [w, n]]), ("transferred", [[j, m], [k, m]])):
            actual = truth(y, n, counts, cal)
            x, _, delta, gap = actual
            for h in BUDGETS:
                mask, values = selected(stream, cmd, key, pct, h)
                record = dict(
                    readouts=stream,
                    calibration=cal,
                    per_readout=h,
                    threshold="0.5",
                    tolerance="0.05",
                )
                request = dict(mask=mask, record_sha256=v.digest(record))
                labels = dict(commands=values, request_sha256=v.digest(request))
                report = a.evaluate(
                    record, request, labels, assume_random_audit=True, assume_iid=True
                )
                if (
                    key == "ibm_kingston/d9_r9/job_4"
                    and pct == 45
                    and ref == "transferred"
                    and h == 256
                ):
                    worked = a.evaluate(record, request, labels, assume_random_audit=True)
                    demo = {
                        z + ".json": json_bytes(obj)
                        for z, obj in (
                            ("record", record),
                            ("request", request),
                            ("labels", labels),
                            ("report", worked),
                        )
                    }
                fin, process = report["finite"], report["process"]
                (m0, k0, _), (m1, k1, _) = report["sample"]
                issued = fin["decision"] != "inconclusive"
                wrong = issued and ((fin["decision"] == "above") != (x > T))
                miss = missed(fin, actual)
                row = dict(
                    snapshot=key,
                    history=prior["history"],
                    percent=pct,
                    calibration=ref,
                    h=h,
                    n=n,
                    y=y,
                    labels=m0 + m1,
                    m0=m0,
                    k0=k0,
                    m1=m1,
                    k1=k1,
                    x=x,
                    delta0=delta[0],
                    delta1=delta[1],
                    gap=gap,
                    prior_error=prior["old_error"],
                    missed=int(miss),
                    wrong=int(wrong),
                )
                for tag, result in (("finite", fin), ("process", process)):
                    row[tag + "_status"] = result["status"]
                    row[tag + "_decision"] = result["decision"]
                    for field in ("prevalence", "max_gap"):
                        row[tag + "_" + field + "_lo"], row[tag + "_" + field + "_hi"] = result[
                            field
                        ] or ("", "")
                rows.append(row)
                totals[f"{ref}/{h}"].update(
                    cases=1,
                    labels=m0 + m1,
                    missed=int(miss),
                    issued=int(issued),
                    wrong=int(wrong),
                    actual_over=int(gap > D),
                    **{fin["status"]: 1, "process_" + process["status"]: 1},
                )
    require(len(rows) == 480 and demo, "incomplete archive")
    return {
        **demo,
        "archive.csv": csv_bytes([rows[0].keys(), *(r.values() for r in rows)]),
        "archive.json": json_bytes(dict(totals)),
    }


def masses(N, K, m):
    return {j: comb(K, j) * comb(N - K, m - j) for j in range(max(0, m + K - N), min(K, m) + 1)}


def optical():
    folder = ROOT / "examples/optical"
    with (folder / "pooled/events.csv").open(encoding="ascii") as f:
        events = list(csv.DictReader(f))
    cal = [
        (
            sum(r["prepared"] == p and r["observed"] == "0" for r in events),
            sum(r["prepared"] == p for r in events),
        )
        for p in ("0", "other")
    ]
    held = pool(json.loads((folder / "holdout.json").read_bytes()))
    y, z = map(sum, held)
    require(
        [y, z]
        == [sum(not r["prepared"] and r["observed"] == p for r in events) for p in ("0", "other")],
        "optical totals",
    )
    actual = truth(y, y + z, [row[0] for row in held], cal)
    result = []
    for h in BUDGETS:
        m0, m1 = min(h, y), min(h, z)
        weights = masses(y, held[0][0], m0), masses(z, held[1][0], m1)
        total = comb(y, m0) * comb(z, m1)
        rates = Counter()
        paths = []
        for (r, i), (s, j) in product(*(w.items() for w in weights)):
            report = a.describe(a.finite(y, y + z, [(m0, r, 0), (m1, s, 0)], cal), F(1, 4), D)
            naive = F(r + s, m0 + m1)
            rates[report["status"]] += i * j
            rates[report["decision"]] += i * j
            rates["naive_wrong"] += i * j * int(naive > F(1, 4))
            rates["missed"] += i * j * int(missed(report, actual))
            paths.append(
                dict(r=r, s=s, probability=F(i * j, total), audit=report, unweighted=naive)
            )
        require(sum(F(p["probability"]) for p in paths) == 1, "optical mass")
        result.append(
            dict(h=h, labels=m0 + m1, stats={k: F(c, total) for k, c in rates.items()}, paths=paths)
        )
    return json.loads(json.dumps(dict(actual=actual, designs=result), default=str))


def exhaustive():
    paths = tables = 0
    worst = F(0)
    for N in range(31):
        for m in range(N + 1):
            bounds = [a.population(N, m, k) for k in range(m + 1)]
            total = comb(N, m)
            for K in range(N + 1):
                dist = masses(N, K, m)
                require(sum(dist.values()) == total, "mass")
                below = sum(w for k, w in dist.items() if K < bounds[k][0])
                above = sum(w for k, w in dist.items() if K > bounds[k][1])
                require(max(below, above) * 280 <= total, "finite risk")
                worst = max(worst, F(below + above, total))
                tables += 1
                paths += len(dist)
    return dict(max_size=30, tables=tables, paths=paths, worst=str(worst))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--part", choices=["archive", "models"])
    args = parser.parse_args()
    require(
        hashlib.sha256(Path(__file__).with_name("PROTOCOL.md").read_bytes()).hexdigest()
        == PROTOCOL,
        "changed protocol",
    )
    files = {}
    if args.part != "models":
        files.update(benchmark())
        files["optical.json"] = json_bytes(optical())
        files["exact.json"] = json_bytes(exhaustive())
    if args.part != "archive":
        files["models.json"] = json_bytes(simulate())
    if args.write:
        OUT.mkdir(exist_ok=True)
    for name, data in files.items():
        if args.write:
            (OUT / name).write_bytes(data)
        else:
            require((OUT / name).read_bytes() == data, "changed " + name)
        print(name, hashlib.sha256(data).hexdigest(), flush=True)


if __name__ == "__main__":
    main()
