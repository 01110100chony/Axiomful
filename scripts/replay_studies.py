"""Replay the research checks used by CI, without regenerating saved evidence."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
STUDIES = {
    "controls": ("examples/interleaved/reproduce.py", "-m experiments.interleaved.run"),
    "optical": ("-m experiments.optical.run",),
    "binary": (
        "-m experiments.comparison.run",
        "-m experiments.binary.run",
        "-m experiments.binary.exact",
    ),
    "selective": ("-m experiments.selective.run", "-I -S experiments/selective/crosscheck.py"),
    "ibm": (
        "-m experiments.ibm.run",
        "-m experiments.ibm.transfer",
        "-m experiments.ibm.confirmed",
        "-m experiments.ibm.crosscheck",
        "-m experiments.ibm.figure",
        "-I -S standalone/verify.py results/ibm/certificate.json --counts results/ibm/counts.json --threshold 0.5",
    ),
    "guard": (
        "-m experiments.guard.run",
        "-m experiments.guard.boundary",
        "-m experiments.guard.crosscheck",
    ),
    "verification": (
        "-m experiments.verification.run",
        "-m experiments.verification.crosscheck",
        "-m experiments.verification.power",
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", choices=STUDIES, help="restrict to one family (default all)")
    parser.add_argument("--out", type=Path, help="new directory for logs and a completion record")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONUTF8="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    checks = []
    for name, commands in STUDIES.items():
        if args.study and name != args.study:
            continue
        for i, command in enumerate(commands, 1):
            print(f"[{name} {i}/{len(commands)}] python {command}", flush=True)
            start = monotonic()
            run = subprocess.run(
                [sys.executable, *command.split()],
                cwd=ROOT,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            elapsed = round(monotonic() - start, 2)
            if args.out:
                (args.out / f"{name}-{i}.log").write_bytes(run.stdout)
            if run.returncode:
                sys.stderr.buffer.write(run.stdout)
                return run.returncode
            checks.append(dict(study=name, command=command, seconds=elapsed))
    if args.out:
        (args.out / "completed.json").write_text(
            json.dumps(checks, indent=2) + "\n", encoding="utf8", newline="\n"
        )
    print(f"Replayed {len(checks)} checks", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
