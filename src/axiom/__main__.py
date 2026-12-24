import argparse
import json
from pathlib import Path
import sys

from axiom_portable import guard, selective, verification
from axiom_portable.verify import POLICIES, inspect_proof, load
from .adaptive import finish, plan
from . import analysis, sizing
from .certificate import infer
from .legacy import adapt
from .lp import InferenceError


def main():
    parser = argparse.ArgumentParser(prog="axiom")
    subs = parser.add_subparsers(dest="action", required=True)
    analysis.add_commands(subs)
    guard.commands(subs.add_parser("guard", help="audit drift and request fresh controls"))
    verification.commands(subs.add_parser("verification", help="audit ordinary acquisition events"))
    selective.commands(subs.add_parser("selective", help="certify or apply a selective risk rule"))
    size = subs.add_parser("size-selective", help="compare selective designs before sampling")
    size.add_argument("plan", type=Path)
    size.add_argument(
        "--errors", type=int, help="validation failures per direction, including unresolved"
    )
    p = subs.add_parser("infer")
    planner = subs.add_parser("plan", help="stop, refine locally or choose one additional block")
    planner.add_argument("--threshold", required=True)
    planner.add_argument("--budget", type=int, required=True)
    planner.add_argument(
        "--calibration-cost",
        type=lambda s: s if "/" in s else int(s),
        default=1,
        help="integer or reduced fraction such as 4/3 for symmetric full-spend triage",
    )
    planner.add_argument(
        "--policy",
        choices=tuple(POLICIES),
        default="sensitivity",
        help="adjusted is experimental and requires cross with equal block spending",
    )
    planner.add_argument(
        "--calibration-cap",
        type=int,
        help="spending limit for calibration under resolution or triage",
    )
    planner.add_argument(
        "--protection",
        choices=("symmetric", "weighted"),
        default="symmetric",
        help="precommit before observing counts. Weighted is experimental and can lose power at unequal costs",
    )
    for sub in (p, planner):
        sub.add_argument("--target", type=int, required=True)
        sub.add_argument("--alpha", default="0.05")
        sub.add_argument(
            "--region",
            choices=("uniform", "focus", "cross", "binary")
            if sub is p
            else ("uniform", "focus", "cross"),
            default=None if sub is p else "uniform",
            help=(
                "fixed 2x2 defaults to exact binary, other shapes to uniform. Precommit before sampling"
                if sub is p
                else "precommit before sampling. Cross requires independent streams. Use triage or adjusted for adaptive plans"
            ),
        )
        sub.add_argument(
            "--focus-row", type=int, help="predeclared measured row for the focus region"
        )
    terminal = subs.add_parser("finish", help="append only the requested increment")
    p.add_argument("--precision", type=int, choices=(32, 64), default=32)
    for sub in (p, planner, terminal, subs.add_parser("import-legacy")):
        sub.add_argument("input", type=Path)
        sub.add_argument("--out", type=Path, required=True)
    terminal.add_argument("increment", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "verification":
            verification.execute(args)
            return 0
        if args.action == "guard":
            guard.execute(args)
            return 0
        if args.action == "size-selective":
            print(json.dumps(sizing.size(load(args.plan), args.errors)))
            return 0
        if args.action == "selective":
            selective.execute(args)
            return 0
        if args.action in ("analyze", "check"):
            analysis.execute(args)
            return 0
        data = load(args.input)
        if args.action == "infer":
            cert, _ = infer(
                data,
                args.target,
                args.alpha,
                precision=args.precision,
                region=args.region,
                focus_row=args.focus_row,
            )
        elif args.action == "plan":
            cert = plan(
                data,
                args.target,
                args.threshold,
                args.budget,
                calibration_cost=args.calibration_cost,
                protection=args.protection,
                policy=args.policy,
                calibration_cap=args.calibration_cap,
                alpha=args.alpha,
                region=args.region,
                focus_row=args.focus_row,
            )
        elif args.action == "finish":
            cert, _ = finish(data, load(args.increment))
        else:
            cert, _ = adapt(data)
        report = inspect_proof(cert)
        if args.input.resolve() == args.out.resolve():
            raise ValueError("input and output must differ")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(cert, indent=2) + "\n"
        with args.out.open("x", encoding="utf8") as f:
            f.write(payload)
        print(json.dumps(dict(report, path=str(args.out))))
    except InferenceError as e:
        print(f"inference failed: {e}", file=sys.stderr)
        return 3
    except (OSError, ValueError, RecursionError) as e:
        print(f"input/output error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
