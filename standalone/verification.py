"""Post-acquisition verification of ordinary binary events. Standard library only."""

import argparse
from fractions import Fraction as F
from functools import lru_cache
import json
from math import comb
from pathlib import Path
from random import SystemRandom
import sys

if __package__:
    from . import verify as v
else:
    import runpy
    from types import SimpleNamespace

    v = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("verify.py"))))

TAIL = F(1, 280)
ALL = F(0), F(1)


def greater(N, K, m, k, denominator):
    """Is Pr[Hypergeom(N,K,m) >= k] strictly above 1/280?"""
    lo, hi = max(0, m + K - N), min(K, m)
    if k <= lo:
        return True
    if k > hi:
        return False
    weight = comb(K, k) * comb(N - K, m - k)
    total = weight
    for j in range(k, hi):
        if 280 * total > denominator:
            return True
        weight = weight * (K - j) * (m - j) // ((j + 1) * (N - K - m + j + 1))
        total += weight
    return 280 * total > denominator


@lru_cache(maxsize=8192)
def minimum(N, m, k):
    """Least possible population success count surviving the upper-tail test."""
    if k == 0 or N == m:
        return k
    denominator = comb(N, m)
    left, right = k, N - m + k
    while left < right:
        mid = (left + right) // 2
        if greater(N, mid, m, k, denominator):
            right = mid
        else:
            left = mid + 1
    return left


def population(N, m, k, missing=0):
    v.integer(N, v.MAX_COUNT, "population")
    v.integer(m, N, "sample")
    v.integer(k, m, "verified zeros")
    v.integer(missing, m - k, "missing")
    return minimum(N, m, k), N - minimum(N, m, m - k - missing)


def binomial(m, k, missing=0):
    if not m:
        return ALL
    return F(v.lower_tick(k, m, TAIL), v.GRID), 1 - F(
        v.lower_tick(m - k - missing, m, TAIL), v.GRID
    )


def complement(band):
    return 1 - band[1], 1 - band[0]


def prevalence(q, r, s):
    # The two strata have complementary weights. Extremize q only at its endpoints.
    return (min(p * r[0] + (1 - p) * s[0] for p in q), max(p * r[1] + (1 - p) * s[1] for p in q))


def response(q, r, s):
    # P(readout=0 | command) increases in q and r, decreases in s.
    def ratio(p, a, b):
        return p * a / (p * a + (1 - p) * b)

    return ratio(q[0], r[0], s[1]), ratio(q[1], r[1], s[0])


def contrast(q, r, s, controls):
    x = prevalence(q, r, s)
    if x[0] == 0 or x[1] == 1:
        return x, None, None, None
    rates = (response(q, r, s), response(q, complement(r), complement(s)))
    signed = tuple((a - d, b - c) for (a, b), (c, d) in zip(rates, controls, strict=True))
    gap = (max(max(F(0), a, -b) for a, b in signed), max(max(-a, b) for a, b in signed))
    return x, rates, signed, gap


def status(gap, tolerance):
    if gap is None:
        return "unsupported"
    if gap[1] <= tolerance:
        return "within"
    return "exceeded" if gap[0] > tolerance else "unresolved"


def point(k, n):
    return (F(k, n),) * 2


def finite(y, n, sample, calibration):
    posterior = []
    for N, (m, k, u) in zip((y, n - y), sample, strict=True):
        a, b = population(N, m, k, u)
        posterior.append((F(a, N), F(b, N)) if N else ALL)
    controls = tuple(point(k, t) for k, t in calibration)
    return (point(y, n), *posterior, controls)


def process(y, n, sample, calibration):
    controls = tuple(binomial(t, k) for k, t in calibration)
    return (binomial(n, y), *(binomial(*item) for item in sample), controls)


def describe(inputs, threshold, tolerance):
    q, r, s, controls = inputs
    x, rates, signed, gap = contrast(*inputs)
    return dict(
        readout=q,
        command_given_readout=[r, s],
        calibration=controls,
        acquisition=rates,
        signed=signed,
        max_gap=gap,
        status=status(gap, tolerance),
        prevalence=x,
        decision=v.decide(*x, threshold),
    )


def validate(record):
    v.fields(record, "calibration readouts per_readout threshold tolerance")
    v.decimal(record["threshold"])
    v.decimal(record["tolerance"])
    v.integer(record["per_readout"], v.MAX_COUNT, "per_readout", 1)
    for col in v.vector(record["calibration"], 2, "calibration"):
        k, n = v.vector(col, 2, "calibration column")
        v.integer(n, v.MAX_COUNT, "controls", 1)
        v.integer(k, n, "zero count")
    stream = record["readouts"]
    v.require(
        type(stream) is str and 0 < len(stream) <= v.MAX_COUNT and set(stream) <= {"0", "1"},
        "invalid readout stream",
    )
    return [[i for i, c in enumerate(stream) if c == y] for y in "01"]


def draw(record):
    groups = validate(record)
    mask = ["0"] * len(record["readouts"])
    rng = SystemRandom()
    for indices in groups:
        for i in rng.sample(indices, min(len(indices), record["per_readout"])):
            mask[i] = "1"
    return dict(record_sha256=v.digest(record), mask="".join(mask))


def summarize(record, request, labels):
    groups = validate(record)
    v.fields(request, "record_sha256 mask")
    v.require(request["record_sha256"] == v.digest(record), "record mismatch")
    v.fields(labels, "request_sha256 commands")
    v.require(labels["request_sha256"] == v.digest(request), "request mismatch")
    mask, commands = request["mask"], labels["commands"]
    n = len(record["readouts"])
    v.require(type(mask) is str and len(mask) == n and set(mask) <= set("01"), "invalid mask")
    v.require(type(commands) is str and len(commands) == n, "invalid commands")
    v.require(
        all(
            (c in "01?" if flag == "1" else c == "-")
            for flag, c in zip(mask, commands, strict=True)
        ),
        "incomplete or extra labels",
    )
    rows = []
    for group in groups:
        selected = [commands[i] for i in group if mask[i] == "1"]
        v.require(len(selected) == min(record["per_readout"], len(group)), "wrong allocation")
        rows.append((len(selected), selected.count("0"), selected.count("?")))
    return len(groups[0]), n, rows, record["calibration"]


def evaluate(record, request, labels, *, assume_random_audit=False, assume_iid=False):
    v.require(type(assume_random_audit) is bool and type(assume_iid) is bool, "invalid assumption")
    v.require(not assume_iid or assume_random_audit, "iid requires a valid audit")
    data = summarize(record, request, labels)
    args = v.decimal(record["threshold"]), v.decimal(record["tolerance"])
    result = dict(
        version="axiom/verification-1",
        tail=[1, 280],
        record_sha256=v.digest(record),
        request_sha256=v.digest(request),
        labels_sha256=v.digest(labels),
        sample=data[2],
        assumptions_verified=False,
        random_audit_asserted=assume_random_audit,
        iid_asserted=assume_iid,
        finite=None,
        process=None,
    )
    if assume_random_audit:
        result["finite"] = describe(finite(*data), *args)
    if assume_iid:
        result["process"] = describe(process(*data), *args)
    return json.loads(json.dumps(result, default=str))


def commands(parser):
    subs = parser.add_subparsers(dest="operation", required=True)
    create = subs.add_parser("draw", help="select ordinary events after closing the stream")
    create.add_argument("record", type=Path)
    create.add_argument("--out", type=Path, required=True)
    check = subs.add_parser("audit", help="verify sampled labels against the locked record")
    for key in ("record", "request", "labels"):
        check.add_argument(key, type=Path)
    check.add_argument(
        "--assume-random-audit",
        action="store_true",
        help="assert fixed records, one uniform audit, and truthful known labels",
    )
    check.add_argument(
        "--assume-iid",
        action="store_true",
        help="also assert iid acquisition pairs and fixed binomial controls",
    )
    group = check.add_mutually_exclusive_group()
    group.add_argument("--out", type=Path)
    group.add_argument("--check", type=Path)


def execute(args):
    record = v.load(args.record)
    if args.operation == "draw":
        result = draw(record)
    else:
        result = evaluate(
            record,
            v.load(args.request),
            v.load(args.labels),
            assume_random_audit=args.assume_random_audit,
            assume_iid=args.assume_iid,
        )
        if args.check is not None:
            v.require(
                json.dumps(v.load(args.check), sort_keys=True)
                == json.dumps(result, sort_keys=True),
                "report mismatch",
            )
    if args.out is not None:
        with args.out.open("x", encoding="utf8", newline="\n") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands(parser)
    try:
        execute(parser.parse_args())
    except (ValueError, OSError, RecursionError) as error:
        print(f"verification: {error}", file=sys.stderr)
        sys.exit(2)
