"""Descriptive two-by-two comparison among discordant acquisitions only."""

from collections import Counter
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit.py"))
D, V, BASE = A["D"], A["V"], A["BASE"]
require = V["require"]
ARMS = ("uniform", "cross")


def trials(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    require(audit["inputs"] == D["inputs"](), "different study")
    for label in D["labels"]():
        raw = gzip.decompress((folder / (label + ".jsonl.gz")).read_bytes())
        require(
            hashlib.sha256(raw).hexdigest() == audit["cells"][label]["records_sha256"],
            "wrong input",
        )
        for i, line in enumerate(raw.splitlines()):
            r = A["parse"](line)
            actions = [r["plans"][arm]["request"]["action"] for arm in ARMS]
            if set(actions) != set(D["ACTIONS"]):
                continue
            require(actions == ["measure", "calibrate"], "unexpected direction")
            selected = A["verify_trial"](r, i)[0]["results"]
            yield label, i, r, selected


def alternate(r, arm):
    action = "calibrate" if arm == "uniform" else "measure"
    counts = BASE["extend"](r["counts"], action, r["increments"][action])
    region = r["plans"][arm]["initial"].get("region")
    return action, counts, region


def generate(folder):
    from axiom.certificate import _solve_sample
    from axiom.model import Sample

    with (
        (folder / "unchosen.gz").open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as output,
    ):
        for label, i, r, _ in trials(folder):
            cases = {}
            for arm in ARMS:
                action, counts, region = alternate(r, arm)
                sample = Sample.parse(counts, D["TARGET"], D["ALPHA"] / 2)
                proof, _, _ = _solve_sample(sample, 64, "fixed_multinomial", region, frozen=True)
                cases[arm] = dict(proof, version="experiment/unchosen-1", design=action)
            item = dict(shard=label, replica=i, cases=cases)
            output.write((json.dumps(item, separators=(",", ":")) + "\n").encode())


def verify(folder):
    totals = Counter()
    correct = Counter()
    lost = Counter()
    digest = hashlib.sha256()
    with gzip.open(folder / "unchosen.gz", "rb") as f:
        for label, i, r, selected in trials(folder):
            line = f.readline(V["MAX_BYTES"] + 1)
            digest.update(line)
            item = A["parse"](line)
            V["fields"](item, "shard replica cases")
            V["fields"](item["cases"], "uniform cross")
            require(
                item["shard"] == label and type(item["replica"]) is int and item["replica"] == i,
                "wrong subject",
            )
            theta = D["world"](r["world"])[3]
            subject = {}
            for arm in ARMS:
                p = item["cases"][arm]
                action, counts, region = alternate(r, arm)
                require(
                    p["version"] == "experiment/unchosen-1"
                    and p["design"] == action
                    and p["target"] == D["TARGET"]
                    and F(*p["alpha"]) == D["ALPHA"] / 2
                    and p.get("region") == region,
                    "different counterfactual",
                )
                version = "axiom/region-prefix-1" if region else "axiom/prefix-1"
                limits = V["_verify"](
                    dict(p, version=version, design="two_prefix"),
                    counts,
                    prefix=True,
                    frozen=region,
                )
                value = BASE["classify"](limits, theta)
                totals["wrong_unchosen"] += value["wrong"]
                totals["verified_unchosen"] += 1
                subject[arm + "_" + action] = value["correct"]
                subject[arm + "_" + selected[arm]["action"]] = selected[arm]["correct"]
            totals["subjects"] += 1
            correct.update(subject)
            if subject["uniform_measure"] > subject["cross_calibrate"]:
                totals["selected_losses"] += 1
                lost.update(subject)
        require(not f.read(1), "unmatched counterfactual")
    report = dict(
        **totals,
        correct=correct,
        correct_among_losses=lost,
        records_sha256=digest.hexdigest(),
        note_sha256=hashlib.sha256((HERE / "EXPLORATORY.md").read_bytes()).hexdigest(),
    )
    (folder / "switches.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(report)


if __name__ == "__main__":
    if sys.argv[1] == "generate":
        generate(Path(sys.argv[2]))
    elif sys.argv[1] == "verify":
        verify(Path(sys.argv[2]))
    else:
        raise ValueError("choose generate or verify")
