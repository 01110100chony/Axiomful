"""Two positive controls given the public design catalogue, never the sampled index."""

from functools import lru_cache
from itertools import permutations
import numpy as np
from scipy.special import xlogy, softmax
from .design import CFG

ORD = np.array(list(permutations(range(4))))
R = np.array([m for _, m in CFG["matrices"]], dtype=float) / 100
LIB = R[:, ORD, :].reshape(-1, 4, 4)
LOG = np.log(LIB)
T = np.r_[np.arange(155, 206), np.arange(295, 346)]
H = np.arange(901)
THETA = np.repeat(T, 901) / 1000


@lru_cache(maxsize=4)
def grid(family):
    h = np.tile(H, len(T))
    a = 1 - THETA
    x = np.column_stack((a * (900 - h) / 1000, a * h / 1000, a / 10, THETA))
    q = x @ R[family].T
    return q, np.log(q)


def posterior(base):
    """Normalize the finite design posterior with an upper bound on omitted mass."""
    y = base[:, 0]
    log_cal = LOG.reshape(len(LIB), -1) @ base[:, 1:].ravel()
    order = np.argsort(-log_cal)
    ceiling = xlogy(y, y / y.sum()).sum()
    support = []
    best = -np.inf
    for j in order:
        if log_cal[j] + ceiling + np.log(len(LIB) * len(THETA)) < best - 45:
            break
        family, perm = divmod(int(j), 24)
        inverse = np.argsort(ORD[perm])
        likelihood = grid(family)[1] @ y[inverse] + log_cal[j]
        best = max(best, likelihood.max())
        support.append((j, likelihood))
    probs = softmax(np.concatenate([x for j, x in support]))
    return softmax(log_cal), np.array([j for j, x in support]), np.cumsum(probs)


def sample(rng, n, post):
    _, indices, cdf = post
    choice = np.searchsorted(cdf, rng.random(n) * cdf[-1], side="right")
    pos, row = np.divmod(choice, len(THETA))
    cells = indices[pos]
    q = np.empty((n, 4))
    for j in np.unique(cells):
        use = cells == j
        q[use] = grid(int(j) // 24)[0][row[use]][:, ORD[j % 24]]
    return np.concatenate((q[:, :, None], LIB[cells]), axis=2), THETA[row]
