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

## Reproduction

From a full checkout create a fresh Python 3.12 environment. For the development suite use the following commands. The Python suite and the formal job have distinct dependencies.

~~~sh
python -m pip install ".[dev]"
python -m pip check
ruff check .
ruff format --check .
python -m pytest -q -W error --tb=short
python -I -S scripts/formal.py
python -I -S scripts/verify_release.py --zip AXIOM-0.29.0rc1-portable.zip
~~~

Use an unused archive path. For the long formal job install the [pinned toolchain and Mathlib cache](formal-verification.md) and run `python -I -S scripts/check_formal.py`. The short release check only compares the recorded proof fingerprints and executes portable examples. GitHub Actions runs the Python checks on Windows and Linux. The full Lean job and the longer numerical reproductions are separate local checks.

## How to repeat the cross-checks

Use the full checkout with the numerical package installed. The paired simulation compares stored output bytes. The two isolated scripts use exact arithmetic on the archived grids and were added after the simulation protocol was frozen.

~~~sh
python examples/interleaved/reproduce.py
python -m experiments.interleaved.run
python -m experiments.binary.run
python -m experiments.binary.exact
python -m experiments.selective.run
python -m experiments.ibm.run
python -m experiments.ibm.transfer
python -m experiments.ibm.confirmed
python -m experiments.ibm.crosscheck
python -m experiments.ibm.figure
python -m experiments.guard.run
python -m experiments.guard.boundary
python -m experiments.guard.crosscheck
python -m experiments.verification.run
python -m experiments.verification.crosscheck
python -m experiments.verification.power
python -I -S scripts/check_early_cues.py
python -I -S scripts/check_route_dependence.py
python -m pytest -q -W error tests/test_interleaved_integration.py
~~~

[Event-level tests](../tests/test_interleaved_integration.py) send a complete synthetic trace for each of the 13 study profiles through the package at a true source probability of 1/2. The suppression trace contains missing records and must fail. The 12 complete traces must agree with the count-level study on the extracted successes, recognition cap, interval emptiness, coverage and direction. Latent routes are excluded from the audit inputs. The [paired experiment](interleaved-study.md) tests many runs per cell with a separate aggregate generator.

The [selective risk study](selective.md) includes exact finite sums and independent validation cohorts simulated under fixed population laws. Check the guarantee's denominator and scope before deployment. The validation route requires trustworthy reference decisions from a representative cohort. The separated route requires lower bounds established outside the data being classified. A passing CI run verifies neither premise.

## Working in parallel

The software branch owns the controller, log schema, portable verifier and synthetic fixtures. The study branch owns the prespecified design, simulator and replay evidence. Integration owns the formal statements, tests across both branches, release metadata and packaged builds. Agree on the count order, observation charge, semantics of withholding, assumptions and target before collecting results. Integrate by commit, review each other's work against the same revision, then advance clean branches to the accepted revision before starting the next experiment. Preserve the frozen protocol when adding follow-up analyses.

## Evidence and remaining checks

[Post-acquisition verification](verification.md) requires independently recoverable commands on the ordinary events. Test the lock, selection, label retrieval and audit trail before relying on the contrasts. The retrospective examples supply numerical evidence only.

The [binary benchmark](comparison.md) compares the uniform projection with an independent construction using SciPy on prespecified simulated inputs. The [binary replication](binary.md) checks the installed fixed 2 × 2 method against the reference on every simulated row and calculates model probabilities by finite summation. This evidence is specific to the studied design. The [event guide](events.md) and [optical records](optical.md) cover acquisition, reconstruction from raw labels and end-to-end replay. The [validation workflow](../.github/workflows/validation.yml) runs the installed package and experiments on Windows and Ubuntu. Verify both jobs on the commit in use. An independent researcher should reproduce the inputs, calculations and conclusions on a separate machine before a stable scientific release. Hosted jobs exercise the code on separate machines but do not supply independent scientific review.

Hardware use would additionally require prospective validation of the controller and the route commitment, timing and detection of missing events. The 5% per-run risk statement does not certify a device or a sequence of repeated analyses. Publishing a release or enabling a device is a separate decision.
