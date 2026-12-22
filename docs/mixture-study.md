# How non-target states change the value of measuring

**AXIOM 0.11 · Synthetic experiment and independent follow-up**

At N/K = 7/13 with 16,384 additional observations, moving most non-target mass from the least to the most confusable state reduced the advantage of measuring by **11.61 percentage points** among pending cases. The separate 95% interval was **7.02 to 16.54 points**. At the original primary ratio of 2/3, the comparison pooled over both budgets remained unresolved. We did not identify a switching threshold for any individual composition. Keep the existing triage rule.

[Mathematical notes](mixture-method.md) · [Initial protocol](../experiments/mixture/PROTOCOL.md) · [Initial results](../results/mixture/summary.json) · [Follow-up protocol](../experiments/mixture/CONFIRMATION.md) · [Follow-up results](../results/mixture-confirmation/summary.json)

## Population and question

The [previous study](transition-study.md) fixed the split of non-target mass at one third per state. We kept its threshold, equal prices and N + K = 20,480, varied the composition on each of four **new** response matrices E–H, and randomized independent subjects across two block sizes and three sample ratios. Differences across releases also reflect different matrices and margin distributions. The controlled comparisons here are within v0.11.

N counts main observations and K counts the total calibration, split equally across four states. The strict question is whether the probability θ of state 3 exceeds 0.25. The six absolute distances from the threshold run from 0.035 to 0.110 in steps of 0.015, on either side. The low composition splits the remaining mass 90%, 5%, 5% across states 0, 1 and 2. High swaps the first two weights. Low and high refer to leakage into observed row 3 before random row permutation. Equal uses one third each. Neither high nor low changes θ. The equal population need not lie halfway between the two extremes.

For every baseline still needing observations, simulate both a new measurement block and a new balanced calibration block, with identical starting counts. A policy sees only the initial data and pays for its chosen block. Calibration samples the same stationary response. An answer scores one only if correct and decisive. The advantage Δ is the mean of the measurement score minus the calibration score **among pending subjects**. Positive favors measurement. Matrix and composition labels are latent in this study. The simulated comparison cannot reveal them to a controller.

## Initial experiment

The [frozen design](../experiments/mixture/protocol.json) generated 12,600 independent cases. Of these, 6,549 stopped at baseline and 6,051 needed data. No case triggered numerical refinement. The primary comparison was Δ(low) − Δ(high) at 2/3, pooling the two randomized budgets. It was **+3.15 pp** with a simultaneous interval of **[−10.02, +17.92] pp**. The interval allows effects in both directions. It does not establish equivalence.

| Composition at 2/3 | Pending / total | Measure only correct | Recalibrate only correct | Δ in pp | Simultaneous 95% in pp |
|---|---:|---:|---:|---:|---:|
| Low | 447 / 1,351 | 42 | 29 | +2.91 | [−5.00, +12.29] |
| Equal | 742 / 1,434 | 58 | 38 | +2.70 | [−2.49, +9.19] |
| High | 826 / 1,347 | 46 | 48 | −0.24 | [−5.63, +5.03] |

![Measurement advantage, split by composition and budget](../results/mixture/effects.svg)

Only three of 18 cells supported a direction under the simultaneous 30-comparison procedure. All used the large block. At 7/13 measurement led by 17.13 pp with low leakage and by 11.01 pp with equal masses. At 7/9 recalibration led by 8.76 pp with high leakage. The other 15 cells, including every small-block cell, were unresolved. No panel has both a supported measurement point and a supported recalibration point. No low-minus-high difference at fixed budget and ratio excluded zero under the original simultaneous bounds. Comparing signs of separate tests would give a misleading impression of a demonstrated shift.

## Independent test at the strongest observed contrast

After inspecting the grid we selected its largest low-minus-high estimate, +17.13 pp at 7/13 with B = 16,384. Its original simultaneous interval was [−5.27, +42.94] pp. We then froze a single new comparison, seed and finite-sample method before simulating another 6,000 subjects. The follow-up uses **only fresh outcomes**. It tests the difference directly. The initial 2/3 comparison and the follow-up have separate error guarantees.

| Composition | Pending / 3,000 | Measure only correct | Recalibrate only correct | Pending Δ | Δ including stops |
|---|---:|---:|---:|---:|---:|
| Low | 948 (31.60%) | 150 | 31 | +12.55 pp | +3.97 pp |
| High | 1,804 (60.13%) | 156 | 139 | +0.94 pp | +0.57 pp |

The conditional difference was 119/948 − 17/1804 = **11.61 pp**. The [bounded product calculation](mixture-method.md#independent-focused-interval) gives [7.02, 16.54] pp. Only the difference is confirmatory. In particular, +0.94 pp is a descriptive estimate and does not establish either equivalence or a preference for recalibration at high leakage.

### Selection into the decision

Subjects who stop have zero paired difference. Including them yields 119/3000 − 17/3000 = **3.40 pp**, descriptively. The conditional and unconditional effects answer different planning questions. A lab deciding what to do after an inconclusive result faces the former. A lab anticipating returns across all baselines also needs the probability of needing a block.

In the [exploratory breakdown](../results/mixture-confirmation/selection.json), all four matrix families had a larger pending Δ under low leakage. We split the observed conditional difference into two terms. For each family, multiply the average of its two pending shares by its difference in Δ. These terms sum to +12.23 pp. Multiply the difference in shares by the mean Δ instead and sum to obtain −0.62 pp. This arithmetic describes the observed data, with no family-specific tests. Selection on other variables remains substantial. At distance 0.110 from threshold there were zero pending cases among 535 low and 53 among 524 high. The code leaves standardization by margin undefined wherever support is absent. A within-person effect or a causal mechanism isolated to a single response entry cannot be inferred.

## Did estimating the masses help the controller?

The candidate solves the empirical response system, clips negative masses to zero, renormalizes and weights the forecast calibration contractions. The original full and single-row rules use equal weights. All actions were locked before either increment. There were no singular pending systems. The [analysis](../results/mixture/summary.json) includes every pair, switch, width and cost.

| Policy | Correct among 6,051 pending | Correct overall | Inconclusive overall | Mean final width | Missed successes versus hindsight |
|---|---:|---:|---:|---:|---:|
| Triage | 1,433 | 7,982 | 4,618 | 0.130271 | 265 |
| Weighted | 1,380 | 7,929 | 4,671 | 0.130012 | 318 |
| Row | 1,350 | 7,899 | 4,701 | 0.130294 | 348 |
| Full | 1,347 | 7,896 | 4,704 | 0.130268 | 351 |
| Measure | 1,343 | 7,892 | 4,708 | 0.130850 | 355 |
| Recalibrate | 1,244 | 7,793 | 4,807 | 0.130813 | 454 |

Hindsight chooses a successful endpoint whenever either one succeeds, an unattainable reference with 1,698 pending successes. Each policy spent 61,980,672 additional observations in total, averaging 4,919.10 per initial case. The weighted rule switched 1,706 choices versus triage. It gained 47 and lost 100 correct decisions, for **−0.88 pp** [−1.90, −0.15] among pending cases despite a slightly narrower mean interval. It missed the prespecified adoption criteria. Triage beat both fixed rules on this mixture of designs, by +1.49 pp [0.34, 2.95] over measurement and +3.12 pp [1.72, 4.79] over calibration. The public policy and certificate formats remain unchanged.

## Validation and limitations

The isolated standard-library verifier checked 36,804 proof objects on the grid and 17,008 in the follow-up, including hypothetical projections and both pending endpoints. There were no failed proofs, wrong decisive answers or observed target misses in either run across the six policies. Coverage of the response and main probability boxes is a different event. For example, both observed boxes along the triage path contained the generating probabilities in 12,267 of 12,600 initial-study cases. Perfect observed target coverage does not imply certain coverage in future samples.

Independent code regenerated all random observations, recomputed directional contractions and actions, and checked the 30 simultaneous intervals against beta quantiles. The largest endpoint discrepancy on the grid was below 8.2 × 10⁻¹¹. In the follow-up the rational outward endpoints agreed with sums of log1p to within 10⁻¹². See the [grid checks](../results/mixture/crosscheck.json) and [follow-up checks](../results/mixture-confirmation/crosscheck.json). We reran the entire [grid](../results/mixture/reproduction.json) and [follow-up](../results/mixture-confirmation/reproduction.json) from their seeds. All 62 uncompressed streams matched by SHA-256 across 18,600 records including plans, increments and proofs. Local hashes detect inconsistency, with no external authentication of data or freeze time.

Simulation took 220.0 s with six workers and 92.8 s with five workers, respectively, excluding audit and analysis, on the recorded Windows host with CPython 3.12.10, NumPy 2.3.5 and SciPy 1.17.0. These are wall times, not throughput guarantees. The model uses four states, stationary independent multinomial streams, one block, equal prices and simulated matrices. No hardware validation, response drift or repeated adaptive acquisition is covered.

The next useful test is a fresh fixed-budget study at 2/3 and 7/9. Vary the split continuously between states 0 and 1 while fixing the third share. Measure both eligibility and paired success, with predeclared direct contrasts and enough subjects to resolve a practically relevant effect. Include a comparison standardized over baseline difficulty where both groups have support. Do not fit a continuous threshold from these three ratios.

## Reproduction

Follow the [installation instructions](../README.md#recompute-from-counts). The first command checks the archived record hashes and recomputes the contrasts from the audited records. It assumes the local audit manifests are trusted. The other commands verify the original plan, its outcome and both potential endpoints in a single case. The [examples](../examples/mixture/index.json) were selected after analysis for illustration. The weighted score requests measurement in this case. The original triage request for recalibration is binding and resolves the threshold above 0.25.

```sh
python -I -S experiments/mixture/report.py
python -I -S experiments/mixture/lookup.py examples/mixture/weighted-loss-plan.json --counts examples/mixture/weighted-loss-counts.json
python -I -S standalone/verify.py examples/mixture/weighted-loss-result.json --plan examples/mixture/weighted-loss-plan.json --initial-counts examples/mixture/weighted-loss-counts.json --increment examples/mixture/weighted-loss-increment.json
python -I -S experiments/mixture/audit.py results/mixture --record part_00 215
```

To regenerate all evidence, start with new output directories and set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1 before starting Python. The comparison commands use the supplied audit hashes of the uncompressed records. To recheck supplied records directly, skip simulation and comparison and point the remaining commands at their corresponding results folders. Generate examples in a fresh directory.

```sh
python -m experiments.mixture.simulate --out run/mixture --workers 6
python -I -S experiments/mixture/audit.py run/mixture --workers 6
python -I -S experiments/mixture/summarize.py run/mixture
python -I -S experiments/mixture/exact.py run/mixture
python -I -S experiments/mixture/figure.py run/mixture
python -m experiments.mixture.check run/mixture
python -m experiments.mixture.repeat run/mixture
python -m experiments.mixture.examples run/mixture run/mixture-examples
python -I -S experiments/acquisition/compare.py results/mixture run/mixture
python -m experiments.mixture.confirm simulate run/mixture-confirmation --workers 5
python -I -S experiments/mixture/confirm.py audit run/mixture-confirmation --workers 5
python -m experiments.mixture.confirm check run/mixture-confirmation
python -I -S experiments/mixture/selection.py run/mixture-confirmation
python -I -S experiments/acquisition/compare.py results/mixture-confirmation run/mixture-confirmation
python -m pytest -q
```
