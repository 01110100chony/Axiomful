"""Independent Lean search for the least tag bound, exact projection and grid checks."""

import argparse
from fractions import Fraction as F
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/challenge"
V = runpy.run_path(str(ROOT / "standalone/challenge.py"))
G = V["G"]


def compare(program, lines, answers):
    payload = "".join(lines).encode("ascii")
    proc = subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", "--run", program],
        cwd=ROOT / "formal",
        input=payload,
        stdout=subprocess.PIPE,
        check=True,
    )
    if proc.stdout.decode("ascii").splitlines() != answers:
        raise ValueError("mismatched " + program)
    return hashlib.sha256(payload + "\n".join(answers).encode("ascii")).hexdigest()


def probes(tab):
    probes = json.loads((DATA / "replay.json").read_bytes())
    if len(probes) != 50:
        raise ValueError("missing probes")
    for item in probes.values():
        for path in item["counts"]:
            for j, n in enumerate((100, 320, 640)):
                m = (5120 - 3 * n) // 10
                counts = [sum(path[i : 5 * (3 - j) : 5]) for i in range(5)]
                tag = [sum(path[i : 20 + 3 * (j + 1) : 3]) for i in range(20, 23)]
                boxes = [
                    tab[f"{a}_{b}_1000"][t]
                    for a, b, t in zip([6 * m, m, m, m, m], [12, 1, 1, 3, 3], counts, strict=True)
                ]
                yield (
                    boxes,
                    [
                        tab[f"{n}_{k}_1000"][c][side]
                        for c, k, side in zip(tag, [4, 4, 2], [1, 1, 0], strict=True)
                    ],
                )


def audit():
    tables = json.loads((DATA / "bands.json").read_bytes())
    tails = {}
    for key, table in tables.items():
        n, k, d = map(int, key.split("_"))
        if len(table) != n + 1:
            raise ValueError(key)
        if d == 800:
            if json.loads((ROOT / "results/recognition/bands.json").read_bytes())[str(k)] != table:
                raise ValueError("unmatched original grid")
            continue
        for i, (lower, h) in enumerate(table):
            V["core"].check_box(i, n, lower, h, F(k, d))
            for hits, a in [(i, lower), (n - i, G - h)]:
                tails[f"{n} {hits} {a} {G - a} {k} {d} {2**112} {2**24}\n"] = None
    lines, answers, cases = [], [], []
    for bands, tag in probes(tables):
        cases.append(tag)
        k = V["cap_milli"](*tag)
        iv = V["rec"].project(bands, F(k, 1000))
        lines.append(" ".join(map(str, [k, 1000, G, *sum(bands, [])])) + "\n")
        if iv is None:
            answers.append("empty")
        else:
            a, b = iv
            label = V["rec"].decide(iv)
            answers.append(f"{a.numerator} {a.denominator} {b.numerator} {b.denominator} {label}")
    projections = compare("CheckRecognition.lean", lines, answers)
    cases.extend(product([0, G // 2 - 1, G // 2, G // 2 + 1, 3 * G // 4, G - 1, G], repeat=3))
    cases.extend(
        (G // 2 + i * G // 2000 + shift, G // 2, G) for i in range(1000) for shift in (0, 1)
    )
    bounds = compare(
        "CheckChallenge.lean",
        [" ".join(map(str, row)) + "\n" for row in cases],
        [str(V["cap_milli"](*row)) for row in cases],
    )
    runpy.run_path(str(ROOT / "scripts/check_paired.py"))["check_batch"](list(tails))
    return dict(
        tags=len(cases),
        projections=len(lines),
        tails=len(tails),
        tag_sha256=bounds,
        projection_sha256=projections,
        tail_sha256=hashlib.sha256("".join(tails).encode()).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = audit()
    path = ROOT / "results/formal/challenge.json"
    if args.record:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    elif json.loads(path.read_bytes()) != result:
        raise ValueError("challenge audit differs")
    print(
        result["tags"],
        "tag caps,",
        result["projections"],
        "projections and",
        result["tails"],
        "distinct new tail inputs agree",
    )
