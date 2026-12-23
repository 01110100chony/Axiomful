"""Compare Lean with the portable checker and an independent integer polynomial evaluation."""

import argparse
from collections import Counter
from fractions import Fraction
from functools import cache
import hashlib
import json
from math import comb
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
V = runpy.run_path(str(ROOT / "standalone/verify.py"))
D = V["GRID"]
SCALE = 1 << 112
CUT = 1 << 24


def numerator(n, k, a, b):
    """Inclusive upper sum. No mode, reflection, tail ratios, division by a or b, or cutoff."""
    if n <= 32:
        return sum(comb(n, j) * a**j * b ** (n - j) for j in range(k, n + 1))

    # Evaluate the homogeneous polynomial by splitting its coefficient list in half.
    # Stream the binomial coefficients to avoid storing O(n^2) bits.
    @cache
    def power(x, r):
        return x**r

    def poly(lo, hi, coef):
        if hi == lo + 1:
            return coef, coef * (n - lo) // (lo + 1)
        mid = (lo + hi) // 2
        left, coef = poly(lo, mid, coef)
        right, coef = poly(mid, hi, coef)
        return left * power(b, hi - mid) + right * power(a, mid - lo), coef

    return a**k * poly(k, n + 1, comb(n, k))[0]


def endpoints(cert):
    """Recover the per-entry tests directly from the terminal certificate."""
    y, cal = cert["counts"]["y"], cert["counts"]["cal"]
    m, d = len(y), len(cal[0])
    if cert["version"] == V["BINARY"]:
        rate = Fraction(*cert["alpha"]) / 6
        for counts, (lo, hi) in zip([y, *zip(*cal)], V["binary_bands"](cert), strict=True):
            yield sum(counts), counts[0], lo, rate
            yield sum(counts), counts[1], D - hi, rate
        return
    rate = Fraction(*cert["alpha"]) / (2 * m * (d + 1))
    rows = cert.get("region", {}).get("rows")
    for stream, counts in enumerate([y, *zip(*cal)]):
        n = sum(counts)
        for i, k in enumerate(counts):
            r = rate
            if rows is not None:
                r *= Fraction(3 * m, 4) if rows[stream] == i else Fraction(m, 4 * (m - 1))
            if stream:
                lo, hi = (table[i][stream - 1] for table in cert["R"])
            else:
                lo, hi = (table[i] for table in cert["q"])
            yield n, k, lo, r
            yield n, n - k, D - hi, r


def cases():
    # Fixed grid. Include equality and its two nearest neighbours in units of D**(-n).
    for n in range(1, 13):
        den = D**n
        for k in range(n + 1):
            for a in (0, 1, D // 10, D // 2, 8 * D // 10, D - 1, D):
                exact = numerator(n, k, a, D - a)
                for u in sorted({0, den // 20, exact - 1, exact, exact + 1}):
                    if 0 <= u < den:
                        yield "small", n, k, a, Fraction(u, den), SCALE, CUT
    # Change precision and truncation only in Lean. Include immediate truncation.
    for n in (5, 17, 37):
        for k in range(1, n + 1):
            for a in (D // 10, D // 2, 9 * D // 10):
                for scale, cut in ((1, 1), (7, 2), (1024, 0)):
                    yield "stress", n, k, a, Fraction(1, 7), scale, cut
    for name, rec in json.loads((ROOT / "results/formal/fixtures.json").read_bytes()).items():
        doc = V["load"](ROOT / rec["source"])
        cert = doc.get("final", doc)
        if doc["version"] in V["ALL_PLANS"]:
            bridge = runpy.run_path(str(ROOT / "scripts/formal.py"))
            cert, _ = bridge["checked"](
                ROOT / rec["source"],
                counts=ROOT / "examples/counts.json",
                threshold=doc["threshold"],
            )
        if V["digest"](cert) != rec["proof_sha256"] or cert["grid"] != D:
            raise ValueError(f"unmatched input {name}")
        for n, k, a, rate in endpoints(cert):
            yield name, n, k, a, rate, SCALE, CUT
    bridge = runpy.run_path(str(ROOT / "scripts/formal.py"))
    binary, _ = bridge["checked"](
        ROOT / "examples/binary/certificate.json",
        counts=ROOT / "examples/binary/counts.json",
        threshold="0.5",
    )
    for n, k, a, rate in endpoints(binary):
        yield "binary", n, k, a, rate, SCALE, CUT
    # Largest supported sample, both sides of the mode and a remote tail.
    for k in (1, 16384, 17000, 32768):
        yield "large", V["MAX_COUNT"], k, D // 2, Fraction(1, 800), SCALE, CUT


def compare(cert=None):
    lines, answers = [], []
    source = (
        cases()
        if cert is None
        else (("input", n, k, a, rate, SCALE, CUT) for n, k, a, rate in endpoints(cert))
    )
    for label, n, k, a, rate, scale, cut in source:
        u, v = rate.as_integer_ratio()
        exact = numerator(n, k, a, D - a)
        ok = a == 0 or exact * v <= D**n * u
        if V["tail_ok"](k, n, a, rate) != ok:
            raise ValueError(f"Python mismatch at {label} {n} {k} {a} {rate}")
        if label not in {"small", "stress", "large"} and not ok:
            raise ValueError(f"rejected saved tail in {label}")
        lines.append(f"{n} {k} {a} {D - a} {u} {v} {scale} {cut}\n")
        answers.append((label, ok, k > 0 and exact * v == D**n * u))
    data = "".join(lines).encode("ascii")
    proc = subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", "--run", "CheckTails.lean"],
        cwd=ROOT / "formal",
        input=data,
        stdout=subprocess.PIPE,
        check=True,
    )
    raw = proc.stdout.decode("ascii").splitlines()
    routes, counts = Counter(), Counter()
    eq = 0
    for i, ((label, ok, equal), out) in enumerate(zip(answers, raw, strict=True)):
        route, result = out.split()
        if result != str(ok).lower():
            raise ValueError(f"Lean mismatch at {label} {lines[i].strip()} with {out}")
        routes[route] += 1
        counts[label] += 1
        eq += equal
    if cert is None and set(routes) != {"boundary", "accept", "reject", "exact"}:
        raise ValueError("not all execution paths covered")
    return {
        "tests": len(answers),
        "groups": dict(counts),
        "routes": dict(routes),
        "positive_count_equalities": eq,
        "input_sha256": hashlib.sha256(data).hexdigest(),
        "output_sha256": hashlib.sha256(("\n".join(raw) + "\n").encode("ascii")).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("certificate", nargs="?", type=Path)
    for name in ("counts", "initial", "plan", "increment"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--threshold")
    args = parser.parse_args()
    pins = {k: getattr(args, k) for k in ("counts", "initial", "plan", "increment", "threshold")}
    if args.certificate:
        if args.record:
            parser.error("--record applies only to the saved regression suite")
        bridge = runpy.run_path(str(ROOT / "scripts/formal.py"))
        try:
            cert, info = bridge["checked"](args.certificate, **pins)
        except (ValueError, OSError, TypeError, KeyError, IndexError) as exc:
            parser.error(str(exc))
        result = compare(cert)
        print(json.dumps(dict(counts_sha256=info["sha256"], terminal_tails=result)))
        return
    if any(v is not None for v in pins.values()):
        parser.error("missing certificate")
    data = compare()
    output = ROOT / "results/formal/tails.json"
    if args.record:
        output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n")
    elif data != json.loads(output.read_bytes()):
        raise ValueError("tail regression inventory differs")
    print(f"{data['tests']} matching tail checks across Lean, portable Python and exact sums")


if __name__ == "__main__":
    main()
