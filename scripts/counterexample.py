"""A vacuous lower bound that passes the legacy checker on an empty set."""

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from axiom.legacy import adapt
from axiom.lp import InferenceError
from axiom_portable.verify import GRID, bound, check_box, digest, verify

ROOT = Path(__file__).resolve().parents[1]


def example():
    # The legacy format uses 2048 per prepared state and 16384 main draws.
    low = [[0] * 4 for _ in range(4)]
    high = [[GRID] * 4 for _ in range(3)] + [[GRID // 100] * 4]
    plus = [[int(28 <= i < 32 or i == 35), 1] for i in range(40)]
    return dict(
        y=[0, 0, 0, 16384],
        cal=[[2048] * 4] + [[0] * 4 for _ in range(3)],
        R=[low, high],
        q=[[0, 0, 0, 99 * GRID // 100], [GRID] * 4],
        dual=[plus, [[0, 1] for _ in range(40)]],
    )


def dual_limits(old):
    """Check all marginal tails and reconstruct the vacuous bounds without a witness."""
    rate = Fraction(1, 800)
    low, high = old["R"]
    left, right = old["q"]
    totals = list(map(sum, zip(*old["cal"], strict=True)))
    for i, count in enumerate(old["y"]):
        check_box(count, sum(old["y"]), left[i], right[i], rate)
        for j, k in enumerate(old["cal"][i]):
            check_box(k, totals[j], low[i][j], high[i][j], rate)
    data = dict(old, target=3)
    plus, minus = old["dual"]
    return [str(bound(data, 4, 4, 1, plus)), str(-bound(data, 4, 4, -1, minus))]


def replay(archive, old, limits):
    if (
        hashlib.sha256(archive.read_bytes()).hexdigest()
        != "15b17eade270ac78190e79c7c3b8ba5ba7438b939c1c6d69ae541c642c9dc35c"
    ):
        raise ValueError("wrong archive")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as z:
        z.extract("verificar.py", tmp)
        (Path(tmp) / "empty.json").write_text(json.dumps(old))
        raw = subprocess.check_output(
            [sys.executable, "-I", "-S", "verificar.py", "empty.json"], cwd=tmp
        )
        if " ".join(limits).encode("ascii") not in raw:
            raise RuntimeError(raw)


def main():
    old = example()
    limits = dual_limits(old)
    archive = ROOT / "reference/Unfold_Axiom_Piloto.zip"
    if archive.exists():
        replay(archive, old, limits)
    try:
        adapt(old)
    except InferenceError as e:
        solver_error = str(e)
    else:
        raise RuntimeError("unexpected solver acceptance")
    counts = {k: old[k] for k in ("y", "cal")}
    proof = dict(
        version="axiom/1",
        counts=counts,
        sha256=digest(counts),
        alpha=[1, 20],
        design="fixed_multinomial",
        grid=GRID,
        target=3,
        witness=old["cal"],
        **{k: old[k] for k in ("R", "q", "dual")},
    )
    try:
        verify(proof)
    except ValueError as e:
        check_error = str(e)
    else:
        raise RuntimeError("unexpected certificate acceptance")
    result = dict(
        legacy_limits=limits,
        legacy_checker_ran=archive.exists(),
        adapter_rejection=solver_error,
        checker_rejection=check_error,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
