# AXIOM 0.9 · When to measure and when to recalibrate

**The starting sample ratio separated the clearest cases.** When N/K was 1/4, measurement won in all four tested groups. At N/K = 4, recalibration won in all four. With equal sample totals, recalibration won for low observed contrast. The two high-contrast comparisons remained unresolved. N counts main observations and K counts calibration observations across all prepared states.

**Keep triage as the research reference.** A conditional selector fitted on separate data changed 233 choices, gained 13 correct decisions and lost 17 relative to triage. Its gain was −0.07 percentage points with a simultaneous interval of [−0.53, +0.39]. This misses the required improvement of more than one point. The study adds a cohort lookup and leaves the public policies and defaults unchanged.

![Action advantages in twelve synthetic cohorts](../results/advantage/effects.svg)

## Design and decision rule

The [v0.8 study](choice-study.md) held the size ratio and the budget fixed. The [new protocol](../experiments/advantage/PROTOCOL.md) varies both and uses a measured contrast available before acquisition. We froze the design locally and used 4,800 fresh development subjects for a single prespecified fit. Six development and eight separate validation response matrices appear in the [configuration](../experiments/advantage/protocol.json). No v0.8 subject entered the fit or the intervals. There was no external registration.

The 9,600 validation subjects were sampled independently from a new synthetic mixture. Initial totals N + K were 20,480. Each of four prepared states received K/4 observations. The two alternative blocks were priced equally, with B extra main draws or B/4 additional calibration draws per state. Recalibrating sampled an unchanged response. The target was whether column 3 had true mass strictly above 0.25. The cross region, independent streams, symmetric two-prefix protection and the entire numerical triage gate were held fixed.

The empirical contrast is the largest absolute difference across rows between the target calibration frequency and the average frequency of the other three columns. A value of 0.50 or higher is high contrast. The [method](advantage-method.md) details sampling, the score, paired inference, and the distinction between a cohort effect and a scientific target interval.

## Where each action won

There were 3,857 initial stops and 5,743 pending cases. All pending baselines admitted feasible values on both sides of the threshold. There was no same-data refinement attempt. Each pending case yielded two verified potential paths. The table reports correct decisive answers. M only and C only count discordant successes. The gain is measurement minus recalibration, in percentage points among all pending cases in the row. Intervals are shown to the nearest 0.01 point. The [exact bounds](../results/advantage/summary.json) control the joint error of these 12 comparisons and six policy comparisons below at 5%.

| N / K | B | Contrast | Pending | M correct | C correct | M only | C only | Gain [simultaneous interval] | Advantage |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1/4 | 4,096 | Low | 455 | 202 | 66 | 152 | 16 | +29.89 [+19.35, +39.44] | Measure |
| 1/4 | 4,096 | High | 465 | 236 | 51 | 191 | 6 | +39.78 [+29.91, +48.35] | Measure |
| 1/4 | 16,384 | Low | 448 | 341 | 179 | 178 | 16 | +36.16 [+25.15, +45.96] | Measure |
| 1/4 | 16,384 | High | 454 | 401 | 141 | 260 | 0 | +57.27 [+48.08, +64.64] | Measure |
| 1 | 4,096 | Low | 373 | 61 | 107 | 16 | 62 | −12.33 [−21.86, −2.29] | Recalibrate |
| 1 | 4,096 | High | 287 | 83 | 96 | 31 | 44 | −4.53 [−17.36, +8.54] | Unclear |
| 1 | 16,384 | Low | 384 | 176 | 298 | 10 | 132 | −31.77 [−41.75, −20.53] | Recalibrate |
| 1 | 16,384 | High | 308 | 193 | 214 | 42 | 63 | −6.82 [−20.49, +7.19] | Unclear |
| 4 | 4,096 | Low | 714 | 18 | 302 | 0 | 284 | −39.78 [−45.78, −32.96] | Recalibrate |
| 4 | 4,096 | High | 617 | 29 | 323 | 1 | 295 | −47.65 [−54.32, −39.81] | Recalibrate |
| 4 | 16,384 | Low | 692 | 64 | 600 | 0 | 536 | −77.46 [−82.30, −70.99] | Recalibrate |
| 4 | 16,384 | High | 546 | 127 | 494 | 1 | 368 | −67.22 [−73.64, −58.94] | Recalibrate |

### Which differences between groups are supported?

Subtracting endpoints of the simultaneous intervals yields conservative bounds for differences in the gains. See `moderators` in the [summary](../results/advantage/summary.json).

* **Starting ratio.** Moving from 1/4 to 4 shifted the gain toward calibration in all four comparisons at fixed budget and contrast. The smallest estimated shift was −69.67 points [−85.22, −52.32]. Differences of two signed gains can exceed 100 points.
* **Budget.** At N/K = 4, the larger block increased the calibration advantage by 37.68 points [25.21, 49.34] at low contrast and 19.57 points [4.63, 33.83] at high contrast. The other four budget differences included zero. The two budgets have different absolute costs. A larger gain difference does not establish better value per unit spent.
* **Contrast.** At B = 16,384, high minus low contrast shifted the gain toward measurement by 21.11 points [2.12, 39.49] at N/K = 1/4 and 24.95 points [0.04, 48.94] at N/K = 1. The second lower bound barely clears zero. The remaining four contrast differences included zero. Different detector geometries and threshold margins contribute to these conditional groups. A causal claim about contrast alone would exceed the design.

The baseline composition matters. In [one recorded exception](../examples/advantage/index.json), N/K was 1/4, the budget was 16,384 and contrast was low. Measurement was favored in the cohort and chosen by triage. It remained inconclusive while recalibration resolved the target at or below the threshold. The group result cannot determine which future fluctuation will occur for an individual subject.

## Did the fitted selector improve the decision?

The [development model](../results/advantage/model.json) used 2,779 pending cases. It estimates the signed difference between the two potential outcomes in each group and forecast band, with shrinkage toward the current forecast. Ten of 36 bins were empty. No validation subject used an empty bin. The rule was frozen before validation. This evaluation does not tune or select another rule on these results.

| Rule | Measure | Recalibrate | Correct / 5,743 | Inconclusive | Mean width when pending | Correct / 9,600 |
|---|---:|---:|---:|---:|---:|---:|
| Triage | 1,927 | 3,816 | 3,646 (63.49%) | 2,097 | 0.14259 | 7,503 |
| Learned | 2,160 | 3,583 | 3,642 (63.42%) | 2,101 | 0.14217 | 7,499 |
| Size balance | 3,174 | 2,569 | 3,412 (59.41%) | 2,331 | 0.14498 | 7,269 |
| Always measure when pending | 5,743 | 0 | 1,931 (33.62%) | 3,812 | 0.17044 | 5,788 |
| Always recalibrate when pending | 0 | 5,743 | 2,871 (49.99%) | 2,872 | 0.14903 | 6,728 |

| Paired comparison | Wins | Losses | Gain in pp [simultaneous interval] |
|---|---:|---:|---:|
| Learned − triage | 13 | 17 | −0.07 [−0.53, +0.39] |
| Learned − size balance | 272 | 42 | +4.00 [+2.72, +5.27] |
| Learned − measure | 1,755 | 44 | +29.79 [+27.42, +32.08] |
| Learned − recalibrate | 838 | 67 | +13.43 [+11.45, +15.37] |
| Triage − measure | 1,772 | 57 | +29.86 [+27.44, +32.21] |
| Triage − recalibrate | 825 | 50 | +13.49 [+11.59, +15.37] |

All 233 overrides moved from recalibration to measurement. Of those, 203 left correctness unchanged. In the two high-contrast groups with equal starting totals, 124 overrides yielded 12 wins and 14 losses. This [post hoc diagnostic](../results/advantage/diagnostics.json) highlights where further research might help. It is separate from the 18 comparisons. The [per-response results](../results/advantage/responses.json) are descriptive.

Because all gates were shared and both blocks had equal price, each policy spent 58,322,944 units across validation, averaging 6,075.31 per subject or 10,155.48 when pending. In hindsight 3,753 pending cases had at least one correct potential outcome. Triage missed 107 and the learned rule missed 111. This ceiling uses future observations, so it need not be achievable by any baseline-only rule.

## Audit and the one missed target

Across development and validation, isolated Python checked 14,400 initial proofs, 17,044 hypothetical projections and 17,044 potential endpoints. All **48,488** checks passed. The [development](../results/advantage/development/audit.json) and [validation](../results/advantage/validation/audit.json) audits share evidence across arms. No validation rule produced an incorrect decisive answer. There was one target exclusion in the fixed recalibration control, which covered 9,599 of 9,600 targets. The other four rules covered all 9,600 in these simulations.

For [validation shard 09, subject 244](../results/advantage/diagnostics.json) the simulated target was 0.275. Row 3 of the main stream had 1,027 counts in 4,096 draws. Its true probability was 0.27575 and its initial upper bound was 0.2708384918. Direct integer summation gives a left-tail probability of about 0.00016058, below the assigned 0.001875. The same row remained excluded under recalibration because that block left the main counts unchanged. The resulting target interval rounded outward to [0.217133, 0.274759]. It missed 0.275 but contained 0.25, correctly triggering an inconclusive report. Measurement covered the true target and also remained inconclusive. A valid proof about the observed boxes does not guarantee that every simulated truth falls inside them.

The [independent numerical check](../results/advantage/crosscheck.json) reproduced all 14,400 random inputs, all 36 training bins and all 18 intervals. The maximum forecast discrepancy was below 9.75 × 10⁻¹³. The largest outward discrepancy from independent beta quantiles was below 1.62 × 10⁻¹⁰. Regeneration with three workers matched the uncompressed [4,800 development](../results/advantage/development/replay.json) and [9,600 validation records](../results/advantage/validation/replay.json) byte for byte. Original generation used five workers and took 118.48 and 245.87 seconds respectively. Repeat times were 195.28 and 355.72 seconds. Tasks overlapped on the host. These are elapsed times under load, unsuitable for comparing worker counts. See the [environment](../results/advantage/validation/environment.json).

## Limits and next test

The design covers only the specified four-state mixtures, independent stationary streams, representative calibration, equal prices and one possible additional block. The observed groups can have different proportions of pending subjects. This experiment provides no threshold for intermediate ratios and no conclusion about real detectors or correlated streams. It cannot establish that the learned rule and triage are equivalent.

A focused follow-up could test whether joint information from several response rows predicts which block will resolve ambiguous cases near equal starting totals. Vary ratios near one and response geometry independently of the threshold margin. Use fresh responses, new seeds and a frozen rule. Keep the two fixed controls and triage. The present outcomes are development material for any such future rule.

## Reproduction

From the repository root, use the [installation instructions](../README.md#recompute-from-counts). To inspect the cohort, verify an individual decision and reproduce the target exclusion without a solver, run

```sh
python -I -S experiments/advantage/lookup.py examples/advantage/measure-plan.json --counts examples/advantage/measure-counts.json
python -I -S standalone/verify.py examples/advantage/measure-result.json --plan examples/advantage/measure-plan.json --initial-counts examples/advantage/measure-counts.json --increment examples/advantage/measure-increment.json
python -I -S experiments/advantage/audit.py results/advantage/validation --development results/advantage/development --record validation_09 244
```

To repeat the complete experiment, start with a fresh output directory. Set `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1` before running Python. The supplied lookup and analysis utilities live in the repository. The wheel supplies the solver and portable proof package.

```sh
python -m experiments.advantage.simulate development --out run/advantage/development --workers 3
python -I -S experiments/advantage/audit.py run/advantage/development --workers 3
python -I -S experiments/advantage/fit.py run/advantage/development run/advantage/model.json
python -m experiments.advantage.simulate validation --out run/advantage/validation --model run/advantage/model.json --workers 3
python -I -S experiments/advantage/audit.py run/advantage/validation --development run/advantage/development --workers 3
python -I -S experiments/advantage/summarize.py run/advantage
python -m experiments.advantage.check run/advantage
python -I -S experiments/advantage/diagnostics.py run/advantage
python -I -S experiments/advantage/figure.py run/advantage
python -m experiments.advantage.examples run/advantage run/advantage-examples
python -I -S experiments/acquisition/compare.py results/advantage/development run/advantage/development
python -I -S experiments/acquisition/compare.py results/advantage/validation run/advantage/validation
python -m pytest -q
```

Use the same audit and analysis commands with `results/advantage` to rebuild the included derived reports. Regeneration and fitting refuse existing destinations. The comparison verifies local stream identity and cannot authenticate provenance.
