"""Descriptive paired moments. Never count matched or repeated paths as new baselines."""

from pathlib import Path
import runpy
import sys
from statistics import fmean

U = runpy.run_path(str(Path(__file__).with_name("summarize.py")))
A = U["A"]
delta = U["delta"]


def moments(rows):
    if not rows:
        return None
    v = [(delta(r), delta(r, "repeat"), r["scores"]["risk"]["full"] / 10**12) for r in rows]

    def loss(x):
        return int(x == 1)

    freq = fmean((abs(x) + abs(y)) / 2 for x, y, q in v)
    gap = fmean(x * y for x, y, q in v)
    noise = fmean((x - y) ** 2 / 2 for x, y, q in v)
    brier = fmean(((loss(x) - q) ** 2 + (loss(y) - q) ** 2) / 2 for x, y, q in v)
    latent = fmean((loss(x) - q) * (loss(y) - q) for x, y, q in v)
    binary_noise = fmean((loss(x) - loss(y)) ** 2 / 2 for x, y, q in v)
    A["require"](
        abs(freq - gap - noise) < 1e-14 and abs(brier - latent - binary_noise) < 1e-14,
        "moment mismatch",
    )
    return dict(
        n=len(rows),
        loss_first=sum(loss(x) for x, y, q in v),
        loss_second=sum(loss(y) for x, y, q in v),
        both_losses=sum(x == y == 1 for x, y, q in v),
        loss_to_win=sum(x == 1 and y == -1 for x, y, q in v),
        loss_to_tie=sum(x == 1 and not y for x, y, q in v),
        exclusive=freq,
        squared_direction=gap,
        direction_noise=noise,
        predicted_loss=fmean(q for x, y, q in v),
        brier=brier,
        latent_mse=latent,
        loss_noise=binary_noise,
    )


def analyze(rows):
    pending = [r for r in rows if r["pending"]]
    flags = U["flag"]
    parts = dict(
        all=pending,
        high=[r for r in pending if flags(r)],
        low=[r for r in pending if not flags(r)],
        selective=[r for r in pending if r["actions"]["selective"] != r["actions"]["triage"]],
    )
    distinct = {}
    for k in ("raw", "score", "gap", "reversal"):
        distinct[k] = {}
        for x, y in ((1, 0), (0, 1), (1, 1), (0, 0)):
            part = [r for r in pending if flags(r) == x and flags(r, k) == y]
            distinct[k][str(x) + str(y)] = dict(
                first=U["outcomes"](part), second=U["outcomes"](part, "repeat")
            )
    cells = {}
    for b in U["CFG"]["budgets"]:
        for p in U["CFG"]["prices"]:
            same = [r for r in pending if r["budget"] == b and r["price"] == p]
            cells[f"{b}_{p}"] = dict(
                all=U["outcomes"](same), high=U["outcomes"]([r for r in same if flags(r)])
            )
    # Exploratory explanation of why close scores can be uninformative.
    gap = [r for r in pending if flags(r, "gap")]
    tiny = [r for r in gap if r["scores"]["signal"]["top"] <= 5 * 10**10]
    gap_check = dict(
        alerted=len(gap),
        both_inconclusive=sum(
            all(o["decision"] == "inconclusive" for o in r["outcomes"].values()) for r in gap
        ),
        both_scores_at_most_five_percent=U["outcomes"](tiny),
    )
    return dict(
        moments={k: moments(part) for k, part in parts.items()},
        overlap=distinct,
        cells=cells,
        exploratory_gap=gap_check,
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    rows, meta = A["read"](folder)
    A["require"](not meta["failures"], "failed proof")
    s = analyze(rows)
    A["save"](folder / "diagnostics.json", s)
    print(s["moments"]["high"])
