"""Analyze the six frozen paired contrasts from verified outcomes."""

from collections import Counter
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "design.py"))
UTIL = runpy.run_path(str(HERE.parent / "refinement/summarize.py"))
require = UTIL["require"]
CFG, ARMS = D["CFG"], D["ARMS"]
require(
    CFG["family_error"] == UTIL["CFG"]["family_error"]
    and CFG["family"] == UTIL["FAMILY"] == 3 * (len(ARMS) - 1),
    "incompatible simultaneous limits",
)


def paired(rows, arm, key):
    if not rows:
        return None
    diffs = []
    for r in rows:
        treated, base = r["results"][arm], r["results"]["uniform"]
        if key == "correct":
            value = (treated["correct"] or 0) - (base["correct"] or 0)
        else:
            value = (
                0
                if "failed" in (base["decision"], treated["decision"])
                else (int(base["spend"] > 0) - int(treated["spend"] > 0))
            )
        diffs.append(value)
    return UTIL["interval"](len(diffs), diffs.count(1), diffs.count(-1))


def describe(rows):
    result = {}
    for arm in ARMS:
        observations = [r["results"][arm] for r in rows]
        result[arm] = UTIL["describe"](observations)
        selections = [r["rows"] for r in observations if r["rows"] is not None]
        if selections:
            result[arm]["row_frequencies"] = [dict(Counter(column)) for column in zip(*selections)]
    return dict(n=len(rows), arms=result)


def read_verified(folder, audit):
    labels = D["labels"]()
    require(
        audit["inputs"] == D["inputs"]() and audit["cells"].keys() == set(labels), "audit mismatch"
    )
    rows = []
    for label in labels:
        meta = audit["cells"][label]
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            require(
                hashlib.file_digest(f, "sha256").hexdigest() == meta["records_sha256"],
                "raw file changed",
            )
        raw = gzip.decompress((folder / (label + ".verified.gz")).read_bytes())
        require(hashlib.sha256(raw).hexdigest() == meta["verified_sha256"], "changed audit output")
        part = [json.loads(line) for line in raw.splitlines()]
        require([r["replica"] for r in part] == list(range(CFG["per_shard"])), "wrong sequence")
        rows.extend(part)
    require(len(rows) == audit["trials"], "wrong denominator")
    return rows


def summarize(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    rows = read_verified(folder, audit)
    swapped = [r for r in rows if r["swap"]]
    effects = {}
    for arm in ARMS[1:]:
        gain = paired(rows, arm, "correct")
        saved = paired(rows, arm, "saving")
        swap = paired(swapped, arm, "correct")
        benefit = (
            not audit["failures"]
            and F(gain["low"]) > F(CFG["minimum_gain"])
            and F(saved["low"]) > -F(CFG["maximum_extra_blocks"])
        )
        effects[arm] = dict(
            correct=gain,
            saving=saved,
            swapped_correct=swap,
            meets_criteria=benefit,
            robust=bool(benefit and swap and F(swap["low"]) > 0),
        )
    report = dict(**describe(rows), effects=effects)
    splits = dict(
        original=describe([r for r in rows if not r["swap"]]),
        swapped=describe(swapped),
        worlds={
            str(w): dict(
                name=D["world"](w)[0],
                theta=str(D["world"](w)[3]),
                **describe([r for r in rows if r["world"] == w]),
            )
            for w in range(10)
        },
    )
    for name, r in (("summary", report), ("splits", splits)):
        (folder / (name + ".json")).write_text(json.dumps(r, indent=2) + "\n", encoding="utf8")
    print(json.dumps(effects, indent=2))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
