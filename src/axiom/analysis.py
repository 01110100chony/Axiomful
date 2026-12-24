"""A fixed-sample analysis tied to the operator's labels and original records."""

from fractions import Fraction
import json
from pathlib import Path

from axiom_portable.verify import BINARY, decimal, digest, inspect_proof, load
from .events import read_events


def add_commands(subs):
    for name, help_text in [
        ("analyze", "infer a labelled state from a fixed event log"),
        ("check", "check a saved analysis against the original log and question"),
    ]:
        sub = subs.add_parser(name, help=help_text)
        sub.add_argument("plan", type=Path, help="declared label order and sample sizes")
        sub.add_argument("--events", required=True, type=Path)
        sub.add_argument("--state", required=True, help="true state label in the plan")
        sub.add_argument("--threshold", required=True, help="strict probability threshold")
        sub.add_argument(
            "--region",
            choices=("uniform", "binary"),
            help="predeclare a method or pin it on replay",
        )
        sub.add_argument("--alpha", default="0.05", help="predeclared risk allowance")
        if name == "analyze":
            sub.add_argument("--out", type=Path, required=True, help="new output directory")
        else:
            sub.add_argument(
                "--from", dest="saved", type=Path, required=True, help="analysis directory"
            )


def analyze(plan, events, state, threshold, alpha="0.05", *, saved=None, region=None):
    """Return verified artifacts. In replay mode the optimizer is never called."""
    if region not in (None, "binary", "uniform"):
        raise ValueError("unsupported analysis region")
    decimal(threshold)
    a = decimal(alpha)
    if not Fraction(1, 10**9) <= a < 1 or a.denominator > 2**128:
        raise ValueError("invalid analysis alpha")
    counts, source = read_events(plan, events)
    if state not in source["states"]:
        raise ValueError("unknown state label")
    target = source["states"].index(state)
    if saved is None:
        from .certificate import infer

        cert, _ = infer(counts, target, alpha, region=region)
    else:
        if digest(load(saved / "counts.json")) != digest(counts):
            raise ValueError("saved counts differ from events")
        cert = load(saved / "certificate.json")
        if type(cert) is not dict or cert.get("version") not in ("axiom/1", BINARY):
            raise ValueError("expected a uniform or binary fixed-sample certificate")
    method = "binary" if cert["version"] == BINARY else "uniform"
    if region is not None and method != region:
        raise ValueError("certificate method differs from the specified region")
    report = inspect_proof(cert, counts=counts, threshold=threshold)
    if (
        report["design"] != "fixed_multinomial"
        or report["target"] != target
        or report["alpha"] != list(a.as_integer_ratio())
    ):
        raise ValueError("certificate does not answer the specified question")
    report.update(
        state=state,
        states=source["states"],
        measured=source["measured"],
        plan_sha256=source["plan_sha256"],
        events_sha256=source["events_sha256"],
        certificate_sha256=digest(cert),
        model_verified=False,
    )
    if saved is not None and digest(load(saved / "report.json")) != digest(report):
        raise ValueError("saved report differs from the verified analysis")
    return {"counts.json": counts, "certificate.json": cert, "report.json": report}


def save(directory, files):
    """Only a completed export with the report written last can pass a replay."""
    directory.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        with (directory / name).open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(data, indent=2) + "\n")


def execute(args):
    if args.action == "analyze" and args.out.exists():
        raise ValueError("analysis destination already exists")
    files = analyze(
        args.plan,
        args.events,
        args.state,
        args.threshold,
        args.alpha,
        saved=getattr(args, "saved", None),
        region=args.region,
    )
    if args.action == "analyze":
        save(args.out, files)
    print(json.dumps(files["report.json"]))
