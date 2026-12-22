"""Independent sampling replay, classifier parity and numerical inference checks."""

import gzip
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import t as student
from axiom_portable.verify import require
from experiments.choice.simulate import terminal
from experiments.futures.engine import bounds
from experiments.futures.kernel import classify
from experiments.futures.pilot import pack, code
from .audit import read, save
from .design import labels, CFG


def replay(r, rng):
    idx = [int(rng.integers(k)) for k in (2, 3, 3, 901, 4, 2, 51)]
    order = rng.permutation(4).tolist()
    require(idx == r["indices"] and order == r["order"], "different scenario")
    i, j, k, h, m, side, u = idx
    n = (8192, 8960)[i]
    b = 12288 + 4096 * j
    t = 250 + (2 * side - 1) * (45 + u)
    mat = np.array(CFG["matrices"][m][1])[order]
    q = mat @ np.array([(900 - h) * (1000 - t), h * (1000 - t), 100 * (1000 - t), 1000 * t]) / 1e8

    def draw(main, cal):
        y = rng.multinomial(main, q).tolist()
        c = np.asarray([rng.multinomial(cal // 4, col / 100) for col in mat.T]).T.tolist()
        return y, c

    y, c = draw(n, 20480 - n)
    require(dict(y=y, cal=c) == r["counts"], "wrong baseline")
    y, c = draw(b, b * (8, 6, 5)[k] // 8)
    require(
        r["branches"][0]["increments"] == dict(measure=dict(y=y), calibrate=dict(cal=c)),
        "wrong pair",
    )
    return t, mat / 100, q, b, b * (8, 6, 5)[k] // 32


def repeats(r, world, shard, spot):
    t, mat, q, b, n = world
    size = CFG["external"]
    rng = np.random.default_rng(
        np.random.SeedSequence(CFG["repeat_seed"], spawn_key=(shard, r["replica"]))
    )
    base = pack(r["counts"])
    main = np.tile(base, (size, 1, 1))
    cal = main.copy()
    main[:, :, 0] += rng.multinomial(b, q, size=size)
    cal[:, :, 1:] += rng.multinomial(n, mat.T, size=(size, 4)).transpose(0, 2, 1)
    p = r["plan"]
    a, c = [classify(bounds(x, p["initial"]["region"]["rows"])) for x in (main, cal)]
    truth = 1 if t > 250 else 2
    cells = (a == truth).astype(int) + 2 * (c == truth)
    digest = hashlib.sha256(
        bytes((truth - 1) * 16 + 4 * int(i) + int(j) for i, j in zip(a, c, strict=True))
    ).hexdigest()
    require(
        dict(
            cells=np.bincount(cells, minlength=4).tolist(),
            digest=digest,
            empty=int((a == 3).sum() + (c == 3).sum()),
        )
        == r["external"],
        "repeat mismatch",
    )
    if spot:
        for x, v in ((main, a), (cal, c)):
            totals = dict(y=x[0, :, 0].tolist(), cal=x[0, :, 1:].tolist())
            proof = terminal(p, totals)
            require(proof["counts"] == totals and code(p, proof) == v[0], "repeat parity error")
    sign = 1 if p["request"]["action"] == "calibrate" else -1
    return sign * ((a == truth).astype(int) - (c == truth).astype(int))


def numerical(rows, observations, s):
    names = ("raw", "current", "flat", "catalogue", "matched")
    n = len(rows)
    y = np.array(observations).mean(axis=1)
    f = {
        k: np.array([[u[k][0] * 1e-12 for u in r["scores"]["draws"][:2]] for r in rows])
        for k in names
    }
    # Common truth-noise correction cancels in each residual contrast.
    res = {k: np.prod(v - y[:, None], axis=1) for k, v in f.items()}
    gain = {k: (v[:, 0] > 0) * y for k, v in f.items()}
    gain["triage"] = np.zeros_like(y)
    critical = student.ppf(1 - 0.05 / 20, n - 1)
    errors = [abs(critical - s["inference"]["critical"])]
    for key, values in (("residual", res), ("policy", gain)):
        for label, e in s["inference"][key].items():
            a, b = label.split("-")
            d = values[a] - values[b]
            margin = critical * d.std(ddof=1) / np.sqrt(n)
            errors.extend([abs(d.mean() - margin - e["low"]), abs(d.mean() + margin - e["high"])])
    require(len(errors) == 21 and max(errors) < 1e-9, "interval mismatch")
    return float(max(errors))


def check(folder):
    rows, meta = read(folder)
    s = json.loads((folder / "summary.json").read_bytes())
    outcomes = []
    gated = []
    paired = spot = offset = 0
    for shard, label in enumerate(labels()):
        rng = np.random.default_rng(np.random.SeedSequence(CFG["seed"], spawn_key=(shard,)))
        count = 0
        with gzip.open(folder / (label + ".jsonl.gz")) as fp:
            for line in fp:
                r = json.loads(line)
                row = rows[offset]
                offset += 1
                world = replay(r, rng)
                if not row["pending"]:
                    continue
                p = r["plan"]
                for a, proof in r["branches"][0]["ends"].items():
                    fast = classify(
                        bounds(pack(proof["counts"])[None], p["initial"]["region"]["rows"])
                    )[0]
                    require(
                        ("inconclusive", "above", "at_or_below")[int(fast)]
                        == row["outcomes"][a]["decision"],
                        "kernel parity",
                    )
                    paired += 1
                if row["internal"]:
                    outcomes.append(repeats(r, world, shard, count < 2))
                    gated.append(row)
                    if count < 2:
                        spot += 2
                    count += 1
        require(count >= 2, "not enough spot checks")
    require(
        offset == meta["trials"] and paired == meta["terminals"] and len(gated) == s["gate"]["n"],
        "incorrect denominator",
    )
    return dict(
        subjects=offset,
        first_parity=paired,
        repeat_pairs=len(gated) * CFG["external"],
        repeat_certificates=spot,
        max_inference_error=numerical(gated, outcomes, s),
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = check(folder)
    save(folder / "crosscheck.json", result)
    print(result)
