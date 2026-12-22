# AXIOM 0.15 · Does an explicit price term improve action selection?

**Retain the current triage rule.** In this matched simulation, more expensive calibration substantially reduced its success at fixed budget. Adding a separate price predictor to a model already using the feasible block sizes changed just 15 of 8,451 pending price decisions. The measured effect was −0.024 percentage points (simultaneous 95% bounds −0.426 to +0.420). Observable case information did help compared with the fitted price-only policy, particularly near the transition.

![Paired differences and winner forecasts](../results/pricing/effects.svg)

## What changed

The [previous study](winner-study.md) found that the historical logistic model underestimated measurement wins at double calibration price. This study used that archive for development only. It trained on prices 1 and 2, then tested **three unseen intermediate prices** on four new response matrices U–X. The price-only fit used 1,009 exclusive outcomes. The correction models used the same 725 intermediate exclusive labels. The [methods](pricing-method.md) describe the exact new price format, estimators, pairing, error control and identification limits.

The stationary multinomial test used seed 384612905 and 16 streams of 300 subjects. Each baseline had 8,192 or 8,960 main draws and equally allocated calibration to a combined 20,480. The strict query was state 3 above 0.25. Margins ranged from 0.045 to 0.095 on each side, with randomized non-target composition and measured row order. Prices were fixed for each menu before sampling. Each additional block cost 16,384 main-observation units. The same subjects, initial counts, priority rows and main increments were used at every price. Nested calibration blocks allowed a direct comparison of the gains from buying more observations.

There were 1,983 common stops and 2,817 pending subjects. No numerical refinement was triggered. All 14,400 triage plans, including stops, were verified. The **independent sample size is 4,800**, even though each baseline produced three price plans and two independent pairs of future increments. Only pair one contributed to confirmatory contrasts.

## What the price changed

A successful action gives a correct conclusive answer. The table estimates the additional probability of success from always measuring instead of always recalibrating among the same 2,817 pending subjects. Positive favors measurement. Each interval is part of the simultaneous 95% family of 33 paired contrasts.

| Calibration price / measurement price | Calibration draws | Only M succeeded | Only C succeeded | M minus C, pp [bounds] |
|---|---:|---:|---:|---:|
| 16/15 ≈ 1.067 | 15,360 | 231 | 342 | −3.94 [−7.59, −0.93] |
| 4/3 ≈ 1.333 | 12,288 | 294 | 271 | +0.82 [−2.32, 4.15] |
| 8/5 = 1.600 | 10,240 | 350 | 206 | +5.11 [2.01, 8.82] |

The sign is resolved at both ends. The data do not locate an exact break-even price or guarantee monotonicity between sampled prices. The middle estimate is compatible with gains in either direction.

| Cheaper versus dearer calibration | Gains | Losses | Change in C success, pp [bounds] |
|---|---:|---:|---:|
| 16/15 vs 4/3 | 149 | 15 | +4.76 [2.75, 6.96] |
| 4/3 vs 8/5 | 131 | 10 | +4.30 [2.44, 6.29] |
| 16/15 vs 8/5 | 264 | 9 | +9.05 [6.55, 11.52] |

These tables are related algebraically. For the shared main outcome M and calibration outcomes C at cheap and dear prices, (M − C_dear) − (M − C_cheap) = C_cheap − C_dear for each subject. The two estimates of the endpoint swing therefore coincide exactly. A subject with M = 1 can move only between a measurement win and a tie, and one with M = 0 only between a calibration win and a tie. The aggregate change of preferred fixed action cannot be interpreted as individual reversals of exclusive winners. The nine losses also show that a longer calibration prefix is not guaranteed to resolve every case already resolved by a shorter one.

## Does learning improve the decision?

The sole adoption candidate was the raw log-odds correction using both case predictors and an explicit price term. Operational effects average the three price-specific success differences with equal weights, on all pending cases. Bounds average simultaneous endpoints without assuming independence of prices. The [full summary](../results/pricing/summary.json) retains all elementary contrasts, exact rational endpoints, switches and strata.

| Comparator | Candidate gain, pp [simultaneous bounds] |
|---|---:|
| Triage, primary operational comparison | +0.083 [−1.008, 1.228] |
| Same case model refitted without explicit price | −0.024 [−0.426, 0.420] |
| Raw log odds plus price and intercept | +0.154 [−0.898, 1.307] |
| Price alone | +1.728 [0.045, 4.000] |
| Frozen 0.14 predictor | +0.438 [−1.148, 2.219] |
| Always measure | +3.041 [0.934, 5.722] |
| Always recalibrate | +3.704 [1.408, 6.592] |

The candidate had 52 improvements and 45 losses versus triage across the three menus, a net seven. The simultaneous interval includes zero and also allows a gain above one point. The lower bound required for adoption was above one point. Positive lower gains over the case-only, shift and legacy controls were also required and were not observed. This is an inconclusive comparison with triage. For the specific added price term, the upper bound is below half a point.

The effect of explicitly adding price was small even before observing outcomes. Compared with the refitted case model, the candidate changed 2, 4 and 9 choices in ascending price order. Of those 15 switches, two improved the outcome, four worsened it and nine tied. Even if every changed action had helped, the gain on these observed plans could not exceed 15/8,451 = 0.178 points. This empirical bound does not apply to future subjects. Changing the actual price, by contrast, switched the candidate from recalibration to measurement on 1,058 of 2,817 baselines between the extremes.

### Where the baseline information mattered most

The price-only policy chose recalibration at 16/15 and measurement at the other two prices. At 4/3 the candidate beat always measuring by 2.77 points [0.70, 5.47] and always recalibrating by 3.59 points [1.22, 6.57] among all pending subjects. These are within-price comparisons. The result is consistent with useful case information where the average fixed actions are close. It does not establish that extra fitted features beat triage, which already uses the measured counts.

| Price | Intermediate cases | Exclusive winners | Candidate hits | Triage hits | Price-only hits | Candidate vs price-only, pp [bounds] | Candidate vs triage, pp [bounds] |
|---|---:|---:|---:|---:|---:|---:|---:|
| 16/15 | 980 | 419 | 277 | 276 | 262 | +3.58 [−5.54, 14.34] | +0.24 [−6.96, 7.58] |
| 4/3 | 924 | 409 | 259 | 255 | 196 | +15.40 [3.01, 30.39] | +0.98 [−6.61, 9.15] |
| 8/5 | 930 | 403 | 259 | 257 | 233 | +6.45 [−2.04, 17.89] | +0.50 [−6.66, 7.95] |

All actions were fixed before the future increments. Which subjects had exactly one successful action was unknown at decision time. Restricting to the 838 subjects in the intermediate range at every price gave 365, 381 and 378 unique winners respectively. On that descriptive subset the candidate identified 241, 240 and 244, compared with 243, 239 and 242 for triage.

## Probability quality and stability

The following are descriptive first-pair diagnostics for price-specific intermediate exclusive outcomes. The raw proxy uses the same ordering as triage. AUC measures how often a randomly chosen measurement win ranks above a recalibration win, with half credit for ties. Lower Brier loss is better.

| Price | Observed M share | Predicted M, price only | Predicted M, candidate | AUC, candidate | Brier, price only | Brier, raw | Brier, case | Brier, candidate | Brier, legacy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16/15 | 37.47% | 46.80% | 39.69% | 0.670 | 0.24301 | 0.21681 | 0.21581 | 0.21588 | 0.21791 |
| 4/3 | 47.92% | 59.41% | 51.45% | 0.675 | 0.26278 | 0.22945 | 0.22864 | 0.22851 | 0.23395 |
| 8/5 | 57.82% | 67.28% | 61.22% | 0.696 | 0.25284 | 0.22161 | 0.21991 | 0.21964 | 0.23751 |

The 0.14 predictor estimated only 45.26% at 8/5, missing the direction of the aggregate majority. The candidate overestimated measurement at all three prices. Adding explicit price to the refitted case model changed Brier loss by +0.000069, −0.000124 and −0.000270. The case model already follows price through projected block sizes. Neither these small differences nor the observed ranking of losses was a promotion criterion.

On fresh pair two the candidate had 2, 5 and 9 net additional successes versus triage and 0, −3 and +1 versus case. This is a repeat with shared baselines. Family-level first-pair net counts versus triage were (+2, −1, 0) for U, (+1, +1, 0) for V, (0, +6, +2) for W and (−2, −2, 0) for X. These sparse contrasts do not support a family-specific prescription.

## Safety, cost and limits

For each rule at each price all 4,800 selected intervals covered the simulated truth. There were zero observed false decisions and zero failures. This does not imply error-free inference in deployment. Each rule spent 46,153,728 additional units at each price. The first simulation took 393.38 seconds with five worker processes during concurrent local work. Counterfactual samples and audit time are computational overhead.

| Price | Candidate correct / inconclusive | Triage correct / inconclusive | Mean width, candidate / triage |
|---|---:|---:|---:|
| 16/15 | 3,178 / 1,622 | 3,177 / 1,623 | 0.135134 / 0.135106 |
| 4/3 | 3,106 / 1,694 | 3,102 / 1,698 | 0.136577 / 0.136565 |
| 8/5 | 3,057 / 1,743 | 3,055 / 1,745 | 0.137118 / 0.137113 |

The audit counted 38,604 distinct proof positions, with 4,800 baselines, 11,268 projections and 22,536 terminal proofs. Shared positions are counted once. All 4,800 records matched a separate three-process run. All 66 confidence endpoints agreed with independent beta inversion within 9.83 × 10⁻¹¹. The largest probability discrepancy was below 5.1 × 10⁻¹³. The installed wheel reproduced the switch example's plan and final proof. At 4/3 that plan requests recalibration and certifies `above`. The paired measurement was inconclusive in both draws. The five illustrative labels cover four distinct records because the loss example also reverses on the repeat.

The evidence covers interpolation between two training prices at a single total budget and one threshold. The model assumes known preparation, stable response, independent main and calibration streams and representative balanced calibration. There is no hardware validation, drift test or evidence for generalization to arbitrary costs. The price-only model trained on all exclusive cases, while the corrections trained in the intermediate range. The controlled comparison for the added price term is case_price versus case.

**Next hypothesis.** At fixed price near 4/3, test whether observed differences in projected endpoint uncertainty predict profitable deviations from triage. Vary budget and price separately, including matched calibration counts at different budgets, to break their current one-to-one relationship. Freeze a minimum switch frequency on development data, test on fresh families and retain a paired all-pending utility endpoint. Avoid selecting a new rule from these test outcomes.

## Verification and replay

The [local freeze](../experiments/pricing/PROTOCOL.md) and [configuration](../experiments/pricing/protocol.json) specify the design. The [environment record](../results/pricing/environment.json) includes hashes of the configuration, fitted parameters and prediction and simulation code. A local digest permits consistency checks and cannot establish provenance or the freeze time. The [portable audit](../results/pricing/audit.json) verifies every original plan, the shared baseline, common measurement projection, recalibration chunks, frozen assignments and all terminal proofs against cumulative counts. The [numerical cross-check](../results/pricing/crosscheck.json) independently reconstructs the historical fit, design, draws, case features, forecast scores, actions, classifications and interval endpoints. The [reproduction manifest](../results/pricing/reproduction.json) compares decompressed scientific records after a second simulation. A repeat of the software with the same seed tests reproducibility. The fresh increments within each subject test outcome stability.

Use Python 3.12 from the repository root. The following commands require only the standard library. The report recomputes statistics from archived verified rows after checking both stream digests. The [examples](../examples/pricing/index.json) were selected after the study for explanation. The lookup requires only baseline counts and plans. The final command binds the result at the selected price to its original plan and real simulated increment.

```sh
python -I -S experiments/pricing/report.py
python -I -S experiments/pricing/lookup.py examples/pricing/switch-plans.json --counts examples/pricing/switch-counts.json
python -I -S standalone/verify.py examples/pricing/switch-result.json --plan examples/pricing/switch-plan.json --initial-counts examples/pricing/switch-counts.json --increment examples/pricing/switch-increment.json
```

For full regeneration use the [installation instructions](../README.md#recompute-from-counts), set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1, retain the 0.14 archive and choose fresh output directories. The fit command checks the frozen coefficients. To examine one entire matched record, pass the shard and zero-based replica from the example index to the audit script with `--record`. The installed package includes the solver and verifier. Research scripts run from the checkout.

```sh
python -m experiments.pricing.fit results/winner
python -m experiments.pricing.simulate --out run/pricing --workers 3
python -I -S experiments/pricing/audit.py run/pricing --workers 4
python -I -S experiments/pricing/summarize.py run/pricing
python -m experiments.pricing.check run/pricing results/winner
python -I -S experiments/pricing/figure.py run/pricing
python -m experiments.pricing.examples run/pricing run/pricing-examples
python -I -S experiments/acquisition/compare.py results/pricing run/pricing
python -I -S experiments/pricing/report.py run/pricing
python -m pytest -q
```
