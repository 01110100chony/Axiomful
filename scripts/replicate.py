"""Re-run the unmodified pilot in disposable storage and audit every row."""

import csv
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict

import numpy
import scipy

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "reference"
OUT = ROOT / "results" / "replication"
DIGEST = "15b17eade270ac78190e79c7c3b8ba5ba7438b939c1c6d69ae541c642c9dc35c"
TOL = 3e-12


def read(path):
    rows = {}
    expected = set(
        itertools.product(
            ["leitura_11", "detector_0.55", "detector_1.05"],
            range(300),
            ["uniforme", "Neyman_local", "dual", "previsao"],
        )
    )
    with path.open(encoding="utf8", newline="") as f:
        for r in csv.DictReader(f):
            key = r.pop("cenario"), int(r.pop("replica")), r.pop("metodo")
            expected.remove(key)
            v = rows[key] = {k: float(x) for k, x in r.items()}
            budget = [v[f"n{i}"] for i in range(4)]
            if not (
                sum(budget) == 8192
                and all(x.is_integer() and x >= 256 for x in budget)
                and (key[2] != "uniforme" or budget == [2048] * 4)
                and v["verdade"] == (0.47 if key[0] == "leitura_11" else 0.05)
                and 0 <= v["l"] <= v["u"] <= 1
                and abs(v["u"] - v["l"] - v["w64"]) <= TOL
                and all(0 <= v[x] <= 1 for x in ("w16", "w32"))
                and v["falha"] in (0, 1)
                and v["cobriu"] == int(v["l"] <= v["verdade"] <= v["u"])
            ):
                raise ValueError(key)
    if expected:
        raise ValueError("Missing keys")
    return rows


def compare():
    a = REF / "original/validacao.csv"
    b = OUT / "reproducao.csv"
    original, actual = read(a), read(b)
    errors, changes, bad, groups = Counter(), Counter(), [], defaultdict(Counter)
    for key, row in original.items():
        for field, value in row.items():
            delta = abs(value - actual[key][field])
            errors[field] = max(errors[field], delta)
            if delta:
                changes[field] += 1
            if delta > (TOL if field in ("l", "u", "w64", "w32", "w16") else 0):
                bad.append([*key, field, delta])
        s = groups[f"{key[0]} {key[2]}"]
        s.update({k: actual[key][k] for k in ("cobriu", "falha", "w64", "w32", "w16")})
    for s in groups.values():
        for k in ("w64", "w32", "w16"):
            s[k] /= 300
    report = dict(
        rows=len(actual),
        byte_equal=a.read_bytes() == b.read_bytes(),
        sha256=hashlib.sha256(b.read_bytes()).hexdigest(),
        max_absolute_errors=errors,
        changed=changes,
        violations=bad,
        groups=groups,
    )
    (OUT / "comparison.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    if bad:
        raise ValueError(bad[:3])
    print(len(actual), "rows passed. Byte equal:", report["byte_equal"])


def main():
    archive = REF / "Unfold_Axiom_Piloto.zip"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Pilot hash mismatch")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if z.read(name) != (REF / "original" / name).read_bytes():
                raise ValueError(name)
        z.extractall(tmp)

        def run(*args):
            return subprocess.check_output(
                [sys.executable, *args],
                cwd=tmp,
                text=True,
                encoding="utf8",
                env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            )

        env = " ".join([sys.version, platform.platform(), numpy.__version__, scipy.__version__])
        (OUT / "environment.txt").write_text(env + "\n", encoding="utf8")
        example = run("-I", "-S", "verificar.py", "exemplo.json")
        (OUT / "example.txt").write_text(example, encoding="utf8")
        run("exemplo.py")
        if json.loads((Path(tmp) / "exemplo.json").read_bytes()) != json.loads(
            z.read("exemplo.json")
        ):
            raise ValueError("Regenerated example differs")
        result = run(
            "unfold_axiom.py", "--runs", "300", "--seed", "76241", "--csv", "reproducao.csv"
        )
        (OUT / "summary.txt").write_text(result, encoding="utf8")
        (OUT / "reproducao.csv").write_bytes((Path(tmp) / "reproducao.csv").read_bytes())
    compare()


if __name__ == "__main__":
    main()
