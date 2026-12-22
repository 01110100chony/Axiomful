"""Run all 0.23 probability bands through Lean and portable integer arithmetic."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
C = runpy.run_path(str(ROOT / "standalone/controls.py"))
V = C["core"]
E = runpy.run_path(str(ROOT / "experiments/controls/evaluate.py"))


def check_batch(lines):
    proc = subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", "--run", "CheckTails.lean"],
        cwd=ROOT / "formal",
        input="".join(lines).encode("ascii"),
        stdout=subprocess.PIPE,
        check=True,
    )
    routes = {}
    for test, answer in zip(lines, proc.stdout.decode("ascii").splitlines(), strict=True):
        route, passed = answer.split()
        if passed != "true" or route not in {"boundary", "accept", "exact"}:
            raise ValueError(f"Lean rejected {test}")
        routes[test] = route
    return routes


def compare():
    tables, sha = E["read_tables"](ROOT / "results/controls")
    lines = []
    for d in E["P"]["designs"]:
        for key, num in (("n", 3), ("h", 1)):
            n = d[key]
            for k, (lo, hi) in enumerate(tables[str(n)]):
                V.check_box(k, n, lo, hi, F(num, 200))
                for hits, a in [(k, lo), (n - k, C["GRID"] - hi)]:
                    lines.append(f"{n} {hits} {a} {C['GRID'] - a} {num} 200 {2**112} {2**24}\n")
    data = "".join(lines).encode("ascii")
    # The reflected endpoint can have exactly the same eight arguments as another
    # endpoint. Reuse only byte-identical inputs, never an assumed symmetry.
    distinct = list(dict.fromkeys(lines))
    jobs = min(3, os.cpu_count() or 1)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        chunks = pool.map(check_batch, (distinct[j::jobs] for j in range(jobs)))
        outputs = {item: answer for chunk in chunks for item, answer in chunk.items()}
    routes = Counter(outputs[test] for test in lines)
    examples = {}
    folder = ROOT / "examples/controls"
    for name in ["clean", "shifted", "below"]:
        proof = V.load(folder / (name + "-proof.json"))
        counts = V.load(folder / (name + "-counts.json"))
        summary = C["inspect"](proof, counts, "shared")
        for (k, n), pair in zip(C["samples"](counts), proof["boxes"], strict=True):
            if tables[str(n)][k] != pair:
                raise ValueError("fixture/endpoint mismatch")
        examples[name] = dict(digest=V.digest(proof), decision=summary["decision"])
    if C["RATES"] != (F(3, 200), F(1, 200), F(1, 200)) or C["GRID"] != E["GRID"]:
        raise ValueError("paired constants")
    return dict(
        bands_sha256=sha,
        tests=len(lines),
        input_sha256=hashlib.sha256(data).hexdigest(),
        routes=routes,
        fixtures=examples,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = compare()
    path = ROOT / "results/formal/paired.json"
    if args.record:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    elif json.loads(path.read_bytes()) != result:
        raise ValueError("paired audit differs")
    print(f"{result['tests']} paired tail comparisons, {len(result['fixtures'])} portable fixtures")


if __name__ == "__main__":
    main()
