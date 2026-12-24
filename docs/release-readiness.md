# Research readiness

## Intended users and scope

The target is a reproducible analysis that another numerical researcher can install, inspect and falsify without access to our development tree. Supported demonstrations use Python 3.12, simulated experiments, held-out optical records, the packaged inference CLI, an isolated standard-library verifier and a pinned Lean project. The archived adaptive policies and earlier studies remain experimental. The claim for interleaved controls concerns one fixed run of 5,120 events under explicit physical assumptions.

## Acceptance checks

The [IBM study](ibm.md) adds retrospective hardware records and tests of calibration transfer. The source labels specify logical commands. Its offline mixtures and file-order splits cannot establish live preparation fidelity or qualify a new device. Independent replay from the Zenodo tarballs includes a QASM map check. CI uses the packed records and stored maps.

| Area | Required evidence for the local candidate | Failure criterion |
|---|---|---|
| Inference | Recompute the original counts and verify the three threshold outcomes using the installed wheel | Changed exact endpoints or any verdict mismatch |
| Instrument protocol | Check the masked record against the private plan and run isolated checks with and without the physical assumption | Missing data accepted, default verdict released, or disagreement with the calibrated source calculation |
| Mathematics | Compile the pinned formal project, audit proof dependencies, connect the routing model to the risk theorem | Unexplained dependency, unproved step, stale inventory or unsupported statistical claim |
| Experimental evidence | Freeze parameters before sampling, include equal costs, uncertainty, a matched-law control and negative cases | Silent exclusion of failures, unmatched cost, tuning on study outcomes, or unreported discrepancies |
| Software | Complete test suite from a clean checkout without private files, formatting, lint, package metadata, extraction and offline verification | Broken tests, missing dependency, absent license or dependence on an untracked input |
| Communication | Distinguish computational verification, synthetic performance and physical premises | Claim of hardware validation, unconditional transfer, or general superiority |

An unfavorable scientific result is reportable. A failed hypothesis does not justify silently altering the acceptance criteria. The package must reproduce it, explain it and place appropriate limits on user-facing conclusions.

## Build and validate the same distribution locally and in CI

Use a clean checkout and an active, fresh Python 3.12 virtual environment. Start at the repository root. The build assembles the wheel from the two package directories in a temporary tree, checks the source bytes and licenses, replays the portable examples after extraction and writes a manifest and checksums. The destination must be new.

~~~sh
python -I -S scripts/prepare_release.py --out run/packages
python -m pip install "run/packages/axiom_inference-0.29.0-py3-none-any.whl[dev]"
python -m pip check
python -I scripts/check_install.py
ruff check .
ruff format --check .
python -m pytest -q -rs -W error --tb=short
python -I -S scripts/formal.py
python -I scripts/replay_studies.py --out run/studies
~~~

The install check requires a wheel installation, compares the installed modules with the checkout, and invokes the console script from a temporary directory. It compares three verdicts with isolated Python and exercises event replay and the binary rule. The study runner executes the 20 release checks in the same order on both systems. Inspect each log and the final completed.json. A restricted run such as **--study verification** is useful for development but does not replace a full run. Replaying a stored negative result is valid.

The short formal check replays fixtures. The package builder checks the recorded fingerprints. For a fresh proof build install the [pinned toolchain and Mathlib cache](formal-verification.md) and run **python -I -S scripts/check_formal.py**. A changed fingerprint requires a reviewed full audit before packaging. Optional C kernels in historical research tests need a compatible C compiler. Report skips explicitly.

## Publication checklist

1. Record the clean source commit, exact interpreter, dependencies and operating systems. Preserve the prior candidate tag.
2. Require the checks above to pass on the intended revision. Compare portable checksums between platforms. Wheel archive bytes can depend on the build environment.
3. Check that the release notes describe the fixed binary default, assumption flags and scope. Preserve license and dataset notices. Record checksums for the exact assets being distributed.
4. Confirm the target repository, approval to publish, and the hosted matrix on the commit intended for tagging. Do not infer hosted CI status from a local run.

The research distribution makes no claim of prospective hardware qualification. Further calibration research and device-specific qualification have separate acceptance criteria.

## Evidence and remaining checks

[Post-acquisition verification](verification.md) requires independently recoverable commands on the ordinary events. Test the lock, selection, label retrieval and audit trail before relying on the contrasts. The retrospective examples supply numerical evidence only.

The [binary benchmark](comparison.md) compares the uniform projection with an independent construction using SciPy on prespecified simulated inputs. The [binary replication](binary.md) checks the installed fixed 2 × 2 method against the reference on every simulated row and calculates model probabilities by finite summation. This evidence is specific to the studied design. The [event guide](events.md) and [optical records](optical.md) cover acquisition, reconstruction from raw labels and end-to-end replay. The [validation workflow](../.github/workflows/validation.yml) runs the installed package and experiments on Windows and Ubuntu. Verify both jobs on the commit in use. An independent researcher should reproduce the inputs, calculations and conclusions on a separate machine before a stable scientific release. Hosted jobs exercise the code on separate machines but do not supply independent scientific review.

Hardware use would additionally require prospective validation of the controller and the route commitment, timing and detection of missing events. The 5% per-run risk statement does not certify a device or a sequence of repeated analyses. Publishing a release or enabling a device is a separate decision.
