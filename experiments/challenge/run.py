"""Run all frozen comparisons at equal cost. The default verifies the saved files."""

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import numpy as np
import scipy
from axiom.boxes import intervals
from axiom_portable.verify import check_box
from experiments.temporal.run import write_csv
from .design import (
    FROZEN,
    GRID,
    N,
    P,
    SPLITS,
    arms,
    digest,
    rates,
    require,
    sample,
    supported,
    tables,
)

EVENTS = "correct wrong open gain loss miss empty under joint oracle_gain oracle_loss fixed_gain fixed_loss".split()
FAMILY = 50 * (8 * 5 + 7 * 4 + 4 * 2 + 2)
RATE = F(1, 200 * FAMILY)


def outcome_digest(result):
    dec, miss, empty, cap = result
    return hashlib.sha256(
        np.column_stack([dec, miss, empty, cap]).astype("<i2").tobytes()
    ).hexdigest()


def cell(pid, x, t):
    profile = P["profiles"][pid]
    r = 10 * max(profile["operating"])
    src, tag, probe = sample(pid, x)
    output = arms(src, tag, t, x, r)
    truth = 1 if x > 50 else -1
    probe["outcomes"] = {arm: outcome_digest(v) for arm, v in output.items()}
    rows = []
    for arm in ["withhold", *output]:
        measured = arm in [str(k) for k in SPLITS]
        n = P["primary"] if arm == "plugin" else (int(arm) if measured else 0)
        valid = (
            supported(profile)
            if measured
            else (False if arm == "plugin" else (arm != "fixed" or r <= 250))
        )
        row = dict(
            profile=profile["id"],
            x=x,
            arm=arm,
            n=n,
            supported=int(valid),
            truth_milli=r,
            cap_sum=None,
            q25=None,
            median=None,
            q75=None,
        )
        row.update(dict.fromkeys(EVENTS))
        if arm == "withhold":
            dec = np.zeros(N, dtype=int)
        else:
            dec, miss, empty, cap = output[arm]
            under = cap < r
            joint = miss | under | (dec == -truth)
            require(not np.any((empty | (dec == -truth)) & ~miss), "bad source classification")
            a, b, c = sorted(cap.tolist())[N // 4 - 1 :: N // 4][:3]
            row.update(
                cap_sum=int(cap.sum()),
                q25=a,
                median=b,
                q75=c,
                miss=int(miss.sum()),
                empty=int(empty.sum()),
                under=int(under.sum()),
                joint=int(joint.sum()),
            )
        win = dec == truth
        row.update(
            correct=int(win.sum()), wrong=int((dec == -truth).sum()), open=int((dec == 0).sum())
        )
        for ref, prefix in [("full", ""), ("oracle", "oracle_"), ("fixed", "fixed_")]:
            if ref == "oracle" and not n or ref == "fixed" and arm != str(P["primary"]):
                continue
            refwin = output[ref][0] == truth
            row[prefix + "gain"] = int((win & ~refwin).sum())
            row[prefix + "loss"] = int((~win & refwin).sum())
        rows.append(row)
    return rows, probe


def limits(rows):
    events = [r[k] for r in rows for k in EVENTS if r[k] is not None]
    require(len(events) == FAMILY and 2 * RATE * FAMILY == F(P["mc_family_alpha"]), "MC family")
    vals = np.array(sorted(set(events)))
    left, right = intervals(vals, N, RATE, True)
    lut = {None: (None, None)}
    for k, lower, h in zip(vals, left, right, strict=True):
        check_box(int(k), N, int(lower), int(h), RATE)
        lut[int(k)] = (max(0, int(lower) - 1), min(GRID, int(h) + 1))
    for row in rows:
        for name in EVENTS:
            row[name + "_low"], row[name + "_high"] = lut[row[name]]
        for prefix in ("", "oracle_", "fixed_"):
            if row[prefix + "gain"] is None:
                low = high = None
            else:
                low = row[prefix + "gain_low"] - row[prefix + "loss_high"]
                high = row[prefix + "gain_high"] - row[prefix + "loss_low"]
            row[prefix + "net_low"] = low
            row[prefix + "net_high"] = high


def summary(rows):
    calibrated = [r for r in rows if r["supported"] and r["arm"] in list(map(str, SPLITS))]
    require(len(calibrated) == 120, "supported cells")
    idx = {(r["profile"], r["x"]): r for r in rows if r["arm"] == str(P["primary"])}
    up = idx["up", 60]
    aware = idx["aware", 50]
    uj = max(r["joint_high"] for r in calibrated)
    uu = max(r["under_high"] for r in calibrated)
    passed = dict(
        coverage=20 * uj < GRID and 50 * uu < GRID,
        gain=2 * up["net_low"] > GRID,
        stress=4 * aware["wrong_low"] > 3 * GRID
        and all(r["open"] == N for r in rows if r["arm"] == "withhold"),
    )
    return dict(
        protocol=digest(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        paths=50 * N,
        comparisons=len(rows),
        family=FAMILY,
        tail=str(RATE),
        grid=GRID,
        calibrated_supported=len(calibrated),
        max_joint_upper=uj,
        max_under_upper=uu,
        gain=[up["net_low"], up["net_high"]],
        aware_wrong=aware["wrong"],
        passed=passed,
        success=all(passed.values()),
    )


def save(folder, name, content, record):
    folder.mkdir(parents=True, exist_ok=True)
    if record:
        with (folder / name).open("x", encoding="utf8", newline="\n") as f:
            f.write(content)
    else:
        require((folder / name).read_bytes() == content.encode(), "stale " + name)


def run(folder, record):
    require(digest() == FROZEN, "protocol changed")
    require(rates(P["profiles"][0], 55) == rates(P["profiles"][8], 50), "identical laws")
    tab = tables()
    t = {k: np.array(v, dtype=np.int64) for k, v in tab.items()}
    rows = []
    probes = {}
    for i, p in enumerate(P["profiles"]):
        print(p["id"], flush=True)
        for x in P["x_percent"]:
            data, probes[f"{p['id']}/{x}"] = cell(i, x, t)
            rows.extend(data)
    limits(rows)
    report = summary(rows)
    for name, content in [
        ("bands.json", json.dumps(tab, separators=(",", ":"))),
        ("replay.json", json.dumps(probes, separators=(",", ":"))),
        ("summary.json", json.dumps(report, indent=2)),
    ]:
        save(folder, name, content + "\n", record)
    save(folder, "risks.csv", write_csv(rows), record)
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.record)
