"""Reconstruct every study result from proofs under Python -I -S."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from fractions import Fraction
import gzip
import hashlib
import io
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
design = runpy.run_path(str(HERE / "design.py"))
CFG = design["CFG"]
check = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
require = check["require"]
FIELDS = "replica arm lower upper inner_low inner_high width gap covered error".split()


def inner(cert, points, limits):
    """Bracket both true LP extrema using feasible joint distributions."""
    check["vector"](points, 2, "inner points")
    m, n = check["dimensions"](cert["counts"])
    rate = Fraction(*cert["alpha"]) / (2 * (m * n + m))
    values = []
    for z in points:
        check["check_primal"](dict(cert, witness=z), m, n, rate)
        values.append(Fraction(sum(row[cert["target"]] for row in z), sum(map(sum, z))))
    a, b = values
    require(limits[0] <= a <= b <= limits[1], "inconsistent inner points")
    return a, b


def prefix(store, size, counts):
    require(sum(counts) == size, "incorrect sample size")
    require(store.setdefault(size, counts) == counts, "same size but different draws")


def check_prefixes(store):
    prev = None
    for size in sorted(store):
        if prev is not None:
            require(
                all(x <= y for x, y in zip(prev, store[size], strict=True)), "incompatible prefixes"
            )
        prev = store[size]


def validate(row, cell, i, arm, streams):
    require(
        row["cell"] == cell["name"]
        and type(row["replica"]) is int
        and row["replica"] == i
        and row["arm"] == arm,
        "wrong record identity",
    )
    n, k = cell["sizes"][arm] if "sizes" in cell else design["sizes"](cell, arm)
    result = dict(replica=i, arm=arm, error="")
    if "error" in row:
        check["fields"](row, "cell replica arm error counts")
        require(type(row["error"]) is str and row["error"], "missing diagnostic")
        result["error"] = row["error"]
        counts = row["counts"]
    else:
        check["fields"](row, "cell replica arm proof limits points")
        cert = row["proof"]
        lo, hi = check["verify"](cert)
        require(
            cert["design"] == "fixed_multinomial"
            and cert["target"] == CFG["target"]
            and Fraction(*cert["alpha"]) == Fraction(CFG["alpha"]),
            "wrong analysis",
        )
        require(row["limits"] == [str(lo), str(hi)], "wrong endpoints")
        a, b = inner(cert, row["points"], (lo, hi))
        counts = cert["counts"]
        result.update(
            lower=lo,
            upper=hi,
            inner_low=a,
            inner_high=b,
            width=float(hi - lo),
            gap=float((a - lo) + (hi - b)),
            covered=int(lo <= Fraction(cell["truth"]) <= hi),
        )
    require(check["dimensions"](counts) == (4, 4), "study shape")
    prefix(streams[0], n, counts["y"])
    for stream, col in zip(streams[1:], zip(*counts["cal"]), strict=True):
        prefix(stream, k // 4, col)
    return result


def audit_cell(job):
    folder, cell = job
    name = cell["name"]
    digest = hashlib.sha256()
    ok = fail = 0
    contents = io.StringIO(newline="")
    writer = csv.DictWriter(contents, fieldnames=FIELDS)
    writer.writeheader()
    with gzip.open(folder / (name + ".jsonl.gz"), "rb") as f:
        for i in range(cell.get("replicates", CFG["replicates"])):
            streams = [{} for _ in range(5)]
            for arm in cell.get("sizes", CFG["arms"]):
                line = f.readline(check["MAX_BYTES"] + 1)
                require(0 < len(line) <= check["MAX_BYTES"], "missing or oversized record")
                digest.update(line)
                row = json.loads(
                    line.decode("utf8"),
                    object_pairs_hook=check["unique"],
                    parse_float=check["invalid_number"],
                    parse_constant=check["invalid_number"],
                )
                result = validate(row, cell, i, arm, streams)
                if result["error"]:
                    fail += 1
                else:
                    ok += 1
                writer.writerow(result)
            for stream in streams:
                check_prefixes(stream)
        require(not f.read(1), "extra proof")
    data = contents.getvalue().encode()
    (folder / (name + ".csv.gz")).write_bytes(gzip.compress(data, mtime=0))
    print(name, ok, "verified", fail, "failed", flush=True)
    return name, dict(
        verified=ok,
        failures=fail,
        records_sha256=digest.hexdigest(),
        csv_sha256=hashlib.sha256(data).hexdigest(),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    env = json.loads((args.folder / "environment.json").read_bytes())
    require(env["inputs"] == design["inputs"](), "protocol mismatch")
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        reports = dict(pool.map(audit_cell, [(args.folder, c) for c in design["cells"]()]))
    report = dict(
        inputs=env["inputs"],
        cells=reports,
        verified=sum(c["verified"] for c in reports.values()),
        failures=sum(c["failures"] for c in reports.values()),
    )
    (args.folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(report["verified"], "fully verified")


if __name__ == "__main__":
    main()
