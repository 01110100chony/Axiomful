"""Second implementation of sampling, decisions and statistical cross-checks."""

from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import binom, beta
from axiom_portable.verify import require
from experiments.transition.check import beta_bounds
from experiments.choice.simulate import terminal
from .audit import read, save
from .design import CFG, labels
from .engine import draw
from .pilot import code


def replay(r, rng):
    idx = [int(rng.integers(k)) for k in (2, 3, 3, 901, 4, 2, 51)]
    order = rng.permutation(4).tolist()
    require(idx == r["indices"] and order == r["order"], "changed scenario")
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
    for a, pair in enumerate(r["branches"]):
        y, c = draw(b, b * (8, 6, 5)[k] // 8)
        require(pair["increments"] == dict(measure=dict(y=y), calibrate=dict(cal=c)), "wrong pair")
    return F(t, 1000)


def classify(o, t):
    lo, hi = F(o["lower"]), F(o["upper"])
    verdict = "above" if lo > F(1, 4) else "at_or_below" if hi <= F(1, 4) else "inconclusive"
    ok = int(verdict == ("above" if t > F(1, 4) else "at_or_below"))
    require(
        ok == o["correct"] and verdict == o["decision"] and int(lo <= t <= hi) == o["covered"],
        "wrong decision",
    )
    return ok


def crosscheck(p, r, shard):
    info, tables_x, blocks = draw(p, shard, r["replica"], 0)
    bank = r["internal"][0]
    require(all(v == bank[k] for k, v in info.items()), "bad acceptance record")
    for j in range(2):
        v = bytes.fromhex(bank["codes"])[j]
        require((tables_x[j] <= 0.25) == (v >= 16), "different inner truth")
        for a, k in enumerate((v // 4 % 4, v % 4)):
            block = blocks[j + 256 * a]
            c = dict(y=block[:, 0].tolist(), cal=block[:, 1:].tolist())
            proof = terminal(p, c)
            require(proof["counts"] == c and code(p, proof) == k, "different internal decision")


def switches(bank, a):
    if not bank["codes"]:
        return [False] * 3
    v = np.frombuffer(bytes.fromhex(bank["codes"]), dtype=np.uint8)
    correct = np.array([v // 4 % 4, v % 4]) == (1 + v // 16)
    d = correct.astype(int)[1] - correct[0]
    if a == "calibrate":
        d = -d
    tail = binom.sf(np.sum(d > 0) - 1, np.sum(d != 0), 0.5)
    return [d[:32].sum() > 0, d.sum() > 0, tail <= 0.025]


def check(folder):
    rows, audit = read(folder)
    summary = json.loads((folder / "summary.json").read_bytes())
    require(audit["failures"] == 0, "failed outer proof")
    subjects = proofs = proposals = worlds = 0
    err = 0
    policies = ("short", "long", "guarded")
    disagreements = np.zeros(3, dtype=int)
    outcomes = []
    for shard, name in enumerate(labels()):
        rng = np.random.default_rng(np.random.SeedSequence(CFG["seed"], spawn_key=(shard,)))
        checked = False
        with gzip.open(folder / (name + ".jsonl.gz")) as f:
            for line in f:
                r = json.loads(line)
                t = replay(r, rng)
                row = rows[subjects]
                subjects += 1
                for pair in ("outcomes", "repeat"):
                    for o in row[pair].values():
                        classify(o, t)
                if not row["pending"]:
                    continue
                p = r["plan"]
                a = p["request"]["action"]
                scores = sorted(p["request"]["resolution_ticks"].values())
                gate = round(F(scores[0] * (10**12 - scores[1]), 10**12)) >= 8 * 10**10
                require(gate == bool(r["internal"]), "different eligibility")
                changes = [False] * 3
                if gate:
                    first, second = r["internal"]
                    changes = switches(first, a)
                    disagreements += np.not_equal(changes, switches(second, a))
                    proposals += sum(256 * b["chunks"] for b in r["internal"])
                    worlds += sum(len(b["codes"]) // 2 for b in r["internal"])
                    if not checked and first["codes"]:
                        crosscheck(p, r, shard)
                        checked = True
                        proofs += 4
                act = dict(triage=a, measure="measure", calibrate="calibrate")
                for key, v in zip(policies, changes, strict=True):
                    act[key] = ("calibrate" if a == "measure" else "measure") if v else a
                require(act == row["actions"], "different forecast assignment")
                outcomes.append(
                    (gate, {k: classify(row["outcomes"][u], t) for k, u in act.items()})
                )
        require(checked, "no parity sample")
    for group, pairs in [
        (
            "primary",
            [(x, "guarded", x) for x in ("triage", "short", "long", "measure", "calibrate")],
        ),
        ("extra", [(x, x, "triage") for x in policies[:2]]),
        ("inside", [(x, x, "triage") for x in policies]),
    ]:
        for key, a, b in pairs:
            diff = [u[a] - u[b] for g, u in outcomes if g or group != "inside"]
            w, lost, n = diff.count(1), diff.count(-1), len(diff)
            e = summary[group][key]
            require((w, lost, n) == (e["wins"], e["losses"], e["n"]), "different contrast")
            lo, hi = beta_bounds(w, lost, n, 12)
            err = max(err, abs(float(F(e["low"])) - lo), abs(float(F(e["high"])) - hi))
    for i, k in enumerate(policies):
        s = summary["stability"][k]
        d, n = int(disagreements[i]), sum(g for g, u in outcomes)
        require(d == s["disagree"] and n == s["n"], "different stability")
        if i < 2:
            a, b = map(F, s["interval"])
            err = max(
                err,
                abs(float(a) - (beta.ppf(0.05 / 48, d, n - d + 1) if d else 0)),
                abs(float(b) - (beta.isf(0.05 / 48, d + 1, n - d) if d < n else 1)),
            )
    require(err < 5e-10 and subjects == audit["trials"], "different limits")
    return dict(
        subjects=subjects,
        certified_inner_endpoints=proofs,
        proposed=proposals,
        retained_worlds=worlds,
        max_interval_difference=err,
        comparisons=12,
        outer_pairs=subjects * 2,
    )


if __name__ == "__main__":
    path = Path(sys.argv[1])
    result = check(path)
    save(path / "crosscheck.json", result)
    print(result)
