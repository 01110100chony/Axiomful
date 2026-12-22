"""Independent response calculation, discrepancy walk, exact stress bounds and replay."""

import argparse
import csv
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from math import comb, prod
from pathlib import Path

import numpy as np
from scipy.stats import beta
from axiom_portable.verify import GRID, check_box
from .design import BINS, N, P, R, UNIT, cdf, probabilities, require
from .run import ARMS, METRICS, summarize


@lru_cache(maxsize=256)
def physical(pid, x, e):
    p = P["profiles"][pid]
    lo, hi = [F(v, 100) for v in p["baseline"]]
    shift = F(p["replacement"], 100)
    common = F(p.get("epochs", [0] * 4)[e], 100)
    rho = F(p["recognition"], 100)

    def change(y, s):
        return lo * ((1 - abs(s)) * y + max(s, 0)) + hi * ((1 - abs(s)) * (1 - y) + max(-s, 0))

    def blind(y):
        return rho * change(y, common) + (1 - rho) * change(y, common + shift)

    q = change(F(x, 100), common + shift)
    a, b, c, d = change(1, common), change(0, common), blind(1), blind(0)
    require((q, a, b, c, d) == tuple(F(t, UNIT) for t in probabilities(p, x, e)), "response rates")
    if rho == 0:
        require(q == F(x, 100) * c + (1 - F(x, 100)) * d and c >= d, "shared path")
    if not shift:
        require((a, b) == (c, d), "matched controls")
    poly = [F(1)]
    for _ in range(6):
        poly = [(1 - q) * u + q * v for u, v in zip([*poly, 0], [0, *poly], strict=True)]
    edges = tuple(int(BINS * sum(poly[:k])) for k in range(1, 7))
    require(edges == tuple(cdf(int(UNIT * q))), "count probabilities")
    return (q, a, b, c, d), edges


@lru_cache(maxsize=32)
def survival(chances):
    """Condition on discordance times. Propagate the still-live sign counts."""
    active = np.zeros(N + 1)
    active[0] = 1
    prob = None
    for visible, hidden in chances:
        plus = (1 - visible) * hidden
        minus = visible * (1 - hidden)
        s = plus + minus
        if s:
            require(prob is None or prob == plus / s, "direction changed across epochs")
            prob = plus / s
        for _ in range(128):
            active[1:] = (1 - float(s)) * active[1:] + float(s) * active[:-1]
            active[0] *= 1 - float(s)
    if prob is None:
        return 1.0
    live = np.ones(1)
    no_hit = active[0]
    powers = [3**k for k in range(N + 1)]
    for m in range(1, N + 1):
        nxt = np.zeros(m + 1)
        nxt[1:] += live * float(prob)
        nxt[:-1] += live * float(1 - prob)
        hit = 80 * (2**m)
        for k in range(m + 1):
            if powers[max(k, m - k)] >= hit:
                nxt[k] = 0
        live = nxt
        no_hit += active[m] * live.sum()
    require(abs(active.sum() - 1) < 1e-12, "discordance mass")
    return float(no_hit)


def predicted(pid):
    laws = [physical(pid, 50, e)[0] for e in range(4)]
    return 1 - prod(survival(tuple((law[i], law[i + 2]) for law in laws)) for i in (1, 2))


def rational_stress():
    # Identity readout and upward replacement. One-sided D discrepancies only.
    def low(p):
        return sum(comb(N, k) * p**k * (1 - p) ** (N - k) for k in range(11))

    require(3**10 < 80 * 2**10 and 3**11 >= 80 * 2**11, "threshold")
    q = F(11, 20)
    p = F(1, 40)
    weights = [comb(6, k) * q**k * (1 - q) ** (6 - k) for k in range(7)]
    inverse = []
    fourth = F(0)
    for d in (0, 1):
        inverse.append(sum(w * F(16, 16 + k - 3 * (1 + d)) for k, w in enumerate(weights)))
        fourth += (p if d else 1 - p) * sum(
            w * F(16 - k + 3 * (1 + d), 16) ** 4 for k, w in enumerate(weights)
        )
    require(fourth <= 1, "fourth moment")
    # No alarm means at most ten D hits. Integrate the positive inverse there.
    miss = 20 * sum(
        comb(N, k) * (p * inverse[1]) ** k * ((1 - p) * inverse[0]) ** (N - k) for k in range(11)
    )
    lower = low(p) - miss - F(1, 20**4)
    require(lower > F(22, 100), "partial-recognition bound")
    require(F(7, 13) + F(6, 13) * p == q, "partial mimic")
    return dict(
        no_alarm_12={
            str(delta): int(low(delta) * 10**12) for delta in [F(1, 10), p, F(1, 50), F(0)]
        },
        partial_fourth=str(fourth),
        partial_inverse=list(map(str, inverse)),
        partial_miss_ceil_12=-int((-miss * 10**12) // 1),
        partial_wrong_floor_12=int(lower * 10**12),
    )


def inputs(folder):
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = [
            {k: (v if k == "profile" else int(v)) for k, v in r.items()} for r in csv.DictReader(f)
        ]
    return rows, json.loads((folder / "replay.json").read_bytes())


def exact(path):
    values = [1] * 4
    alarm = 0
    currents = [1, 1, 1, 1]
    first = candidate = 0
    for j, (q, a, b, c, d, extra) in enumerate(path, 1):
        for i, diff in enumerate([c - a, a - c, d - b, b - d]):
            currents[i] *= 2 + diff
        if not alarm and max(currents) >= 80 * (1 << j):
            alarm = j
        full = q + extra - 4 * (a + b)
        hid = q - 3 * (c + d)
        for i, delta in enumerate([full, -full, hid, -hid]):
            values[i] *= 16 + delta
        bound = 20 * 16**j
        if not first and max(values[:2]) >= bound:
            first = j if values[0] >= bound else -j
        if not candidate and max(values[2:]) >= bound:
            candidate = j if values[2] >= bound else -j
    require(j == N, "path length")
    return dict(
        first=int(np.sign(first)),
        fixed=int(values[0] >= bound) - int(values[1] >= bound),
        candidate=int(np.sign(candidate)),
        audited=0 if alarm else int(np.sign(candidate)),
        alarm=alarm,
        first_cycles=abs(first) or N,
        candidate_cycles=abs(candidate) or N,
    )


def audit(folder):
    rows, probes = inputs(folder)
    grid = [(p["id"], x) for p in P["profiles"] for x in P["x_percent"]]
    require(
        len(probes) == len(rows) == 45 and [(r["profile"], r["x"]) for r in rows] == grid,
        "cell grid",
    )
    rate = F(1, 126000)
    require(2 * rate * len(rows) * len(METRICS) == F(1, 100), "family")
    require(F(N * 12, BINS) < F(1, 10**9), "quantization")
    alerts = {}
    for pid, profile in enumerate(P["profiles"]):
        alerts[profile["id"]] = predicted(pid)
        for x in P["x_percent"]:
            for e in range(4):
                physical(pid, x, e)
    for r in rows:
        for arm in ARMS:
            require(sum(r[arm + "_" + s] for s in ["correct", "wrong", "open"]) == R, "partition")
        require(
            r["audited_open"] >= r["alert"] and r["candidate_wrong"] >= r["audited_wrong"], "veto"
        )
        require(r["gain"] - r["loss"] == r["audited_correct"] - r["first_correct"], "pair")
        for m in METRICS:
            k = r[m]
            a, b = r[m + "_low"], r[m + "_high"]
            check_box(k, R, a + 10 if a else 0, b - 10 if b < GRID else GRID, rate)
            for t, u in ((k, a), (R - k, GRID - b)):
                q = 0 if t == 0 else beta.ppf(float(rate), t, R - t + 1)
                require(-1e-13 <= q - u / GRID < 1.2e-9, "MC band")
        for t, o in (("low", "high"), ("high", "low")):
            require(r["net_" + t] == r["gain_" + t] - r["loss_" + o], "net band")
        probe = probes[f"{r['profile']}/{r['x']}"]
        require(len(probe["paths"]) == 2, "replicate count")
        for i, path in enumerate(probe["paths"]):
            for k, value in exact(path).items():
                require(probe[k][i] == value, "probe " + k)
    summary = json.loads((folder / "summary.json").read_bytes())
    require(summary == summarize(rows, rate), "summary")
    # Report disagreements rather than dropping or replacing a simulation.
    outside = [
        (r["profile"], r["x"])
        for r in rows
        if not r["alert_low"] <= alerts[r["profile"]] * GRID <= r["alert_high"]
    ]
    stress = rational_stress()
    for name, p in [("weak", "1/50"), ("up", "1/10"), ("partial", "1/40"), ("recognized", "0")]:
        require(abs(1 - alerts[name] - stress["no_alarm_12"][p] / 10**12) < 2e-12, "binomial audit")
    return dict(
        physical_checks=180,
        exact_paths=90,
        mc_bounds=630,
        integer_fallbacks=sum(item["fallbacks"] for item in probes.values()),
        walk_alarm={k: round(v, 12) for k, v in alerts.items()},
        outside=outside,
        **stress,
    )


def full(folder):
    """Regenerate from raw words and use dyadic cumulative products with an integer guard."""
    rows, probes = inputs(folder)
    guards = 0
    for row in rows:
        x, name = row["x"], row["profile"]
        pid = next(i for i, p in enumerate(P["profiles"]) if p["id"] == name)
        raw = np.random.PCG64DXSM(np.random.SeedSequence([P["seed"], pid, x]))
        stream = hashlib.sha256()
        decisions = []
        batch = 256
        for start in range(0, R, batch):
            u = (raw.random_raw((batch, N, 5)) >> np.uint64(11)).astype(np.int64)
            block = np.empty((batch, N, 6), dtype=np.int8)
            for e in range(4):
                probs, edges = physical(pid, x, e)
                indices = slice(128 * e, 128 * (e + 1))
                sample = u[:, indices]
                values = block[:, indices]
                values[:, :, 0] = np.digitize(sample[:, :, 0], edges)
                for j, v in enumerate(probs[1:], 1):
                    values[:, :, j] = sample[:, :, j] < int(v * BINS)
                values[:, :, 5] = np.add(
                    sample[:, :, 3] < int(probs[0] * BINS),
                    sample[:, :, 4] < int(probs[0] * BINS),
                    dtype=np.int8,
                )
            stream.update(block.tobytes())
            q, a, b, c, d, extra = block.transpose(2, 0, 1)

            def cross(diff, den, limit):
                nonlocal guards
                crossed = np.zeros(diff.shape, dtype=np.int8)
                for direction in (-1, 1):
                    w = np.cumprod(1.0 + direction * diff / den, axis=1)
                    hit = w >= limit
                    for i, j in zip(*np.nonzero(abs(w - limit) < 1e-10), strict=True):
                        guards += 1
                        hit[i, j] = prod(
                            den + direction * int(v) for v in diff[i, : j + 1]
                        ) >= limit * den ** int(j + 1)
                    crossed[hit] = direction
                t = np.argmax(crossed != 0, axis=1)
                return crossed[np.arange(len(t)), t] * (t + 1), crossed[:, -1]

            first, fixed = cross(q + extra - 4 * (a + b), 16, 20)
            hid, _ = cross(q - 3 * (c + d), 16, 20)
            alarm = np.minimum.reduce(
                [
                    np.where(t == 0, N + 1, abs(t))
                    for t in [cross(c - a, 2, 80)[0], cross(d - b, 2, 80)[0]]
                ]
            )
            decisions.append(np.stack([first, fixed, hid, np.where(alarm > N, 0, alarm)]))
        ref = probes[f"{name}/{x}"]
        require(stream.hexdigest() == ref["sha256"], "independent path hash")
        first, fixed, hid, alarm = np.concatenate(decisions, axis=1)
        baseline = np.sign(first)
        audited = np.where(alarm == 0, np.sign(hid), 0)
        truth = 1 if x > 50 else -1
        for arm, code in zip(ARMS, [baseline, fixed, audited], strict=True):
            for key, sign in [("correct", truth), ("wrong", -truth), ("open", 0)]:
                require(np.sum(code == sign) == row[arm + "_" + key], "wrong outcome count")
        issued = hid != 0
        checks = dict(
            alert=np.sum(alarm > 0),
            candidate_wrong=np.sum(np.sign(hid) == -truth),
            candidate_open=np.sum(~issued),
            gain=np.sum((audited == truth) & (baseline != truth)),
            loss=np.sum((baseline == truth) & (audited != truth)),
            late=np.sum(issued & (alarm > abs(hid))),
            before=np.sum((alarm > 0) & (alarm < abs(hid))),
            same=np.sum(issued & (alarm == abs(hid))),
            no_candidate_alert=np.sum(~issued & (alarm > 0)),
            first_cycles=np.where(first == 0, N, abs(first)).sum(),
            alert_cycle_sum=alarm.sum(),
        )
        for key, value in checks.items():
            require(value == row[key], key)
        print(name, x, flush=True)
    return dict(
        streams=len(rows),
        pairs=len(rows) * R,
        dyadic_prefixes=len(rows) * R * N * 8,
        guard_replays=guards,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    files = {"audit.json": audit(args.folder)}
    if args.full:
        files["crosscheck.json"] = full(args.folder)
    for name, data in files.items():
        path = args.folder / name
        if args.record:
            with path.open("x", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(data, indent=2) + "\n")
        else:
            require(json.loads(path.read_bytes()) == data, "different " + name)
        print(name, data)
