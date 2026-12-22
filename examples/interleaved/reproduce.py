"""Generate or byte-check two deterministic synthetic interleaved acquisitions."""

import argparse
import csv
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from axiom.interleaved import certify, write_plan
from axiom_portable import interleaved as v

ROOT = Path(__file__).resolve().parent
FILES = ("plan.csv", "view.csv", "observed.csv", "proof.json")
CASES = {"down": 20261222, "silent": 20261224}


def bench(folder, case):
    silent = case == "silent"
    seed = CASES[case]
    random = Random(seed + 1)
    truth = 50 if silent else 35
    recognition = 100 if silent else 25
    fidelity = 100 if silent else 90
    ordinary_zero = (100, 10) if silent else (90, 0)
    visible_zero = (100, 0)
    plan, view, observed, proof_path = (folder / name for name in FILES)

    def coin(percent):
        return random.randrange(100) < percent

    with (
        plan.open("x", newline="", encoding="utf8") as private,
        view.open("x", newline="", encoding="utf8") as masked,
    ):
        write_plan(private, masked, Random(seed))

    with (
        plan.open(newline="", encoding="utf8") as private,
        view.open(newline="", encoding="utf8") as masked,
        observed.open("x", newline="", encoding="utf8") as log,
    ):
        writer = csv.writer(log, lineterminator="\n")
        writer.writerow(v.OBSERVED_HEADER)
        for slot, public in zip(csv.DictReader(private), csv.DictReader(masked), strict=True):
            event = slot["event"]
            precursor = slot["precursor"]
            base = (int(event) - 1) * 7
            state = int(not coin(truth)) if precursor == "Q" else "ABCD".index(precursor) % 2
            routed = precursor in ("A", "B") or (precursor in ("C", "D") and coin(recognition))
            # The recorder logs commitment before consulting the final role.
            prepare, commit, reveal = base + 1, base + 2, base + 3
            role = slot["role"]
            action, force, issued, tag = "ordinary", "", "", ""
            if role in v.TAG_ROLES:
                action = "force" if role == "P" else "probe"
                if role == "P":
                    force, routed = base + 4, True
                elif silent:
                    # The hardware silently abandons the committed control path after reveal.
                    routed = False
                issued, tag = base + 5, random.getrandbits(1)
                readout = tag ^ int(not coin(fidelity)) if routed else random.getrandbits(1)
            else:
                readout = int(not coin((visible_zero if routed else ordinary_zero)[state]))
            writer.writerow(
                [
                    event,
                    public["visible_role"],
                    prepare,
                    commit,
                    reveal,
                    action,
                    force,
                    issued,
                    tag,
                    base + 6,
                    readout,
                ]
            )

    proof, report = certify(plan, observed, assume_commitment=True)
    proof_path.write_text(json.dumps(proof, indent=2) + "\n", encoding="utf8", newline="\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, help="write both fixtures to a new directory")
    args = parser.parse_args()
    if args.record is not None:
        args.record.mkdir()
    for case in CASES:
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            report = bench(folder, case)
            if args.record is not None:
                dest = args.record / case
                dest.mkdir()
                for name in FILES:
                    (dest / name).write_bytes((folder / name).read_bytes())
            else:
                for name in FILES:
                    if (folder / name).read_bytes() != (ROOT / case / name).read_bytes():
                        raise SystemExit(f"fixture differs: {case}/{name}")
            print(json.dumps({"case": case, **report}, sort_keys=True))


if __name__ == "__main__":
    main()
