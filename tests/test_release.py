"""Cross-component tests for the synthetic release candidate."""

from fractions import Fraction as F
from math import comb
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]


def test_shared_route_is_not_binomial():
    diagnostic = runpy.run_path(str(ROOT / "scripts/check_route_dependence.py"))
    iid, shared = diagnostic["compare"]()
    assert F(1, 10**6) < iid < F(11, 10**7)
    assert F(4969, 10000) < shared < F(497, 1000)


def test_hidden_permutation_does_not_make_slots_independent():
    # Conditioning on either member of the C/TC pair.
    p = F(comb(735, 319), comb(736, 320))
    assert p == F(320, 736)
    assert F(comb(734, 318), comb(736, 320)) < p**2


def test_exact_early_cue_grid_against_paired_study():
    diagnostic = runpy.run_path(str(ROOT / "scripts/check_early_cues.py"))
    risks = diagnostic["compare"]()
    assert risks[0] == 0
    assert max(risks[:30]) < F(1, 20) < risks[30]
    assert F(7129, 10000) < risks[50] < F(713, 1000)
    assert F(963, 1000) < risks[100] < F(964, 1000)


def test_versions_and_formal_audit():
    release = runpy.run_path(str(ROOT / "scripts/verify_release.py"))
    version, count = release["metadata"]()
    assert version and count >= 436
