"""Fit fixed log-odds corrections on the 0.14 archive alone."""

from pathlib import Path
from collections import Counter
import json
import hashlib
import sys
import numpy as np
from scipy.special import expit
from experiments.winner.audit import read
from . import design as d


def solve(rows):
    x, y, h = zip(*rows, strict=True)
    x = np.asarray(x) / 10000
    offset = np.asarray(h) / 10**13
    b = np.zeros(x.shape[1])
    reg = d.CFG["penalty"] * np.diag([0] + [1] * (len(b) - 1))
    for _ in range(50):
        p = expit(x @ b + offset)
        grad = x.T @ (p - y) + reg @ b
        if max(abs(grad)) < 1e-10:
            return [round(float(v) * 10**9) for v in b]
        b -= np.linalg.solve(x.T @ ((p * (1 - p))[:, None] * x) + reg, grad)
    raise ValueError("fit failed")


def fit(source):
    rows, audit = read(source)
    if audit["failures"]:
        raise ValueError("failed development proofs")
    data = {k: [] for k in d.MODELS}
    plans = []
    for r in rows:
        if not r["pending"]:
            continue
        price = r["price"]
        ticks = r["scores"]["ticks"]
        f = r["scores"].get("features")
        plans.append((price, ticks, f))
        m, c = (r["outcomes"][a]["correct"] for a in d.ACTIONS)
        if m == c:
            continue
        for k, x in d.predictors(price, f).items():
            data[k].append((x, int(m), 0 if k == "price" else d.logit_ticks(d.raw(ticks))))
    coef = {k: solve(v) for k, v in data.items()}
    changes = Counter()
    for p, t, f in plans:
        a = d.predict(p, t, f, coef)["actions"]
        for k in d.ARMS[1:]:
            changes[k] += int(a[k] != a["case_price"])
    if min(changes.values()) == 0:
        raise ValueError("redundant policy")
    return dict(
        coefficients=coef,
        labels={k: len(v) for k, v in data.items()},
        development_changes=changes,
        development_sha256=hashlib.sha256(
            json.dumps(data, separators=(",", ":")).encode()
        ).hexdigest(),
    )


if __name__ == "__main__":
    model = fit(Path(sys.argv[1]))
    path = d.HERE / "model.json"
    if path.exists():
        if d.model() != model:
            raise ValueError("changed fit")
    else:
        path.write_text(json.dumps(model, indent=2) + "\n", encoding="utf8", newline="\n")
    print(model)
