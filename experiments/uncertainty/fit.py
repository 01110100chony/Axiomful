"""Develop only on first-pair 0.15 labels, equal total weight per baseline."""

import gzip
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.special import expit
from experiments.pricing.audit import read
from . import design as d


def training(folder):
    rows, audit = read(folder)
    if audit["failures"]:
        raise ValueError("invalid development archive")
    it = iter(rows)
    for file in sorted(folder.glob("*.jsonl.gz")):
        with gzip.open(file) as src:
            for line in src:
                row = next(it)
                if not row["pending"]:
                    continue
                for price, p in json.loads(line)["plans"].items():
                    s = d.signal(p)
                    outcome = row["pairs"][0]
                    y = outcome[price]["correct"] - outcome["measure"]["correct"]
                    yield s, y if s["selected"] == "measure" else -y
    if next(it, None) is not None:
        raise ValueError("history missing")


def fit(rows):
    features = [d.predictors(s) for s, y in rows]
    offsets = [d.offsets(s) for s, y in rows]
    y = np.array([v for s, v in rows])
    coef = {}
    for task, keep in [("risk", np.ones(len(y), dtype=bool)), ("direction", y != 0)]:
        z = np.array([v[task] for v in offsets])[keep] / 1e13
        target = (y[keep] > 0).astype(float)
        coef[task] = {}
        for k in ("score", "full"):
            x = np.array([v[k] for v in features])[keep] / 1e4
            b = np.zeros(x.shape[1])
            reg = 3 * d.CFG["penalty"] * np.diag([0] + [1] * (len(b) - 1))
            for _ in range(50):
                p = expit(z + x @ b)
                grad = x.T @ (p - target) + reg @ b
                if max(abs(grad)) < 1e-9:
                    break
                b -= np.linalg.solve(x.T @ ((p * (1 - p))[:, None] * x) + reg, grad)
            else:
                raise ValueError("failed convergence")
            coef[task][k] = [round(float(t) * 10**9) for t in b]
    predictions = [d.scores(s, coef) for s, v in rows]
    cut = {k: sorted(r["risk"][k] for r in predictions)[4 * len(rows) // 5] for k in d.DETECTORS}
    decisions = [d.decide(s, r, cut) for (s, v), r in zip(rows, predictions, strict=True)]
    return dict(
        coefficients=coef,
        cut=cut,
        n=len(y),
        losses=int(sum(y > 0)),
        exclusive=int(sum(y != 0)),
        switches={
            a: sum(x[a] != x["triage"] for f, x in decisions) for a in d.ARMS if a != "triage"
        },
        different=sum(x["selective"] != x["score_only"] for f, x in decisions),
        flags={k: sum(f[k] for f, x in decisions) for k in d.DETECTORS},
        training_sha256=hashlib.sha256(
            json.dumps(rows, separators=(",", ":")).encode()
        ).hexdigest(),
    )


if __name__ == "__main__":
    model = fit(list(training(Path(sys.argv[1]))))
    path = d.HERE / "model.json"
    if path.exists():
        if model != d.model():
            raise ValueError("frozen fit changed")
    else:
        path.write_text(json.dumps(model, indent=2) + "\n", encoding="utf8", newline="\n")
    print(model)
