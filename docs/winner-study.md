# AXIOM 0.14 · Can we predict which action will win?

**Keep triage.** A logistic predictor trained on exclusive winners identified 472 of 725 winners. A direct signed-gain model identified 485 and triage identified 497. The predictor beat both constant actions but did not establish an improvement over either adaptive comparator. Across 4,726 pending plans the simultaneous upper bound on gain over triage was +0.36 percentage points, below the required +1 point. The data still allow small gains and losses. They do not establish equivalence.

![Accuracy and conditional forecast error by price](../results/winner/effects.svg)

## Design and scope

The [local protocol](../experiments/winner/PROTOCOL.md), [configuration](../experiments/winner/protocol.json) and [fitted coefficients](../experiments/winner/model.json) were fixed before generating the test outcomes. Local hashes support replay and cannot authenticate the freeze time. The [method](winner-method.md) proves that the ideal conditional winner and signed-gain rules have the same sign wherever an exclusive win is possible. The experiment tests how well their finite-sample approximations work.

Development used 2,130 historical intermediate cases including 860 exclusive winners from 0.12 and 0.13. Test data came from 9,000 independent synthetic subjects across four new response matrices Q–T, with seed 713642903 and 30 streams. The target was state 3 strictly above 0.25. Sampled margins were ±0.045 through ±0.095 in steps of 0.001. The non-target mixture varied independently, with weights (900−h, h, 100)/1000 and h uniform over 0 through 900. Each baseline used 8,192 or 8,960 main observations plus balanced calibration to 20,480 observations. All rules used the same symmetric cross design, error level 0.05 and baseline stopping rule. No numerical retry was triggered.

Each additional block cost 16,384 units. It bought 16,384 main observations or 16,384 calibration observations at equal prices, and only 8,192 calibration observations at double price. The price was randomized independently with probabilities 2/3 and 1/3. Development had only equal prices. Prices affected the projected block sizes. The regressions had no separate price coefficient. The seven rules committed before any future draws and shared the two independent pairs of potential increments for that subject. Only the first pair scores the 20 predeclared estimates. A win requires a correct decisive answer. A tie includes two inconclusive answers or two correct decisions.

Of 9,000 subjects, 4,274 stopped immediately. Among the 4,726 pending, 1,009 had a unique winner. The intermediate range, defined by the mean of the two forecast scores in [0.20, 0.90), selected 1,752 cases. Within it, 371 were measurement-only, 354 recalibration-only, 694 both correct and 333 neither. Thus the 725 informative labels were known only after the actions had been selected. The screen retained 71.85% of the pending exclusive winners. Its 41.38% yield is specific to this deliberately concentrated design.

## Confirmatory results

All intervals in this section belong to one conservative simultaneous 95% family. Percentage-point differences are paired, with the conditional model as the first term. Values are rounded for display. The [summary](../results/winner/summary.json) retains rational limits. Only the 725 middle exclusive winners enter the first table.

| Rule | Correct | Accuracy, % [interval] | Conditional minus rule, pp [interval] |
|---|---:|---:|---:|
| Conditional | 472 | 65.10 [59.19, 70.71] | — |
| Direct gain | 485 | 66.90 [61.04, 72.41] | −1.79 [−7.51, 2.97] |
| Guarded | 497 | 68.55 [62.75, 73.98] | outside this family of contrasts |
| Triage | 497 | 68.55 [62.75, 73.98] | −3.45 [−10.57, 2.26] |
| 0.13 gated table | 457 | 63.03 [57.07, 68.73] | +2.07 [−4.31, 9.24] |
| Always measure | 371 | 51.17 [45.12, 57.20] | +13.93 [3.38, 25.52] |
| Always recalibrate | 354 | 48.83 [42.80, 54.88] | +16.28 [8.51, 25.13] |

The primary comparison with direct gain involved 30 improvements and 43 losses. Against triage the model made 365 changes, with 53 improvements, 78 losses and 234 ties. Of those changes, 334 replaced measurement with recalibration and produced 44 improvements against 71 losses. Going the other way yielded 9 improvements against 7 losses. Only 725/4,726 of pending cases could contribute to this comparison, so the observed −3.45 points among winners became −0.53 points operationally.

| Comparator on all 4,726 pending cases | Improvements | Losses | Conditional gain, pp [interval] |
|---|---:|---:|---:|
| Direct gain | 30 | 43 | −0.28 [−1.17, 0.46] |
| Guarded | 49 | 74 | −0.53 [−1.64, 0.33] |
| Triage | 53 | 78 | −0.53 [−1.66, 0.36] |
| 0.13 gated table | 81 | 66 | +0.32 [−0.68, 1.46] |
| Always measure | 390 | 256 | +2.84 [0.97, 5.07] |
| Always recalibrate | 286 | 77 | +4.42 [2.75, 6.34] |

| Recalibration price | Exclusive | Conditional correct | Triage correct | Conditional gain, pp [interval] |
|---|---:|---:|---:|---:|
| Equal | 481 | 316 | 315 | +0.21 [−5.99, 6.53] |
| Double | 244 | 156 | 182 | −10.66 [−28.31, 3.38] |

Both price-specific intervals include zero. These are comparisons within separately eligible populations. Price changes the forecasts, middle membership and probability of exclusivity. This design does not estimate a causal price interaction within a fixed common subgroup. No interaction test was registered. The adoption criteria required a positive lower bound against direct among winners, a lower bound exceeding one point over triage among pending, positive lower bounds against both fixed actions and the table among pending, and no failures. Only the fixed-action and failure criteria passed.

## Why did the predictions miss?

The following diagnostics are descriptive. In particular, the error decomposition and price-only comparison were added after seeing the holdout. No new policy was fitted to these results.

| Price | Mean predicted M win | Observed M win | Raw proxy mean | Conditional Brier | Raw proxy Brier | Conditional AUC |
|---|---:|---:|---:|---:|---:|---:|
| Equal | 37.43% | 188/481 = 39.09% | 36.79% | 0.22133 | 0.21893 | 0.655 |
| Double | 53.40% | 183/244 = 75.00% | 73.91% | 0.22735 | 0.18151 | 0.631 |
| Pooled | 42.80% | 371/725 = 51.17% | 49.28% | 0.22335 | 0.20633 | 0.722 |

The conditional Brier loss improves on the historical constant (0.27068) and table (0.23568). The raw proxy m(1−c)/(m+c−2mc) had smaller loss. At double price the conditional residual mean was −0.21601. Its square contributes 0.04666 to Brier loss, versus 0.00012 for the proxy. After mean centering the residuals, the remaining losses were 0.18069 and 0.18140. This arithmetic locates almost the entire observed Brier disadvantage in the mean level at this price. Subtracting a test-set bias would use labels unavailable in advance.

The conditional selector recovered 160/371 measurement wins and 312/354 recalibration wins. At double price, triage chose measurement in 565/576 intermediate plans. It recovered 181/183 measurement wins but only 1/61 recalibration wins. Its high accuracy there largely reflects the class mix. A retrospective rule choosing recalibration at equal price and measurement at double price would have scored 293+183 = 476/725, four more than conditional. This comparison and the lower AUC within each price caution against attributing the pooled performance to case-specific discrimination alone.

At fitted confidence of at least 65%, only 263 of 692 intermediate plans had an exclusive winner. Conditional and triage each got 197 of those right. Below the cutoff they got 275 and 300 of 462. The guarded rule therefore tied triage in aggregate while making 41 different decisions. The conditional rule trailed triage in each family on pair one (Q 82/85, R 119/120, S 147/160, T 124/132, shown as conditional hits / triage hits). Family denominators were 118, 182, 237 and 188.

## Stability, safety and cost

The repeat had 747 middle exclusive winners. Conditional identified 493, direct 513, guarded 519 and triage 521. The conditional difference from triage was +6 hits at equal prices and −34 at double price. Of the original 725 exclusive cases, 311 became ties, 370 kept the same winner and 44 reversed. The 370/414 agreement among repeated exclusive pairs cannot be used as prospective accuracy. The estimated mean discordance 0.42009 splits into 0.18607 for the mean squared scenario-specific gain and 0.23402 for within-scenario noise. The repeat shares the baseline and is never counted as an independent new subject.

| Rule | Correct of 9,000 | Inconclusive | Mean interval width | M / C among pending |
|---|---:|---:|---:|---:|
| Conditional | 6,434 | 2,566 | 0.128976 | 2,037 / 2,689 |
| Direct gain | 6,447 | 2,553 | 0.128880 | 2,212 / 2,514 |
| Guarded | 6,459 | 2,541 | 0.128807 | 2,299 / 2,427 |
| Triage | 6,459 | 2,541 | 0.128789 | 2,340 / 2,386 |
| Table | 6,419 | 2,581 | 0.128904 | 2,260 / 2,466 |
| Always measure | 6,300 | 2,700 | 0.129866 | 4,726 / 0 |
| Always recalibrate | 6,225 | 2,775 | 0.129547 | 0 / 4,726 |

All seven had 9,000 covered intervals, zero observed wrong decisions and zero failures. Every policy spent 77,430,784 additional units across subjects. The counterfactual duplicates are simulation overhead. The five-process simulation took 361.07 seconds on the recorded system, excluding audit. Timing depends on concurrent work. The [isolated audit](../results/winner/audit.json) checked 9,000 baselines, 9,452 projections and 18,904 terminal proofs. The [cross-check](../results/winner/crosscheck.json) independently reconstructed the fitted coefficients within half a billionth, replayed all draws and checked assignments and outcomes. All 40 interval endpoints agreed with the independent beta inversion within 1.39 × 10⁻¹⁰. A [four-process rerun](../results/winner/reproduction.json) matched all 9,000 uncompressed records. These checks address numerical validity and reproducibility. No rate from a synthetic sample guarantees performance on hardware.

**Limits and next experiment.** Results assume stationary response, representative balanced calibration, known preparations and independent multinomial streams. This is one threshold, margin distribution, budget and four-state design. No drift, hardware cost model or multi-block adaptation was tested. The diagnostic models do not authorize changing the action in an existing proof. Next, develop a price-aware adjustment to the raw forecast using separate development data at several prices. Compare a price-only rule, raw proxy, triage and a model with case features on fresh response families and unseen intermediate prices. Use the same baseline at each price for a paired sensitivity analysis, preserve independent future repeats and declare an all-pending contrast before sampling. This can separate a shift in the mean from better discrimination within prices.

## Reproduction

From the repository root, the first command checks the archived hashes and regenerates the analysis from audited rows. The other commands inspect a double-price example, verify the binding triage result and recheck all four possible endpoints. The [nine examples](../examples/winner/index.json) were selected for explanation after the study. The transfer example predicts 57.302% for measurement conditional on an exclusive winner. Measurement gives `at_or_below` and recalibration gives `inconclusive` on both pairs.

```sh
python -I -S experiments/winner/report.py
python -I -S experiments/winner/lookup.py examples/winner/transfer-plan.json --counts examples/winner/transfer-counts.json
python -I -S standalone/verify.py examples/winner/transfer-result.json --plan examples/winner/transfer-plan.json --initial-counts examples/winner/transfer-counts.json --increment examples/winner/transfer-increment.json
python -I -S experiments/winner/audit.py results/winner --record part_00 61
```

For full regeneration use the [installation instructions](../README.md#recompute-from-counts), fresh output paths, the archived development results and the [recorded environment](../results/winner/environment.json). Set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1. The research scripts run from the checkout. The solver and portable verifier are installable. The fit command checks the frozen model without replacing it.

```sh
python -m experiments.winner.fit results
python -m experiments.winner.simulate --out run/winner --workers 4
python -I -S experiments/winner/audit.py run/winner --workers 5
python -I -S experiments/winner/summarize.py run/winner
python -m experiments.winner.check run/winner results
python -I -S experiments/winner/diagnostics.py run/winner
python -I -S experiments/winner/figure.py run/winner
python -m experiments.winner.examples run/winner run/winner-examples
python -I -S experiments/acquisition/compare.py results/winner run/winner
python -I -S experiments/winner/report.py run/winner
python -m pytest -q
```
