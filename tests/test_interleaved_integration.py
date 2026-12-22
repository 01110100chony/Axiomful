"""Send synthetic instrument records from the study through the released software."""

import csv
from fractions import Fraction

import numpy as np
import pytest

from axiom.interleaved import certify
from axiom_portable import interleaved as verifier
from experiments.interleaved import design
from experiments.interleaved.audit import event_trace


@pytest.mark.parametrize(
    "index,profile",
    list(enumerate(design.profiles())),
    ids=lambda x: x["id"] if isinstance(x, dict) else str(x),
)
def test_study_instrument_to_certificate(tmp_path, index, profile):
    assert tuple(verifier.TOTALS) == design.ROLES
    assert list(verifier.TOTALS.values()) == design.TOTALS.tolist()
    plan, log = tmp_path / "plan.csv", tmp_path / "observed.csv"
    counts = dict.fromkeys(design.ROLES, 0)
    totals = counts.copy()
    with plan.open("w", newline="") as f, log.open("w", newline="") as g:
        private, public = csv.writer(f, lineterminator="\n"), csv.writer(g, lineterminator="\n")
        private.writerow(verifier.PLAN_HEADER)
        public.writerow(verifier.OBSERVED_HEADER)
        for i, e in enumerate(event_trace(profile, index), 1):
            private.writerow([i, e.role, e.precursor])
            if not e.retained:
                continue
            totals[e.role] += 1
            counts[e.role] += int(e.readout == (e.tag if e.tag is not None else 0))
            # Encode only recorded events. The controller never reports latent route bits.
            start = 6 * i
            forced = e.role == "P"
            action = "force" if forced else ("ordinary" if e.tag is None else "probe")
            public.writerow(
                [
                    i,
                    verifier.visible_role(e.precursor),
                    start,
                    start + 1,
                    start + 2,
                    action,
                    start + 3 if forced else "",
                    start + 4 if e.tag is not None else "",
                    e.tag,
                    start + 5,
                    e.readout,
                ]
            )
    hits = np.array([list(counts.values())])
    sizes = np.array([list(totals.values())])
    expected = design.evaluate(hits, sizes, 50, design.MIXED)[0]
    if profile["id"] == "suppression":
        assert expected[design.STATUS] == design.REJECTED
        with pytest.raises(ValueError, match="invalid observed row"):
            certify(plan, log, assume_commitment=True)
        return
    proof, default = certify(plan, log)
    assert default["status"] == "commitment_required" and default["interval"] is None
    assert proof["counts"] + proof["matches"] == hits[0].tolist()
    report = verifier.inspect(proof, plan, log, assume_commitment=True)
    assert expected[design.STATUS] == design.ANALYZED
    assert Fraction(report["conditional_cap"]) * 1000 == expected[design.CAP]
    assert (
        report["decision"]
        == {-1: "at_or_below", 0: "inconclusive", 1: "above"}[expected[design.DECISION]]
    )
    endpoints = report["interval"]
    assert (endpoints is None) == bool(expected[design.EMPTY])
    missed = endpoints is None or not Fraction(endpoints[0]) <= Fraction(1, 2) <= Fraction(
        endpoints[1]
    )
    assert missed == bool(expected[design.MISS])
