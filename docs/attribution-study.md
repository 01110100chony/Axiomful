# Which observed frequencies improve acquisition?

**The subject's main measurements explain most of the improvement in this experiment.** Among 3,951 pending subjects, restoring the main vector to the resolution score contributed an estimated **+12.79 percentage points** to the probability of a correct decision. Restoring the calibration table contributed **−0.87 points**. The simultaneous interval for calibration includes zero and extends outside the ±2-point equivalence margin. The evidence does not justify removing calibration from the score. Every scientific proof still requires the subject's actual calibration.

[Prespecified protocol](../experiments/attribution/PROTOCOL.md) · [Population definitions and seed](../experiments/attribution/protocol.json) · [Method and derivations](attribution-method.md) · [All seven contrasts](../results/attribution/primary.csv) · [Decision criteria](../results/attribution/criteria.json)

![Simultaneous bounds on the contribution of the two streams and replication](../results/attribution/effects.svg)

## What changed in the experiment?

We generated 8,000 independent subjects and 8,000 independent donor baselines matched to their respective subjects' populations. Each subject sampled one of the ten [v0.4 populations](frequency-study.md#what-was-held-constant) with equal probability. The target was the last of four states. The question was whether its true probability exceeded 0.25. Every baseline had 12,288 main observations and 3,072 observations for each of four calibration columns. Both options cost another 12,288 units. Error allocation was 0.025 per branch for an overall 0.05.

The actual subject baseline alone determined eligibility. All four arms stopped immediately on the same 4,049 subjects. On the remaining 3,951 we independently varied which of the two streams came from the subject or its donor for scoring. Each combination used exactly the same decision algorithm. Only the original subject observations and that subject's potential increments were used to judge the selected action. A donor is a simulation control requiring knowledge of the population. It supplies a new noisy observation of the same response. It does not model absence of calibration.

| Subject streams retained in the score | Measure | Calibrate | Correct if pending | Rate if pending | Correct among all 8,000 | Mean interval width if pending |
|---|---:|---:|---:|---:|---:|---:|
| Both | 1,948 | 2,003 | 2,685 | 67.96% | 6,734 | 0.06786 |
| Main only | 1,848 | 2,103 | 2,707 | 68.51% | 6,756 | 0.06791 |
| Calibration only | 1,259 | 2,692 | 2,167 | 54.85% | 6,216 | 0.06846 |
| Neither | 1,166 | 2,785 | 2,214 | 56.04% | 6,263 | 0.06849 |

All four strategies spent 48,549,888 additional units in total, or 6,068.736 per subject. The independent control samples were simulation inputs and are excluded from the subject's budget. The ordinary policy obtained 471 additional correct decisions relative to replacing both streams. This is +11.92 points among pending subjects and +5.89 points across the entire experiment. There were 1,422 action switches, 547 gains and 76 losses. A switch only affects the endpoint if one continuation resolves the question and the other does not. The ordinary policy missed 245 opportunities in hindsight. [All actions, costs, coverage and widths](../results/attribution/summary.csv)

## How much came from each stream?

We restored one stream at a time, in both orders. Restoring the main vector first means holding donor calibration fixed. Restoring it last means holding subject calibration fixed. Averaging these two changes gives the main contribution. The calibration contribution uses the same two paths. This allocation splits the interaction equally. Negative estimates are possible, so contributions need not fall between zero and the total.

| Effect among pending subjects | Gain in points | Paired Monte Carlo SE | Simultaneous 95% interval |
|---|---:|---:|---:|
| Both restored | +11.92 | 0.60 | [9.64, 14.17] |
| Main restored first | +12.48 | 0.56 | [10.48, 14.43] |
| Main restored last | +13.11 | 0.59 | [10.96, 15.22] |
| Calibration restored first | −1.19 | 0.30 | [−2.41, 0.03] |
| Calibration restored last | −0.56 | 0.36 | [−2.07, 0.95] |
| Main contribution | +12.79 | 0.54 | [10.72, 14.83] |
| Calibration contribution | −0.87 | 0.27 | [−2.24, 0.49] |
| Main minus calibration contribution | +13.67 | 0.60 | [11.45, 15.84] |
| Interaction | +0.63 | 0.39 | [−2.10, 3.36] |

The direct difference between contributions exceeds the prespecified two-point threshold even at its lower endpoint. Restoring the subject's calibration after its main vector lost 22 decisions on balance, with 93 gains and 115 losses. Its interval allows zero plus both modest improvement and loss. Neither calibration path established equivalence or harm. No prespecified evidence establishes an interaction or rules out a meaningful one. Do not choose an artificial donor intervention as an operational policy based on the largest observed rate.

We protected the six pairwise contrasts plus the replication with a family error of 0.05. We bounded the probabilities of paired gains and losses by exact binomial inversion with a tail budget of 0.05/28. The [derived component intervals](../results/attribution/components.csv) follow by intersecting two algebraically equivalent enclosures on that simultaneous event. They can be conservative. Criteria use rational endpoints, while displayed values are rounded. Monte Carlo SEs describe the paired sampling variation. The intervals govern the decisions. [Statistical details](attribution-method.md#simultaneous-uncertainty)

## Replication and dependence on eligibility

The earlier study only compared trials where both the subject and the independently drawn donor were pending. We repeated that prespecified comparison with fresh draws. On 2,397 such pairs, the ordinary policy resolved 1,506 cases correctly and the donor choice resolved 1,390. There were 163 gains and 47 losses. The difference was **+4.84 points** with simultaneous interval **[2.46, 7.20]** and paired SE 0.60 points. The [previous estimate](frequency-study.md#does-the-particular-sample-matter) was +4.37 points [1.17, 7.52]. The samples were kept separate.

The main result includes 1,554 additional pending subjects whose donors would have stopped. For that group the experiment forces the donor score to rank continuations that the donor itself would never need. A post-hoc breakdown found 355 net gains there, or +22.84 points. This explains why the main and replication averages differ. The +11.92-point result should not be applied to donors that are themselves pending. [Descriptive breakdown by donor status](../results/attribution/diagnostics.csv)

## Heterogeneity and limits

The overall result depends on the instrument mixture. The following are exploratory, conditional on the subject being pending. Values compare both original streams with both replaced.

| Response | Pending | Net gains | Gain in points |
|---|---:|---:|---:|
| Clean | 789 | 293 | +37.14 |
| Middle | 714 | 70 | +9.80 |
| Leaky | 1,049 | 2 | +0.19 |
| Narrow Gaussian | 1,257 | 80 | +6.36 |
| Two-bit readout | 142 | 26 | +18.31 |

The clean response accounted for 293 of the 471 net gains. Dropping it in a post-hoc sensitivity calculation leaves 178 gains over 3,162 pending subjects, or +5.63 points. Below the threshold the gain was +14.51 points and above it +10.04. No simultaneous inference was assigned to these subgroups. [Exploratory paired tables](../results/attribution/exploratory.csv)

All evidence is synthetic. The result concerns matching observed fluctuations within a population at fixed cost and symmetric protection. It does not establish that measuring is always better than recalibrating, that a noisy calibration can be ignored, or that the rule transfers to drifting hardware. A useful next test would compare a cheaper score driven by the main frequencies and a precommitted independent response estimate with the full resolution score. Price that estimate explicitly, keep the full observed calibration in every scientific proof and use fresh populations. The default policy remains unchanged.

## Validation and reproducibility

The [isolated audit](../results/attribution/audit.json) verified 51,461 enclosures. They include 8,000 initial subject proofs, 3,951 donor eligibility checks, 7,902 subject terminal proofs and 31,608 hypothetical projections. No projection fallback, failed fit or wrong decision was observed. The 32,000 arm outcomes all covered the generating probability. There were only 8,000 independent subjects. Zero observed errors cannot establish zero risk.

The [numerical cross-check](../results/attribution/crosscheck.json) regenerated every baseline, population label and increment from the seed. It checked component identities by matrix multiplication and compared all 115 direct intervals to SciPy beta quantiles, with maximum discrepancy below 1.81 × 10⁻¹⁰. A separate [score diagnostic](../results/attribution/score-check.json) rebuilt dense LP constraints, predictive covariance matrices and normal probabilities in binary64. Across 31,608 scores the maximum absolute probability difference was below 9.67 × 10⁻¹³. There were 41 action comparisons within twice the diagnostic tolerance of 10⁻⁸ and no ranking reversals outside that zone. The portable checker replays all comparisons on the original tick grid, including close calls. Numerical agreement does not establish statistical calibration of the forecasts.

### Reproduction

The [first run](../results/attribution/environment.json) took 294.14 seconds with four local workers on Windows using CPython 3.12.10, NumPy 2.3.5 and SciPy 1.17.0. An independent process repeated the same seeds under concurrent load in 318.73 seconds. The [replay](../results/attribution/replay.json) matched all 8,000 uncompressed records byte for byte across 16 streams. It checks reproducibility and adds no independent observations. The local protocol hashes establish file identity, without an external time stamp.

From the project root after [installation](../README.md#recompute-from-counts), check a single example or validate all archived records with standard Python. The full audit rewrites the derived outcome streams and tables.

```sh
python -I -S experiments/attribution/audit.py results/attribution --record part_00 4
python -I -S experiments/attribution/audit.py results/attribution
python -I -S experiments/attribution/summarize.py results/attribution
python -I -S experiments/attribution/diagnostics.py results/attribution
python -I -S experiments/attribution/figure.py results/attribution
```

The numerical diagnostics require the installed package. For a full replay use new output directories.

```sh
python -m experiments.attribution.check results/attribution
python -m experiments.attribution.verify_scores results/attribution
python -m experiments.attribution.simulate --out run/attribution-new
python -I -S experiments/acquisition/compare.py results/attribution run/attribution-new
python -m experiments.attribution.examples results/attribution --out run/attribution-examples
```

The [examples](../examples/attribution/index.json) are the first trials in archive order in which replacing each input alone changed the action. Trial 3 illustrates replacing the main frequencies and trial 4 replacing calibration. In both examples the original request is measurement and the verified result remains inconclusive. In trial 4 recalibration would have resolved the question. Only the observed request and subject increment appear in the portable terminal example. No selection on terminal success was used.
