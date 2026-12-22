"""Paired estimates from the audited proof streams. Standard library only."""

from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
import runpy
from statistics import fmean
import sys

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "design.py"))
V = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
CFG = D["CFG"]
require = V["require"]
FAMILY = CFG["family"]


@lru_cache(maxsize=None)
def lower(k, n, parts):
    rate = F(CFG["family_error"]) / (2 * FAMILY * parts)
    lo, hi = 0, V["GRID"]
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if V["tail_ok"](k, n, mid, rate):
            lo = mid
        else:
            hi = mid
    return F(lo, V["GRID"])


def interval(n, wins, losses=None):
    require(
        n > 0 and min(wins, losses or 0) >= 0 and wins + (losses or 0) <= n, "invalid event counts"
    )
    if losses is None:
        lo, hi = lower(wins, n, 1), 1 - lower(n - wins, n, 1)
    else:
        lo = lower(wins, n, 2) + lower(n - losses, n, 2) - 1
        hi = 1 - lower(n - wins, n, 2) - lower(losses, n, 2)
    return dict(
        n=n,
        wins=wins,
        losses=losses,
        estimate=(wins - (losses or 0)) / n,
        low=str(lo),
        high=str(hi),
    )


def describe(arm):
    valid = [r for r in arm if r["decision"] != "failed"]
    return dict(
        actions=dict(Counter(x["action"] for x in arm)),
        decisions=dict(Counter(x["decision"] for x in arm)),
        verified=len(valid),
        correct=sum(x["correct"] for x in valid),
        wrong=sum(x["wrong"] for x in valid),
        covered=sum(x["covered"] for x in valid),
        mean_spend=fmean(x["spend"] for x in arm),
        mean_width=fmean(x["width"] for x in valid) if valid else None,
    )


def metrics(rows):
    n = len(rows)
    controls = [r["control"] for r in rows]
    treated = [r["triage"] for r in rows]
    diag = [r["numerical"] for r in rows if r["numerical"] is not None]
    attempted = sum(int(d["attempted"]) for d in diag)
    saved = sum(int(r["action"] == "refine") for r in treated)
    diffs = [
        (b["correct"] or 0) - (a["correct"] or 0) for a, b in zip(controls, treated, strict=True)
    ]
    gaps = [F(d["gap"]) for d in diag]
    improvements = [
        (F(d["outer"][1]) - F(d["outer"][0])) - (F(d["after"][1]) - F(d["after"][0]))
        for d in diag
        if d["attempted"]
    ]
    return dict(
        n=n,
        control=describe(controls),
        triage=describe(treated),
        gates=dict(Counter(d["gate"] for d in diag)),
        mean_gap=fmean(gaps) if gaps else None,
        max_gap=float(max(gaps, default=0)),
        mean_tightening_when_attempted=fmean(improvements) if improvements else None,
        attempted=attempted,
        saved=saved,
        wins=diffs.count(1),
        losses=diffs.count(-1),
    )


def summarize(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    labels = D["labels"]()
    require(
        audit["inputs"] == D["inputs"]() and set(labels) == audit["cells"].keys(), "audit mismatch"
    )
    require(3 * len(D["CONDITIONS"]) == FAMILY, "changed multiplicity")
    rows = []
    for label in labels:
        cell = audit["cells"][label]
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            require(
                hashlib.file_digest(f, "sha256").hexdigest() == cell["records_sha256"],
                "changed raw records",
            )
        raw = gzip.decompress((folder / (label + ".verified.gz")).read_bytes())
        require(hashlib.sha256(raw).hexdigest() == cell["verified_sha256"], "changed audit output")
        records = [json.loads(line) for line in raw.splitlines()]
        require([r["replica"] for r in records] == list(range(CFG["per_shard"])), "missing trials")
        rows.extend(records)
    require(len(rows) == audit["trials"], "incorrect denominator")
    result = {}
    for name in D["CONDITIONS"]:
        stats = metrics([r["results"][name] for r in rows])
        n = stats["n"]
        effects = dict(
            attempt=interval(n, stats["attempted"]),
            saving=interval(n, stats["saved"]),
            correct_gain=interval(n, stats["wins"], stats["losses"]),
        )
        meets = (
            audit["failures"] == 0
            and F(effects["saving"]["low"]) > F(CFG["minimum_saving"])
            and F(effects["correct_gain"]["low"]) > -F(CFG["maximum_loss"])
        )
        result[name] = dict(**stats, effects=effects, meets_criteria=meets)
    splits = {}
    for w in sorted({r["world"] for r in rows}):
        splits[str(w)] = dict(
            response=D["world"](w)[0],
            theta=str(D["world"](w)[3]),
            **{
                name: metrics([r["results"][name] for r in rows if r["world"] == w])
                for name in D["CONDITIONS"]
            },
        )
    for path, data in (("summary", result), ("worlds", splits)):
        (folder / (path + ".json")).write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
