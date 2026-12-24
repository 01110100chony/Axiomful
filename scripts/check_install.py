"""Exercise the installed console script and compare it with this checkout."""

from importlib import metadata
import json
from pathlib import Path
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
import tomllib

ROOT = Path(__file__).resolve().parents[1]
CLI = Path(sysconfig.get_path("scripts")) / ("axiom.exe" if sys.platform == "win32" else "axiom")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(cwd, *args):
    return subprocess.check_output(args, cwd=cwd, encoding="utf8").strip()


def installed():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf8"))["project"][
        "version"
    ]
    dist = metadata.distribution("axiom-inference")
    require(dist.version == version, "wrong installed version")
    for package, source in (("axiom", "src/axiom"), ("axiom_portable", "standalone")):
        files = sorted((ROOT / source).glob("*.py"))
        shipped = {
            p.name for p in dist.files or () if str(p.parent) == package and p.suffix == ".py"
        }
        require(shipped == {p.name for p in files}, f"wheel file list differs for {package}")
        for path in files:
            other = Path(dist.locate_file(package)) / path.name
            require(
                other.resolve() != path.resolve(), "test an installed wheel in a fresh environment"
            )
            require(
                other.read_bytes() == path.read_bytes(), f"installed code differs for {path.name}"
            )
    return version


def check(cwd):
    version = installed()
    require(run(cwd, CLI, "--version") == f"axiom {version}", "wrong console version")

    def invoke(*args):
        return json.loads(run(cwd, CLI, *args))

    demo = invoke("demo", "--out", "sample")
    count = Path("sample/counts.json")
    proof = Path("sample/certificate.json")
    require(
        json.loads((cwd / count).read_bytes())
        == json.loads((ROOT / "examples/counts.json").read_bytes()),
        "demo counts",
    )
    require(
        demo["decision"] == "inconclusive" and demo["outward"] == ["0.442579", "0.507053"], "demo"
    )
    infer = invoke("infer", count, "--target", "3", "--threshold", "0.45", "--out", "fresh.json")
    require(infer["decision"] == demo["decision"] and infer["counts_matched"], "fresh inference")
    for t, want in (("0.44", "above"), ("0.45", "inconclusive"), ("0.51", "at_or_below")):
        args = ["--counts", count, "--target", "3", "--alpha", "0.05", "--threshold", t]
        out = invoke("verify", "fresh.json", *args)
        reference = json.loads(
            run(cwd, sys.executable, "-I", "-S", ROOT / "standalone/verify.py", proof, *args)
        )
        require(
            out == reference and out["decision"] == want and out["counts_matched"],
            "fixed certificate",
        )
    directory = ROOT / "examples/optical/full"
    inputs = [
        directory / "plan.json",
        "--events",
        directory / "events.csv",
        "--state",
        "0",
        "--threshold",
        "0.25",
    ]
    original = invoke("analyze", *inputs, "--out", "optical")
    replay = invoke("check", *inputs, "--from", "optical")
    require(original == replay and replay["decision"] == "inconclusive", "event workflow")
    binary = ROOT / "examples/binary"
    output = invoke(
        "verify",
        binary / "certificate.json",
        "--counts",
        binary / "counts.json",
        "--threshold",
        "0.5",
    )
    require(output["method"] == "binary" and output["counts_matched"], "binary checker")
    print(
        json.dumps(
            dict(version=version, demo=demo["outward"], fixed_questions=3, events=True, binary=True)
        )
    )


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        check(Path(work))
