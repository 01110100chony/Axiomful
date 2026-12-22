"""Exact, standard-library integration of frozen count maps. Run after generate.py."""

import argparse
from collections import Counter
import csv
from fractions import Fraction as F
import hashlib
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
ALPHA = F(P["alpha"])
THRESHOLD = F(P["threshold"])
GUARD = F(P["guard"])
ACTIONS = ("stop", "refine", "measure", "calibrate", "failure")
OUTCOMES = ("above", "at_or_below", "inconclusive", "failure")


def protocol_hash():
    return hashlib.sha256(
        b"".join(
            (HERE / name).read_bytes().replace(b"\r\n", b"\n")
            for name in ["PROTOCOL.md", "protocol.json"]
        )
    ).hexdigest()


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def masses(n, p):
    """Integer masses, common denominator p.denominator**n."""
    a, d = p.as_integer_ratio()
    ensure(type(n) is int and n >= 0 and 0 <= a <= d, "invalid count or probability")
    b = d - a
    if not b:
        return [0] * n + [1]
    result = [b**n]
    for j in range(n):
        term, r = divmod(result[-1] * (n - j) * a, (j + 1) * b)
        ensure(not r, "nonintegral recurrence")
        result.append(term)
    ensure(sum(result) == d**n, "normalization")
    return result


def decision(interval, rho):
    if interval is None:
        return "failure"
    lo, hi = map(F, interval)
    ensure(0 <= lo <= hi <= 1 and 0 <= rho < 1, "interval or guard")
    if lo > THRESHOLD + rho * (1 - THRESHOLD):
        return "above"
    if hi <= THRESHOLD * (1 - rho):
        return "at_or_below"
    return "inconclusive"


def build_map(doc, rho):
    n, b = doc["design"]["main"], doc["design"]["budget"]
    actions = doc["actions"]
    ensure(len(actions) == n + 1 and set(actions) <= set(ACTIONS), "actions")
    ensure(
        all(str(int(k)) == k for table in ["direct", "pooled"] for k in doc[table]),
        "noncanonical count",
    )
    direct = {int(k): decision(val, rho) for k, val in doc["direct"].items()}
    expected = {k for k, a in enumerate(actions) if a not in ("measure", "failure")}
    ensure(set(direct) == expected, "missing direct result")
    pooled = {int(k): decision(val, rho) for k, val in doc["pooled"].items()}
    # Compress runs of identical verdicts, never interpolate a missing result.
    runs = []
    for pooled_count, v in sorted(pooled.items()):
        if runs and runs[-1][1] == pooled_count and runs[-1][2] == v:
            runs[-1][1] += 1
        else:
            runs.append([pooled_count, pooled_count + 1, v])
    support = [False] * (n + b + 1)
    for k, a in enumerate(actions):
        if a == "measure":
            support[k : k + b + 1] = [True] * (b + 1)
    ensure(set(pooled) == {j for j, used in enumerate(support) if used}, "pooled support")
    ensure(
        actions.count("failure")
        + list(direct.values()).count("failure")
        + list(pooled.values()).count("failure")
        == len(doc["errors"]),
        "failure log",
    )
    return actions, direct, runs


def integrate(policy, initial, extension):
    actions, direct, runs = policy
    b = len(extension) - 1
    prefix = [0]
    for mass in extension:
        prefix.append(prefix[-1] + mass)
    totals, spent, immediate = Counter(), Counter(), Counter()
    for k, (a, h) in enumerate(zip(actions, initial, strict=True)):
        spent[a] += h
        if a != "measure":
            immediate[direct[k] if a != "failure" else "failure"] += h
            continue
        for lo, hi, v in runs:
            start, end = max(0, lo - k), min(b + 1, hi - k)
            if start < end:
                totals[v] += h * (prefix[end] - prefix[start])
    for key, mass in immediate.items():
        totals[key] += mass * prefix[-1]
    denom = sum(initial) * prefix[-1]
    ensure(sum(totals.values()) == denom and set(totals) <= set(OUTCOMES), "partition")
    ensure(sum(spent.values()) == sum(initial), "action mass")
    return totals, spent, denom


def fmt(x):
    # Round once from the rational to twelve decimal places.
    unit = 10**12
    v = round(x * unit)
    return f"{v // unit}.{v % unit:012d}"


def run(doc):
    d = doc["design"]
    policies = [build_map(doc, r) for r in (0, GUARD)]
    n, b = d["main"], d["budget"]
    rows = []
    identical = {}
    for pct in P["true_percent"]:
        x = F(pct, 100)
        above = x > THRESHOLD
        wrong, good = ("at_or_below", "above") if above else ("above", "at_or_below")
        for delta in P["replacement_percent"]:
            ref = None
            for dest in P["destination"]:
                q = (1 - F(delta, 100)) * x + F(delta, 100) * int(dest == P["target"])
                v = masses(n, q)
                e = v if b == n else masses(b, q)
                normal, s, total = integrate(policies[0], v, e)
                guarded, s2, total2 = integrate(policies[1], v, e)
                ensure(
                    total == total2 and s == s2 and guarded["failure"] == normal["failure"],
                    "changed acquisition or failure",
                )
                ensure(all(guarded[k] <= normal[k] for k in [wrong, good]), "nonconservative guard")
                # World pairs with equal q share all observable probabilities.
                pair = (normal, guarded, s, total)
                ensure(
                    identical.setdefault(q, pair) == pair,
                    "distinct laws for identical observations",
                )
                if F(delta, 100) <= GUARD and above != (q > THRESHOLD):
                    decisive = guarded["above"] + guarded["at_or_below"]
                    ensure(
                        decisive * ALPHA.denominator <= total * ALPHA.numerator, "ambiguity bound"
                    )
                if not delta:
                    if ref is not None:
                        ensure(ref == (normal, guarded, s), "different stationary controls")
                        continue
                    ref = (normal, guarded, s)
                row = dict(
                    design=d["id"],
                    x_percent=pct,
                    drift_percent=delta,
                    destination=str(dest) if delta else "none",
                    q=str(q),
                )
                row.update({a: fmt(F(s[a], sum(v))) for a in ACTIONS[:-1]})
                row["failure"] = fmt(F(normal["failure"], total))
                for name, t in [("", normal), ("guard_", guarded)]:
                    row[name + "error"] = fmt(F(t[wrong], total))
                    row[name + "correct"] = fmt(F(t[good], total))
                    row[name + "inconclusive"] = fmt(F(t["inconclusive"], total))
                    row[name + "exceeds_alpha"] = int(
                        t[wrong] * ALPHA.denominator > total * ALPHA.numerator
                    )
                row["lost_decisions"] = fmt(
                    F(guarded["inconclusive"] - normal["inconclusive"], total)
                )
                rows.append(row)
    return rows


def evaluate(folder):
    maps = {}
    all_rows = []
    for d in P["designs"]:
        file = folder / (d["id"] + ".json")
        raw = file.read_bytes().replace(b"\r\n", b"\n")
        doc = json.loads(raw)
        ensure(doc["protocol"] == protocol_hash() and doc["design"] == d, "protocol mismatch")
        rows = run(doc)
        all_rows.extend(rows)
        maps[d["id"]] = dict(
            sha256=hashlib.sha256(raw).hexdigest(),
            initial=Counter(doc["actions"]),
            pooled=len(doc["pooled"]),
            failures=len(doc["errors"]),
        )
    ensure(not any(r["exceeds_alpha"] for r in all_rows if not r["drift_percent"]), "control")
    within = [r for r in all_rows if F(r["drift_percent"], 100) <= GUARD]
    ensure(not any(r["guard_exceeds_alpha"] for r in within), "guard failure")
    first = {}
    for d in maps:
        for dest in P["destination"]:
            for x in P["true_percent"]:
                series = [
                    r
                    for r in all_rows
                    if r["design"] == d
                    and r["x_percent"] == x
                    and r["destination"] in ("none", str(dest))
                ]
                for key in ["error", "guard_error"]:
                    flag = key.replace("error", "exceeds_alpha")
                    idx = next((j for j, r in enumerate(series) if r[flag]), None)
                    first[f"{d}/{x}/{dest}/{key}"] = (
                        None
                        if idx is None
                        else [[r["drift_percent"], r[key]] for r in series[idx - 1 : idx + 1]]
                    )
    summary = dict(
        protocol=protocol_hash(),
        scenarios=len(all_rows),
        maps=maps,
        stationary_max=max(
            (r for r in all_rows if not r["drift_percent"]), key=lambda r: F(r["error"])
        ),
        guard_range_max=max(within, key=lambda r: F(r["guard_error"])),
        first=first,
    )
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(all_rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(all_rows)
    return {"risks.csv": stream.getvalue(), "summary.json": json.dumps(summary, indent=2) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    files = evaluate(args.folder)
    for name, data in files.items():
        path = args.folder / name
        if args.record:
            with path.open("x", encoding="utf8", newline="\n") as f:
                f.write(data)
        else:
            ensure(
                path.read_bytes().replace(b"\r\n", b"\n") == data.encode(), f"stale result {name}"
            )
    report = json.loads(files["summary.json"])
    print(f"{report['scenarios']} exact scenarios. Primary design, target at the threshold.")
    for field, name in [("error", "Original"), ("guard_error", "Guard")]:
        crossing = report["first"]["large/50/0/" + field]
        print(f"{name} first crossing", crossing)
    rows = list(csv.DictReader(io.StringIO(files["risks.csv"])))
    print("Replacement    Observed target    Wrong decision    Wrong with guard")
    for row in rows:
        if (
            row["design"] == "large"
            and row["x_percent"] == "50"
            and row["destination"] in ("none", "0")
            and int(row["drift_percent"]) <= 5
        ):
            print(
                f"{row['drift_percent']:>10}%   {float(F(row['q'])):>16.2%}"
                f"{float(row['error']):>18.5%}{float(row['guard_error']):>20.5%}"
            )
    print("Only display values are rounded. The 5% guard is experimental.")


if __name__ == "__main__":
    main()
