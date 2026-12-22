"""Export the first swapped win and loss with ordinary portable proofs."""

import gzip
import json
from pathlib import Path
import sys

from axiom.adaptive import finish, plan
from axiom_portable.verify import digest, require, inspect_proof
from .audit import verify_trial
from .design import ARMS, B, TARGET, THRESHOLD, labels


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
                score = json.loads(analyzed)
                arms = score["results"]
                if not score["swap"]:
                    continue
                diff = arms["cross"]["correct"] - arms["uniform"]["correct"]
                name = {1: "win", -1: "loss"}.get(diff)
                if not name or name in index:
                    continue
                record = json.loads(line)
                require(verify_trial(record, i)[0] == score, "unverified case")
                counts = record["counts"]
                save(name + "-counts", counts)
                entry = dict(shard=label, replica=i, world=record["world"], swap=1, arms={})
                for arm in ARMS:
                    p = plan(
                        counts,
                        TARGET,
                        THRESHOLD,
                        B,
                        policy="triage",
                        region=arm,
                        focus_row=3 if arm == "focus" else None,
                    )
                    require(digest(p) == digest(record["plans"][arm]), "plan mismatch")
                    stem = name + "-" + arm
                    save(stem + "-plan", p)
                    checked = inspect_proof(p, counts=counts)
                    action = p["request"]["action"]
                    if checked["stage"] == "collect":
                        inc = record["increments"][action]
                        cert, _ = finish(p, inc)
                        require(
                            digest(cert["final"]) == digest(record["finals"][arm]),
                            "terminal mismatch",
                        )
                        checked = inspect_proof(cert, pinned=p, initial=counts, increment=inc)
                        save(stem + "-increment", inc)
                        save(stem + "-result", cert)
                    require(checked["decision"] == arms[arm]["decision"], "decision mismatch")
                    entry["arms"][arm] = dict(action=action, decision=checked["decision"])
                index[name] = entry
                if len(index) == 2:
                    save("index", index)
                    return
    raise ValueError("missing discordant pair")


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
