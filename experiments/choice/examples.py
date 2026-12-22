"""Extract the first paired win and loss in frozen stream order, for illustration only."""

import gzip
import json
from pathlib import Path
import sys

from axiom.adaptive import finish, plan
from axiom_portable.verify import digest, inspect_proof, require
from .audit import reference_plan, verify_trial
from .design import B, TARGET, THRESHOLD, labels
from .summarize import answer, reward


def generate(folder, out):
    out.mkdir(parents=True, exist_ok=False)
    index = {}

    def save(name, obj):
        (out / (name + ".json")).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")

    for label in labels():
        with (
            gzip.open(folder / (label + ".jsonl.gz"), "rb") as raw,
            gzip.open(folder / (label + ".verified.gz"), "rb") as audited,
        ):
            for i, (line, analyzed) in enumerate(zip(raw, audited, strict=True)):
                s = json.loads(analyzed)
                name = {1: "win", -1: "loss"}.get(reward(s, "adjusted") - reward(s, "triage"))
                if not name or name in index:
                    continue
                record = json.loads(line)
                require(verify_trial(record, i, label.split("_")[0])[0] == s, "unverified case")
                counts = record["counts"]
                save(name + "-counts", counts)
                entry = dict(shard=label, replica=i, world=s["world"], arms={})
                for arm in ("triage", "adjusted"):
                    p = plan(counts, TARGET, THRESHOLD, B, policy=arm, region="cross")
                    source = record["plan"]
                    expected = reference_plan(source) if arm == "triage" else source
                    require(digest(p) == digest(expected), "plan mismatch")
                    action = p["request"]["action"]
                    inc = record["increments"][action]
                    cert, _ = finish(p, inc)
                    require(
                        digest(cert["final"]) == digest(record["ends"][action]), "terminal mismatch"
                    )
                    checked = inspect_proof(cert, pinned=p, initial=counts, increment=inc)
                    require(checked["decision"] == answer(s, arm)["decision"], "decision mismatch")
                    for suffix, obj in [("plan", p), ("increment", inc), ("result", cert)]:
                        save(f"{name}-{arm}-{suffix}", obj)
                    entry["arms"][arm] = dict(action=action, decision=checked["decision"])
                index[name] = entry
                if len(index) == 2:
                    save("index", index)
                    return
    raise ValueError("missing discordant pair")


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
