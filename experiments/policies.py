"""Planning has no access to the simulator, its response or its truth."""

from time import perf_counter

import numpy as np
from scipy.optimize import nnls

from axiom.boxes import boxes
from axiom.lp import solve, InferenceError
from axiom.model import Sample


def split(score, budget, exploration):
    p = score / score.sum() if score.sum() > 0 else np.ones(len(score)) / len(score)
    v = budget * ((1 - exploration) * p + exploration / len(score))
    k = np.floor(v).astype(int)
    k[np.argsort(k - v)[: budget - k.sum()]] += 1
    return k


def project(mat, plan):
    expected = mat * plan
    cal = np.floor(expected).astype(int)
    for j, k in enumerate(plan):
        order = np.argsort(cal[:, j] - expected[:, j])
        cal[order[: k - cal[:, j].sum()], j] += 1
    return cal


def planning_lp(cal, y, target, alpha):
    s = Sample.parse(dict(cal=cal.tolist(), y=y.tolist()), target, alpha)
    # Floating planning widths cannot issue a decision.
    return solve(*boxes(s, check=False), target)


def plan(pilot, y, budget, exploration, smoothing, target, alpha):
    m, n = pilot.shape
    remaining = int(budget - pilot.sum())
    uniform = np.full(n, remaining // n)
    if uniform.sum() != remaining:
        raise ValueError("fixed design needs equal integral allocation")
    plans = {"uniforme": uniform, "uniforme_com_descarte": uniform}
    errors = {}
    times = dict.fromkeys(plans, 0.0)
    start = perf_counter()
    mat = (pilot + smoothing) / (pilot.sum(0) + m * smoothing)
    try:
        x0 = nnls(mat, y / y.sum())[0]
        g = np.linalg.pinv(mat)[target, :]
        neyman = x0 * np.sqrt(np.maximum(0, (g * g) @ mat - (g @ mat) ** 2))
        plans["Neyman_local"] = split(neyman, remaining, exploration)
    except (RuntimeError, np.linalg.LinAlgError) as e:
        errors["Neyman_local"] = str(e)
    times["Neyman_local"] = perf_counter() - start
    dual_start = perf_counter()
    try:
        score = planning_lp(pilot, y, target, alpha).scores
        plans["dual"] = split(score ** (2 / 3), remaining, exploration)
    except InferenceError as e:
        errors["dual"] = str(e)
    times["dual"] = perf_counter() - dual_start
    chosen = ""
    try:
        if errors:
            raise InferenceError("missing candidate: " + str(errors))
        candidates = ["uniforme_com_descarte", "Neyman_local", "dual"]
        widths = []
        for name in candidates:
            res = planning_lp(project(mat, plans[name]), y, target, alpha)
            widths.append(res.upper - res.lower)
        chosen = candidates[int(np.argmin(widths))]
        plans["previsao"] = plans[chosen]
    except InferenceError as e:
        errors["previsao"] = str(e)
    times["previsao"] = perf_counter() - start
    return plans, chosen, times, errors
