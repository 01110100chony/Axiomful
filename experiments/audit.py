"""Recheck the stored study using only Python -I -S and the portable verifier."""

import csv
from fractions import Fraction
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
checker = runpy.run_path(str(HERE.parent / "standalone/verify.py"))
require = checker["require"]


def pairing(certs, chosen, cfg):
    ys = {tuple(c["counts"]["y"]) for c in certs.values()}
    require(len(ys) <= 1 and all(sum(y) == cfg["shots"] for y in ys), "main sample")
    if "previsao" in certs:
        require(chosen in ("uniforme_com_descarte", "Neyman_local", "dual"), "unknown prediction")
        if chosen in certs:
            require(certs["previsao"]["counts"] == certs[chosen]["counts"], "prediction mismatch")
    for j in range(4):

        def column(name):
            return tuple(row[j] for row in certs[name]["counts"]["cal"])

        if "uniforme" in certs and "uniforme_com_descarte" in certs:
            a, b = column("uniforme"), column("uniforme_com_descarte")
            require(
                all(u >= v for u, v in zip(a, b)) and sum(a) - sum(b) == cfg["pilot_per_column"],
                "pilot mismatch",
            )
        fresh = sorted([column(k) for k in certs if k != "uniforme"], key=sum)
        for small, big in zip(fresh, fresh[1:]):
            require(all(u <= v for u, v in zip(small, big)), "incompatible prefixes")


def audit(out):
    cfg = json.loads((HERE / "protocol.json").read_bytes())
    meta = json.loads((out / "environment.json").read_bytes())
    for name in ("protocol.json", "PROTOCOL.md"):
        require(
            hashlib.sha256((HERE / name).read_bytes()).hexdigest() == meta["inputs"][name],
            "protocol digest",
        )
    passed = failures = groups = 0
    with (out / "trials.csv").open(newline="") as f:
        rows = csv.DictReader(f)
        for case, t, truths in cfg["cases"]:
            for truth in truths:
                v = Fraction(truth)
                with gzip.open(out / f"{case}_{truth}.jsonl.gz", "rb") as proofs:
                    for i in range(cfg["runs"]):
                        certs = {}
                        chosen = ""
                        for name in cfg["policies"]:
                            r = next(rows)
                            require(
                                (
                                    r["case"],
                                    r["truth"],
                                    r["threshold"],
                                    r["policy"],
                                    int(r["replica"]),
                                )
                                == (case, truth, t, name, i),
                                "row key",
                            )
                            line = proofs.readline(checker["MAX_BYTES"] + 1)
                            require(0 < len(line) <= checker["MAX_BYTES"], "proof size")
                            c = json.loads(
                                line,
                                object_pairs_hook=checker["unique"],
                                parse_float=checker["invalid_number"],
                                parse_constant=checker["invalid_number"],
                            )
                            if name == "previsao":
                                chosen = r["chosen"]
                            if c is None:
                                require(
                                    r["error"]
                                    and r["verified"] == "0"
                                    and not any(
                                        r[k]
                                        for k in (
                                            "lower",
                                            "upper",
                                            "decision",
                                            "covered",
                                            "width",
                                            "false_decision",
                                        )
                                    ),
                                    "invalid failure",
                                )
                                failures += 1
                                continue
                            lo, hi = checker["verify"](c)
                            certs[name] = c
                            require(
                                not r["error"]
                                and r["verified"] == "1"
                                and c["target"] == cfg["target"]
                                and Fraction(*c["alpha"]) == Fraction(cfg["alpha"]),
                                "metadata",
                            )
                            fresh = name != "uniforme"
                            require(
                                c["design"]
                                == ("fresh_after_pilot" if fresh else "fixed_multinomial"),
                                "design",
                            )
                            per = cfg["pilot_per_column"]
                            paid = [int(r[f"n{j}"]) for j in range(4)]
                            require(
                                sum(paid) == cfg["budget"]
                                and int(r["paid_pilot"]) == 4 * per
                                and int(r["discarded"]) == 4 * per * fresh
                                and int(r["used"]) == sum(paid) - 4 * per * fresh
                                and [sum(col) + per * fresh for col in zip(*c["counts"]["cal"])]
                                == paid,
                                "budget",
                            )
                            if name.startswith("uniforme"):
                                require(paid == [cfg["budget"] // 4] * 4, "fixed allocation")
                            decision = checker["decide"](lo, hi, Fraction(t))
                            wrong = decision != "inconclusive" and (decision == "above") != (
                                v > Fraction(t)
                            )
                            require(
                                (
                                    str(lo),
                                    str(hi),
                                    float(hi - lo),
                                    decision,
                                    int(lo <= v <= hi),
                                    int(wrong),
                                )
                                == (
                                    r["lower"],
                                    r["upper"],
                                    float(r["width"]),
                                    r["decision"],
                                    int(r["covered"]),
                                    int(r["false_decision"]),
                                ),
                                "incorrect inference",
                            )
                            passed += 1
                        pairing(certs, chosen, cfg)
                        groups += 1
                    require(not proofs.read(1), "extra certificate")
        require(next(rows, None) is None, "extra row")
    print(
        json.dumps(
            dict(
                fully_verified=passed,
                failures=failures,
                paired_groups=groups,
                trials_sha256=hashlib.sha256((out / "trials.csv").read_bytes()).hexdigest(),
            )
        )
    )


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
