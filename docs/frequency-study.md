# Do experimental frequencies improve the autonomous choice?

**Yes, under a common stopping rule and error allocation in the tested mixture.** The resolution policy delivered 187 more correct decisions than measuring whenever the baseline was inconclusive. It delivered 473 more than always adding calibration data in that situation. The simultaneous lower bounds exceeded the two-point practical margin against both controls. A second test using an independent sample of the same population found evidence that frequencies from the particular experiment mattered.

**A fixed design still answered more questions when allowed to spend the full block every time.** Precommitted measurement produced 181 more correct answers than the resolution policy. It required 2,420 more acquisition blocks. No policy has been promoted to the default.

[Protocol recorded before simulation](../experiments/frequencies/PROTOCOL.md) · [Seed and settings](../experiments/frequencies/protocol.json) · [Mathematical interpretation](frequency-method.md) · [Primary contrasts](../results/frequencies/primary.csv) · [Decision criteria](../results/frequencies/criteria.json)

## What was held constant?

Each of 4,800 independent subjects began with 12,288 main draws and 12,288 calibration draws spread uniformly across four columns. The question was whether the last state probability exceeded 0.25. Each new block cost 12,288 and bought either that many main draws or 3,072 calibration observations per state. The symmetric adaptive design used 0.025 for each possible terminal branch and the shared baseline. A fixed design used 0.05 at one terminal analysis. A stop cost zero additional units.

Each subject independently drew one of ten equally probable populations, with five responses and two sides of the threshold. No population label, generating probability or future draw entered a planner. Each subject also had an independently sampled donor baseline under exactly the same response and true probabilities. Both plans were locked before either potential continuation of the subject was generated. The donor never contributed data to a subject interval. The study used one acquisition decision per subject.

| Response | True probability below / above | Subjects | Protected measure correct | Protected calibrate correct | Resolution correct | Contrast correct |
|---|---:|---:|---:|---:|---:|---:|
| Clean | 0.234 / 0.266 | 965 | 882 | 570 | 884 | 882 |
| Middle | 0.220 / 0.280 | 980 | 870 | 812 | 873 | 858 |
| Leaky | 0.177 / 0.323 | 927 | 631 | 789 | 789 | 789 |
| Narrow Gaussian | 0.220 / 0.280 | 963 | 513 | 465 | 539 | 513 |
| Two-bit readout | 0.219 / 0.281 | 965 | 964 | 938 | 962 | 964 |

The first three responses are stress tests constructed to span different relative sources of uncertainty. The last two reuse the earlier population definitions. The population proportions are experimental choices. The crossover is important. For example, protected measurement led calibration by 312 decisions on the clean response, while calibration led by 158 on the leaky response. A different mixture could change the result.

## Decision performance

| Policy | Stop | Measure | Calibrate | Correct | Inconclusive | Correct rate | Mean additional spend |
|---|---:|---:|---:|---:|---:|---:|---:|
| Resolution | 2,420 | 1,246 | 1,134 | 4,047 | 753 | 84.31% | 6,092.8 |
| Contrast | 2,420 | 1,644 | 736 | 4,006 | 794 | 83.46% | 6,092.8 |
| Sensitivity | 2,420 | 1,536 | 844 | 4,002 | 798 | 83.38% | 6,092.8 |
| Protected measure / cost balance | 2,420 | 2,380 | 0 | 3,860 | 940 | 80.42% | 6,092.8 |
| Protected calibrate | 2,420 | 0 | 2,380 | 3,574 | 1,226 | 74.46% | 6,092.8 |
| Fixed measure | 0 | 4,800 | 0 | 4,228 | 572 | 88.08% | 12,288 |
| Fixed calibrate | 0 | 0 | 4,800 | 3,934 | 866 | 81.96% | 12,288 |

![All prespecified gains with simultaneous bounds](../results/frequencies/gains.svg)

For resolution, the paired gain over protected measurement was +3.90 percentage points, with simultaneous interval [2.31, 5.47]. Against protected calibration it was +9.85 [7.90, 11.78]. Since the expected reward of an independent randomization lies between those of its two constant actions, the policy beats the full class of count-independent continuation mixtures under this common design. This comparison isolates action selection after the shared stop check.

The calibration-only contrast score also beat both protected constants, with gains of +3.04 [1.63, 4.44] and +9.00 [6.85, 11.13] points. Its smaller lower bound fell short of the two-point practical criterion. Compared directly, resolution won 95 trials and lost 54 against contrast. Its advantage was +0.85 [−0.25, 1.96] points. This fails the prespecified criterion for justifying its extra computation. The comparison changes both data inputs and scoring functions, so it cannot isolate the incremental value of the main frequencies alone.

Against fixed measurement, resolution lost 3.77 points [−5.45, −2.08]. Against fixed calibration it gained 2.35 [0.14, 4.56]. Fixed measurement uses the full error budget and always acquires the block. Protected strategies saved 50.42% of **additional** spend and 16.81% including baseline spend. The comparison combines stopping and protection effects. It cannot estimate an effect at equal realized spend or the benefit of reallocating unused blocks.

There were 2,380 pending subjects. Resolution missed 145 cases where the other protected action would have given a correct answer. Contrast missed 186, sensitivity 190, protected measurement 332 and protected calibration 618. These are hindsight diagnostics. A selector cannot observe both potential outcomes in advance.

[Full summary, including width and coverage](../results/frequencies/summary.csv) · [Exploratory results by response and by sign](../results/frequencies/exploratory.csv)

## Does the particular sample matter?

Among 1,489 pairs in which both baselines were inconclusive, we replaced each subject's chosen action with the action chosen on its matched independent sample. The outcome always came from the subject. These contrasts preserve the action distribution within each underlying population while breaking its connection to the subject's fluctuations.

| Policy | Different actions | Own correct | Donor choice correct | Wins / losses | Gain in points | Simultaneous 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| Resolution | 407 | 926 | 861 | 97 / 32 | +4.37 | [1.17, 7.52] |
| Contrast | 102 | 896 | 896 | 18 / 18 | 0.00 | [−1.82, 1.82] |

Resolution benefited from matching the action to the particular baseline under this conditional mixture. Its lower endpoint clears zero but falls short of two points. Contrast met the prespecified equivalence criterion within ±2 points for the **average** matched comparison. It still benefited from adapting across populations. The two matched effects are separate contrasts. Their difference has no prespecified interval.

The conditional sample overrepresents difficult populations. The narrow detector contributed 618 pairs and the readout response only 15. In the leaky setting both choices were always calibration among 376 eligible pairs. The matched gain can be positive without beating the best constant in each separate population. The [covariance identity](frequency-method.md#a-control-for-the-value-of-a-particular-sample) explains the distinction.

## Inference and verification

Define each paired observation as the candidate correct-decision indicator minus the control indicator. An inconclusive answer receives zero. The mean is (wins − losses)/pairs and Monte Carlo SE is the sample standard deviation divided by the square root of the paired count. We bounded win and loss probabilities separately by Clopper–Pearson inversion using 0.05/(4 × 11) per tail. Subtracting opposite endpoints and applying a union bound gives simultaneous coverage of at least 95% for all 11 primary differences. The grid is 10⁻¹⁰ with outward bounds. Qualification used exact rationals. Displayed percentages are rounded. The exact intervals concern simulation performance, distinct from confidence statements about each subject.

Independent population draws make the pooled pairs identically distributed. For the matched comparison the conditional law given eligibility and the number eligible supplies the corresponding binomial model. Exploratory comparisons use pointwise bounds. No inference treats the seven policies as independent subjects. Selection on a baseline remains covered by the [two-prefix argument](adaptive-method.md#simultaneous-proof) under a stationary response, independent streams and precommitted sizes. This does not imply a conditional error guarantee after stopping.

The [isolated standard-library audit](../results/frequencies/audit.json) checked 28,800 enclosures on simulated counts and 9,584 hypothetical projections. All 33,600 policy outcomes covered the generating value, with no observed false decisions or failed fits. This cannot establish zero risk. The [independent numerical cross-check](../results/frequencies/crosscheck.json) regenerated the labels, two baselines and both potential continuations for every unit. SciPy beta quantiles agreed with all 234 primary and descriptive intervals to within 2.01 × 10⁻¹⁰. The portable verifier uses no SciPy. The two examples are the first pending contrast requests of each type in archive order, part 00 trials 0 and 3. Their terminal results were not used to select them.

## Computational cost and implications

We timed the complete public planning call on the first 12 subjects of each shard, using a single process after warm-up. We rotated policy order and cleared the binomial-tail cache before each call. All 432 requests matched the archive. There were 75 pending subjects and 69 stops among the 144 timed cases.

| Policy | Median pending time | 90th percentile pending | Median stop time |
|---|---:|---:|---:|
| Resolution | 108.84 ms | 122.80 ms | 35.58 ms |
| Contrast | 37.18 ms | 43.49 ms | 35.02 ms |
| Sensitivity | 38.71 ms | 45.08 ms | 36.87 ms |

The ratio of pending medians for resolution and contrast was 2.93. The extra projected LPs are only needed for pending resolution cases. These [timings](../results/frequencies/timings.json) are local measurements of planning, excluding acquisition and terminal inference. The [individual times and order](../results/frequencies/timings.csv) are separate from the scientific record digests.

The practical tradeoff depends on the objective. The full fixed measurement design returned more answers when every subject could spend the whole block. The protected rules allowed early stops. Among them resolution had the highest observed success rate, while contrast required less computation. Neither the two-point advantage required for the extra work nor general superiority over fixed acquisition was established. The evidence comes from synthetic stationary responses. No real device was tested.

**Next experiment.** Keep the resolution algorithm fixed and separately replace the measured vector or calibration table used for scoring with an independent counterpart from the same population. Preserve the subject's observed baseline for stopping and proof, and prespecify how to handle incompatible hybrid projections. This would test which frequencies explain the matched gain. It needs new streams and must keep all substitute observations out of terminal inference.

## Reproduction

Run from the project root after [installation](../README.md#recompute-from-counts). These commands check the stored record streams and regenerate the derived summaries, independent cross-check and graph.

```sh
python -I -S experiments/frequencies/audit.py results/frequencies
python -I -S experiments/frequencies/summarize.py results/frequencies
python -I -S experiments/frequencies/figure.py results/frequencies
python -m experiments.frequencies.check results/frequencies
```

To rerun the experiment, use unused directories. The last command measures public plan generation on a single process and rewrites machine-specific timing data.

```sh
python -m experiments.frequencies.simulate --out run/frequencies-new
python -I -S experiments/acquisition/compare.py results/frequencies run/frequencies-new
python -m experiments.frequencies.examples results/frequencies --out run/frequency-examples
python -m experiments.frequencies.benchmark results/frequencies
```

The [first simulation](../results/frequencies/environment.json) took 237.82 seconds on Windows with four workers, CPython 3.12.10, NumPy 2.3.5 and SciPy 1.17.0. The [second run](../results/frequencies/replay.json) took 269.11 seconds under concurrent load and reproduced the 4,800 records byte for byte after decompression. The environment record includes protocol hashes and generator spawn keys. PCG64 sampling and LP bases can vary across software versions. A replay checks reproducibility in the recorded environment and contributes no new evidence.
