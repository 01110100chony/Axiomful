"""Independent confirmation of a selected mixture contrast. See CONFIRMATION.md."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import platform
import runpy
from time import perf_counter

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
A, D, require, CFG = U["A"], U["D"], U["require"], U["CFG"]
C = json.loads((HERE / "confirmation.json").read_bytes())
require(
    C["strata"] == [0, 2]
    and C["seed"] != CFG["seed"]
    and C["main_index"] == 0
    and C["budget_index"] == 1
    and F(C["rate"]) == F(1, 5)
    and F(C["error"]) == F(1, 20),
    "invalid confirmation",
)


def inputs():
    return dict(
        D["inputs"](),
        **{
            k: hashlib.sha256((HERE / k).read_bytes()).hexdigest()
            for k in ("confirmation.json", "CONFIRMATION.md")
        },
    )


def labels():
    return {
        f"mix_{i}_{j:02d}": (0, 1, i) for i in C["strata"] for j in range(C["shards_per_stratum"])
    }


def simulate(folder, workers):
    from .simulate import run, np, scipy

    names = labels()
    start = perf_counter()
    seeds = np.random.SeedSequence(C["seed"]).spawn(len(names))
    folder.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cells = dict(
            pool.map(run, [(folder, s, t, names[s]) for s, t in zip(names, seeds, strict=True)])
        )
    A["save"](
        folder / "environment.json",
        dict(
            python=platform.python_version(),
            numpy=np.__version__,
            scipy=scipy.__version__,
            workers=workers,
            inputs=inputs(),
            cells=cells,
            elapsed_s=perf_counter() - start,
        ),
    )


def verify_job(job):
    return A["audit_part"](job)


def analyze(folder, workers):
    names = labels()
    meta = json.loads((folder / "environment.json").read_bytes())
    require(
        meta["inputs"] == inputs()
        and set(names) == set(meta["cells"])
        and all(meta["cells"][s]["spawn_key"] == [i] for i, s in enumerate(names)),
        "wrong confirmation design",
    )
    require(
        {f.name.removesuffix(".jsonl.gz") for f in folder.glob("*.jsonl.gz")} == set(names),
        "wrong shards",
    )
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cells = dict(pool.map(verify_job, [(folder, s) for s in names]))
    totals = {key: sum(c[key] for c in cells.values()) for key in A["STATS"]}
    trials = len(cells) * CFG["per_shard"]
    report = dict(inputs=inputs(), cells=cells, trials=trials, **totals)
    rows = read(folder, report)
    groups = {}
    for mix, part in rows.items():
        cases = [r for r in part if r["pending"]]
        xs = [U["reward"](r, "measure") - U["reward"](r, "calibrate") for r in cases]
        groups[mix] = dict(
            n=len(xs),
            wins=xs.count(1),
            losses=xs.count(-1),
            pending=U["describe"](cases),
            all=U["describe"](part),
        )
    delta = contrast(groups["low"], groups["high"])
    result = dict(
        inputs=inputs(),
        groups=groups,
        contrast=delta,
        direction="unresolved"
        if totals["failures"] or not delta
        else "positive"
        if F(delta["low"]) > 0
        else "negative"
        if F(delta["high"]) < 0
        else "unresolved",
    )
    A["save"](folder / "audit.json", report)
    A["save"](folder / "summary.json", result)
    print(totals, delta, result["direction"])


def read(folder, report):
    names = labels()
    require(report["inputs"] == inputs() and set(names) == set(report["cells"]), "wrong archive")
    groups = {"low": [], "high": []}
    for label, fixed in names.items():
        cell = report["cells"][label]
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            require(
                hashlib.file_digest(f, "sha256").hexdigest() == cell["records_sha256"],
                "changed data",
            )
        raw = gzip.decompress((folder / (label + ".verified.gz")).read_bytes())
        require(hashlib.sha256(raw).hexdigest() == cell["verified_sha256"], "changed audit")
        part = list(map(json.loads, raw.splitlines()))
        require(
            [r["replica"] for r in part] == list(range(CFG["per_shard"]))
            and all(tuple(r["indices"][:3]) == fixed for r in part),
            "wrong stratum",
        )
        groups[list(CFG["mixtures"])[fixed[2]]].extend(part)
    return groups


def log_lower(x, terms=16):
    """Certified lower bound via the atanh series and geometric tail."""
    z = F(x - 1, x + 1)
    require(abs(z) <= F(1, 3) and terms > 0, "log outside range")
    partial = sum(2 * z**i / i for i in range(1, 2 * terms, 2))
    return partial - 2 * abs(z) ** (2 * terms + 1) / ((2 * terms + 1) * (1 - z * z))


def contrast(a, b):
    n, m = a["n"], b["n"]
    for g in (a, b):
        require(
            0 <= g["wins"] and 0 <= g["losses"] and g["wins"] + g["losses"] <= g["n"], "bad counts"
        )
    if min(n, m) == 0:
        return None
    scale = F(C["rate"]) * min(n, m)

    def bound(sign):
        lp = 5 * log_lower(F(1, 2)) + log_lower(F(4, 5))
        for group, s in ((a, sign), (b, -sign)):
            u = s * scale / group["n"]
            lp += group["wins"] * log_lower(1 + u) + group["losses"] * log_lower(1 - u)
        grid = 10**12
        return max(F(-2), F((lp * grid) // scale, grid))

    value = F(a["wins"] - a["losses"], n) - F(b["wins"] - b["losses"], m)
    return dict(estimate=str(value), low=str(bound(1)), high=str(-bound(-1)), scale=str(scale))


def check(folder):
    from math import log, log1p
    import numpy as np
    from .check import replay, check_assignment

    audit = json.loads((folder / "audit.json").read_bytes())
    summary = json.loads((folder / "summary.json").read_bytes())
    require(not audit["failures"] and summary["inputs"] == inputs(), "failed proof or inputs")
    groups = read(folder, audit)
    names = labels()
    seeds = np.random.SeedSequence(C["seed"]).spawn(len(names))
    offsets = dict.fromkeys(groups, 0)
    samples = {k: [] for k in groups}
    error = 0
    for (label, fixed), seed in zip(names.items(), seeds, strict=True):
        rng = np.random.default_rng(seed)
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for line in f:
                r = json.loads(line)
                name, mix, budget, t, _, _ = replay(rng, r, fixed=fixed)
                s = groups[mix][offsets[mix]]
                offsets[mix] += 1
                require(
                    s["actions"] == r["actions"]
                    and s["scores"] == r["scores"]
                    and s["family"] == name
                    and s["budget"] == budget
                    and s["pending"] == bool(r["ends"]),
                    "record mismatch",
                )
                error = max(error, check_assignment(r))
                if s["pending"]:

                    def ok(key):
                        o = s["outcomes"][key]
                        return int(
                            F(o["lower"]) > F(1, 4)
                            and t > F(1, 4)
                            or F(o["upper"]) <= F(1, 4)
                            and t <= F(1, 4)
                        )

                    samples[mix].append(ok("measure") - ok("calibrate"))
    for k, x in samples.items():
        g = summary["groups"][k]
        require(
            (len(x), x.count(1), x.count(-1)) == (g["n"], g["wins"], g["losses"]), "wrong gains"
        )
    x, y = samples["low"], samples["high"]
    L = min(len(x), len(y)) / 5

    def bound(sign):
        return (
            sum(log1p(sign * L * v / len(x)) for v in x)
            + sum(log1p(-sign * L * v / len(y)) for v in y)
            - log(40)
        ) / L

    delta = summary["contrast"]
    diffs = [bound(1) - float(F(delta["low"])), bound(-1) + float(F(delta["high"]))]
    sign = "positive" if bound(1) > 0 else "negative" if bound(-1) > 0 else "unresolved"
    require(summary["direction"] == sign, "wrong conclusion")
    require(
        min(diffs) >= -1e-14
        and max(diffs) < 2e-12
        and error < 5e-10
        and F(delta["estimate"]) == F(sum(x), len(x)) - F(sum(y), len(y))
        and sum(offsets.values()) == audit["trials"] == 6000,
        "failed cross-check",
    )
    A["save"](
        folder / "crosscheck.json",
        dict(matched=offsets, max_forecast_difference=error, outward_differences=diffs),
    )
    print(offsets, diffs)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", choices=["simulate", "audit", "check"])
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=6)
    args = p.parse_args()
    if args.task == "simulate":
        simulate(args.folder, args.workers)
    elif args.task == "audit":
        analyze(args.folder, args.workers)
    else:
        check(args.folder)


if __name__ == "__main__":
    main()
