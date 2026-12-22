"""Descriptive follow-up. Trace missed targets and localize overrides."""

from collections import Counter
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
A, D, CFG = U["A"], U["D"], U["CFG"]
V = A["V"]


def binomial_left(k, n, p):
    """Sum integer probability numerators, converting to float only for display."""
    a, b = p.numerator, p.denominator - p.numerator
    if not b:
        return F(k == n)
    term = total = b**n
    for j in range(k):
        term = term * (n - j) * a // ((j + 1) * b)
        total += term
    return F(total, p.denominator**n)


def excluded(proof, r, theta, matrix):
    x = [(1 - theta) * F(v, 100) for v in CFG["nuisance_percent"]] + [theta]
    out = []

    def check(stream, i, value, lower, upper, counts, column):
        lo, hi = F(lower, V["GRID"]), F(upper, V["GRID"])
        if not lo <= value <= hi:
            n, k = sum(counts), counts[i]
            tail = binomial_left(k, n, value) if value > hi else binomial_left(n - k, n, 1 - value)
            priority = proof["region"]["rows"][column] == i
            budget = F(*proof["alpha"]) * (F(3, 4) if priority else F(1, 12)) / 10
            V["require"](tail < budget, "unexpected exclusion inside tail budget")
            out.append(
                dict(
                    stream=stream,
                    row=i,
                    true=str(value),
                    low=str(lo),
                    high=str(hi),
                    k=k,
                    n=n,
                    tail_probability=float(tail),
                    tail_budget=str(budget),
                )
            )

    for i, k in enumerate(r["order"]):
        values = [F(v, 100) for v in matrix[k]]
        q = sum(a * b for a, b in zip(values, x, strict=True))
        check("q", i, q, proof["q"][0][i], proof["q"][1][i], proof["counts"]["y"], 0)
        for j, v in enumerate(values):
            check(
                f"R_{j}",
                i,
                v,
                proof["R"][0][i][j],
                proof["R"][1][i][j],
                [a[j] for a in proof["counts"]["cal"]],
                j + 1,
            )
    return out


def trace(folder, offset, s, action):
    shard, i = divmod(offset, CFG["per_shard"])
    label = D["labels"]("validation")[shard]
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for _ in range(i + 1):
            r = json.loads(f.readline())
    _, _, _, _, matrix, theta = D["scenario"]("validation", r["indices"])
    initial = r["plan"]["initial"]
    final = r["ends"][action] if s["pending"] else initial
    result = s["outcomes"][action]
    V["require"](not F(result["lower"]) <= theta <= F(result["upper"]), "covered target")
    missed = excluded(final, r, theta, matrix)
    V["require"](missed, "target excluded despite all true cells being feasible")
    return dict(
        shard=label,
        replica=i,
        response=s["response"],
        theta=str(theta),
        action=action,
        decision=result["decision"],
        limits=[result["lower"], result["upper"]],
        initial_exclusions=excluded(initial, r, theta, matrix),
        final_exclusions=missed,
    )


def run(root):
    model = A["bound_model"](root / "validation", root / "development")
    rows, audit = A["read"](root / "validation", "validation", model)
    V["require"](not audit["failures"], "failed proofs")
    misses = []
    occupied = Counter()
    switches = {g: Counter() for g in D["groups"]()}
    for i, r in enumerate(rows):
        for a, o in r["outcomes"].items():
            if not o["covered"]:
                misses.append(trace(root / "validation", i, r, a))
        if r["pending"]:
            f = r["baseline"]
            occupied[f["bin"]] += 1
            cell = switches[f["group"]]
            if r["actions"]["triage"] != r["actions"]["learned"]:
                difference = U["reward"](r, "learned") - U["reward"](r, "triage")
                cell["changes"] += 1
                cell["wins"] += int(difference == 1)
                cell["losses"] += int(difference == -1)
    empty = [k for k, v in model["bins"].items() if not v["n"]]
    report = dict(
        post_hoc=True,
        overrides=switches,
        misses=misses,
        empty_development_bins=empty,
        validation_fallback=sum(occupied[k] for k in empty),
        validation_bins=occupied,
    )
    A["save"](root / "diagnostics.json", report)
    print(misses, switches, report["validation_fallback"])


if __name__ == "__main__":
    run(Path(sys.argv[1]))
