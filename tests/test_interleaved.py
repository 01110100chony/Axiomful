"""Interleaved scheduling, conditional reporting, and evidence rejection."""

from collections import Counter
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from axiom.interleaved import certify, schedule
from axiom_portable import interleaved as v

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "interleaved"


def example(case="down"):
    folder = EXAMPLES / case
    proof = json.loads((folder / "proof.json").read_bytes())
    return proof, folder / "plan.csv", folder / "observed.csv"


def rows(path):
    with path.open(newline="", encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def rewrite(path, header, records, proof, index):
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=header, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    proof["sha256"][index] = hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    "case,decision,truth", [("down", "at_or_below", "0.35"), ("silent", "above", "0.50")]
)
def test_proof_issue_and_conditional_decisions(case, decision, truth):
    saved, plan, observed = example(case)
    proof, default = certify(plan, observed)
    assert proof == saved
    assert default["verified"] and default["recorded_order_verified"]
    assert default["status"] == "commitment_required"
    assert default["decision"] == "inconclusive" and default["interval"] is None
    assert all(not default[f"{name}_verified"] for name in ("commitment", "model", "randomization"))
    assert default["observations"] == 5120 and default["challenge_observations"] == 960
    assert default["conditional_cap_error_limit"] == "1/100"
    assert default["conditional_joint_error_limit"] == "1/20"
    assert "commitment_assumed" not in proof

    conditional = v.inspect(saved, plan, observed, assume_commitment=True)
    left, right = map(Fraction, conditional["interval"])
    assert conditional["decision"] == decision and conditional["status"] == "conditional"
    assert conditional["conditional_cap"] == default["conditional_cap"]
    assert (left <= Fraction(truth) <= right) == (case == "down")


def test_incompatible_and_full_cap_paths(tmp_path):
    # Swap readout to one for every Q, A, B, C and D except both hidden roles.
    proof, plan, observed = example()
    records = rows(observed)
    for slot, row in zip(rows(plan), records, strict=True):
        role = slot["role"]
        if role in v.SOURCE_ROLES:
            row["readout"] = "0" if role in ("C", "D") else "1"
        elif role == "P":
            row["readout"] = str(1 - int(row["tag"]))
    changed = tmp_path / "observed.csv"
    rewrite(changed, v.OBSERVED_HEADER, records, proof, 1)
    issued, report = certify(plan, changed, assume_commitment=True)
    assert issued["counts"] == [0, 0, 0, 416, 416]
    assert report["conditional_cap"] == "1" and report["tag_informative"] is False
    assert report["status"] == "incompatible"
    assert report["decision"] == "inconclusive" and report["interval"] is None


def test_missing_mask_directory_leaves_private_path_unused(tmp_path):
    plan, view = tmp_path / "plan.csv", tmp_path / "new" / "view.csv"
    with pytest.raises(ValueError, match="directories"):
        schedule(plan, view)
    assert not plan.exists() and not view.exists()
    view.parent.mkdir()
    schedule(plan, view)
    assert plan.stat().st_size and view.stat().st_size


def test_production_schedule_and_mask(tmp_path):
    plan, view = (tmp_path / name for name in ("plan.csv", "view.csv"))
    schedule(plan, view)
    private, masked = rows(plan), rows(view)
    assert Counter(slot["role"] for slot in private) == v.TOTALS
    for event, (slot, public) in enumerate(zip(private, masked, strict=True), 1):
        assert slot["event"] == public["event"] == str(event)
        role, precursor = slot["role"], slot["precursor"]
        assert precursor in v.PRECURSORS[role]
        assert public == {"event": str(event), "visible_role": v.visible_role(precursor)}
    assert Counter(rec["visible_role"] for rec in masked) == {"A": 416, "B": 416, "Q": 4288}
    assert view.read_bytes().splitlines()[0] == b"event,visible_role"
    with pytest.raises(ValueError, match="distinct unused"):
        schedule(plan, tmp_path / "new.csv")
    with pytest.raises(ValueError, match="distinct unused"):
        schedule(tmp_path / "same.csv", tmp_path / "same.csv")
    assert not (tmp_path / "new.csv").exists()


def test_isolated_cli_without_installation(tmp_path):
    proof, plan, observed = example()
    for name in ("interleaved", "challenge", "recognition", "blind", "temporal", "verify"):
        shutil.copy(ROOT / "standalone" / (name + ".py"), tmp_path)
    cmd = [
        sys.executable,
        "-I",
        "-S",
        "interleaved.py",
        str(plan.with_name("proof.json")),
        "--plan",
        str(plan),
        "--observed",
        str(observed),
    ]
    for flag in ([], ["--assume-commitment"]):
        result = json.loads(subprocess.check_output(cmd + flag, cwd=tmp_path))
        assert result == v.inspect(proof, plan, observed, assume_commitment=bool(flag))

    bad = tmp_path / "observed.csv"
    bad.write_bytes(observed.read_bytes()[:-10])
    cmd[-1] = str(bad)
    failed = subprocess.run(cmd + ["--assume-commitment"], cwd=tmp_path, capture_output=True)
    assert failed.returncode == 2
    report = json.loads(failed.stdout)
    assert report["status"] == "rejected" and report["verified"] is False
    assert report["interval"] is report["conditional_cap"] is None
    assert report["decision"] == "inconclusive"


@pytest.mark.parametrize(
    "role,field,value,reason",
    [
        ("TC", "visible_role", "TC", "masked role"),
        ("P", "visible_role", "A", "masked role"),
        ("C", "visible_role", "C", "masked role"),
        ("A", "visible_role", "Q", "masked role"),
        ("D", "intervention", "probe", "ordinary event"),
        ("C", "tag", "0", "ordinary event"),
        ("TC", "tag", "", "invalid tag"),
        ("TD", "tag", "2", "invalid tag"),
        ("P", "tag_seq", "", "invalid tag"),
        ("P", "commit_seq", "", "invalid sequence"),
        ("TC", "reveal_seq", "commit_seq", "invalid order"),
        ("TC", "tag_seq", "prepare_seq", "tag order"),
        ("TC", "tag_seq", "commit_seq", "tag order"),
        ("TC", "tag_seq", "readout_seq", "tag order"),
        ("TC", "force_seq", "tag_seq", "force marker"),
        ("P", "intervention", "probe", "invalid tag"),
        ("P", "force_seq", "", "force marker"),
        ("P", "force_seq", "commit_seq", "force order"),
        ("P", "force_seq", "readout_seq", "force order"),
        ("P", "force_seq", "tag_seq", "tag order"),
        ("Q", "readout_seq", "reveal_seq", "invalid order"),
        ("Q", "readout", "", "invalid readout"),
        ("TD", "prepare_seq", "1", "invalid order"),
        ("Q", "readout_seq", "9223372036854775808", "out of range"),
        ("Q", "commit_seq", "01", "invalid sequence"),
    ],
)
def test_bad_log_rejected_even_with_updated_binding(tmp_path, role, field, value, reason):
    proof, plan, observed = example()
    records = rows(observed)
    i = next(i for i, slot in enumerate(rows(plan)) if slot["role"] == role)
    row = records[i]
    row[field] = row.get(value, value)
    changed = tmp_path / "observed.csv"
    rewrite(changed, v.OBSERVED_HEADER, records, proof, 1)
    with pytest.raises(ValueError, match=reason):
        v.inspect(proof, plan, changed, assume_commitment=True)


@pytest.mark.parametrize(
    "action,reason",
    [("omitted", "row"), ("duplicate", "row"), ("appended", "extra"), ("swapped", "row")],
)
@pytest.mark.parametrize("index", [0, 1])
def test_complete_event_sequence(tmp_path, action, reason, index):
    proof, plan, observed = example()
    paths = [plan, observed]
    records = rows(paths[index])
    if action == "omitted":
        records.pop(99)
    elif action == "duplicate":
        records[99] = records[98].copy()
    elif action == "appended":
        records.append(records[-1].copy())
    else:
        records[98], records[99] = records[99], records[98]
    paths[index] = tmp_path / "changed.csv"
    rewrite(paths[index], list(records[0]), records, proof, index)
    with pytest.raises(ValueError, match=reason):
        v.inspect(proof, *paths)


@pytest.mark.parametrize(
    "role,change,reason",
    [
        ("TC", {"precursor": "D"}, "precursor"),
        ("P", {"precursor": "P"}, "precursor"),
        ("Q", {"role": "C", "precursor": "C"}, "role totals"),
    ],
)
def test_private_role_contract(tmp_path, role, change, reason):
    proof, plan, observed = example()
    private = rows(plan)
    next(slot for slot in private if slot["role"] == role).update(change)
    changed = tmp_path / "plan.csv"
    rewrite(changed, v.PLAN_HEADER, private, proof, 0)
    with pytest.raises(ValueError, match=reason):
        v.inspect(proof, changed, observed)


@pytest.mark.parametrize("index", [0, 1])
def test_raw_bindings_and_size_limit(tmp_path, index):
    proof, plan, observed = example()
    paths = [plan, observed]
    original = paths[index].read_bytes()
    paths[index] = tmp_path / "changed.csv"
    paths[index].write_bytes(original.replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="mismatched sha256"):
        v.inspect(proof, *paths)
    paths[index].write_bytes(b" " * (256 * 1024 + 1))
    with pytest.raises(ValueError, match="size limit"):
        v.inspect(proof, *paths)


@pytest.mark.parametrize(
    "field,value,reason",
    [
        ("version", "axiom/challenge-1", "mismatched version"),
        ("per_role", 320.0, "fixed per_role"),
        ("counts", [0] * 5, "mismatched counts"),
        ("matches", [0] * 3, "mismatched matches"),
        ("sha256", ["a", "b"], "mismatched sha256"),
        ("bands", [[0, 0]] * 5, "too narrow"),
        ("tag_limits", [v.G, v.G, v.G], "one-sided tag bound"),
        ("tag_limits", [0, v.G, 0], "one-sided tag bound"),
        ("tag_limits", [v.G, 0, 0], "one-sided tag bound"),
        ("tag_limits", [v.G, v.G, True], "tag endpoint"),
        ("assume_commitment", True, "expected fields"),
    ],
)
def test_forged_proof(field, value, reason):
    proof, plan, observed = example()
    proof[field] = value
    with pytest.raises(ValueError, match=reason):
        v.inspect(proof, plan, observed)


def test_requires_boolean_assumption():
    with pytest.raises(ValueError, match="invalid commitment assumption"):
        v.inspect(*example(), assume_commitment="true")


def test_log_permits_private_tag_after_commitment_and_before_reveal(tmp_path):
    proof, plan, observed = example()
    records = rows(observed)
    i = next(i for i, slot in enumerate(rows(plan)) if slot["role"] == "P")
    row = records[i]
    row["tag_seq"], row["reveal_seq"], row["force_seq"] = (
        row["reveal_seq"],
        row["force_seq"],
        row["tag_seq"],
    )
    changed = tmp_path / "observed.csv"
    rewrite(changed, v.OBSERVED_HEADER, records, proof, 1)
    assert v.inspect(proof, plan, changed)["recorded_order_verified"]


def test_deterministic_fixtures_regenerate():
    subprocess.run([sys.executable, str(EXAMPLES / "reproduce.py")], cwd=ROOT, check=True)
