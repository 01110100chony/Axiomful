"""Lean differential tests on replayed products and the four-epoch binomial tails."""

import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "results/temporal"
EX = ROOT / "examples/temporal"
V = runpy.run_path(str(ROOT / "standalone/temporal.py"))
CORE = V["core"]


def cases():
    replay = json.loads((FOLDER / "replay.json").read_bytes())
    for data in replay.values():
        for block in data.values():
            if block is None:
                continue
            for i, code in enumerate(block["decisions"]["product"]):
                bins = [0] * 17
                for epoch in block["histograms"]:
                    for j, mass in enumerate(epoch[i]):
                        bins[8 + j // 4 - 4 * ((j // 2) % 2 + j % 2)] += mass
                yield bins, {1: "above", 0: "inconclusive", -1: "at_or_below"}[code]
    for name in ["ramp", "phase_up", "alternating"]:
        proof = CORE.load(EX / (name + ".json"))
        result = V["inspect"](proof, EX / "plan.csv", EX / (name + ".csv"))
        yield proof["histogram"], result["decision"]
    for sign in (-1, 1):
        for n in [0, 1, 7, 8, 9, 10, 511, 512]:
            bins = [0] * 17
            bins[8] = 512 - n
            bins[8 + sign * 8] = n
            yield bins, V["decide"](*V["numerators"](bins))


def compare():
    lines = []
    expected = []
    for bins, answer in cases():
        if V["decide"](*V["numerators"](bins)) != answer:
            raise ValueError("portable product mismatch")
        lines.append(" ".join(map(str, bins)) + "\n")
        expected.append(answer)
    payload = "".join(lines).encode("ascii")
    proc = subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", "--run", "CheckTemporal.lean"],
        cwd=ROOT / "formal",
        input=payload,
        stdout=subprocess.PIPE,
        check=True,
    )
    if proc.stdout.decode("ascii").splitlines() != expected:
        raise ValueError("Lean temporal replay mismatch")
    check = runpy.run_path(str(ROOT / "scripts/check_paired.py"))["check_batch"]
    tables = json.loads((FOLDER / "bands.json").read_bytes())
    prior = json.loads((ROOT / "results/controls/bands.json").read_bytes())["endpoints"]
    if any(prior[str(n)] != tables[str(n)] for n in [4096, 512]):
        raise ValueError("different pooled maps")
    tests = []
    for n, num in [(1024, 3), (128, 1)]:
        pairs = tables[str(n)]
        if len(pairs) != n + 1:
            raise ValueError("epoch table length")
        for k, (lo, hi) in enumerate(pairs):
            CORE.check_box(k, n, lo, hi, F(num, 800))
            for j, a in [(k, lo), (n - k, CORE.GRID - hi)]:
                tests.append(f"{n} {j} {a} {CORE.GRID - a} {num} 800 {2**112} {2**24}\n")
    out = check(list(dict.fromkeys(tests)))
    return dict(
        products=len(lines),
        outcomes=Counter(expected),
        epoch_tails=len(tests),
        routes=Counter(out[test] for test in tests),
        product_input_sha256=hashlib.sha256(payload).hexdigest(),
        tail_input_sha256=hashlib.sha256("".join(tests).encode()).hexdigest(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = compare()
    path = ROOT / "results/formal/temporal.json"
    if args.record:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    elif json.loads(path.read_bytes()) != result:
        raise ValueError("stale temporal comparisons")
    print(result["products"], "product checks and", result["epoch_tails"], "epoch tails agree")


if __name__ == "__main__":
    main()
