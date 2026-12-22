# Can baseline counts reveal the effect of non-target states?

**AXIOM 0.12 · Held-out synthetic study**

Yes, in the tested populations. The estimated shift in the selected row had a mean absolute error of **0.304 percentage points**. Its conservative interval resolved the sign in **4,687 of 9,000** cases. Explicitly supplying the estimate to a decision model gave **nine more correct decisions** than the same model without that feature, with uncertainty spanning zero. The existing triage policy still scored two more successes than the augmented model. Keep triage.

[Mathematical derivation](observable-method.md) · [Frozen protocol](../experiments/observable/PROTOCOL.md) · [Parameters](../experiments/observable/protocol.json) · [Model coefficients](../experiments/observable/model.json) · [Results](../results/observable/summary.json)

## What we estimated

The [v0.11 experiment](mixture-study.md) established that changing simulated non-target shares could alter the relative value of measuring. In a laboratory those shares are unknown. We separated the task of estimating a physical contribution from the task of choosing an action.

* **L** is the joint probability of a non-target state and an observation in the selected row. Its denominator is **all observations**.
* **D** is the shift in that row's probability relative to an equal split of the non-target mass at the same target probability and response. Positive D means the actual mix sends more observations to this row than the equal split would.

The row comes from the initial cross plan. The new [portable diagnostic](../standalone/leakage.py) checks the plan and the external counts, estimates the masses from all observed streams and computes conservative bounds for L and D. The public threshold decision and acquisition request are unchanged. A signed point estimate alone does not authorize a sign claim.

## Fresh evaluation

We froze two regression rules fitted on 3,027 historical pending cases from v0.11. The augmented model adds the estimated shift and four interactions to the base features. The test used a new seed and four new matrices I–L. All 9,000 subjects were independent, with paired potential outcomes for pending cases. The initial size was N = 8,192 or 8,960, with total calibration K = 20,480 − N equally divided across columns. The single additional block cost 16,384 for either action. The threshold was 0.25, with six distances from 0.035 to 0.110 on both sides. The third non-target share was fixed at 10% and the remaining 90% varied across 901 possible allocations. Row order was randomized.

The estimator received only the initial plan. The two development regressions used historical paired outcomes as labels. Neither could access the test generator, simulated population, matrix name, true margin or future draws. This is a simulation result under stationary independent multinomial sampling.

## Estimation performance

All errors and widths below are in percentage points of the measured row probability. The accuracy event was absolute error no greater than two points. It was fixed before sampling.

| Quantity and estimator | Mean absolute error | Root mean squared error | Bias | Within two points |
|---|---:|---:|---:|---:|
| D from the full empirical response | 0.304 | 0.401 | +0.002 | 8,999 / 9,000 |
| D set to zero | 3.441 | 4.386 | −0.011 | 3,817 / 9,000 |
| D from one row at the threshold | 4.819 | 5.168 | −0.145 | 498 / 9,000 |
| L from the full empirical response | 0.484 | 0.638 | +0.009 | 8,931 / 9,000 |

The gain in D accuracy was **+57.58 pp** over zero, with simultaneous 95% interval [55.79, 59.20], and **+94.46 pp** over the single-row proxy [93.52, 95.17]. The latter mixes the shift with the unknown distance to the threshold. These are accuracy-rate differences, separate from the magnitude of the errors.

![Estimated shift error and sign resolution by matrix](../results/observable/effects.svg)

The mean D interval width was 6.371 pp, compared with 8.672 pp for L. The D interval was positive in 2,368 cases, negative in 2,319 and unresolved in 4,313. All resolved signs agreed with the generating values. Among 4,820 pending subjects the mean absolute D error was 0.325 pp and 2,421 signs were resolved. Among 4,180 stops the corresponding numbers were 0.280 pp and 2,266. These subgroup results are descriptive.

### The difficult matrix and the error beyond tolerance

For matrix L, the three nuisance probabilities in the original target row are 0.10, 0.16 and 0.13. The first two calibration columns are also similar across the remaining rows. The true shift is small over the chosen design. Even zero was within tolerance in 2,195 of its 2,304 subjects. The estimated D had mean absolute error 0.420 pp and mean interval width 8.557 pp. No sign was resolved. The design changes multiple response entries, so it does not isolate which property accounts for this difference.

The [only error exceeding two points](../results/observable/diagnostics.json) occurred in part_01, record 1. The true shift was −0.3475 pp, the estimate −2.546 pp. The estimated mass of state 1 was zero after clipping, while its generating mass was 26.3835%. Substituting the fitted masses at the true response accounted for −1.478 pp of the error. Changing to the estimated response contributed a further −0.721 pp in that order. The interval included zero and the true value. No empirical response was exactly singular. A separate [exact example](../results/observable/exact.json) exhibits opposite shifts with identical complete observation laws, showing why universal recovery is impossible.

## Does the estimate help choose the next block?

A correct decisive answer scores one. A wrong, failed or inconclusive answer scores zero. Of the initial 9,000 subjects, 4,180 stopped and 4,820 needed more data. No numerical refinement was attempted. All policies used the same stops, prices, initial counts and pair of future blocks. Each was charged for a single chosen block on pending cases, for 78,970,880 additional observations in total per policy.

| Policy | Correct among pending | Correct overall | Inconclusive overall | Missed successes vs hindsight |
|---|---:|---:|---:|---:|
| Triage | 1,441 | 5,621 | 3,379 | 219 |
| Augmented | 1,439 | 5,619 | 3,381 | 221 |
| Base | 1,430 | 5,610 | 3,390 | 230 |
| Weighted from v0.11 | 1,397 | 5,577 | 3,423 | 263 |
| Always recalibrate | 1,403 | 5,583 | 3,417 | 257 |
| Always measure | 1,239 | 5,419 | 3,581 | 421 |

Hindsight succeeds whenever either action succeeds and is unattainable before the draw. The primary policy gain was **+0.187 pp** [−0.207, +0.693] against base. Against triage it was **−0.041 pp** [−0.541, +0.434]. Against weighted, measurement and recalibration the respective gains were +0.871, +4.149 and +0.747 pp, with all three simultaneous lower bounds above zero. The prespecified adoption rule required superior performance over all controls and a lower bound above +1 pp over triage. That criterion failed.

The two models differed on 1,110 actions. On 1,032 of those cases neither action succeeded, while both succeeded on 59. Only **19 switches** affected the score, with 14 gains and five losses. The augmented model also had slightly higher descriptive mean squared error in predicting the paired outcome, 0.13580 versus 0.13549. Better estimation of a physical quantity does not guarantee better decisions under a fixed budget.

### Observable regions

These comparisons use the estimated D on pending subjects, pooled over both ratios. Gains are measurement minus recalibration in percentage points of correct decisions.

| Estimated D | Pending | Measurement only | Calibration only | Gain and simultaneous 95% interval |
|---|---:|---:|---:|---:|
| Below −3 pp | 957 | 60 | 73 | −1.36 [−6.36, +3.09] |
| −3 through +3 pp | 2,539 | 119 | 210 | −3.58 [−6.59, −1.17] |
| Above +3 pp | 1,324 | 78 | 138 | −4.53 [−9.28, −0.88] |

Recalibration had a supported advantage in the middle and upper bands. The direct low-minus-high comparison was +3.17 pp [−5.48, +12.37]. The evidence does not establish an interaction across bands or identify a switching boundary. The earlier v0.11 follow-up used a different ratio, 7/13, and groups defined by true composition. Here the groups are selected from observed data at 2/3 and 7/9. Their populations and estimands differ.

## Checks and limits

The [isolated audit](../results/observable/audit.json) verified 28,280 objects, including 9,000 initial proofs, 9,640 hypothetical projections and 9,640 potential endpoints. There were no proof failures, wrong decisive answers or target misses in any policy in this run. Both diagnostic intervals covered the generating values in all 9,000 cases. The entire baseline region contained the generating response and main probabilities in 8,789. An exclusion elsewhere in that region need not invalidate either projection. Empirical perfect coverage is not a claim of certain future coverage.

The [independent check](../results/observable/crosscheck.json) regenerated observations with integer population arithmetic, used determinant expansions and nested-set bounds, checked the estimates, policy assignments and scores, compared both fitted regressions to least squares and all 12 intervals to beta quantiles. The largest coefficient discrepancy was below 5.1 × 10⁻¹³ and the largest interval endpoint discrepancy below 2.1 × 10⁻¹⁰. The fit was reproduced and all 30 uncompressed proof streams matched on a [second simulation](../results/observable/reproduction.json). Local hashes establish consistency only. The initial simulation took 176.4 s on the [recorded host](../results/observable/environment.json) with five workers, excluding analysis and replay.

This study used a fixed budget, four states, one acquisition step, known preparation labels and stationary simulations. It does not validate hardware, correlated errors, drift, unequal prices or arbitrary matrix families. The performance intervals cover the 12 planned comparisons, conditional on the two fitted rules. The switch and rare-error breakdowns are exploratory.

**Next experiment.** Estimate the probability that exactly one action will resolve the question, using only baseline information. Separately estimate which action will win when they differ. Compare against triage at a fixed price on a new held-out population. The observed 1,091 ties among 1,110 policy changes motivate targeting the rare situations where the choice can affect the score.

## Reproduction

The first command rechecks archive hashes and recomputes the contrasts using the local audit manifests. The others check a single [illustrative case](../examples/observable/index.json) selected after analysis. Run from the checkout with standard Python 3.12.

```sh
python -I -S experiments/observable/report.py
python -I -S standalone/leakage.py examples/observable/positive-plan.json --counts examples/observable/positive-counts.json
python -I -S experiments/observable/lookup.py examples/observable/positive-plan.json --counts examples/observable/positive-counts.json
python -I -S standalone/verify.py examples/observable/positive-result.json --plan examples/observable/positive-plan.json --initial-counts examples/observable/positive-counts.json --increment examples/observable/positive-increment.json
python -I -S experiments/observable/audit.py results/observable --record part_01 1
```

For a full regeneration use the [installation procedure](../README.md#recompute-from-counts), set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1, and use fresh output folders. Fitting checks the existing frozen coefficients against the historical archive. The package installs the diagnostic as `python -m axiom_portable.leakage`. Experiments run from the repository.

```sh
python -I -S experiments/observable/fit.py results/mixture
python -m experiments.observable.simulate --out run/observable --workers 5
python -I -S experiments/observable/audit.py run/observable --workers 5
python -I -S experiments/observable/summarize.py run/observable
python -I -S experiments/observable/exact.py run/observable
python -I -S experiments/observable/diagnostics.py run/observable
python -I -S experiments/observable/figure.py run/observable
python -m experiments.observable.check run/observable results/mixture
python -m experiments.observable.examples run/observable run/observable-examples
python -I -S experiments/acquisition/compare.py results/observable run/observable
python -m pytest -q
```
