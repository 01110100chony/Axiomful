"""Import experimental logs through the public API and the inference CLI."""

import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from axiom.events import load_events, read_events
from axiom_portable import verify as v

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "events"
PLAN = EXAMPLE / "plan.json"
EVENTS = EXAMPLE / "events.csv"
COUNTS = json.loads((EXAMPLE / "counts.json").read_bytes())


def write_plan(tmp_path, **updates):
    plan = json.loads(PLAN.read_bytes())
    plan.update(updates)
    path = tmp_path / "plan.json"
    path.write_bytes(json.dumps(plan).encode())
    return path


def command(plan, events, out):
    return [
        sys.executable,
        "-m",
        "axiom.events",
        "--plan",
        str(plan),
        "--events",
        str(events),
        "--out",
        str(out),
    ]


def test_api_counts_mappings_and_hashes():
    counts, report = read_events(PLAN, EVENTS)
    assert counts == load_events(PLAN, EVENTS) == COUNTS
    assert v.dimensions(counts) == (3, 2)
    assert report == {
        "measured": ["high", "low", "unresolved"],
        "states": ["reference_a", "reference_b"],
        "plan_sha256": hashlib.sha256(PLAN.read_bytes()).hexdigest(),
        "events_sha256": hashlib.sha256(EVENTS.read_bytes()).hexdigest(),
    }


def test_cli_to_infer_and_no_overwrite(tmp_path):
    generated = tmp_path / "run" / "counts.json"
    invocation = command(PLAN, EVENTS, generated)
    run = subprocess.run(invocation, check=True, capture_output=True)
    assert json.loads(run.stdout) == read_events(PLAN, EVENTS)[1]
    baseline = generated.read_bytes()
    assert json.loads(baseline) == COUNTS
    assert baseline == (EXAMPLE / "counts.json").read_bytes()

    certificate = tmp_path / "run" / "certificate.json"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "axiom",
            "infer",
            str(generated),
            "--target",
            "0",
            "--out",
            str(certificate),
        ],
        check=True,
        capture_output=True,
    )
    proof = json.loads(certificate.read_bytes())
    assert proof["counts"] == COUNTS and v.inspect_proof(proof)["verified"]

    existing = subprocess.run(invocation, capture_output=True)
    assert existing.returncode == 2 and not existing.stdout
    assert generated.read_bytes() == baseline


def test_cli_existing_input_output_alias_and_bad_input(tmp_path):
    plan = write_plan(tmp_path)
    baseline = plan.read_bytes()
    alias = subprocess.run(command(plan, EVENTS, plan), capture_output=True)
    assert alias.returncode == 2 and not alias.stdout
    assert plan.read_bytes() == baseline

    broken = tmp_path / "broken.csv"
    broken.write_bytes(b"event,prepared,observed\n")
    dest = tmp_path / "new" / "counts.json"
    rejected = subprocess.run(command(plan, broken, dest), capture_output=True)
    assert rejected.returncode == 2 and not rejected.stdout
    assert not dest.parent.exists()


@pytest.mark.parametrize(
    "updates,reason",
    [
        ({"extra": 0}, "expected fields"),
        ({"measured": ["low"]}, "measured size"),
        ({"measured": list("ABCDEFGHI")}, "measured size"),
        ({"states": []}, "state size"),
        ({"states": "ab"}, "state size"),
        ({"measured": ["a", "a"]}, "duplicate measured"),
        ({"states": ["a", "a"]}, "duplicate state"),
        ({"states": ["", "a"]}, "state label"),
        ({"states": ["state\nzero", "a"]}, "state label"),
        ({"states": [" state", "a"]}, "state label"),
        ({"measured": ["bad ", "a"]}, "measured label"),
        ({"measured": ["é", "a"]}, "measured label"),
        ({"measured": ["\x7f", "a"]}, "measured label"),
        ({"measured": ["x" * 65, "a"]}, "measured label"),
        ({"states": [1, "a"]}, "state label"),
        ({"source_total": 0}, "source_total"),
        ({"source_total": v.MAX_COUNT + 1}, "source_total"),
        ({"source_total": True}, "source_total"),
        ({"source_total": "8"}, "source_total"),
        ({"source_total": 8.0}, "JSON integers"),
        ({"source_total": float("nan")}, "JSON integers"),
        ({"calibration_totals": [6]}, "calibration_totals length"),
        ({"calibration_totals": [6, 7, 8]}, "calibration_totals length"),
        ({"calibration_totals": [-1, 7]}, "calibration total"),
        ({"calibration_totals": [6, True]}, "calibration total"),
        ({"calibration_totals": [6, v.MAX_COUNT + 1]}, "calibration total"),
    ],
)
def test_plan_validation(tmp_path, updates, reason):
    with pytest.raises(ValueError, match=reason):
        load_events(write_plan(tmp_path, **updates), EVENTS)


def test_duplicate_keys_and_plan_size(tmp_path):
    plan = tmp_path / "plan.json"
    plan.write_bytes(
        PLAN.read_bytes().replace(b'"source_total": 8', b'"source_total": 8, "source_total": 8')
    )
    with pytest.raises(ValueError, match="duplicate key"):
        load_events(plan, EVENTS)
    plan.write_bytes(PLAN.read_bytes() + b" " * v.MAX_BYTES)
    with pytest.raises(ValueError, match="plan exceeds size limit"):
        load_events(plan, EVENTS)


def test_api_requires_paths():
    with pytest.raises(TypeError, match="pathlib.Path"):
        read_events(str(PLAN), EVENTS)


@pytest.mark.parametrize(
    "row,reason",
    [
        (b"", "missing event 21"),
        (b"20,,high\n", "event ID 21"),
        (b"22,,high\n", "event ID 21"),
        (b"021,,high\n", "event ID 21"),
        (b"+21,,high\n", "event ID 21"),
        (b"21,,high,extra\n", "three CSV fields"),
        (b"21,high\n", "three CSV fields"),
        (b"21,,\n", "unknown observed"),
        (b"21,,unknown\n", "unknown observed"),
        (b"21,unknown,high\n", "unknown prepared"),
        (b"21, ,high\n", "unknown prepared"),
        (b"21,,\xff\n", "invalid UTF-8"),
        (b'21,,"unclosed\n', "three CSV fields"),
        (b'21,,hi"gh\n', "three CSV fields"),
        (b'21,,"hi"gh\n', "three CSV fields"),
        (b'21,,"\nhigh"\n', "three CSV fields"),
        (b"21,reference_a,high\n", "stream total exceeded"),
        (b"21,reference_b,high\n", "stream total exceeded"),
        (b"21,," + b"a" * 300 + b"\n", "oversized row"),
        (b"21,,high\n\n", "extra rows"),
        (b"21,,high\n22,,low\n", "extra rows"),
    ],
)
def test_event_validation(tmp_path, row, reason):
    events = tmp_path / "events.csv"
    events.write_bytes(b"".join(EVENTS.read_bytes().splitlines(keepends=True)[:-1]) + row)
    with pytest.raises(ValueError, match=reason):
        load_events(PLAN, events)


@pytest.mark.parametrize(
    "header",
    [b"event,observed,prepared", b"event,event,observed", b"event,prepared,observed,comment"],
)
def test_exact_csv_header(tmp_path, header):
    events = tmp_path / "events.csv"
    events.write_bytes(EVENTS.read_bytes().replace(b"event,prepared,observed", header, 1))
    with pytest.raises(ValueError, match="header"):
        load_events(PLAN, events)


@pytest.mark.parametrize(
    "updates,reason",
    [
        ({"source_total": 9}, "missing event 22"),
        ({"source_total": 7}, "extra rows"),
        ({"calibration_totals": [5, 8]}, "stream total exceeded"),
        ({"calibration_totals": [7, 6]}, "stream total exceeded"),
    ],
)
def test_declared_totals(tmp_path, updates, reason):
    with pytest.raises(ValueError, match=reason):
        load_events(write_plan(tmp_path, **updates), EVENTS)


def test_quoted_labels_crlf_bom_and_no_final_newline(tmp_path):
    quote_heavy_label = '"' * 64
    plan = write_plan(
        tmp_path,
        measured=[quote_heavy_label, "a,b"],
        states=[quote_heavy_label, "wave 2"],
        source_total=1,
        calibration_totals=[1, 1],
    )
    events = tmp_path / "events.csv"
    with events.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerows(
            [
                ["event", "prepared", "observed"],
                [1, quote_heavy_label, quote_heavy_label],
                [2, "wave 2", "a,b"],
                [3, "", "a,b"],
            ]
        )
    events.write_bytes(events.read_bytes().removesuffix(b"\r\n"))
    counts, report = read_events(plan, events)
    assert counts == {"y": [0, 1], "cal": [[1, 0], [0, 1]]}
    assert report["measured"] == [quote_heavy_label, "a,b"]
    assert report["events_sha256"] == hashlib.sha256(events.read_bytes()).hexdigest()


def test_full_axiom_event_budget(tmp_path):
    labels = list("ABCDEFGH")
    plan = write_plan(
        tmp_path,
        measured=labels,
        states=labels,
        source_total=v.MAX_COUNT,
        calibration_totals=[v.MAX_COUNT] * len(labels),
    )
    events = tmp_path / "events.csv"
    with events.open("w", newline="", encoding="utf8") as stream:
        stream.write("event,prepared,observed\n")
        for i, prepared in enumerate(["", *labels]):
            for event in range(i * v.MAX_COUNT + 1, (i + 1) * v.MAX_COUNT + 1):
                stream.write(f"{event},{prepared},{prepared or labels[-1]}\n")
    counts = load_events(plan, events)
    assert counts["y"] == [0] * 7 + [v.MAX_COUNT]
    assert counts["cal"] == [
        [v.MAX_COUNT if row == col else 0 for col in range(8)] for row in range(8)
    ]
