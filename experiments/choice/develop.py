"""Development only. Complete all v0.7 pending cross paths from stored paired increments."""

import gzip
import hashlib
import json
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F

from experiments.regions import audit as A
from axiom.certificate import _solve_sample
from axiom.model import Sample
from axiom_portable import verify as v

ROOT = Path(__file__).resolve().parents[2]
PREVIOUS = ROOT / "results/regions"


def part(job):
    label, folder = job
    meta = json.loads((PREVIOUS / "audit.json").read_bytes())
    v.require(
        meta["inputs"] == A.D["inputs"]() and not meta["failures"], "missing development audit"
    )
    data = gzip.decompress((PREVIOUS / (label + ".jsonl.gz")).read_bytes())
    v.require(
        hashlib.sha256(data).hexdigest() == meta["cells"][label]["records_sha256"],
        "changed development stream",
    )
    output = bytearray()
    for i, line in enumerate(data.splitlines()):
        r = A.parse(line)
        p = r["plans"]["cross"]
        selected = p["request"]["action"]
        if selected not in A.ACTIONS:
            continue
        v.verify_plan(p, r["counts"])
        other = next(a for a in A.ACTIONS if a != selected)
        expected = A.BASE["extend"](r["counts"], other, r["increments"][other])
        region = p["initial"]["region"]
        proof, _, _ = _solve_sample(
            Sample.parse(expected, 3, F(1, 40)), 64, "fixed_multinomial", region, frozen=True
        )
        outcomes = {}
        for a in A.ACTIONS:
            end = (
                r["finals"]["cross"]
                if a == selected
                else dict(proof, version="axiom/region-prefix-1", design="two_prefix")
            )
            counts = A.BASE["extend"](r["counts"], a, r["increments"][a])
            bounds = v._verify(end, counts, prefix=True, frozen=region)
            v.require(end["target"] == 3 and F(*end["alpha"]) == F(1, 40), "wrong branch")
            outcomes[a] = A.BASE["classify"](bounds, A.D["world"](r["world"])[3])["correct"]
        widths = {}
        for a, bundle in p["forecasts"].items():
            cert = bundle["projection"]
            lo, hi = v._verify(
                dict(cert, version="axiom/region-prefix-1", design="two_prefix"),
                prefix=True,
                frozen=region,
            )
            widths[a] = hi - lo
        l0, u0 = map(F, p["request"]["numerical"]["after"])
        ticks = p["request"]["resolution_ticks"]
        item = dict(
            i=i,
            world=r["world"],
            selected=selected,
            ticks=ticks,
            gain=str((widths["calibrate"] - widths["measure"]) / (u0 - l0)),
            outcomes=outcomes,
            alternative=dict(proof, version="experiment/unchosen-1", design=other),
        )
        output.extend((json.dumps(item, separators=(",", ":")) + "\n").encode())
    (folder / (label + ".dev.gz")).write_bytes(gzip.compress(bytes(output), mtime=0))
    return label, hashlib.sha256(output).hexdigest()


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=4) as pool:
        report = dict(pool.map(part, [(name, out) for name in A.D["labels"]()]))
    (out / "hashes.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print("Development pair archive complete")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
