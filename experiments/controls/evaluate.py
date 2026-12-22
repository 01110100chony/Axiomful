"""Exact integration of the frozen binary experiment. Only the standard library is used."""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
import csv
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import io
from itertools import accumulate
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "protocol.json").read_bytes())
GRID = 10**10
ALPHA = F(P["alpha"])


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def digest():
    return hashlib.sha256(
        b"".join(
            (HERE / name).read_bytes().replace(b"\r\n", b"\n")
            for name in ("PROTOCOL.md", "protocol.json")
        )
    ).hexdigest()


def read_tables(folder):
    raw = (folder / "bands.json").read_bytes().replace(b"\r\n", b"\n")
    doc = json.loads(raw)
    ensure(doc["protocol"] == digest() and doc["grid"] == GRID, "protocol or grid")
    ensure(
        (ALPHA, F(P["threshold"]), F(P["guard"]), P["target"]) == (F(1, 20), F(1, 2), F(1, 20), 0),
        "unexpected decision settings",
    )
    ensure(2 * F(P["main_tail"]) + 4 * F(P["control_tail"]) == ALPHA, "spending")
    sizes = {d[k] for d in P["designs"] for k in ("n", "h")}
    tables = doc["endpoints"]
    ensure(set(tables) == set(map(str, sizes)), "designs")
    for k, pairs in tables.items():
        ensure(len(pairs) == int(k) + 1, "support size")
        ensure(
            all(
                type(lower) is int and type(upper) is int and 0 <= lower <= upper <= GRID
                for lower, upper in pairs
            ),
            "box",
        )
        ensure(all(list(z) == sorted(z) for z in zip(*pairs, strict=True)), "nonmonotone")
    return tables, hashlib.sha256(raw).hexdigest()


def masses(n, p):
    """Exact numerators at denominator p.denominator**n, including degenerate controls."""
    a, d = p.as_integer_ratio()
    ensure(type(n) is int and n >= 0 and 0 <= a <= d, "invalid binomial")
    if a == d:
        return [0] * n + [1]
    v = [(d - a) ** n]
    for k in range(n):
        upper, r = divmod(v[-1] * (n - k) * a, (k + 1) * (d - a))
        ensure(r == 0, "binomial recurrence")
        v.append(upper)
    ensure(sum(v) == d**n, "binomial mass")
    return v


@lru_cache(maxsize=4)
def main_prefix(n, q):
    return list(accumulate(masses(n, q), initial=0))


def cutpoints(lows, highs, a, b, fixed):
    """Feasible range [start,end), negative [start,left), positive [right,end)."""
    al, au = a
    bl, bu = b
    if al <= bu:
        return None
    start = bisect_left(highs, bl)
    end = bisect_right(lows, au)
    # All thresholds have denominator 40. For integer grid values, z <= c iff z <= floor(c).
    shift = int(fixed)
    left = bisect_right(highs, ((20 - shift) * al + (20 + shift) * bl) // 40)
    right = bisect_right(lows, ((20 + shift) * au + (20 - shift) * bu) // 40)
    ensure(start <= left <= right <= end, "invalid count cutoffs")
    return start, left, right, end


def coefficients(main, controls, a, b, fixed):
    """Collect exact control weights by boundary before multiplying by large main masses."""
    h = len(controls) - 1
    lows, highs = zip(*main, strict=True)
    first = [(z, w) for z, w in zip(controls, masses(h, a), strict=True) if w]
    second = [(z, w) for z, w in zip(controls, masses(h, b), strict=True) if w]
    total = (a.denominator * b.denominator) ** h
    unresolved = positive_loss = 0
    edges = [Counter() for _ in range(4)]
    for za, wa in first:
        for zb, wb in second:
            weight = wa * wb
            if GRID - za[1] + zb[0] > 0:
                positive_loss += weight
            cut = cutpoints(lows, highs, za, zb, fixed)
            if cut is None:
                unresolved += weight
                continue
            for counter, k in zip(edges, cut, strict=True):
                counter[k] += weight
    ensure(all(sum(z.values()) + unresolved == total for z in edges), "control partition")
    return edges, unresolved, positive_loss, total


def loss_miss(controls, a, b, loss):
    """Probability the controls miss the true loss of contrast in the main path."""
    h = len(controls) - 1
    lows, highs = zip(*controls, strict=True)
    prefix = list(accumulate(masses(h, b), initial=0))
    mass = 0
    for (al, au), w in zip(controls, masses(h, a), strict=True):
        if w:
            start = bisect_left(highs, (loss - 1) * GRID + al)
            end = bisect_right(lows, (loss - 1) * GRID + au)
            mass += w * (prefix[end] - prefix[start])
    return 1 - F(mass, (a.denominator * b.denominator) ** h)


def integrate(n, q, coeff):
    edges, unresolved, positive_loss, controls_total = coeff
    prefix = main_prefix(n, q)
    start, left, right, end = [sum(w * prefix[k] for k, w in z.items()) for z in edges]
    total = controls_total * prefix[-1]
    unresolved *= prefix[-1]
    mass = dict(
        above=end - right,
        at_or_below=left - start,
        inconclusive=right - left + unresolved,
        incompatible=total - unresolved - end + start,
    )
    ensure(all(v >= 0 for v in mass.values()) and sum(mass.values()) == total, "outcome partition")
    return {k: F(v, total) for k, v in mass.items()} | dict(
        order_unresolved=F(unresolved, total), positive_loss=F(positive_loss, controls_total)
    )


def scenarios():
    for detector in ("identity", "noisy"):
        cfg = P if detector == "identity" else P["stress"]
        a0, b0 = [F(k, 100) for k in cfg.get("response_percent", P["identity_percent"])]
        for d in P["designs"]:
            if detector == "noisy" and d["name"] != cfg["design"]:
                continue
            ensure(d["n"] + 2 * d["h"] == P["total"] and d["n"] % d["h"] == 0, "unmatched cost")
            for delta in cfg["replacement_percent"]:
                z = F(delta, 100)
                for dest in P["destinations"] if delta else ["none"]:
                    r = a0 if dest == 0 else b0
                    a, b = (1 - z) * a0 + z * r, (1 - z) * b0 + z * r
                    for x in cfg["populations_percent"]:
                        q = b + (a - b) * F(x, 100)
                        for arm in P["arms"]:
                            ca, cb = (a, b) if arm == "shared" else (a0, b0)
                            yield (d, detector, delta, dest, x, arm, q, a, b, ca, cb)


def fmt(v):
    n = round(v * 10**12)
    return f"{n // 10**12}.{n % 10**12:012d}"


def evaluate(folder):
    tables, sha = read_tables(folder)

    @lru_cache(maxsize=16)
    def coeff(n, h, a, b, fixed):
        return coefficients(tables[str(n)], tables[str(h)], a, b, fixed)

    @lru_cache(maxsize=48)
    def loss(h, ca, cb, value):
        return loss_miss(tables[str(h)], ca, cb, value)

    rows = []
    primary = {}
    maxima = {}
    for d, detector, delta, dest, x, arm, q, a, b, ca, cb in scenarios():
        n, h = d["n"], d["h"]
        if x == P["populations_percent"][0] and delta == 0 and arm == "ordinary":
            print("Integrating", d["name"], flush=True)
        if detector == "noisy" and x == 50 and arm == "ordinary":
            print("Integrating noisy", delta, dest, flush=True)
        v = integrate(n, q, coeff(n, h, ca, cb, arm == "fixed"))
        v["loss_miss"] = loss(h, ca, cb, 1 - a + b)
        above = x > 50
        v["correct"] = v["above" if above else "at_or_below"]
        v["error"] = v["at_or_below" if above else "above"]
        ensure(v["correct"] + v["error"] + v["inconclusive"] + v["incompatible"] == 1, "partition")
        if arm == "shared":
            ensure(v["loss_miss"] <= 4 * F(P["control_tail"]), "control coverage")
        if arm == "shared" or (arm == "fixed" and F(delta, 100) <= F(P["guard"])) or delta == 0:
            ensure(v["error"] <= ALPHA, "risk violation inside contract")
        tag = (detector, d["name"], x, delta, str(dest), arm)
        if (
            detector == "identity"
            and d["name"] == P["primary"]
            and ((x, delta, dest) == (52, 0, "none") or (x, delta, dest) == (50, 4, 0))
        ):
            primary[(x, arm)] = v
        group = arm if arm != "fixed" or delta <= 5 else "fixed_outside"
        if group not in maxima or v["error"] > maxima[group][0]:
            maxima[group] = (v["error"], tag)
        row = dict(
            response=detector,
            design=d["name"],
            x_percent=x,
            delta_percent=delta,
            destination=dest,
            arm=arm,
            q=str(q),
            main_a=str(a),
            main_b=str(b),
            control_a=str(ca),
            control_b=str(cb),
        )
        row.update({k: fmt(vv) for k, vv in v.items()})
        row["exceeds_alpha"] = int(v["error"] > ALPHA)
        rows.append(row)

    clean, altered = primary[52, "shared"], primary[50, "shared"]
    gain = clean["correct"] - primary[52, "fixed"]["correct"]
    bypass = primary[50, "bypass"]["error"]
    ensure(bypass == clean["correct"], "matched laws")
    summary = dict(
        protocol=digest(),
        bands_sha256=sha,
        rows=len(rows),
        success=gain >= F(P["minimum_gain"]) and max(clean["error"], altered["error"]) <= ALPHA,
        correct_gain=fmt(gain),
        bypass_error=fmt(bypass),
        bypass_exceeds=bool(bypass > ALPHA),
        maxima={k: dict(error=fmt(value), case=tag) for k, (value, tag) in maxima.items()},
        primary=[
            r
            for r in rows
            if r["response"] == "identity"
            and r["design"] == P["primary"]
            and (r["x_percent"], r["delta_percent"], r["destination"])
            in ((52, 0, "none"), (50, 4, 0))
        ],
    )
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return {"risks.csv": stream.getvalue(), "summary.json": json.dumps(summary, indent=2) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    files = evaluate(args.folder)
    for name, data in files.items():
        path = args.folder / name
        if args.record:
            with path.open("x", encoding="utf8", newline="\n") as f:
                f.write(data)
        else:
            ensure(path.read_text(encoding="utf8") == data, f"stale {name}")
    report = json.loads(files["summary.json"])
    print(report["rows"], "exact comparisons. Primary criterion met", report["success"])
    print("Clean gain in correct decisions", report["correct_gain"])
    print("Bypass error", report["bypass_error"])
    for row in report["primary"]:
        print(row["x_percent"], row["arm"], "error", row["error"], "correct", row["correct"])


if __name__ == "__main__":
    main()
