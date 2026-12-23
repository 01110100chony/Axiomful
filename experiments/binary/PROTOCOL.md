# Binary complement correction and replication

This is a prospective implementation check and a new simulation, following a known result. The original comparison at d588ab3 is frozen. Its strong channel, thin calibration, x = 75% cell suggested the change. Replaying that seed is a regression test. Only the second seed supplies fresh Monte Carlo observations within the same model. No external validity is implied.

## Intervention and identification

For fixed 2 by 2 inputs use one Clopper–Pearson interval per stream, six equal tails at alpha/6. The second category is the complement. Use the tight safe 10^-10 grid, integer tail checks, rational half-space inversion and no numerical optimizer. Support both targets. Keep explicit uniform inference as the baseline. Preserve the pre-existing adaptive, regional, fresh-pilot and non-2-by-2 methods. Never fall back to a wider method on an empty set. The method is fixed by the design before sampling.

## Paired experiment

Use the [original protocol](../comparison/PROTOCOL.md), parameter file, count generator, 50 cells, 4096 rows per cell, target zero, threshold 1/2, alpha 1/20 and exact-grid uniform comparator. First use seed 1820369443. Confirm the archived per-cell count and outcome fingerprints. Then use seed 3764910201 once with the same stream indexing. Keep methods paired within every run. The new seed tests replication of the previously observed advantage and is not used for tuning.

Call the actual fixed-sample inference API and check its certificate against external counts on **every** row. Compare endpoints exactly against the frozen SciPy reference with independent integer correction. Include the ten deterministic edge rows for both targets, checking empty-set rejection. Cross-check all possible counts at sizes 32, 256 and 512 against the reference grid. Record disagreements and block acceptance on any. A call that fails without an empty reference set is an implementation error. For an empty set count noncoverage and abstention, width one, no directional release. Check containment in the uniform feasible set on every row. Keep the original comparison intact and rerun it, including the production LP subset.

## Reporting

For each seed retain per-cell coverage, abstentions, unavailable intervals, correct and wrong directions, mean width and paired gains and losses (corrected minus uniform). Reuse the original simultaneous interval algorithm and error limits per seed (99% family coverage over 1150 estimates, with the same outward rounding and grid padding). Exact agreement with the reference makes a third set of confidence intervals redundant. The two families do not have a combined 99% guarantee.

Apply the original coverage, strong balanced direction and singular abstention criteria to both arms. For the new seed require the simultaneous lower bound for the **net correct decision gain** at strong/thin/75 to exceed zero to declare replication of that particular gain. Report failures and any lost coverage or extra wrong releases. Do not claim universal dominance. Save a compact, deterministic replay and record the seed, protocol digest and production checks.
