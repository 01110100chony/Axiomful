"""Train only on previous releases. First pair for every historical subject."""

from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import sys

import numpy as np

from . import design as d


def training(root):
    for name in ("observable", "discordance"):
        audit = runpy.run_path(str(d.HERE.parent / name / "audit.py"))
        rows, report = audit["read"](root / name)
        if report["failures"]:
            raise ValueError("invalid development archive")
        seq = iter(rows)
        for label in audit["D"]["labels"]():
            with gzip.open(root / name / (label + ".jsonl.gz"), "rb") as file:
                for line in file:
                    s = next(seq)
                    if not s["pending"]:
                        continue
                    p = json.loads(line)["plan"]
                    f = d.features(p)
                    if f is not None:
                        m, c = [s["outcomes"][a]["correct"] for a in d.ACTIONS]
                        yield name, f, m - c, s["actions"]["triage"]
        if next(seq, None) is not None:
            raise ValueError("missing historical subjects")


def solve(x, y):
    penalty = np.eye(x.shape[1])
    penalty[0, 0] = 0
    direct = np.linalg.solve(x.T @ x + d.CFG["direct_penalty"] * penalty, x.T @ y)
    z = x[y != 0]
    target = (y[y != 0] > 0).astype(float)
    b = np.zeros(x.shape[1])
    reg = d.CFG["logistic_penalty"] * penalty
    for _ in range(40):
        p = 1 / (1 + np.exp(-(z @ b)))
        grad = z.T @ (p - target) + reg @ b
        if np.max(abs(grad)) < 1e-10:
            break
        b -= np.linalg.solve(z.T @ ((p * (1 - p))[:, None] * z) + reg, grad)
    else:
        raise ValueError("logistic model did not converge")
    return {
        k: [round(float(t) * d.C) for t in v] for k, v in (("conditional", b), ("direct", direct))
    }


def fit(root):
    data = list(training(root))
    f = np.array([r[1] for r in data], dtype=float) / d.S
    y = np.array([r[2] for r in data])
    coefficients = solve(f, y)
    switches = Counter()
    for name, v, label, triage in data:
        _, a = d.predict(v, triage, coefficients)
        for control in ("direct", "guarded", "triage"):
            switches[control] += int(a["conditional"] != a.get(control, triage))
    if min(switches.values()) == 0:
        raise ValueError("redundant selector on development inputs")
    return dict(
        training_sha256=hashlib.sha256(
            json.dumps(data, separators=(",", ":")).encode()
        ).hexdigest(),
        middle=len(data),
        exclusive=int(np.count_nonzero(y)),
        measure_only=int(sum(y == 1)),
        development_changes=switches,
        coefficients=coefficients,
    )


if __name__ == "__main__":
    result = fit(Path(sys.argv[1]))
    path = d.HERE / "model.json"
    if path.exists():
        if result != d.model():
            raise ValueError("frozen fit changed")
    else:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    print({k: v for k, v in result.items() if k != "coefficients"})
