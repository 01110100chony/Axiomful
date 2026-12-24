# Measuring the acquisition response by verifying ordinary events

Freeze before computing the new bounds. The IBM and optical records,
earlier errors and the two confounded models are known. This is a new
analysis of fixed archives and controlled experiments, not a prospective
hardware trial. No release, tuning or model selection based on scores.

## Design and estimands

Freeze the full binary readout stream, calibration counts and analysis
plan. Only afterwards sample uniformly without replacement within each
readout stratum, independently. Take min(h, size) in each. A separate
authority supplies the requested command (or true label in classification)
on exactly those ordinary events. Preserve every selected position,
including unknowns. This requires reliable identifiers and an independent
record of truth. A detector predicting its own labels does not qualify.
No new test route. Use only one look.

Compare zero response conditional on each command against the corresponding
calibration. Report signed acquisition minus calibration differences and
bound their maximum absolute value D. At tolerance 0.05 declare within
only if the upper limit is at most tolerance and exceeded only if the
lower limit is strictly larger. Otherwise leave unresolved. Suppress
the contrast if either command can be absent. Bound the fraction of
zero commands separately. Use the strict question x > 0.5 (0.25 for
the optical example). Withhold conclusions until assumptions are asserted.

1. Fixed records. Invert both inclusive hypergeometric tails for the
   unknown number of command zeros in each readout stratum. Treat
   calibration fractions as fixed. This measures the empirical gap in
   these records, with no independence assumption on the hardware.
2. Process. Require iid source pairs and binomial calibration marginals
   with fixed sizes. Use Clopper-Pearson bands for the readout fraction,
   the two probabilities of command zero given readout, and the two
   calibration responses. Condition on the readout vector for the
   verified labels. Map the three source bands by total probability
   and Bayes' rule. Never pool the sampled rows as if self-weighted.

Allocate 1/280 per tail for all seven bands, giving at most 5% joint
error per experiment under the process model. Widen for unknown labels
by all completions. No inference on future transfer, unobserved quantum
states, conditional risk among releases or unlimited repeated inspection.
No automatic plug-in to the previous guard with a second 5% budget.

## Hardware archive and optical cross-check

Use all 80 mixtures at the 16 matched IBM settings from 2845e2c in
file order. Reconstruct and verify the observed source counts, current
and transferred calibrations. Treat selectors as the reference record.
Compare each audit to the **realized** fractions for both full local and
transferred calibration. Also show process projections as sensitivity,
without asserting iid data. Use h=256 primary and 64 and 1024 as budget
sensitivities. For each snapshot, mixture and readout shuffle indices
once with Python 3.12 Random seeded by
"verification-1/{snapshot}/{percent}/{readout}". Take nested prefixes.
Keep the four prior mistakes visible. Report actual label costs, counts
within/exceeded/unresolved, missed bounds and direction errors, without
independence claims. Archive labels are available for scoring. A real
experiment must obtain them independently. The prior target was the
selector probability, distinct from its realized fraction.

Use the existing pooled zero vs nonzero optical study as a second
application. Compute exact randomization probabilities for every
possible verification table under the fixed holdout at all three
budgets, using integer weights. Compare against the unweighted
verified fraction. No new selection of digits.

## Controlled models

Use 4096 source events and 2048 controls per command with probabilities
(0.96,0.04). Simulate 2048 experiments for each of seeds 312731 and
859173 for each profile. Observations follow the factorization readout
then command given readout. Use integer binomial CDFs with Python Random.
Use h=64,256,1024. Share calibration and readout draws within budgets,
and the same calibration and readout counts between twin and hidden.
For each budget, condition on readout counts and draw the verified
command counts. No paired budget inference. Compare to a rule assuming
the calibration applies perfectly (ordinary AXIOM binary at 5%).

| Profile | x | Acquisition response |
| --- | --- | --- |
| twin | 131/230 | 0.96, 0.04 |
| hidden | 0.45 | 0.96, 0.24 |
| boundary | 0.5 | 0.96, 0.09 |
| rare | 0.02 | 0.76, 0.04 |
| reversed | 0.55 | 0.04, 0.96 |

For hidden repeat with every verified command one producing readout
zero marked unknown and separately falsified as command zero. The latter
violates the reference assumption. Report every arm even if inconclusive.
For each cell record issuance, wrong per run, within, exceeded, and
joint failure (any missed process prevalence, response, signed gap,
absolute gap, or calibration parameter). Use simultaneous 99% exact
binomial intervals across 7 arms x 3 budgets x 2 seeds x 5 rates.
Stress criterion for each valid model is joint failure upper bound
at most 5%. Report failures without retuning. No minimum power assumed.

## Checks

Enumerate all populations up to 30 and sample sizes, including empty
strata, verifying hypergeometric tail coverage in integer arithmetic.
Check census, unknowns, invalid references and unbalanced examples.
Recompute hardware bounds and simulation decisions independently with
scientific-library quantiles or direct summation. Publish inputs for a
worked example, the replay, code, proofs and discrepancies.
