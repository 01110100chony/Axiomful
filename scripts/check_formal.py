"""Regenerate the fixture claims in memory, build Lean and audit proof dependencies."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "formal"
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def run(*args):
    proc = subprocess.run(
        args,
        cwd=PROJECT,
        encoding="utf8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env={**os.environ, "NO_COLOR": "1"},
    )
    if proc.returncode:
        sys.stderr.write(proc.stdout)
        raise RuntimeError("failed command " + " ".join(map(str, args)))
    return proc.stdout


def dependencies(output):
    expected = [
        s.split()[-1]
        for s in (PROJECT / "Audit.lean").read_text(encoding="utf8").splitlines()
        if s.startswith("#print axioms ")
    ]
    deps = {}
    for name, values in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", output):
        names = set(v.strip() for v in values.split(",") if v.strip())
        if not names <= ALLOWED:
            raise RuntimeError(f"unexpected dependencies for {name}: {names - ALLOWED}")
        deps[name] = sorted(names)
    for name in re.findall(r"'([^']+)' does not depend on any axioms", output):
        deps[name] = []
    if not expected or len(expected) != len(set(expected)) or set(deps) != set(expected):
        raise RuntimeError("incomplete axiom inventory\n" + output)
    return deps


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    # Lake emits non-ASCII diagnostics even when isolated Python uses a legacy code page.
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    print(run(sys.executable, "-I", "-S", "../scripts/formal.py").strip(), flush=True)
    files = sorted([*PROJECT.glob("*.lean"), *(PROJECT / "Axiom").glob("*.lean")])
    for p in files:
        if re.search(r"\b(sorry|admit|native_decide|axiom|unsafe)\b", p.read_text(encoding="utf8")):
            raise RuntimeError(f"disallowed shortcut in {p}")
    toolchain = (PROJECT / "lean-toolchain").read_text().strip()
    version = run("lake", "env", "lean", "--version").strip()
    if not version.startswith(f"Lean (version {toolchain.split(':v')[-1]},"):
        raise RuntimeError(f"expected {toolchain}, found {version}")
    print(version, flush=True)
    print(run("lake", "build", "Axiom").strip(), flush=True)
    deps = dependencies(run("lake", "env", "lean", "-DwarningAsError=true", "Audit.lean"))
    record = ["--record"] if args.record else []
    print(run(sys.executable, "-I", "-S", "../scripts/check_tails.py", *record).strip(), flush=True)
    print(
        run(sys.executable, "-I", "-S", "../scripts/check_adaptive.py", *record).strip(), flush=True
    )
    print(
        run(sys.executable, "-I", "-S", "../scripts/check_paired.py", *record).strip(), flush=True
    )
    print(
        run(sys.executable, "-I", "-S", "../scripts/check_temporal.py", *record).strip(), flush=True
    )
    print(
        run(sys.executable, "-I", "-S", "../scripts/check_sequential.py", *record).strip(),
        flush=True,
    )
    print(run(sys.executable, "-I", "-S", "../scripts/check_blind.py", *record).strip(), flush=True)
    print(
        run(sys.executable, "-I", "-S", "../scripts/check_recognition.py", *record).strip(),
        flush=True,
    )
    print(
        run(sys.executable, "-I", "-S", "../scripts/check_challenge.py", *record).strip(),
        flush=True,
    )
    docs = (
        files
        + [PROJECT / k for k in ["lean-toolchain", "lakefile.toml", "lake-manifest.json"]]
        + [
            ROOT / k
            for k in [
                "standalone/verify.py",
                "standalone/selective.py",
                "standalone/guard.py",
                "standalone/verification.py",
                "examples/binary/counts.json",
                "examples/binary/certificate.json",
                "standalone/temporal.py",
                "standalone/sequential.py",
                "standalone/blind.py",
                "standalone/recognition.py",
                "standalone/challenge.py",
                "scripts/check_challenge.py",
                "results/formal/challenge.json",
                "results/challenge/replay.json",
                "results/challenge/bands.json",
                "scripts/check_recognition.py",
                "results/formal/recognition.json",
                "results/recognition/replay.json",
                "results/recognition/bands.json",
                "scripts/check_blind.py",
                "results/formal/blind.json",
                "results/blind/replay.json",
                "scripts/check_sequential.py",
                "results/formal/sequential.json",
                "results/sequential/replay.json",
                "scripts/check_temporal.py",
                "results/formal/temporal.json",
                "results/temporal/bands.json",
                "results/temporal/replay.json",
                "standalone/controls.py",
                "scripts/check_paired.py",
                "experiments/controls/evaluate.py",
                "results/formal/paired.json",
                "scripts/formal.py",
                "scripts/check_formal.py",
                "scripts/check_tails.py",
                "scripts/check_adaptive.py",
                "results/formal/fixtures.json",
                "results/formal/tails.json",
                "results/formal/adaptive.json",
            ]
        ]
    )
    metadata = dict(
        toolchain=toolchain,
        mathlib=next(
            p["rev"]
            for p in json.loads((PROJECT / "lake-manifest.json").read_bytes())["packages"]
            if p["name"] == "mathlib"
        ),
        dependencies=deps,
        sha256_lf={p.relative_to(ROOT).as_posix(): digest(p) for p in docs},
    )
    result = ROOT / "results/formal/audit.json"
    if args.record:
        result.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf8", newline="\n")
    elif json.loads(result.read_bytes()) != metadata:
        raise RuntimeError("proof manifest differs")
    print(f"Lean build and dependency check passed for {len(deps)} named declarations")


if __name__ == "__main__":
    main()
