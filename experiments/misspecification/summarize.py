"""Paired subject-level diagnostics. No numerical package or solver required."""

from fractions import Fraction as F
from math import atan, cos, sin, pi, sqrt
from pathlib import Path
from statistics import fmean, stdev
import runpy
import sys

A = runpy.run_path(str(Path(__file__).with_name("audit.py")))
D = A["D"]
CFG, MODELS, S = D["CFG"], D["MODELS"], D["S"]
ALL = ("raw", *MODELS)
N = CFG["external"]


def critical(n, family):
    """Invert the t density after x = sqrt(df) tan(u)."""
    df = n - 1

    def integral(angle):
        v, w = angle, sin(angle)
        if df == 1:
            return v
        c = cos(angle)
        power = w
        for j in range(2, df):
            power *= c
            v, w = w, ((j - 1) * v + power) / j
        return w

    limit = integral(pi / 2) * (1 - 0.05 / family)
    lo, hi = 0, 1000
    for _ in range(60):
        mid = (lo + hi) / 2
        if integral(atan(mid / sqrt(df))) < limit:
            lo = mid
        else:
            hi = mid
    return hi


def moment(r, loss=False):
    cells = r["external"]["cells"]
    pos = 1 + D["ACTIONS"].index(r["actions"]["triage"])
    w, lost = cells[3 - pos], cells[pos]
    if loss:
        lost = 0
    mean = (w - lost) / N
    var = (w + lost - N * mean**2) / (N - 1)
    return mean, var


def errors(f, g, y, v):
    return dict(
        single=(f - y) ** 2 - v / N,
        simulation=(f - g) ** 2 / 2,
        residual=(f - y) * (g - y) - v / N,
        bias=f - y,
        predicted=f,
        external=y,
        noise=v,
        mean_square=y * y - v / N,
    )


def score(r, k, j=0, loss=False):
    return r["scores"]["draws"][j][k][int(loss)] / S


def loss_terms(r, k, j=0, loss=False):
    return errors(score(r, k, j, loss), score(r, k, j + 1, loss), *moment(r, loss))


def averages(records):
    return {k: fmean(u[k] for u in records) for k in records[0]}


def switched(r, k):
    return int(r["actions"][k] != r["actions"]["triage"])


def actual(r, k):
    return r["outcomes"][r["actions"][k]]["correct"]


def describe(rows, j=0):
    if not rows:
        return dict(n=0)
    out = {}
    for k in ALL:
        f = [score(r, k, j) for r in rows]
        g = [score(r, k, j + 1) for r in rows]
        y = [moment(r)[0] for r in rows]
        out[k] = dict(
            gain=averages([loss_terms(r, k, j) for r in rows]),
            loss=averages([loss_terms(r, k, j, True) for r in rows]),
            disagreements=sum((u > 0) != (v > 0) for u, v in zip(f, g, strict=True)),
            changes=sum(u > 0 for u in f),
            policy_gain=fmean(t * (u > 0) for u, t in zip(f, y, strict=True)),
            reference_disagreements=sum((score(r, k) > 0) != (score(r, k, j) > 0) for r in rows),
        )
    return dict(n=len(rows), models=out)


def physical(rows):
    out = {}
    for k in D["ARMS"]:
        obs = [r["outcomes"][r["actions"][k]] for r in rows]
        change = [actual(r, k) - actual(r, "triage") for r in rows]
        out[k] = dict(
            correct=sum(o["correct"] for o in obs),
            covered=sum(o["covered"] for o in obs),
            width=fmean(float(F(o["upper"]) - F(o["lower"])) for o in obs),
            wrong=sum(o["decision"] in ("above", "at_or_below") and not o["correct"] for o in obs),
            inconclusive=sum(o["decision"] == "inconclusive" for o in obs),
            helped=change.count(1),
            hurt=change.count(-1),
            changes=sum(switched(r, k) for r in rows),
        )
    return dict(n=len(rows), arms=out)


def contrasts(rows):
    n = len(rows)
    c = critical(n, CFG["family"])

    def paired(values):
        m = fmean(values)
        se = stdev(values) / sqrt(n)
        count = sum(x != 0 for x in values)
        return dict(
            n=n,
            nonzero=count,
            estimate=m,
            se=se,
            low=m - c * se,
            high=m + c * se,
            inferential=count >= 30,
        )

    e = {
        a + "-" + b: paired(
            [loss_terms(r, a)["residual"] - loss_terms(r, b)["residual"] for r in rows]
        )
        for a, b in [(k, "current") for k in ("raw", "flat", "catalogue", "matched")]
        + [("matched", "catalogue")]
    }
    gain = {
        a + "-" + b: paired([moment(r)[0] * (switched(r, a) - switched(r, b)) for r in rows])
        for a, b in [(k, "triage") for k in MODELS] + [("matched", "current")]
    }
    A["require"](len(e) + len(gain) == CFG["family"], "different comparison family")
    return dict(critical=c, residual=e, policy=gain)


def summarize(rows, meta):
    A["require"](not meta["failures"], "outer proof failure")
    pending = [r for r in rows if r["pending"]]
    gated = [r for r in pending if r["internal"]]
    ref = [r for r in gated if len(r["scores"]["draws"]) == 4]
    banks = [b for r in gated for b in r["internal"]["banks"]]
    ess = [
        b["flat"]["ess"] / 1000 / (CFG["worlds"] if i < 2 else CFG["reference"])
        for r in gated
        for i, b in enumerate(r["internal"]["banks"])
        if b["flat"]
    ]
    strata = {
        k: {
            str(v): describe([r for r in gated if r[k] == v])
            for v in sorted({r[k] for r in gated}, key=str)
        }
        for k in ("family", "budget")
    }
    diag = dict(
        banks=len(banks),
        exhausted={k: sum(b[k] is None for b in banks) for k in MODELS},
        retained=sum(
            (CFG["worlds"] if j < 2 else CFG["reference"])
            * sum(b[k] is not None for k in ("current", "catalogue", "matched"))
            for r in gated
            for j, b in enumerate(r["internal"]["banks"])
        ),
        empty=sum(
            b[k]["empty"] for b in banks for k in ("current", "catalogue", "matched") if b[k]
        ),
        external_empty=sum(r["external"]["empty"] for r in gated),
        minimum_relative_ess=min(ess),
        mean_relative_ess=fmean(ess),
        max_weight=max(b["flat"]["maximum"] for b in banks if b["flat"]) / S,
        max_catalogue_support=max(r["internal"]["support"] for r in gated),
    )
    return dict(
        all_subjects=physical(rows),
        pending=physical(pending),
        gate=physical(gated),
        predictive=describe(gated),
        low=describe(ref),
        high=describe(ref, 2),
        strata=strata,
        inference=contrasts(gated),
        diagnostics=diag,
        external_pairs=N * len(gated),
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = summarize(*A["read"](folder))
    A["save"](folder / "summary.json", result)
    print(result["predictive"]["n"], result["inference"]["residual"]["matched-current"])
