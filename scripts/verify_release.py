"""Check the research release with an isolated interpreter and the standard library."""

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "verify",
    "temporal",
    "blind",
    "recognition",
    "challenge",
    "interleaved",
    "selective",
    "guard",
    "verification",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def metadata():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf8"))["project"]
    version = project["version"]
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf8").splitlines()
    lake = tomllib.loads((ROOT / "formal/lakefile.toml").read_text(encoding="utf8"))
    require(f'version: "{version}"' in citation, "citation version")
    require(lake["version"] == version.replace("rc", "-rc"), "Lean version")
    require(project["license"] == "Apache-2.0", "license")
    audit = json.loads((ROOT / "results/formal/audit.json").read_bytes())
    for name, digest in audit["sha256_lf"].items():
        content = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(content).hexdigest() == digest, f"formal input changed: {name}")
    deps = audit["dependencies"]
    expected = [
        line.split()[-1]
        for line in (ROOT / "formal/Audit.lean").read_text(encoding="utf8").splitlines()
        if line.startswith("#print axioms ")
    ]
    require(len(expected) == len(deps) and set(expected) == set(deps), "stale audit inventory")
    require("formal/Axiom/Interleaved.lean" in audit["sha256_lf"], "missing proof fingerprint")
    require("Axiom.Interleaved.joint" in deps, "no joint theorem")
    require(
        "Axiom.Verification.incomplete" in deps
        and "standalone/verification.py" in audit["sha256_lf"],
        "missing verification audit",
    )
    require(
        "Axiom.Guard.simultaneous" in deps and "standalone/guard.py" in audit["sha256_lf"],
        "missing calibration guard audit",
    )
    require(
        {"Axiom.Selective.impossible", "Axiom.Selective.validation", "Axiom.Selective.separated"}
        <= deps.keys()
        and "standalone/selective.py" in audit["sha256_lf"],
        "missing selective-risk audit",
    )
    require(
        {"Axiom.Binary.simultaneous", "Axiom.Binary.band_nested", "Axiom.BinaryExample.correct"}
        <= deps.keys(),
        "missing binary proof",
    )
    require(
        all(set(v) <= {"propext", "Classical.choice", "Quot.sound"} for v in deps.values()),
        "unexpected Lean dependency",
    )
    return version, len(deps)


def run(root, module, *args):
    cmd = [sys.executable, "-I", "-S", "standalone/" + module + ".py", *args]
    return json.loads(subprocess.check_output(cmd, cwd=root))


def check(root):
    tag = runpy.run_path(str(root / "standalone/challenge.py"))
    for cut, answer in [("0.44", "above"), ("0.45", "inconclusive"), ("0.51", "at_or_below")]:
        pilot = run(
            root,
            "verify",
            "examples/certificate.json",
            "--counts",
            "examples/counts.json",
            "--threshold",
            cut,
        )
        require(pilot["verified"] and pilot["decision"] == answer, "pilot decision")
        require(
            pilot["counts_matched"]
            and pilot["target"] == 3
            and pilot["alpha"] == [1, 20]
            and pilot["lower"] == "594020759578359097/1342177280000000000"
            and pilot["upper"] == "8506922757415531/16777216000000000",
            "pilot endpoints or configuration",
        )
    binary = run(
        root,
        "verify",
        "examples/binary/certificate.json",
        "--counts",
        "examples/binary/counts.json",
        "--threshold",
        "0.5",
    )
    require(
        binary["verified"]
        and binary["counts_matched"]
        and binary["method"] == "binary"
        and binary["target"] == 0
        and binary["alpha"] == [1, 20]
        and binary["lower"] == "1136420202/2241310291"
        and binary["upper"] == "2466883070/2785920313"
        and binary["decision"] == "above",
        "binary projection",
    )
    for mode, assumption in [("validation", "population"), ("separated", "separation")]:
        base = Path("examples/selective") / mode
        args = [
            "apply",
            base / "plan.json",
            "--certificate",
            base / "certificate.json",
            "--counts",
            base / "counts.json",
        ]
        if mode == "validation":
            args.extend(["--validation", base / "validation.csv"])
        withheld = run(root, "selective", *args)
        issued = run(root, "selective", *args, "--assume-" + assumption)
        require(
            withheld["decision"] == "inconclusive"
            and withheld["status"] == "assumptions_required"
            and issued["decision"] == "above"
            and issued["mode"] == mode
            and issued["assumed"]
            and not issued["assumptions_verified"],
            "selective risk gate",
        )
    directory = Path("results/verification")
    inputs = ["audit", *(directory / (name + ".json") for name in ("record", "request", "labels"))]
    locked = run(root, "verification", *inputs)
    verified = run(
        root, "verification", *inputs, "--assume-random-audit", "--check", directory / "report.json"
    )
    require(
        locked["finite"] is None
        and verified["process"] is None
        and verified["finite"]["status"] == "exceeded"
        and verified["finite"]["decision"] == "at_or_below",
        "ordinary event audit",
    )
    folder = Path("results/guard")
    args = [folder / "plan.json", folder / "counts.json"]
    default = run(root, "guard", *args)
    first = run(root, "guard", *args, "--assume-model", "--check", folder / "pilot.json")
    final = run(
        root,
        "guard",
        *args,
        "--assume-model",
        "--increment",
        folder / "increment.json",
        "--check",
        folder / "final.json",
    )
    require(
        default["action"] == "assumptions_required"
        and default["interval"] is None
        and first["additional_per_state"] == 3968
        and first["history_action"] == "retire"
        and final["action"] == "withhold"
        and final["controls_used"] == 8192,
        "guarded calibration replay",
    )
    tables = json.loads((ROOT / "results/challenge/bands.json").read_bytes())
    checked = []
    for case in sorted((root / "examples/interleaved").glob("*/proof.json")):
        folder = case.parent.relative_to(root)
        args = [
            folder / "proof.json",
            "--plan",
            folder / "plan.csv",
            "--observed",
            folder / "observed.csv",
        ]
        withheld = run(root, "interleaved", *args)
        require(
            withheld["verified"]
            and withheld["status"] == "commitment_required"
            and not withheld["commitment_assumed"]
            and withheld["decision"] == "inconclusive"
            and withheld["interval"] is None,
            "unsafe default",
        )
        result = run(root, "interleaved", *args, "--assume-commitment")
        proof = json.loads(case.read_bytes())
        require(result["verified"], "unverified")
        # Compare the fixed-320 design against the archived grids for all eight roles.
        for key, count, band in zip(
            ("2496_12_1000", "416_1_1000", "416_1_1000", "416_3_1000", "416_3_1000"),
            proof["counts"],
            proof["bands"],
            strict=True,
        ):
            require(tables[key][count] == band, "source band differs from the archived grid")
        for tick, side, count, end in zip(
            (4, 4, 2), (1, 1, 0), proof["matches"], proof["tag_limits"], strict=True
        ):
            require(tables[f"320_{tick}_1000"][count][side] == end, "tag grid")
        require(not result["commitment_verified"] and result["commitment_assumed"], "assumption")
        if folder.name == "down":
            require(
                result["decision"] == "at_or_below" and result["conditional_cap"] == "501/1000",
                "down fixture",
            )
        if folder.name == "silent":
            require(result["decision"] == "above", "missing silent rerouting counterexample")
        cap = Fraction(tag["cap_milli"](*proof["tag_limits"]), 1000)
        require(cap == Fraction(result["conditional_cap"]), "tag bound")
        bounds = tag["rec"].project(proof["bands"], cap)
        require(
            (None if result["interval"] is None else list(map(Fraction, result["interval"])))
            == (None if bounds is None else list(bounds)),
            "interval",
        )
        require(result["decision"] == tag["rec"].decide(bounds), "verdict")
        checked.append(folder.name)
    require({"down", "silent"} <= set(checked), "missing protocol examples")
    return checked


def kit(path):
    names = [
        "LICENSE",
        "NOTICE",
        "CITATION.cff",
        "examples/counts.json",
        "examples/certificate.json",
        "examples/binary/counts.json",
        "examples/binary/certificate.json",
        "docs/interleaved.md",
        "docs/calibrated-challenge.md",
        "docs/interleaved-proof.md",
        "scripts/verification_labels.py",
    ]
    names.extend("standalone/" + name + ".py" for name in SOURCES)
    names.extend(
        f"results/verification/{name}.json" for name in ("record", "request", "labels", "report")
    )
    names.extend(
        f"results/guard/{name}.json" for name in ("plan", "counts", "pilot", "increment", "final")
    )
    for mode in ("validation", "separated"):
        for name in ("plan.json", "certificate.json", "counts.json"):
            names.append(f"examples/selective/{mode}/{name}")
    names.append("examples/selective/validation/validation.csv")
    for p in (ROOT / "examples/interleaved").glob("*/proof.json"):
        for name in ("proof.json", "plan.csv", "observed.csv", "view.csv"):
            names.append((p.parent / name).relative_to(ROOT).as_posix())
    # Follow .gitattributes even when a Windows checkout predates the LF rule.
    # The evidence is byte-bound and must never be transformed.
    files = {}
    for name in [*names, "README.md"]:
        source = "docs/portable-release.md" if name == "README.md" else name
        data = (ROOT / source).read_bytes()
        files[name] = data if source.startswith("examples/") else data.replace(b"\r\n", b"\n")
    files["SHA256SUMS.txt"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
    ).encode()
    with ZipFile(path, "x") as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with TemporaryDirectory() as tmp, ZipFile(path) as z:
        require(z.testzip() is None and set(z.namelist()) == set(files), "corrupt archive")
        z.extractall(tmp)
        for name, data in files.items():
            require((Path(tmp) / name).read_bytes() == data, name)
        return check(Path(tmp))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--zip", type=Path, help="write a new portable kit and test after extraction"
    )
    args = parser.parse_args()
    version, proofs = metadata()
    cases = check(ROOT)
    if args.zip:
        require(kit(args.zip) == cases, "incomplete kit")
    print(
        json.dumps(
            dict(
                version=version,
                audited_declarations=proofs,
                fixtures=cases,
                extracted=args.zip is not None,
            )
        )
    )
