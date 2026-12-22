# Does reallocating confidence error improve decisions?

**Cross allocation increased correct decisions from 84.81% to 91.42% while avoiding 483 of the 1,746 blocks requested by uniform allocation.** It met all three prespecified criteria on this synthetic mixture. A fixed focus row lost decisions overall. Cross remains opt-in because it requires independent streams and the simulation covered a narrow response family.

[Method and coverage proof](regions-method.md) · [Frozen local protocol](../experiments/regions/PROTOCOL.md) · [Parameters](../experiments/regions/protocol.json) · [Exact effect bounds](../results/regions/summary.json) · [Label and population splits](../results/regions/splits.json)

![Six paired comparisons relative to uniform allocation](../results/regions/effects.svg)

## Paired design

The two protocol files and the [inherited design](../experiments/frequencies/protocol.json) were hashed before sampling. See the [environment record](../results/regions/environment.json). This is a local freeze without independent timestamping. The response families and margins were known from prior work. The new subjects are separate from the 4,800 subjects of v0.6.

Seed 640293817 generated 12 spawned PCG64 substreams of 300 subjects. Each subject drew one of ten equally likely populations and a fair swap flag. Exchange observed rows 0 and 3 on a swap. Preserve true state labels. Every policy saw the same main and calibration counts and shared both possible future blocks. The planner received neither the population index nor the swap flag, truth or future observations. Freeze the three plans before sampling either increment.

Target column 3, threshold 0.25, 12,288 initial main observations and 3,072 initial observations per prepared state followed the previous design. Each additional block cost 12,288 units. Symmetric protection assigned 0.025 to each terminal branch at family error 0.05. All arms used triage with the same algorithm and binary64 multiplier export. Changing the input region can change the stop, forecasts, acquisition and terminal interval. This comparison estimates the combined effect. No numerical refinement was attempted in any arm.

## Results

| Region | Stop | Measure | Calibrate | Correct | Inconclusive | Wrong | Mean width | Mean extra spend |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Uniform | 1,854 | 870 | 876 | 3,053 | 547 | 0 | 0.065850 | 5,959.68 |
| Fixed row 3 | 1,853 | 880 | 867 | 2,968 | 632 | 0 | 0.065686 | 5,963.09 |
| Cross | 2,337 | 589 | 674 | 3,291 | 309 | 0 | 0.062624 | 4,311.04 |

Relative to uniform allocation, cross yielded 238 more correct answers and **43.51% fewer inconclusives**. It saved 5,935,104 draws, or 27.66% of **additional** observation spend. Initial collection was identical in all arms. A block avoided on 13.42% of all subjects corresponds to a different denominator from the 27.66% reduction among the 1,746 requested blocks.

| Comparison against uniform | Wins | Losses | Difference in percentage points | Simultaneous interval |
|---|---:|---:|---:|---:|
| Cross correct | 254 | 16 | +6.61 | [5.02, 8.18] |
| Cross block saved | 483 | 0 | +13.42 | [11.66, 15.12] |
| Cross correct after swap | 119 | 5 | +6.39 | [4.23, 8.49] |
| Fixed correct | 144 | 229 | −2.36 | [−4.49, −0.22] |
| Fixed block saved | 252 | 253 | −0.03 | [−2.50, 2.44] |
| Fixed correct after swap | 9 | 218 | −11.72 | [−14.44, −8.89] |

Each contrast is the paired difference in probabilities of winning and losing. Separate Clopper–Pearson bounds use 0.05/(6×4) per tail. Subtract opposite endpoints and take the union bound across six comparisons. This gives at least 95% simultaneous Monte Carlo coverage for independent subjects. Condition on the number swapped for the two subgroup contrasts. The table rounds interval bounds outward. The figure rounds for display. The Monte Carlo intervals and each subject's confidence region address different uncertainties.

The frozen criteria required a lower correct-gain bound above +2 points, a lower block-saving bound above −1 point, and a lower correct-gain bound above zero among swapped subjects for label robustness. Cross met all three. Fixed focus failed. There were no proof failures.

## Label dependence and coverage

In the 1,816 original-order cases, both alternatives yielded 1,657 correct answers against 1,533 for uniform. In the 1,784 swapped cases, cross yielded 1,634, uniform 1,520 and fixed focus 1,311. For the main stream the cross contrast picked the row corresponding to original row 3 in every case. This unusually strong separation limits generalization. The other calibration assignments agreed with the mapped row in 2,912 cases per non-target stream and 2,531 for the target. Across the ten descriptive world splits, cross gained in eight, tied in one and lost one answer in the remaining world. These splits do not include simultaneous inference.

The [independent replay](../results/regions/crosscheck.json) found 3,600/3,600 selected intervals covering the true target in each arm. Checking **all scalar boxes at all observed prefixes** gave 3,531/3,600 (98.08%) for uniform, 3,521/3,600 (97.81%) for fixed focus and 3,522/3,600 (97.83%) for cross. Missing a scalar probability can still leave the true target inside its projected interval. These descriptive rates use the simulated generating probabilities. They do not prove the uniform guarantee or validate independence in an instrument.

[Exact small-sample checks](../results/regions/exact.json) summed 85,766,121 joint count paths by conditioning on baselines. Simultaneous containment at both prefixes was 99.721%, 99.497% and 99.394% for uniform, fixed and cross, respectively, in this one design. A separate [counterexample](regions-method.md#an-unsafe-selection-rule) showed 5.331% family failure at a 5% limit when the stream chose its own priority category using its own counts. The implementation excludes that rule.

## Where did the gains and losses arise?

The [transition counts](../results/regions/transitions.json) are descriptive. Among subjects taking the same additional action under both rules, cross gained 91 correct answers on calibration and 102 on measurement with no losses. Among 483 earlier stops it gained 16. For 211 subjects uniform chose measurement and cross chose calibration. This group contained 45 wins and **all 16 losses**.

After seeing this pattern, we [recorded a diagnostic](../experiments/regions/EXPLORATORY.md) and checked the other two possible results for each of those 211 subjects. Both potential increments had been generated in the main study. [The 422 additional proofs](../results/regions/switches.json) use separate experimental tags. No original result or selection changed.

| Initial region | Measure | Recalibrate |
|---|---:|---:|
| Uniform | 153 correct | 80 correct |
| Cross | 185 correct | 182 correct |

Under cross, measuring would have resolved all 16 losses. In the full selected subgroup, however, the net difference was only three correct answers in favor of measurement. The group was selected for an action disagreement after observing the main results. These counts cannot support a general override or a confirmatory assessment of a different selector.

## Verification and cost

The [isolated audit](../results/regions/audit.json) checked 10,800 baseline proofs, 9,512 hypothetical projections and 4,756 selected terminal proofs. The **25,068** checks share subjects and exclude the exploratory diagnostic. The separate stream replay reproduced all draws and row choices, checked target and path coverage, and matched all six intervals to independent beta quantiles within 1.78 × 10⁻¹⁰. The [full repeated simulation](../results/regions/replay.json) matched all 3,600 uncompressed proof records byte for byte.

Generation took 143.77 seconds and repetition 161.70 seconds with four workers on Windows, Python 3.12.10, NumPy 2.3.5 and SciPy 1.17.0. The independent audit also ran during repetition. [Public API timing](../results/regions/timing.json) on the first 120 subjects rotated the method order and cleared the tail cache before each plan. Mean times for uniform, fixed and cross were 53.47, 53.12 and 48.62 ms. All 360 plans and 142 terminal proofs matched the archive. Early stops avoid projections, so these figures mix computational overhead and changes in action frequencies. They exclude instrument time.

## Limits and next test

This applies to simulated stationary, independent streams with one price ratio, one target and a particular 4×4 mixture. Only two row orderings were tested. The observations provide no evidence about real detector drift, shared calibration noise, hidden losses or hardware performance. The 3/4 share is a design choice. Uniform remains the default.

The next useful test would hold the cross region fixed and compare the existing acquisition forecast against measurement and calibration controls on fresh populations with weak or ambiguous contrasts. Measure gains and losses separately before changing the selector. Include dependence sensitivity as a violation study, without claiming cross coverage under dependence.

## Reproduction

Use the [installation instructions](../README.md). These commands use ordinary Python. The single-record check is read-only. The full audit, summary, figure and exact checks regenerate derived outputs.

```sh
python -I -S experiments/regions/audit.py results/regions --record part_00 4
python -I -S experiments/regions/audit.py results/regions --workers 3
python -I -S experiments/regions/summarize.py results/regions
python -I -S experiments/regions/figure.py results/regions
python -I -S experiments/regions/exact.py results/regions
python -I -S experiments/regions/switches.py verify results/regions
```

The following commands also use the numerical environment. Use fresh paths for examples and simulation. The reported run used `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1`.

```sh
python -m experiments.regions.check results/regions
python -m experiments.regions.diagnostics results/regions
python -m experiments.regions.examples results/regions run/region-examples
python -m experiments.regions.simulate --out run/region-repeat --workers 4
python -I -S experiments/acquisition/compare.py results/regions run/region-repeat
```

To regenerate the exploratory paths in a fresh simulated folder, first audit it. Then run `python -m experiments.regions.switches generate run/region-repeat` followed by `python -I -S experiments/regions/switches.py verify run/region-repeat`. The generator refuses to replace an existing archive.
