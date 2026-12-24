"""Shared scoring of the predeclared decisions and the QASM-checked challenge."""

from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
import hashlib
from pathlib import Path

from axiom_portable import guard, verify as v
from experiments.ibm.archive import OUT as IBM, ROOT, csv_bytes, json_bytes, require
from experiments.ibm.confirmed import WIRING, cases, confirmed
from experiments.ibm.design import match, mix
from experiments.ibm.run import read_records

OUT = ROOT / "results" / "guard"
PROTOCOL = "6f33c3879c902f60e94d9afcc7651299bdae7364170f7bd0687ea54c7683539b"
HALF = F(1, 2)
TOL = F(1, 20)
METHODS = ("old", "no_alarm", "guard", "full")
STATES = ("within", "exceeded", "unresolved", "conflict")
DIRECTIONS = ("above", "at_or_below")


def check_design():
    require(
        hashlib.sha256(Path(__file__).with_name("PROTOCOL.md").read_bytes()).hexdigest()
        == PROTOCOL,
        "changed protocol",
    )


def emit(files, write):
    if write:
        OUT.mkdir(exist_ok=True)
    for name, content in files.items():
        if write:
            (OUT / name).write_bytes(content)
        else:
            require((OUT / name).read_bytes() == content, f"changed {name}")
        print(name, hashlib.sha256(content).hexdigest(), flush=True)


def table(rows):
    return csv_bytes([rows[0].keys(), *(r.values() for r in rows)])


def fixed(q, k, m):
    iv = v.binary_project(q, *(v.binary_band(i, m, F(1, 120)) for i in k), 0)
    return (iv, v.decide(*iv, HALF) if iv else "source_conflict")


def path(values, sizes, gap):
    y, a, b, c, d, e, f = values
    n, m, h, t = sizes
    old = guard.bands((a, b), m)
    pilot = guard.bands((c, d), h)
    q = v.binary_band(y, n, guard.RATE)
    first = guard.assess(q, old, pilot, None, gap, HALF)
    if first[2] != guard.UNCLEAR or h == t:
        return [first]
    full = guard.bands((c + e, d + f), t)
    return [first, guard.assess(q, old, pilot, full, gap, HALF)]


def failed(looks, x, drift):
    for change, iv, _ in looks:
        if change is None or iv is None or not (iv[0] <= x <= iv[1]):
            return True
        if not change[0] <= drift * v.GRID <= change[1]:
            return True
    return False


def wrong(decision, x):
    return decision in DIRECTIONS and (decision == "above") != (x > HALF)


def score(values, sizes, gap, x):
    y, a, b, c, d, e, f = values
    n, m, h, t = sizes
    q = v.binary_band(y, n, F(1, 120))
    old = fixed(q, (a, b), m)
    full = fixed(q, (c + e, d + f), t)
    looks = path(values, sizes, gap)
    start = guard.classify(looks[0][0], TOL)
    stop = guard.classify(looks[-1][0], TOL)
    blocked = start in ("exceeded", "conflict") or looks[0][1] is None
    naive = (None, "blocked") if blocked else old
    arms = (old, naive, looks[-1][1:], full)
    return looks, arms, start, stop


def accumulate(stats, result, sizes, x):
    looks, arms, start, stop = result
    _, _, h, t = sizes
    extra = len(looks) > 1
    stats["cases"] += 1
    stats["topup"] += int(extra)
    stats["pilot_" + start] += 1
    stats["final_" + stop] += 1
    stats["pilot_difference"] += int(looks[0][0] is not None and looks[0][0][0] > 0)
    stats["final_difference"] += int(looks[-1][0] is not None and looks[-1][0][0] > 0)
    for method, (iv, decision), cost in zip(
        METHODS, arms, (0, 2 * h, 2 * (t if extra else h), 2 * t), strict=True
    ):
        issued = decision in DIRECTIONS
        stats[method + "_issued"] += int(issued)
        stats[method + "_wrong"] += int(wrong(decision, x))
        stats[method + "_incompatible"] += int(decision.endswith("_conflict"))
        stats[method + "_controls"] += cost
        stats[method + "_miss"] += int(iv is None or not iv[0] <= x <= iv[1])
    stats["blocked"] += int(arms[1][1] == "blocked")


def rates(stats):
    out = dict(stats)
    for stage in ("pilot", "final"):
        for label in STATES:
            out[stage + "_" + label] = stats[stage + "_" + label]
    for method in METHODS:
        issued = stats[method + "_issued"]
        out[method + "_withheld"] = stats["cases"] - issued
        out[method + "_wrong_given_issued"] = (
            str(F(stats[method + "_wrong"], issued)) if issued else None
        )
    return out


def record(values, sizes, gap):
    n, m, h, t = sizes
    y, a, b, c, d, e, f = values
    plan = dict(
        source=n, history=m, pilot=h, total=t, threshold="0.5", tolerance="0.05", max_gap=gap
    )
    data = dict(source=y, history=[a, b], pilot=[c, d])
    more = dict(additional=[e, f])
    return plan, data, more


def replay(values, sizes, gap, result):
    plan, data, more = record(values, sizes, gap)
    output = guard.evaluate(plan, data, assume_model=True)
    if output["action"] == "recalibrate":
        output = guard.evaluate(plan, data, more, assume_model=True)
    expected = result[0]
    for (change, iv, decision), row in zip(expected, output["conditional_looks"], strict=True):
        require(
            row["result"] == decision
            and row["interval"] == (list(map(str, iv)) if iv else None)
            and row["drift_ticks"] == (list(change) if change else None),
            "guard disagree",
        )
    final = expected[-1][2]
    require(output["decision"] == (final if final in DIRECTIONS else "inconclusive"), "bad release")
    return output


def inputs():
    jobs = read_records()
    wiring = IBM / "wiring.csv"
    require(hashlib.sha256(wiring.read_bytes()).hexdigest() == WIRING, "changed maps")
    with wiring.open(encoding="ascii") as f:
        excluded, _ = confirmed(jobs, csv.DictReader(f))
    other = match(jobs)
    refs = {
        (r["path"], r["x_percent"], r["arm"]): r
        for r in cases(IBM / "sensitivity.csv")
        if not r["radius_pp"]
    }
    for job in jobs:
        if job.path not in other:
            continue
        peer = other[job.path]
        if {job.path, peer.path} & excluded:
            continue
        (a, b, m), _ = peer.split(False)
        (u, w, n), src = job.split(False)
        for pct in (25, 45, 50, 55, 75):
            y, _ = mix(src, job.selectors(), pct)
            for h, g in ((128, "0"), (32, "0"), (512, "0"), (128, "0.05")):
                require(h <= n, "insufficient controls")
                c, d = job.zero[:h].count("0"), job.one[:h].count("0")
                values = y, a, b, c, d, u - c, w - d
                yield job.path, peer.path, pct, g, values, (n, m, h, n), refs


def archive():
    summary = defaultdict(Counter)
    by_job = defaultdict(Counter)
    rows = []
    examples = {}
    for j, peer, pct, g, values, sizes, refs in inputs():
        x = F(pct, 100)
        h = sizes[2]
        result = score(values, sizes, int(F(g) * v.GRID), x)
        looks, arms, start, stop = result
        output = replay(values, sizes, g, result)
        for name, (iv, answer) in (("same", arms[3]), ("other", arms[0])):
            ref = refs[j, pct, name]
            require(
                peer == refs[j, pct, "other"]["calibration"]
                and (ref["low"], ref["high"], ref["verdict"]) == (*map(str, iv), answer),
                "IBM mismatch",
            )
        group = f"{h}/{g}"
        accumulate(summary[group], result, sizes, x)
        accumulate(by_job[(group, j)], result, sizes, x)
        y, a, b, c, d, e, f = values
        low, high = looks[0][0]
        last = output["conditional_looks"][-1]
        row = dict(
            snapshot=j,
            history=peer,
            x_percent=pct,
            pilot=h,
            gap=g,
            n=sizes[0],
            m=sizes[1],
            y=y,
            a=a,
            b=b,
            c=c,
            d=d,
            e=e,
            f=f,
            old=arms[0][1],
            no_alarm=arms[1][1],
            guard=arms[2][1],
            full=arms[3][1],
            old_error=int(wrong(arms[0][1], x)),
            guard_error=int(wrong(arms[2][1], x)),
            lower_tick=low,
            upper_tick=high,
            pilot_status=start,
            final_status=stop,
            action=output["action"],
            cost=output["controls_used"],
            low=(last["interval"] or ["", ""])[0],
            high=(last["interval"] or ["", ""])[1],
        )
        rows.append(row)
        if j == "ibm_kingston/d9_r9/job_4" and pct == 45 and group == "128/0":
            plan, data, more = record(values, sizes, g)
            demo = dict(plan=plan, counts=data, pilot=guard.evaluate(plan, data, assume_model=True))
            if len(looks) == 2:
                demo.update(increment=more, final=output)
            examples = {k + ".json": json_bytes(obj) for k, obj in demo.items()}
    require(len(rows) == 320 and len(by_job) == 64 and examples, "incomplete challenge")
    for stats in summary.values():
        require(stats["old_wrong"] == 4 and stats["full_wrong"] == 0, "baseline changed")
    return {
        "archive.csv": table(rows),
        "archive.json": json_bytes(
            {
                "protocol": PROTOCOL,
                "groups": {key: rates(val) for key, val in summary.items()},
                "snapshots": [
                    dict(group=k, path=j, **rates(s)) for (k, j), s in sorted(by_job.items())
                ],
            }
        ),
        **examples,
    }
