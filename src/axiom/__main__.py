"""One command for fixed analyses, portable verification and experimental designs."""

import argparse
import csv
from importlib.metadata import version
import json
from pathlib import Path
import sys

from axiom_portable import guard, selective, verification, verify
from axiom_portable.verify import POLICIES, inspect_proof, load
from . import analysis, events, interleaved, sizing
from .errors import InferenceError


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        # An abbreviated flag must not count as asserting a physical premise.
        super().__init__(*args, allow_abbrev=False, **kwargs)


def demo(directory):
    """Exercise the installed numerical backend without any external fixtures."""
    from .certificate import infer

    counts = {
        "y": [7716, 1108, 1218, 6342],
        "cal": [[1937, 240, 164, 16], [72, 1759, 2, 161], [39, 4, 1837, 205], [0, 45, 45, 1666]],
    }
    proof, _ = infer(counts, 3)
    report = inspect_proof(proof, counts=counts, threshold="0.45")
    report.update(example="synthetic", model_verified=False)
    if directory is not None:
        analysis.save(
            directory, {"counts.json": counts, "certificate.json": proof, "report.json": report}
        )
    print(json.dumps(report))


def main():
    parser = Parser(
        prog="axiom",
        description="Bound a state probability under finite calibration and verify the result.",
        epilog="Start with axiom demo --out sample. For counts use infer then verify. For events use analyze then check.",
    )
    parser.add_argument(
        "--version", action="version", version="%(prog)s " + version("axiom-inference")
    )
    subs = parser.add_subparsers(dest="action", required=True, metavar="COMMAND")
    example = subs.add_parser("demo", help="run the synthetic example without external files")
    example.add_argument(
        "--out", type=Path, help="write counts, certificate and report to a new directory"
    )
    p = subs.add_parser("infer", help="issue a certificate from counts")
    p.add_argument(
        "--threshold", help="also report whether the target probability strictly exceeds this value"
    )
    verify.commands(
        subs.add_parser(
            "verify", help="verify a certificate, counts and optional question without a solver"
        )
    )
    analysis.add_commands(subs)
    events.commands(subs.add_parser("events", help="convert a planned CSV log into counts"))
    guard.commands(subs.add_parser("guard", help="audit drift and request fresh controls"))
    verification.commands(subs.add_parser("verification", help="audit ordinary acquisition events"))
    selective.commands(subs.add_parser("selective", help="certify or apply a selective risk rule"))
    size = subs.add_parser("size-selective", help="compare selective designs before sampling")
    size.add_argument("plan", type=Path)
    size.add_argument(
        "--errors", type=int, help="validation failures per direction, including unresolved"
    )
    interleaved.commands(
        subs.add_parser("interleaved", help="schedule or audit the masked-control experiment")
    )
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
    for sub in (
        p,
        planner,
        terminal,
        subs.add_parser("import-legacy", help="convert a historical pilot proof"),
    ):
        sub.add_argument("input", type=Path)
        sub.add_argument("--out", type=Path, required=True)
    terminal.add_argument("increment", type=Path)
    args = parser.parse_args()
    try:
        runners = {
            "verification": verification.execute,
            "guard": guard.execute,
            "selective": selective.execute,
            "verify": verify.execute,
            "events": events.execute,
            "interleaved": interleaved.execute,
            "analyze": analysis.execute,
            "check": analysis.execute,
        }
        if args.action in runners:
            runners[args.action](args)
            return 0
        if args.action == "demo":
            demo(args.out)
            return 0
        if args.action == "size-selective":
            print(json.dumps(sizing.size(load(args.plan), args.errors)))
            return 0
        data = load(args.input)
        if args.action == "infer":
            from .certificate import infer

            if args.threshold is not None:
                verify.decimal(args.threshold)
            cert, _ = infer(
                data,
                args.target,
                args.alpha,
                precision=args.precision,
                region=args.region,
                focus_row=args.focus_row,
            )
        elif args.action == "plan":
            from .adaptive import plan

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
            from .adaptive import finish

            cert, _ = finish(data, load(args.increment))
        else:
            from .legacy import adapt

            cert, _ = adapt(data)
        if args.action == "infer":
            report = inspect_proof(cert, counts=data, threshold=args.threshold)
        else:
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
    except (OSError, ValueError, csv.Error, RecursionError) as e:
        print(f"input/output error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
