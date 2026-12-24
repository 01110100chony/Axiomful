"""Import a fixed experimental event log as AXIOM source and calibration counts."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

from axiom_portable import verify as core

MAX_LABEL_LENGTH = 64
MAX_EVENTS = (core.MAX_DIM + 1) * core.MAX_COUNT
# Decimal event ID, optional quotes, two possibly escaped labels, commas and CRLF.
MAX_ROW_BYTES = len(str(MAX_EVENTS)) + 2 * (2 * MAX_LABEL_LENGTH + 2) + 6
HEADER = ["event", "prepared", "observed"]
LABEL = re.compile(r"[!-~](?:[ -~]*[!-~])?")
CSV_FIELD = r'(?:[^",\r\n]*|"(?:[^"\r\n]|"")*")'
CSV_RECORD = re.compile(",".join([CSV_FIELD] * len(HEADER)))


def _labels(values, name):
    core.require(type(values) is list and 2 <= len(values) <= core.MAX_DIM, f"invalid {name} size")
    core.require(
        all(
            type(value) is str and len(value) <= MAX_LABEL_LENGTH and LABEL.fullmatch(value)
            for value in values
        ),
        f"invalid {name} label",
    )
    core.require(len(set(values)) == len(values), f"duplicate {name} label")
    return values


def _plan(path):
    with path.open("rb") as stream:
        raw = stream.read(core.MAX_BYTES + 1)
    core.require(len(raw) <= core.MAX_BYTES, "plan exceeds size limit")
    plan = json.loads(
        raw.decode("utf8"),
        object_pairs_hook=core.unique,
        parse_float=core.invalid_number,
        parse_constant=core.invalid_number,
    )
    core.fields(plan, "measured states source_total calibration_totals")
    measured = _labels(plan["measured"], "measured")
    states = _labels(plan["states"], "state")
    source = core.integer(plan["source_total"], core.MAX_COUNT, "source_total", 1)
    calibration = core.vector(plan["calibration_totals"], len(states), "calibration_totals")
    totals = [core.integer(value, core.MAX_COUNT, "calibration total", 1) for value in calibration]
    return measured, states, [*totals, source], hashlib.sha256(raw).hexdigest()


def _record(stream, digest, event):
    place = f"event {event}" if event else "CSV header"
    raw = stream.readline(MAX_ROW_BYTES + 1)
    core.require(raw, f"missing {place}")
    core.require(len(raw) <= MAX_ROW_BYTES, f"oversized row at {place}")
    digest.update(raw)
    try:
        line = raw.decode("utf8" if event else "utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(f"invalid UTF-8 at {place}") from None
    if line.endswith("\n"):
        line = line[:-1].removesuffix("\r")
    # csv.reader accepts some stray quotes in bare fields even in strict mode.
    core.require(CSV_RECORD.fullmatch(line), f"expected three CSV fields at {place}")
    return next(csv.reader([line], strict=True))


def read_events(plan: Path, events: Path) -> tuple[dict, dict]:
    """Return exact counts and ordered label mappings with hashes of the input bytes."""
    if not isinstance(plan, Path) or not isinstance(events, Path):
        raise TypeError("plan and events must be pathlib.Path objects")
    measured, states, remaining, plan_sha256 = _plan(plan)
    outcome_index = {label: index for index, label in enumerate(measured)}
    prepared_index = {label: index for index, label in enumerate([*states, ""])}
    # The accumulator puts the source in its last column.
    table = [[0] * len(remaining) for _ in measured]
    digest = hashlib.sha256()
    with events.open("rb") as stream:
        core.require(_record(stream, digest, 0) == HEADER, "invalid CSV header")
        for event in range(1, sum(remaining) + 1):
            number, prepared, observed = _record(stream, digest, event)
            core.require(number == str(event), f"expected consecutive event ID {event}")
            row = outcome_index.get(observed)
            col = prepared_index.get(prepared)
            core.require(row is not None, f"unknown observed label at event {event}")
            core.require(col is not None, f"unknown prepared state at event {event}")
            core.require(remaining[col] > 0, f"stream total exceeded at event {event}")
            table[row][col] += 1
            remaining[col] -= 1
        core.require(not stream.read(1), "extra rows after the planned event total")

    counts = {"y": [row[-1] for row in table], "cal": [row[:-1] for row in table]}
    core.dimensions(counts)
    return counts, dict(
        states=states,
        measured=measured,
        plan_sha256=plan_sha256,
        events_sha256=digest.hexdigest(),
    )


def load_events(plan: Path, events: Path) -> dict:
    """Return the counts object accepted by axiom infer."""
    counts, _ = read_events(plan, events)
    return counts


def commands(parser):
    for name in ("plan", "events", "out"):
        parser.add_argument("--" + name, type=Path, required=True)


def execute(args):
    counts, report = read_events(args.plan, args.events)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf8", newline="\n") as output:
        output.write(json.dumps(counts, indent=2) + "\n")
    print(json.dumps(report, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands(parser)
    try:
        execute(parser.parse_args())
    except (OSError, ValueError, csv.Error, RecursionError) as exc:
        print(f"input/output error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
