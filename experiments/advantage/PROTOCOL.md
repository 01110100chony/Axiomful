# AXIOM 0.9 · Frozen conditional advantage study

## Scope and split

Identify when a measurement block yields more correct decisions than an equally priced recalibration block, among baselines still pending. Test a conditional ranking rule on unused response matrices. Previous v0.8 results motivated the question only. No prior trial enters fitting or validation. Numerical probes at rounded population means with target mass 0.25 informed the difficulty scales. No trial outcomes were used for those probes. The freeze is local.

Use six response matrices and 4,800 new subjects for development. Fit the single rule below from solver-free audited development outcomes. Lock that file before generating 9,600 validation subjects on eight separate response matrices and a separate seed. Do not refit after viewing validation or drop difficult trials. No adoption following any failed proof.

## Sampling and protected paths

Use the parameters in protocol.json. For each split, spawn independent PCG64 shard streams in label order. Within a stream sample one size pair, budget, matrix, threshold side and margin multiplier by independent uniform index draws in that order. Then uniformly permute the four measured rows. Matrices are percentages, columns are prepared states. Target mass is 0.25 plus (side 1) or minus (side 0) the matrix-specific scale in thousandths times the margin multiplier. Nuisance probabilities share the remainder in ratios 45/35/20. Form each R entry and true mixture q exactly as rational numbers and convert each probability once to binary64 for sampling.

Generate main counts, then four calibration columns. Apply triage under symmetric two-prefix protection (0.025 per branch), cross allocation, strict threshold and native multiplier export. Keep priority rows fixed. The two fixed actions, triage, size balance (measure if N ≤ K) and learned selector share the entire stop and same-data refinement gate. N is baseline main size, K is total calibration size. For pending subjects, both actions cost B units. Measure B times or recalibrate B/4 times per column. Choose before generating either block. Always draw measurement then calibration increments in column order, including at stops. Solve both potential extensions only for pending cases. No retries or substitutions.

## Conditioning and training

Use only baseline information for assignment. The contrast is the maximum absolute difference between the target empirical calibration column and the unweighted mean of the other three normalized columns. Split at 0.50 (high includes equality). Cross three N/K ratios by two budgets by two observed contrast bands. These twelve strata are defined before extension and do not use the response label or truth.

For pending cases let g be triage's measurement minus calibration forecast in units of probability. Within each stratum make three further groups g < −0.10, −0.10 ≤ g ≤ 0.10, g > 0.10. In each group store n development cases and d, the sum of correct measurement minus correct calibration indicators. For a new pending case estimate advantage as (d + 20g)/(n + 20). The constant 20 is a design choice giving the individual forecast the weight of twenty observations. Use exact tick arithmetic, measure for positive estimates, recalibrate for negative, follow triage on equality. Empty bins fall back to triage. This estimator ranks the two blocks. No probability or coverage guarantee is claimed for the fitted score.

## Evaluation

A correct verified decisive answer scores one. Wrong, inconclusive and failed results score zero. Report pending and overall performance, cost, stop and refinement counts, target containment, widths, switches and hindsight regret. In each of the twelve validation strata estimate the paired difference in correctness of measure minus calibrate. Also compare learned against triage, balance and both fixed actions, and triage against both fixed actions, over all validation pending subjects. A single family of 18 two-sided intervals uses Clopper–Pearson marginal bounds on the two discordance probabilities with tail 0.05/72, subtract opposite endpoints and round outward. Subject designs are iid within split. Condition on each eligible count. Empty strata yield no claim.

Call a stratum in favor of one action only when the entire simultaneous interval is strictly on that side of zero. Otherwise label it unresolved. Subtract simultaneous interval endpoints to bound differences between conditional advantages. Avoid attributing such differences to a pure causal moderator since eligibility and response composition can vary. Other breakdowns are descriptive. Require a lower gain bound above +1 percentage point against triage and above zero against balance and both fixed controls for recommending the learned rule. Do not change the production default from this simulation alone.

Audit the raw paths and frozen assignments with isolated standard Python. Independently replay random draws, conditional arithmetic and statistical intervals. Regenerate both splits and compare uncompressed scientific records. Report limitations, negative findings and any departures.
