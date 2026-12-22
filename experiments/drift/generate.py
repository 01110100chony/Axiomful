"""Enumerate every count used by the public policy. No latent probabilities enter the fits."""

import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

from axiom.adaptive import finish, plan
from axiom.lp import InferenceError
from axiom_portable.verify import inspect_proof

HERE = Path(__file__).resolve().parent
PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())


def protocol_hash():
    return hashlib.sha256(
        b"".join(
            (HERE / name).read_bytes().replace(b"\r\n", b"\n")
            for name in ["PROTOCOL.md", "protocol.json"]
        )
    ).hexdigest()


def baseline(design, k):
    n, h = design["main"], design["per_state"]
    counts = {"y": [k, n - k], "cal": [[h, 0], [0, h]]}
    settings = {
        key: PROTOCOL[key]
        for key in [
            "target",
            "threshold",
            "alpha",
            "policy",
            "protection",
            "region",
            "calibration_cost",
        ]
    }
    locked = plan(counts, budget=design["budget"], **settings)
    summary = inspect_proof(locked, counts=counts, threshold=settings["threshold"])
    return locked, summary


def terminal(locked, k):
    request = locked["request"]
    if request["action"] == "measure":
        inc = {"y": [k, request["main_draws"] - k]}
    else:
        h = request["per_state"]
        inc = {"cal": [[h, 0], [0, h]]}
    data, _ = finish(locked, inc)
    info = inspect_proof(data, pinned=locked, initial=locked["initial"]["counts"], increment=inc)
    return info


def interval(info):
    lo, hi = info["lower"], info["upper"]
    if not (0 <= F(lo) <= F(hi) <= 1 and info["verified"] and info["stage"] == "complete"):
        raise ValueError("invalid terminal report")
    return [lo, hi]


def generate(design):
    n, b = design["main"], design["budget"]
    actions, direct, pooled, errors = [], {}, {}, []
    for k in range(n + 1):
        try:
            locked, info = baseline(design, k)
        except (InferenceError, ValueError) as exc:
            actions.append("failure")
            errors.append(["initial", k, str(exc)])
            continue
        action = locked["request"]["action"]
        actions.append(action)
        if action == "measure":
            for pooled_count in range(k, k + b + 1):
                if str(pooled_count) in pooled:
                    continue
                try:
                    pooled[str(pooled_count)] = interval(terminal(locked, pooled_count - k))
                except (InferenceError, ValueError) as exc:
                    pooled[str(pooled_count)] = None
                    errors.append(["measure", pooled_count, str(exc)])
        elif action == "calibrate":
            try:
                direct[str(k)] = interval(terminal(locked, None))
            except (InferenceError, ValueError) as exc:
                direct[str(k)] = None
                errors.append(["calibrate", k, str(exc)])
        elif action in ("stop", "refine"):
            direct[str(k)] = interval(info)
        else:
            raise ValueError("unknown action")
        if k % 256 == 0:
            print(design["id"], k, len(pooled), len(errors), flush=True)
    print(design["id"], Counter(actions), "failures", len(errors), flush=True)
    return dict(
        design=design,
        protocol=protocol_hash(),
        actions=actions,
        direct=direct,
        pooled=pooled,
        errors=errors,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--design", choices=[d["id"] for d in PROTOCOL["designs"]])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for d in PROTOCOL["designs"]:
        if args.design and d["id"] != args.design:
            continue
        dest = args.out / (d["id"] + ".json")
        if dest.exists():
            raise FileExistsError(dest)
        obj = generate(d)
        with dest.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
