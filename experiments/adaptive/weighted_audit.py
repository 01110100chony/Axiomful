"""Replay both policies and assess the prespecified weighted follow-up without SciPy."""

from concurrent.futures import ProcessPoolExecutor
import csv
from fractions import Fraction as F
import gzip
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit.py"))
S = runpy.run_path(str(HERE / "summarize.py"))
V = A["V"]
require = V["require"]
C = json.loads((HERE / "weighted.json").read_bytes())
NAMES = ("weighted", "symmetric", "measure", "calibrate")


def inspect(row, case, i):
    name, _, n, k, v, t, cost = case
    V["fields"](row, "cell replica counts increments weighted symmetric measure calibrate")
    require(row["cell"] == name and type(row["replica"]) is int and row["replica"] == i, "identity")
    counts = row["counts"]
    require(
        V["dimensions"](counts) == (4, 4)
        and sum(counts["y"]) == n
        and all(sum(col) == k // 4 for col in zip(*counts["cal"])),
        "incorrect initial sample",
    )
    V["fields"](row["increments"], "measure calibrate")
    ends = {a: A["terminal"](counts, row["increments"][a], a, cost) for a in A["ACTIONS"]}
    results = {}
    for policy in NAMES:
        data = row[policy]
        if A["failed"](data):
            continue
        reason = ""
        if policy in ends:
            limits = V["verify"](data, ends[policy])
            require(
                data["design"] == "fixed_multinomial"
                and data["target"] == C["target"]
                and F(*data["alpha"]) == F(C["alpha"]),
                "fixed analysis",
            )
            action = policy
            spend = C["budget"]
        else:
            final = data["version"] == "axiom/adaptive-1"
            plan = data["plan"] if final else data
            action = plan["request"]["action"]
            expected = V["PLAN_VERSIONS"][int(policy == "weighted")]
            require(
                plan["version"] == expected
                and plan["budget"] == C["budget"]
                and plan["calibration_cost"] == cost
                and plan["threshold"] == t
                and F(*plan["alpha"]) == F(C["alpha"])
                and plan["initial"]["target"] == C["target"],
                "plan mismatch",
            )
            if final:
                require(action in ends, "unexpected action")
                limits = V["verify_adaptive"](
                    data, external=ends[action], initial=counts, increment=row["increments"][action]
                )
            else:
                limits = V["verify_plan"](plan, counts)
                require(action == "stop", "incomplete plan")
            spend = plan["request"]["spend"]
            reason = plan["request"]["reason"]
        lo, hi = limits
        d = V["decide"](lo, hi, F(t))
        results[policy] = dict(
            action=action,
            reason=reason,
            spend=spend,
            covered=int(lo <= F(v) <= hi),
            decision=d,
            inconclusive=int(d == "inconclusive"),
            wrong=int(d != "inconclusive" and (d == "above") != (F(v) > F(t))),
            width=float(hi - lo),
            lower=str(lo),
            upper=str(hi),
        )
    return results


def audit(job):
    folder, case = job
    name = case[0]
    groups = {key: {} for key in NAMES}
    proofs = 0
    content = io.StringIO(newline="")
    writer = csv.DictWriter(
        content,
        fieldnames="replica policy action reason spend covered decision inconclusive wrong width lower upper".split(),
    )
    writer.writeheader()
    digest = hashlib.sha256()
    with gzip.open(folder / (name + ".jsonl.gz"), "rb") as f:
        for i in range(C["runs"]):
            line = f.readline(V["MAX_BYTES"] + 1)
            require(0 < len(line) <= V["MAX_BYTES"], "invalid record length")
            digest.update(line)
            row = json.loads(
                line,
                object_pairs_hook=V["unique"],
                parse_constant=V["invalid_number"],
                parse_float=V["invalid_number"],
            )
            outcomes = inspect(row, case, i)
            for policy in NAMES:
                if policy in outcomes:
                    rec = outcomes[policy]
                    groups[policy][i] = rec
                    proofs += 1 + int(
                        policy in ("symmetric", "weighted") and rec["action"] != "stop"
                    )
                    writer.writerow(dict(replica=i, policy=policy, **rec))
                else:
                    writer.writerow(dict(replica=i, policy=policy, decision="failed"))
        require(not f.read(1), "extra records")
    raw = content.getvalue().encode()
    (folder / (name + ".csv.gz")).write_bytes(gzip.compress(raw, mtime=0))
    summaries = []
    contrasts = []
    for policy, g in groups.items():
        stats = S["summarize"](g)
        stats["failures"] = C["runs"] - len(g)
        summaries.append(dict(cell=name, policy=policy, **stats))
        if policy != "weighted":
            comparison = S["stats"]["paired"](
                g, groups["weighted"], 6 if name != "expensive" else 1, C["runs"]
            )
            contrasts.append(dict(cell=name, A=policy, B="weighted", **comparison))
    verified = sum(map(len, groups.values()))
    return (
        name,
        dict(
            verified=verified,
            failures=C["runs"] * len(groups) - verified,
            proofs=proofs,
            records_sha256=digest.hexdigest(),
            csv_sha256=hashlib.sha256(raw).hexdigest(),
        ),
        summaries,
        contrasts,
    )


def main(folder):
    env = json.loads((folder / "environment.json").read_bytes())
    expected = {
        p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
        for p in ("WEIGHTED.md", "weighted.json")
    }
    require(
        env["inputs"] == expected
        and all(C[k] == A["CFG"][k] for k in ("budget", "alpha", "target")),
        "protocol mismatch",
    )
    cells = {}
    summaries, contrasts = [], []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for name, report, rows, comp in pool.map(audit, [(folder, c) for c in C["cases"]]):
            cells[name] = report
            summaries.extend(rows)
            contrasts.extend(comp)
    S["stats"]["write"](folder / "summary.csv", summaries)
    S["stats"]["write"](folder / "contrasts.csv", contrasts)
    checks = {}
    for r in contrasts:
        if r["family"] != 6:
            continue
        better = "calibrate" if r["cell"] == "broad" else "measure"
        threshold = F(-1, 20) if r["A"] == better else F(1, 20)
        checks[r["cell"] + " vs " + r["A"]] = (
            r["support"] != "suppressed"
            and S["stats"]["difference_bounds"](r["wins_B"], r["losses_B"], r["pairs"], 6)[0]
            > threshold
        )
    require(len(checks) == 6, "missing comparisons")
    result = dict(
        cells=cells,
        inputs=expected,
        verified=sum(x["verified"] for x in cells.values()),
        failures=sum(x["failures"] for x in cells.values()),
        proofs=sum(x["proofs"] for x in cells.values()),
        trials=len(cells) * C["runs"],
        checks=checks,
        qualified=all(checks.values()),
    )
    (folder / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
