"""Simulate conditional decisions without access to outer truth or external increments."""

import hashlib
import numpy as np
from experiments.futures.engine import bounds
from experiments.futures.kernel import classify
from .catalogue import LIB, posterior, sample
from .design import CFG, S, size, eligible


def generator(root, *key):
    return np.random.default_rng(np.random.SeedSequence(root, spawn_key=key))


def future(p, z, rng):
    c = p["initial"]["counts"]
    base = np.column_stack((c["y"], c["cal"]))
    blocks = np.tile(base, (2 * len(z), 1, 1))
    b = p["budget"]
    blocks[: len(z), :, 0] += rng.multinomial(b, z[:, :, 0])
    blocks[len(z) :, :, 1:] += rng.multinomial(
        size(b, p["calibration_cost"]) // 4, z[:, :, 1:].transpose(0, 2, 1)
    ).transpose(0, 2, 1)
    return blocks


def evaluate(p, blocks, t):
    rows = p["initial"]["region"]["rows"]
    a, b = [classify(bounds(c, rows)) for c in np.split(blocks, 2)]
    truth = 1 + (t <= 0.25).astype(np.uint8)
    codes = (truth - 1) * 16 + 4 * a + b
    cells = (a == truth).astype(int) + 2 * (b == truth)
    return dict(
        cells=np.bincount(cells, minlength=4).tolist(),
        empty=int((a == 3).sum() + (b == 3).sum()),
        digest=hashlib.sha256(codes.tobytes()).hexdigest(),
    ), cells


def proposal(rng, base, n, cat=None):
    accepted = 0
    pieces = []
    for chunk in range(1, CFG["chunks"] + 1):
        if cat is None:
            z = np.stack([rng.dirichlet(col + 0.5, size=n) for col in base.T], axis=2)
        else:
            q = rng.dirichlet(base[:, 0] + 0.5, size=n)
            r = LIB[rng.choice(len(LIB), size=n, p=cat)]
            z = np.concatenate((q[:, :, None], r), axis=2)
        q, r = z[:, :, 0], z[:, :, 1:]
        x = np.linalg.solve(r, q[:, :, None])[:, :, 0]
        mask = (
            (x.min(axis=1) >= 0)
            & (np.abs(x.sum(axis=1) - 1) <= 1e-10)
            & (np.max(np.abs((r @ x[:, :, None])[:, :, 0] - q), axis=1) <= 1e-10)
        )
        accepted += int(mask.sum())
        pieces.append((z[mask], x[mask, 3]))
        if accepted >= n:
            return (
                chunk,
                np.concatenate([a for a, b in pieces])[:n],
                np.concatenate([b for a, b in pieces])[:n],
            )
    return chunk, None, None


def bank(p, base, post, shard, idx, rep, n):
    out = {}
    for model in range(3):
        rng = generator(CFG["predict_seed"], shard, idx, rep, model)
        if model == 2:
            z, t = sample(rng, n, post)
            h = 1
        else:
            h, z, t = proposal(rng, base, n, None if model == 0 else post[0])
        key = ("current", "catalogue", "matched")[model]
        if z is None:
            out[key] = None
            if not model:
                out["flat"] = None
            continue
        rec, cells = evaluate(p, future(p, z, rng), t)
        out[key] = dict(**rec, chunks=h)
        if model == 0:
            w = np.sqrt(np.prod(z[:, :, 0], axis=1)) / np.abs(np.linalg.det(z[:, :, 1:]))
            w /= w.sum()
            prob = np.bincount(cells, weights=w, minlength=4)
            out["flat"] = dict(
                ticks=[round(float(v) * S) for v in prob],
                ess=round(1000 / float(w @ w)),
                maximum=round(float(w.max()) * S),
            )
    return out


def predict(p, shard, idx):
    if not eligible(p):
        return None
    c = p["initial"]["counts"]
    base = np.column_stack((c["y"], c["cal"]))
    post = posterior(base)
    lengths = [CFG["worlds"]] * 2
    if idx % CFG["every"] == 0:
        lengths += [CFG["reference"]] * 2
    return dict(
        support=len(post[1]),
        banks=[bank(p, base, post, shard, idx, rep, n) for rep, n in enumerate(lengths)],
    )
