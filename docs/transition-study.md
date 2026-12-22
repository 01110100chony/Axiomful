# AXIOM 0.10 · Where the preferred acquisition changes

**The main experiment located an uncertain region below equal starting totals.** At a main-to-calibration ratio of 3/7 the data favor measuring. The two intermediate ratios 7/13 and 2/3 have opposite point estimates but both intervals include zero. The first supported recalibration result, at 7/9, barely excludes zero. At equal starting totals, recalibration gained 11.56 percentage points [5.54, 18.51]. This is a grid of conditional effects. It cannot identify a unique continuous switching threshold.

**Retain triage as the research reference.** Using the inverse response direction changed only eight choices relative to the single-row surrogate and gained one decision. Against triage the full rule lost 27 net correct decisions. Neither the performance criterion nor the evidence for a new default was met. The study code leaves all public plans binding.

![Joint action intervals on nine ratios across three panels](../results/transition/effects.svg)

## Main experiment

The [v0.9 study](advantage-study.md) highlighted the transition near balance and the possible role of several response rows. We fixed a [new protocol](../experiments/transition/PROTOCOL.md) before simulating the main sample. We used a fresh seed, four new matched response pairs, both sides of a strict 0.25 threshold and five independently sampled margins. Deterministic population-mean checks informed the margin range. No selector was fitted on the outcomes. The local freeze has no external registration.

Each of 13,500 subjects had N main draws and K calibration draws, with N + K = 20,480. Calibration was divided evenly over four states. We fixed the larger budget from v0.9, 16,384 additional observations, to vary the starting ratio in isolation. The measurement block adds 16,384 main draws. The recalibration block adds 4,096 per prepared state under the same response. Both have the same price. Every policy used the initial symmetric cross triage gate. All choices preceded both potential blocks. Each action was evaluated on its own protected extension. All shared the same initial observations.

There were **6,411 stops and 7,089 pending subjects**. No baseline required a numerical refinement attempt. Correct means a decisive, verified answer on the right side of the threshold. An inconclusive answer scores zero. The [method](transition-method.md) explains why the projected width score never decides the scientific question.

### Pooled action advantage

The gain is measurement minus recalibration in percentage points among pending cases. The positive and negative discordances count cases where only one action yielded a correct answer. Cases resolved by both or neither remain in the denominator. Intervals have at least 95% simultaneous coverage across the 33 main contrasts under the sampling design. Entries are rounded for display. All classifications use [exact endpoints](../results/transition/summary.json).

| N | K | N/K | Pending | M only | C only | Gain [interval] in pp | Favored action |
|---:|---:|---:|---:|---:|---:|---:|---|
| 6,144 | 14,336 | 3/7 | 812 | 125 | 20 | +12.93 [+6.62, +20.05] | Measure |
| 7,168 | 13,312 | 7/13 | 757 | 70 | 38 | +4.23 [−0.67, +11.09] | Unclear |
| 8,192 | 12,288 | 2/3 | 749 | 51 | 63 | −1.60 [−8.26, +4.33] | Unclear |
| 8,960 | 11,520 | 7/9 | 773 | 45 | 84 | −5.05 [−12.26, −0.00068] | Recalibrate, borderline |
| 9,728 | 10,752 | 19/21 | 810 | 25 | 80 | −6.79 [−13.30, −1.88] | Recalibrate |
| 10,240 | 10,240 | 1 | 813 | 20 | 114 | −11.56 [−18.51, −5.54] | Recalibrate |
| 10,752 | 9,728 | 21/19 | 774 | 20 | 124 | −13.44 [−20.86, −6.85] | Recalibrate |
| 11,776 | 8,704 | 23/17 | 804 | 10 | 173 | −20.27 [−27.25, −13.16] | Recalibrate |
| 12,800 | 7,680 | 5/3 | 797 | 4 | 182 | −22.33 [−28.59, −15.42] | Recalibrate |

At 7/9 there were 129 discordant pairs. Under equal chances of each winner, the exact binomial probability of at most 45 measurement wins is 0.0003779451. The per-tail cutoff was 1/2,640, approximately 0.0003787879. Reversing a single discordant pair hypothetically would raise that tail probability to 0.0007146163. The resulting interval would include zero. The [integer calculation](../results/transition/exact.json) retains both results. This sensitivity analysis was prompted by the observed endpoint. No observation was modified.

## Independent follow-up

The narrow 7/9 result prompted a [separate protocol](../experiments/transition/CONFIRMATION.md) after the main analysis. We froze three ratios before drawing 5,400 fresh subjects, with 1,800 at each ratio and a [new seed](../experiments/transition/confirmation.json). The four response pairs, equal costs and marginal laws were unchanged. This checks sampling reproducibility on the same population mixture. It does not test a different detector population.

| N/K | Pending | M only | C only | Fresh gain [interval] in pp | Favored action |
|---:|---:|---:|---:|---:|---|
| 7/13 | 926 | 92 | 42 | +5.400 [+1.655, +10.210] | Measure |
| 2/3 | 921 | 63 | 70 | −0.760 [−5.020, +3.224] | Unclear |
| 7/9 | 940 | 49 | 85 | −3.830 [−8.439, −0.396] | Recalibrate |

The [fresh family](../results/transition-confirmation/summary.json) supports measurement at 7/13 and recalibration at 7/9. The 2/3 result remains compatible with either sign. These two supported ratios, approximately 0.538 and 0.778, delimit the observed change in preference. They are not a confidence interval for a threshold. We did not pool the studies. Intervals cover the three follow-up comparisons simultaneously at 95% or more. There is no joint 95% claim over both studies. Different family sizes and fresh random outcomes both affect the reported limits.

The [follow-up audit](../results/transition-confirmation/audit.json) checked 5,400 baselines, 5,574 projections and 5,574 endpoints. There were 2,613 initial stops, no same-data refinement attempts, no failed proofs and no wrong decisive answers. The [independent replay](../results/transition-confirmation/crosscheck.json) reproduced all inputs and three effects. It found one missed target in the always-recalibrate control. In shard `size_1_03`, replica 124, the initial main row 0 count was 1,934 of 7,168. Its generating probability 0.29485 exceeded the upper box limit 0.2852628747. The same exclusion persisted through recalibration. The terminal target interval rounded outward to [0.237071, 0.293405], missing the true 0.295 but containing the 0.25 threshold. The verdict remained inconclusive. Triage selected measurement and covered the target. This example illustrates the difference between coverage and decision error.

## Does response geometry move the transition?

The flat member of each pair has the same probability in the three nuisance columns of the priority row at population level. The tilted member reallocates probability between columns while keeping the target column, average nuisance column, entire main distribution and maximum contrast unchanged. The [exact example](transition-method.md#what-one-row-can-miss) demonstrates that a single measured frequency of 0.275 can coexist with true targets of 0.23 or 0.27 if nuisance masses are free. The simulation itself used equal nuisance masses to enforce the match.

The initial gate left 2,765 of 6,723 flat cases pending and 4,324 of 6,777 tilted cases pending. Only nine flat cases at margin 0.095 remained pending, versus 535 tilted cases. Thus the conditional groups can have substantially different compositions despite independent assignment before stopping. The following estimates are paired within each group. Different subjects supply the two geometry groups.

| Ratio | Flat pending | Flat gain [interval] | Tilted pending | Tilted gain [interval] | Tilted − flat [derived interval] |
|---:|---:|---:|---:|---:|---:|
| 3/7 | 304 | +19.41 [+7.67, +32.17] | 508 | +9.06 [+2.51, +17.45] | −10.35 [−29.67, +9.78] |
| 7/13 | 273 | +7.33 [−3.20, +21.48] | 484 | +2.48 [−4.05, +10.43] | −4.85 [−25.53, +13.63] |
| 2/3 | 292 | −3.08 [−16.85, +9.26] | 457 | −0.66 [−8.33, +6.63] | +2.43 [−17.59, +23.48] |
| 7/9 | 317 | −9.15 [−22.45, −0.08] | 456 | −2.19 [−10.91, +5.34] | +6.96 [−10.83, +27.79] |
| 19/21 | 319 | −7.52 [−19.64, +0.66] | 491 | −6.31 [−14.05, −0.88] | +1.21 [−14.71, +18.76] |
| 1 | 323 | −16.10 [−26.90, −6.02] | 490 | −8.57 [−17.51, −1.91] | +7.53 [−11.49, +24.99] |
| 21/19 | 313 | −15.65 [−27.41, −5.30] | 461 | −11.93 [−21.58, −4.02] | +3.72 [−16.28, +23.39] |
| 23/17 | 308 | −27.60 [−38.79, −14.97] | 496 | −15.73 [−24.29, −7.55] | +11.87 [−9.32, +31.25] |
| 5/3 | 316 | −26.90 [−37.30, −14.83] | 481 | −19.33 [−26.88, −10.94] | +7.56 [−12.05, +26.36] |

The first supported calibration ratio was 7/9 for flat responses and 19/21 for tilted responses. In the flat panel, 19/21 itself remained unresolved. **All nine derived geometry differences included zero.** The evidence cannot establish a shift of the action boundary due to geometry. The derived intervals use opposite simultaneous endpoints and may be wide. See the [descriptive decomposition](../results/transition/diagnostics.json) and [family results](../results/transition/families.json).

## Selector comparison

The row rule measures contraction along the highest-contrast main row. The full rule combines all rows using cofactors of the empirical calibration matrix. Both use the existing hypothetical projections. The full rule did not need its singular-matrix fallback. The existing triage policy estimates the chance of resolving the threshold question.

| Rule | Measure | Calibrate | Correct / 7,089 | Inconclusive | Mean pending width | Correct / 13,500 |
|---|---:|---:|---:|---:|---:|---:|
| Triage | 2,799 | 4,290 | 2,174 (30.67%) | 4,915 | 0.13049 | 8,585 |
| Full direction | 1,837 | 5,252 | 2,147 (30.29%) | 4,942 | 0.12871 | 8,558 |
| Single row | 1,843 | 5,246 | 2,146 (30.27%) | 4,943 | 0.12871 | 8,557 |
| Measure | 7,089 | 0 | 1,479 (20.86%) | 5,610 | 0.14184 | 7,890 |
| Recalibrate | 0 | 7,089 | 1,987 (28.03%) | 5,102 | 0.13056 | 8,398 |

| Contrast | Wins | Losses | Gain in pp [simultaneous interval] |
|---|---:|---:|---:|
| Full − row | 1 | 0 | +0.01 [−0.15, +0.15] |
| Full − triage | 36 | 63 | −0.38 [−1.11, +0.14] |
| Full − measure | 795 | 127 | +9.42 [+7.49, +11.46] |
| Full − recalibrate | 243 | 83 | +2.26 [+1.20, +3.53] |
| Triage − measure | 820 | 125 | +9.80 [+7.85, +11.86] |
| Triage − recalibrate | 245 | 58 | +2.64 [+1.57, +3.88] |

Only eight choices differed between full and row. All seven changes in the tilted group left correctness unchanged. The sole additional success was in the flat group. Compared with triage, the full rule switched 1,604 choices, with 36 wins and 63 losses. The smaller mean width did not translate into more correct decisions. The upper gain bound against triage was below the required one-point improvement, and the lower bound against row was negative.

All arms spent 116,146,176 additional units in the main experiment, averaging 8,603.42 per subject including stops. At least one block succeeded on 2,357 pending cases. Triage missed 183 and the full rule missed 210 relative to that hindsight ceiling. Observing both future outcomes would be required to realize the ceiling by construction. The gap need not be recoverable.

## Verification and limits

The [primary audit](../results/transition/audit.json) checked 13,500 initial proofs, 14,178 hypothetical projections and 14,178 terminal proofs. All 41,856 checks passed. There were no wrong decisive answers or missed targets in the main sample. The simultaneous boxes can miss individual generating probabilities even when the target is covered. For example, the observed boxes on the triage path contained all generating values for 13,108 of 13,500 subjects.

The [independent calculation](../results/transition/crosscheck.json) matched every random input and all 33 performance intervals. It independently reconstructed cofactor directions, projected widths, row priorities, LP forecasts and outcomes. The largest forecast discrepancy was below 7.98 × 10⁻¹³ and the maximum outward difference against independent beta quantiles was below 1.39 × 10⁻¹⁰. A [complete rerun](../results/transition/replay.json) reproduced all 13,500 uncompressed records byte for byte. Four-worker generation took 575.87 seconds, and three-worker repetition took 714.15 seconds on the [recorded Windows environment](../results/transition/environment.json). Both jobs overlapped, so these times cannot establish scaling efficiency.

These results concern four matched pairs, independent stationary streams, representative calibration, equal acquisition prices, one threshold and one block size. The low success rates include subjects far more difficult than others. They should not be compared directly with percentages from earlier studies. Neither the numerical threshold for a real device nor a universal ranking follows from these simulated conditional averages.

## Next test

Vary nuisance masses while holding N/K near 2/3. Include a smaller and a larger block at equal prices within each comparison. The tilted example shows exactly how varying nuisance proportions can change identifiability from one row. It remains unknown whether that translates into better acquisition decisions. Use new response families and seeds, designate the primary contrast in advance, and retain both fixed controls and triage.

## Reproduction

Use the [installation instructions](../README.md#recompute-from-counts). The following commands use the included files and isolated standard Python. The lookup verifies a plan and recomputes the pooled contrast without consulting the subject's simulated geometry. The scientific proof keeps the original triage request. The [examples](../examples/transition/index.json) include an exception and both a gain and a loss from changing the action, selected after analysis for illustration.

```sh
python -I -S experiments/transition/lookup.py examples/transition/unresolved-plan.json --counts examples/transition/unresolved-counts.json
python -I -S standalone/verify.py examples/transition/unresolved-result.json --plan examples/transition/unresolved-plan.json --initial-counts examples/transition/unresolved-counts.json --increment examples/transition/unresolved-increment.json
python -I -S experiments/transition/audit.py results/transition --record part_00 33
```

For full regeneration, use fresh output directories. Set `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1` before starting Python. The study scripts live in the checkout. The package supplies the solver and portable verifier. The main run and the targeted replication use distinct protocols.

```sh
python -m experiments.transition.simulate --out run/transition --workers 4
python -I -S experiments/transition/audit.py run/transition --workers 4
python -I -S experiments/transition/summarize.py run/transition
python -I -S experiments/transition/exact.py run/transition
python -I -S experiments/transition/diagnostics.py run/transition
python -I -S experiments/transition/figure.py run/transition
python -m experiments.transition.check run/transition
python -m experiments.transition.examples run/transition run/transition-examples
python -I -S experiments/acquisition/compare.py results/transition run/transition
python -m experiments.transition.confirm simulate run/transition-confirmation --workers 5
python -I -S experiments/transition/confirm.py audit run/transition-confirmation --workers 5
python -m experiments.transition.confirm check run/transition-confirmation
python -I -S experiments/acquisition/compare.py results/transition-confirmation run/transition-confirmation
python -m pytest -q
```

Use the corresponding report commands with `results/transition` and `results/transition-confirmation` to recheck the shipped data. Content hashes establish local consistency only.
