# AXIOM 0.16 · Can we anticipate triage losses?

**The warnings located higher-risk cases. The extra dispersion features did not demonstrate additional predictive value. Keep triage.** In 3,551 pending subjects the full detector flagged 703 and found 120 of the 210 cases where the alternative alone succeeded. The reduced detector also found 120. Blindly switching on every full alert would have cost 89 correct decisions. The selective policy gained three, with a simultaneous interval spanning zero.

![Alert sensitivity and consequences of reversing triage](../results/uncertainty/effects.svg)

## Test design

A loss means the rejected action alone gave a correct decisive answer. A win means only triage did so. Both correct and neither correct are ties. A loss is distinct from a wrong scientific declaration. Both potential outcomes are available in the simulator. A one-action log does not normally reveal either exclusive category.

The [local protocol](../experiments/uncertainty/PROTOCOL.md), [configuration](../experiments/uncertainty/protocol.json), [model](../experiments/uncertainty/model.json) and [mathematical notes](uncertainty-method.md) specify the development decisions and confirmatory criteria. Training used only the 0.15 archive. An initial top-fifth intervention changed 71/8,451 historical choices and missed the 1% development minimum. Before new sampling we lowered the intervention risk cutoff to 10% while retaining a strict estimated advantage for the alternative. This changed 106 historical choices. The risk alert threshold stayed at 15.2333%. This distinction matters when interpreting a warning.

The test uses 6,000 new independent four-state subjects from four new response matrices, with seed 691420357, 20 streams and 300 subjects per stream. The design independently crossed budgets of 12,288, 16,384 and 20,480 with prices 1, 4/3 and 8/5. Only 16,384 was present in training. Each baseline used 8,192 or 8,960 measurements and balanced calibration to 20,480 total observations. The strict query was whether state 3 exceeds 0.25. Margins were 0.045 through 0.095 on either side. The non-target composition and observed row order varied independently. Symmetric cross triage used α = 0.05 and froze priority rows. All actions and alerts were locked before two independent future pairs, conditional on the shared latent scenario and baseline.

There were 2,449 common immediate stops and no numerical retries. The remaining 3,551 had 210 losses, 463 exclusive wins and 2,878 ties on the first pair. Only that pair contributes to the 26 confirmatory quantities. All intervals below are conservative simultaneous 95% bounds from exact binomial inversion with multiplicity control. The [full summary](../results/uncertainty/summary.json) retains counts, rational endpoints, policy totals and strata. AUC, Brier loss, repeats and subgroup analyses are descriptive.

## 1. Can a warning locate triage losses?

**Yes in this design.** The full model flagged 19.80% of pending cases. The loss rate was 120/703 = 17.07% [12.69, 22.17] among alerts and 90/2,848 = 3.16% [2.19, 4.39] elsewhere. The descriptive risk ratio is 5.40. The two simultaneous bounds establish enrichment. They also show that most flagged cases did not result in a loss.

| Detector | Alerts | Losses caught | Loss rate among alerts, % [bounds] | Sensitivity, % [bounds] | AUC | Brier loss |
|---|---:|---:|---:|---:|---:|---:|
| Full, including dispersion | 703 | 120 | 17.07 [12.69, 22.17] | 57.14 [45.53, 68.23] | 0.8294 | 0.051076 |
| Reduced, without added dispersion | 698 | 120 | 17.19 [12.78, 22.33] | 57.14 [45.53, 68.23] | 0.8295 | 0.051063 |
| Raw loss proxy | 687 | 123 | 17.90 [13.38, 23.15] | 58.57 [46.96, 69.56] | 0.8305 | 0.050927 |
| Small score gap | 771 | 5 | 0.65 [0.08, 2.25] | 2.38 [0.30, 8.07] | 0.3474 | — |
| Rank reversal proxy alone | 680 | 47 | 6.91 [4.12, 10.69] | 22.38 [13.78, 33.02] | 0.6471 | — |

The two ranking proxies have no Brier entry because their numerical scales do not estimate the loss probability. Cutoffs were fixed using the historical upper fifth and differ in test alert volume. The raw proxy is (1−a)b, where a and b are the resolution scores for the chosen and rejected actions. It is an independence approximation. Its point estimates are competitive, but no superiority over the full or reduced models was established.

**Why a narrow gap failed.** In an exploratory check after scoring, 750 of 771 small-gap alerts had both forecast scores at or below 5%. Those 750 yielded 749 ties, one exclusive triage win and no losses. Overall 753 of the 771 small-gap alerts left both actions inconclusive. Very similar chances of success can simply mean neither action is likely to help. The 5% diagnostic was not used to retune the rule.

## 2. Does explicitly modeling dispersion help beyond the existing forecasts?

The full and reduced detectors overlapped on 679 alerts and 118 caught losses. Full alone flagged 24 cases and caught two losses. Reduced alone flagged 19 and also caught two. Paired sensitivity changed by **0.00 percentage points [−7.17, +7.17]**. The false positive rate among 3,341 nonlosses changed by +0.15 points [−0.77, +1.17]. Neither the positive sensitivity requirement nor the predeclared upper limit of +1 point on extra false positives passed. This does not establish equivalence.

| Full minus comparator | Sensitivity difference, pp [bounds] | False positive difference, pp [bounds] |
|---|---:|---:|
| Reduced | 0.00 [−7.17, 7.17] | +0.15 [−0.77, 1.17] |
| Raw proxy | −1.43 [−8.07, 6.44] | +0.57 [−0.48, 1.94] |
| Small gap | +54.76 [36.83, 66.89] | outside family |
| Rank reversal | +34.76 [14.81, 55.48] | outside family |

The reduced fit still uses resolution scores computed with uncertainty. A negative result for the additional terms does not show that projected uncertainty is useless. The full Brier loss minus reduced was +0.0000125 with paired standard error 0.0000333. Mean predicted risk was 6.68% versus 5.91% observed. For alerts the corresponding values were 19.40% and 17.07%. The five fixed risk bins in the summary show some overprediction, including 10–20% where the mean prediction was 15.09% and 105/839 = 12.51% were losses.

## 3. Should a warning change the action?

Among full alerts the alternative alone succeeded on 120 cases, triage alone on 209, and 374 tied. Conditional on a unique winner the alternative therefore won **36.47% [27.96, 45.63]** among alerts, below one half even at the simultaneous upper limit. Its corresponding rate without alerts was 26.16% [18.79, 34.61]. Automatic reversal decreased success by **2.51 points [0.68, 4.84]** across all pending subjects. This is the cost of a specific intervention, not the cost of displaying a warning.

The selective rule required estimated loss risk of at least 10% and a conditional loss probability above 50%. It changed 44 choices, improving nine, worsening six and tying on 29. It scored 3,882 correct decisions across all 6,000 cases versus 3,879 for triage. The predeclared one-point gain over triage is above the simultaneous upper bound. The fitted policy remains experimental and the public solver is unchanged.

| Comparator | Selective improvements | Selective losses | Selective gain on pending, pp [bounds] |
|---|---:|---:|---:|
| Triage | 9 | 6 | +0.084 [−0.571, 0.778] |
| Reduced selective rule | 4 | 4 | 0.000 [−0.559, 0.559] |
| Blindly flip all full alerts | 206 | 114 | +2.591 [0.767, 4.910] |
| Always measure | 239 | 111 | +3.605 [1.588, 6.076] |
| Always recalibrate | 227 | 96 | +3.689 [1.715, 6.102] |

## 4. Stability and matched budgets

On the independent repeat, triage lost 220 times. Full alerts caught 120 of them, the reduced model 121 and the raw proxy 122. Full AUC was 0.8175. The selective rule again gained three decisions. Blind reversal lost 99. These are dependent replications at the same baselines.

| First pair | Repeat triage win | Repeat tie | Repeat triage loss |
|---|---:|---:|---:|
| Triage win | 245 | 196 | 22 |
| Tie | 219 | 2,555 | 104 |
| Triage loss | 17 | 99 | 94 |

Of 210 first losses only 94 recurred. Among the 120 flagged first losses, 57 recurred, 55 became ties and eight reversed. The [repeat diagnostics](../results/uncertainty/diagnostics.json) split the average two-pair Brier loss 0.05231 into 0.03407 of within-scenario sampling noise and 0.01824 of mean squared distance from the latent scenario risk. This second component also includes hidden scenario variation. Two draws do not identify the optimal action for an individual baseline.

| Stratum | Pending | Losses | Alerts | Losses caught | Selective net successes |
|---|---:|---:|---:|---:|---:|
| Budget 12,288 | 1,183 | 65 | 223 | 36 | +2 |
| Budget 16,384 | 1,192 | 79 | 231 | 47 | +1 |
| Budget 20,480 | 1,176 | 66 | 249 | 37 | 0 |
| Price 1 | 1,168 | 55 | 208 | 26 | 0 |
| Price 4/3 | 1,153 | 87 | 241 | 52 | +2 |
| Price 8/5 | 1,230 | 68 | 254 | 42 | +1 |

Each subject belongs to one budget and one price row. Full AUC ranged from 0.782 to 0.871 across the four response families. Family net changes versus triage were +2, −1, +4 and −2. Sparse switches prevent a stable family-specific prescription.

**Companion control.** For 697 baselines at budget 12,288 and unit price, a second locked plan at budget 16,384 and price 4/3 shared exactly 12,288 calibration draws. Among the 414 pending companions, increasing the main block by 4,096 improved 27 and worsened six outcomes. Measurement successes rose from 135 to 156, a gain of +5.07 points [0.22, 12.46]. Recalibration succeeded on 155 under either design. Triage changed action 68 times and the full alert changed 18 times. Companions never count as new subjects. This controls calibration availability while changing the measurement block.

## Engineering, validity and next hypothesis

All six primary policies had 6,000 covered intervals, zero observed wrong threshold declarations and zero failures. Triage made 1,992 measurement and 1,559 calibration requests, with mean final width 0.135050 and 2,121 inconclusive results. The selective rule made 1,966 and 1,585 requests, with width 0.135076 and 2,118 inconclusives. Both spent 58,150,912 additional units across the primary cases. No zero-variance fallback was triggered. The [first simulation](../results/uncertainty/environment.json) took 312.14 seconds with five processes under concurrent local load.

The [portable audit](../results/uncertainty/audit.json) checked 6,697 plan baselines, 7,930 projections and 15,032 terminal proofs, totaling 29,659 verification operations. This includes repeated checks of shared companion inputs. The [three-process rerun](../results/uncertainty/reproduction.json) matched all 6,000 uncompressed records. The [independent numerical check](../results/uncertainty/crosscheck.json) replayed all samples, recalculated 3,965 pending plans and reproduced all 52 confidence endpoints within 1.70 × 10⁻¹⁰. Fitted coefficients agreed within half a billionth. The installed wheel reproduced the repeated-loss example plan and result exactly. Local digests support consistency checks and cannot authenticate the freeze date.

The repeated-loss example at part_00, replica 90 predicted 22.62% loss risk and 42.23% conditional loss probability. Both future pairs favored recalibration while the binding measurement remained inconclusive. The protected-win example at replica 19 also triggered a warning. In its first pair only the selected recalibration returned a decisive correct answer. Together they show why evaluating a detector requires all cases.

This is a synthetic, stationary, balanced four-state study with a single threshold and one extra block. It assumes representative calibration, known preparation and independent streams. The warning scores are empirical diagnostics. No hardware validation, drift tolerance or guaranteed screening rate follows from the interval proof. **Next test** whether repeated conditional simulations near the decision boundary can distinguish stable alternative advantages from ties and reversals. Use separate draws for internal prediction and external assessment, compare with the cheap raw proxy and triage under a fixed computational budget, and keep abstention when the estimated direction is unresolved.

## Reproduction

Use CPython 3.12 from the checkout. These commands use the standard library. The first reads both stream types, checks digests against the local audit manifest and recomputes the study. The lookup takes only a verified baseline plan and matching counts. The final command verifies the outcome of the actual triage request. Research recommendations cannot substitute a different increment into an existing plan.

```sh
python -I -S experiments/uncertainty/report.py
python -I -S experiments/uncertainty/lookup.py examples/uncertainty/repeated-loss-plan.json --counts examples/uncertainty/repeated-loss-counts.json
python -I -S experiments/uncertainty/lookup.py examples/uncertainty/protected-win-plan.json --counts examples/uncertainty/protected-win-counts.json
python -I -S standalone/verify.py examples/uncertainty/repeated-loss-result.json --plan examples/uncertainty/repeated-loss-plan.json --initial-counts examples/uncertainty/repeated-loss-counts.json --increment examples/uncertainty/repeated-loss-increment.json
```

The [examples](../examples/uncertainty/index.json) are illustrative selections made after scoring. To verify both actions and both repeats of an example, run the audit script on results/uncertainty with `--record` followed by the shard and zero-based replica from the index. For the matched example, use the same counts file with either matched-plan.json or matched-companion.json.

To regenerate, follow the [installation instructions](../README.md#recompute-from-counts), retain the 0.15 pricing archive, set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1, and use fresh output paths. The fit command checks the frozen development model. An installed package supplies the numerical solver and portable verifier. The research models are in the checkout.

```sh
python -m experiments.uncertainty.fit results/pricing
python -m experiments.uncertainty.simulate --out run/uncertainty --workers 3
python -I -S experiments/uncertainty/audit.py run/uncertainty --workers 4
python -I -S experiments/uncertainty/summarize.py run/uncertainty
python -I -S experiments/uncertainty/diagnostics.py run/uncertainty
python -I -S experiments/uncertainty/figure.py run/uncertainty
python -m experiments.uncertainty.check run/uncertainty results/pricing
python -m experiments.uncertainty.examples run/uncertainty run/uncertainty-examples
python -I -S experiments/acquisition/compare.py results/uncertainty run/uncertainty
python -I -S experiments/uncertainty/report.py run/uncertainty
python -m pytest -q
```
