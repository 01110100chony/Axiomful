# AXIOM 0.29.0 · Research distribution

This is the release target prepared after the original candidate, 0.29.0rc1. The original tag and its artifacts remain unchanged. Use the commit and artifact digest to identify the build you tested.

## For users

- Run **axiom demo --out sample** from a fresh directory, including outside the checkout. It produces counts, a certificate and a report.
- Use **axiom verify** to check the original counts and optionally require a specific target and alpha. The standalone checker accepts the same flags. Fixed certificates can be queried at different thresholds. Adaptive certificates keep their planned threshold.
- Use **axiom infer --threshold** to include the direction in the report. The command checks the certificate against its input. Successful verification does not guarantee a direction.
- Use **axiom analyze** and **axiom check** for labelled CSV events. The **events** and **interleaved** commands are available under the same entry point. Existing module invocations remain available.
- The installed verifier and event replay avoid loading the numerical backend. Specify assumption flags in full. Abbreviating a physical assumption on the main CLI is rejected.

## Changes since the candidate

Fixed 2 × 2 analyses use complementary binary probabilities by default. To repeat an old uniform analysis, request **--region uniform** explicitly. Previously issued certificates retain their own verification rules.

The studies now include a paired binary benchmark, conditional risk among issued decisions, a held-out handwriting cohort, archival IBM data, a calibration guard and independent verification of ordinary acquisition events. The latter two are separate optional designs. They do not change the assumptions behind existing proofs.

## Scope

The supported core is fixed-sample inference and reproducible verification under declared sampling assumptions. Adaptive policies, calibrated challenges and hardware-facing protocols require separate validation for a deployment. The IBM records are retrospective. A verified numerical result does not qualify a device or establish a clinical, operational or safety assurance.

Install the wheel in a Python 3.12 virtual environment. The portable ZIP checks saved results with the standard library. See the included INICIO.md for the first run. The full checkout adds formal proofs, experimental records and reproduction scripts.
