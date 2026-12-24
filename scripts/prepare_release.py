"""Assemble a local research distribution. Does not publish or change Git refs."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import runpy

ROOT = Path(__file__).resolve().parents[1]
release = runpy.run_path(str(ROOT / "scripts/verify_release.py"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wheel(folder, version):
    # Do not reuse an older build directory or package stray research files.
    with TemporaryDirectory() as tmp:
        source = Path(tmp)
        for name in ("pyproject.toml", "README.md", "LICENSE", "NOTICE"):
            shutil.copyfile(ROOT / name, source / name)
        files = {}
        for name, package in (("src/axiom", "axiom"), ("standalone", "axiom_portable")):
            (source / name).mkdir(parents=True)
            for path in sorted((ROOT / name).glob("*.py")):
                shutil.copyfile(path, source / name / path.name)
                files[package + "/" + path.name] = path
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "wheel",
                "--no-deps",
                "--disable-pip-version-check",
                "--wheel-dir",
                str(folder),
                str(source),
            ],
            check=True,
            env=dict(os.environ, SOURCE_DATE_EPOCH="946684800"),
        )
    path = folder / f"axiom_inference-{version}-py3-none-any.whl"
    with ZipFile(path) as z:
        package = {
            name
            for name in z.namelist()
            if not name.startswith(f"axiom_inference-{version}.dist-info/")
        }
        if (
            z.testzip() is not None
            or package != files.keys()
            or any(z.read(k) != p.read_bytes() for k, p in files.items())
        ):
            raise ValueError("wheel differs from source")
        for name in ("LICENSE", "NOTICE"):
            if (
                z.read(f"axiom_inference-{version}.dist-info/licenses/{name}")
                != (ROOT / name).read_bytes()
            ):
                raise ValueError(f"wheel license mismatch: {name}")
    return path


def assemble(out):
    version, proofs = release["metadata"]()
    out = out.resolve()
    if out.exists():
        raise FileExistsError(f"choose a new destination: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as scratch:
        folder = Path(scratch) / "package"
        folder.mkdir()
        wheel(folder, version)
        if release["kit"](folder / f"AXIOM-{version}-portable.zip") != release["check"](ROOT):
            raise ValueError("portable replay differs after extraction")
        for src, name in (
            ("docs/inicio.md", "INICIO.md"),
            ("docs/portable-release.md", "README.md"),
            ("LICENSE", "LICENSE"),
            ("NOTICE", "NOTICE"),
            ("CITATION.cff", "CITATION.cff"),
            ("CHANGELOG.md", "CHANGELOG.md"),
        ):
            shutil.copyfile(ROOT / src, folder / name)
        inventory = {
            "version": version,
            "audited_declarations": proofs,
            "formal_manifest_sha256": sha(ROOT / "results/formal/audit.json"),
            "files": {file.name: sha(file) for file in sorted(folder.iterdir())},
        }
        (folder / "manifest.json").write_text(
            json.dumps(inventory, indent=2) + "\n", encoding="utf8", newline="\n"
        )
        lines = [f"{sha(p)}  {p.name}\n" for p in sorted(folder.iterdir())]
        (folder / "SHA256SUMS.txt").write_text("".join(lines), encoding="utf8", newline="\n")
        folder.rename(out)
    print(json.dumps(inventory, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    try:
        assemble(parser.parse_args().out)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
