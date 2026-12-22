"""Baseline-only posterior predictive experiment. No certificate authority."""

from functools import lru_cache
import numpy as np
from scipy.special import betaincinv
from axiom_portable.verify import GRID
from .design import CFG, size, eligible
from .kernel import classify


@lru_cache(maxsize=32)
def lower(n):
    k = np.arange(1, n + 1)[:, None]
    quant = betaincinv(k, n + 1 - k, [1 / 4800, 3 / 1600])
    return np.vstack((np.zeros((1, 2), dtype=np.int64), np.floor(quant * GRID).astype(np.int64)))


def bounds(counts, rows):
    if counts.ndim != 3 or counts.shape[1:] != (4, 5) or np.any(counts < 0):
        raise ValueError("bad table")
    n = counts.sum(axis=1)
    if np.any(n != n[0]) or np.any(n[0] <= 0):
        raise ValueError("different designs")
    hot = (np.arange(4)[:, None] == rows).astype(int)
    box = np.empty((len(counts), 2, 4, 5), dtype=np.int64)
    for j, t in enumerate(n[0]):
        k = counts[:, :, j]
        lo = lower(int(t))
        box[:, 0, :, j] = lo[k, hot[:, j]]
        box[:, 1, :, j] = GRID - lo[t - k, hot[:, j]]
    return box


def draw(p, shard, idx, batch, worlds=None):
    m = CFG["worlds"] if worlds is None else worlds
    seed = np.random.SeedSequence(CFG["forecast_seed"], spawn_key=(shard, idx, batch))
    rng = np.random.Generator(np.random.PCG64(seed))
    old = p["initial"]["counts"]
    base = np.column_stack((old["y"], old["cal"]))
    accepted = 0
    pieces = []
    for h in range(1, CFG["chunks"] + 1):
        proposal = np.stack([rng.dirichlet(col + 0.5, size=m) for col in base.T], axis=2)
        q, R = proposal[:, :, 0], proposal[:, :, 1:]
        x = np.linalg.solve(R, q[:, :, None])[:, :, 0]
        valid = (
            (x.min(axis=1) >= 0)
            & (np.abs(x.sum(axis=1) - 1) <= 1e-10)
            & (np.abs((R @ x[:, :, None])[:, :, 0] - q).max(axis=1) <= 1e-10)
        )
        pieces.append((proposal[valid], x[valid, 3]))
        accepted += int(valid.sum())
        if accepted >= m:
            break
    info = dict(chunks=h, accepted=accepted)
    if accepted < m:
        return info, None, None
    z = np.concatenate([v for v, t in pieces])[:m]
    theta = np.concatenate([t for v, t in pieces])[:m]
    future = np.tile(base, (2 * m, 1, 1))
    budget = p["budget"]
    future[:m, :, 0] += rng.multinomial(budget, z[:, :, 0])
    per = size(budget, p["calibration_cost"]) // 4
    future[m:, :, 1:] += rng.multinomial(per, z[:, :, 1:].transpose(0, 2, 1)).transpose(0, 2, 1)
    return info, theta, future


def bank(p, shard, idx, batch, worlds=None):
    info, theta, future = draw(p, shard, idx, batch, worlds)
    if future is None:
        return dict(**info, codes="")
    codes = classify(
        np.concatenate(
            [bounds(block, p["initial"]["region"]["rows"]) for block in np.split(future, 2)]
        )
    )
    measure, calibrate = np.split(codes, 2)
    packed = 16 * (theta <= 0.25).astype(np.uint8) + 4 * measure + calibrate
    return dict(**info, codes=packed.tobytes().hex())


def predict(p, shard, idx):
    if not eligible(p):
        return []
    return [bank(p, shard, idx, i) for i in range(2)]
