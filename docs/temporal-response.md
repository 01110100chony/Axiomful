# AXIOM 0.24 · When the response changes during acquisition

[Prospective protocol](../experiments/temporal/PROTOCOL.md) · [Parameters](../experiments/temporal/protocol.json) · [Primary findings](../results/temporal/summary.json) · [All outcomes](../results/temporal/risks.csv) · [Paired counts](../results/temporal/pairs.csv) · [Numerical checks](../results/temporal/audit.json) · [Lean inventory](../results/formal/audit.json)

**Control placement matters.** Under a repeated disturbance that avoids the first and last slots of every ten-slot cycle, the new product test made a false decision in 65,529 of 65,536 simulated runs with controls fixed at those two positions. Randomly choosing the control positions independently in each cycle reduced that count to 415. This is an intentionally adverse synthetic example. The physical response at any given time is the same for controls and unknowns.

![An aligned ten-slot disturbance and a four-step progression. Monte Carlo results for the two predeclared primary comparisons.](../results/temporal/comparison.svg)

The two primary criteria passed. All rules use the same 5,120 observations and one final look. The new method is a binary threshold test. It is an experimental command separate from the adaptive acquisition policy. It supplies a verdict about the source probability, with no point estimate or interval for that probability.

## What was tested

The preparation probability $x$ of source state 0 stays fixed. Ask whether $x>1/2$. Each of 512 cycles contains eight unknown observations and one known preparation of each state. Four epochs each contain 128 cycles. For random schedules, choose the ordered positions of the two controls uniformly from the 90 distinct pairs, independently each cycle. For the locked schedule, control A is first and control B last. Both precede analysis.

For cycle $i$ and slot $t$, let $a_{it},b_{it}$ be the probabilities of readout 0 given states 0 and 1. The probability for an unknown is $q_{it}=x a_{it}+(1-x)b_{it}$. These probabilities may change from slot to slot. The simulation supplies a predetermined trajectory and draws independently given the roles. Positive changes replace a state by state 0, negative changes by state 1, with probability given by the magnitude. Replacement happens before the baseline response. There is no free offline calibration.

| Profile | Replacement pattern |
|---|---|
| `stable` | None |
| `ramp` | Four successive steps of 0%, 3%, 6% and 9% toward state 0 |
| `jump` | 0% for two epochs, 10% toward state 0 for two |
| `alternating` | 10% toward state 0, then 1, then 0, then 1 by epoch |
| `phase_up` | Each cycle, no change at slots 1 and 10, 10% toward state 0 in slots 2 through 9 |
| `phase_down` | The same timing toward state 1 |
| `noisy_phase` | The upward pattern with baseline readout probabilities 0.98 and 0.03 |

The first six profiles use an identity baseline. Source probabilities were 45%, 48%, 50%, 52% and 55%. The five arms give 175 cells. Each cell uses 65,536 simulated runs. Analyses on the same schedule reuse the same paths. With a constant response inside each epoch, the distribution of the three counts is identical for locked and randomized timing, so these cases share a count realization. With slot variation the locked and randomized simulations use distinct random streams.

### Three analyses and their domains

1. **Pooled counts**, randomized or locked. Apply the [0.23 projection](paired-controls.md) to all counts. Per-tail allowances are 0.015 for the main stream and 0.005 for each control. For independent draws with changing probabilities, the sum can have a different law from the binomial at their mean. Its variance differs by $-\sum_j(p_j-\bar p)^2$. This invalidates direct use of the earlier binomial premise. It does not alone prove a violation of the risk bound. In the phase profiles the locked controls also fail to represent the main path.
2. **Epoch votes**, randomized. Repeat the paired projection within each predeclared epoch. Spend 3/800 on each main tail and 1/800 per control tail, totaling 1/80 per epoch. An asserted direction requires a local vote and no opposing votes. Opposing votes or any incompatible bands give a conflict and no decision. If every epoch abstains, the result is inconclusive. This proof applies to the first four profiles with matched stationary epochs. The last three stress its assumptions.
3. **Cycle product**, randomized or locked. Use the ten-slot score derived below. The random design protects against changes *within* a cycle under the local response and independence assumptions. The locked product is an intentional negative control when the unperturbed and disturbed slots align with the acquisition order.

## Why the randomized product works

Let $Q_i$ count readouts of 0 among eight unknowns. Let $A_i,B_i$ be the corresponding indicators for the two known controls. Write $S_i=Q_i-4(A_i+B_i)$, so $-8\le S_i\le8$. A particular slot receives A with probability 1/10, B with probability 1/10, and an unknown with probability 8/10. Consequently,

$$
\mathbb E[S_i] = \frac{8}{10}(x-1/2)\sum_{t=1}^{10}(a_{it}-b_{it}).
$$

The required sign follows if each cycle has nonnegative **total contrast**. The response may invert in an individual slot. A cycle whose contrast sums to zero carries no directional mean. The assignment must be representative at each slot. In particular the unknown and the two preparations must obey the stated affine relation conditional on the assigned role. Carryover or role-dependent routing can break it.

Form the two nonnegative products

$$
W_+ = \prod_i(1+S_i/16),\qquad W_- = \prod_i(1-S_i/16).
$$

Report `above` at $W_+\ge20$, `at_or_below` at $W_-\ge20$, otherwise `inconclusive`. Both cannot pass because $W_+W_-=\prod_i(1-S_i^2/256)\le1$. For $x\le1/2$, independence of the cycles gives $\mathbb E[W_+]\le1$. Markov's inequality bounds the probability of a false above report by $1/20$. For $x>1/2$, use $W_-$ instead. **Only one direction is wrong at a fixed truth**, including the strict tie. This explains the cutoff 20. The assertion concerns unconditional wrong decisions at the fixed horizon, not conditional correctness given a decision.

### Formal boundary

| Lean module | Checked result |
|---|---|
| [Temporal](../formal/Axiom/Temporal.lean) | Finite-product expectation, nonnegativity, Markov bound, choice of the wrong direction and conversion of real thresholds to integer comparisons |
| [RandomSlots](../formal/Axiom/RandomSlots.lean) | Recover the role probabilities from a uniform ordered pair of distinct positions, bound the score and expand expected readout counts |
| [TemporalRisk](../formal/Axiom/TemporalRisk.lean) | Prove the expected score identity, `randomized_risk` for heterogeneous independent cycles and mutual exclusion of the two verdicts |
| [Epochs](../formal/Axiom/Epochs.lean) | Prove four-epoch error spending and `combined_risk` given local binomial marginal laws, shared response and supporting votes |
| [PhaseBound](../formal/Axiom/PhaseBound.lean) | Prove an explicit lower bound on wrong decisions for one locked cycle law at the threshold |

`LocalLaw` states the observable, role-conditional first moments and uniform pair probabilities as equalities of finite masses. Within-cycle independence of all ten readouts is unnecessary for the sign proof. The product proof uses independent cycles, which may have different laws. The sampling model, precommitment, detector physics and Python implementation are outside the Lean kernel. No conclusion about optional stopping or a rule chosen after seeing the results follows from this build.

## A counterexample independent of Monte Carlo

In `phase_up` at $x=1/2$ the locked controls always give $A=1,B=0$. Each unknown reads 0 with probability $11/20$. Thus $Q$ has distribution $\mathrm{Binomial}(8,11/20)$ and the score $Q-4$ has mean $2/5$, even at the null boundary. The upward factor becomes $(12+Q)/16$. The exact mean of its reciprocal is

$$
m=\sum_{k=0}^{8}\binom{8}{k}\frac{11^k9^{8-k}}{20^8}\frac{16}{12+k}
=\frac{264164575489609}{268736000000000}.
$$

Avoiding a false above report requires $W_+<20$. Applying Markov's inequality to the reciprocal product gives

$$
P(\text{wrong})\ge 1-20m^{512} > 0.9969 .
$$

`Axiom.Temporal.Phase.locked_failure` checks the strict bound for the explicit 512-fold count law. The [independent audit](../experiments/temporal/audit.py) evaluates the sharper rational expression and rounds **down** to 0.996938180723. This explanatory bound was developed after the simulation. It is additional evidence for the specified negative control, not a general statement about fixed schedules.

## Empirical findings

All rates use the full denominator. The intervals below are simultaneous 99% Monte Carlo intervals for the simulated proportions. They measure precision of the simulation. The mathematical 5% bound governs a single precommitted experimental decision under its assumptions.

| Upward phase alignment, x = 50% | Wrong count | Wrong probability | Simultaneous interval |
|---|---:|---:|---:|
| Locked positions, product | 65,529 | 99.989% | 99.959% to 99.999% |
| Locked positions, pooled | 65,521 | 99.977% | 99.940% to 99.994% |
| Random positions, product | 415 | 0.633% | 0.508% to 0.778% |
| Random positions, pooled | 27 | 0.041% | 0.015% to 0.087% |
| Random positions, epoch votes | 4 | 0.006% | 0.0002% to 0.032% |

The first primary criterion required the random product upper limit below 5% and the locked product lower limit above 5%. Both held. At this tie, the random product also issued 460 correct reports and 64,661 inconclusive reports. Thus **98.665%** were inconclusive. Of the 875 decisive reports, 415 were wrong. A guarantee on the unconditional error probability cannot be read as a 95% chance of correctness given a decision.

| Four-step ramp, x = 55% | Correct probability | Simultaneous interval |
|---|---:|---:|
| Random positions, product | 99.591% | 99.472% to 99.690% |
| Random positions, pooled | 95.581% | 95.223% to 95.921% |
| Random positions, epoch votes | 21.048% | 20.362% to 21.745% |

On the common paths the product alone was correct 51,477 times and the epoch rule alone was correct 3 times, with 14,056 ties in correct-decision status. The net gain was **78.543 percentage points**. The simultaneous marginal limits imply a conservative gain interval of **77.727 to 79.328 percentage points**, clearing the predeclared minimum of five. Relative to the randomized pool, the observed gain was 4.010 percentage points. The product and epoch methods already have the same randomized data. The large primary gain on the ramp therefore compares ways of combining evidence. It cannot be attributed to randomization alone.

### Performance away from the two primary comparisons

The following percentages are unconditional correct decisions at x = 52%. This source lies just two percentage points above the threshold.

| Profile | Random product | Random pool | Random epoch votes |
|---|---:|---:|---:|
| Stable | 52.59% | 38.28% | 0.41% |
| Ramp | 35.90% | 9.53% | 0.30% |
| Jump | 34.64% | 8.55% | 0.28% |
| Alternating | 24.12% | 0.76% | 0.08% |
| Phase up | 26.57% | 5.70% | 0.18% |
| Phase down | 29.38% | 2.87% | 0.00% |
| Noisy phase | 18.69% | 0.98% | 0.02% |

The largest observed random product error was **514/65,536 = 0.784%** on the ramp at x = 50%. Its simultaneous interval was 0.644% to 0.944%. This was also the largest upper endpoint for that rule. Random pooling had lower maximum observed error, 0.203%. The experiment supplies no empirical example of an error above 5% for random pooling. The advantage of the product here is higher resolution with a proof that permits time-varying slots. None of these grid comparisons establishes uniform dominance. A displayed zero can represent a positive rate below display precision. No conflicts occurred in this run.

## Reproducibility

The [frozen protocol](../experiments/temporal/PROTOCOL.md) records the grid, hypotheses and analysis before outcomes. Each simulated cycle has 36 possible triples $(Q,A,B)$. The [generator](../experiments/temporal/design.py) sums over all control positions and uses integer polynomial coefficients for the remaining eight Bernoulli trials. In locked cases only one pair of positions is used. Under constant profiles per epoch, independent sampling of 128 cycles reduces to a multinomial histogram. This also applies to phase profiles since each cycle has the same internal pattern within an epoch.

The cycle probabilities are exact rational numbers before conversion to binary floating point for NumPy's multinomial sampler. The 65,536-run frequencies are **Monte Carlo estimates**. Seed and stream indexing are in the protocol. The [simulator](../experiments/temporal/run.py) records separate counts of correct, wrong, inconclusive and conflicting decisions plus paired wins, losses and ties. The four proportions in each of 175 cells use checked outward Clopper–Pearson intervals with per-tail rate $1/140000$. Bonferroni gives at least 99% simultaneous coverage under the simulation sampling assumptions, allowing dependence between arms. In the CSV, outcome fields are raw counts, and suffixes `_low` and `_high` store integer limits on a $10^{10}$ grid.

The portable checker compares the two integer products to $20\cdot16^{512}$. The simulation accelerates the same comparison by bounding the base-two logarithm with integer bit lengths. For each positive integer factor numerator $v$, the floor of $65536\log_2 v$ is `bit_length(v**65536) - 1`. Each of the 512 terms adds less than one unit of rounding uncertainty on that scale. Ambiguous sums use direct integer products. There were 905 such fallbacks. No floating logarithm chooses a verdict.

- [Assignment audit](../experiments/temporal/audit.py) independently enumerates possible role allocations in time order. It matched all 280 profile, epoch, population and scheduling combinations, with 90 distinct input laws. The audit replayed 540 individual decisions by direct multiplication and rational projection and checked all 700 simulation intervals.
- [Lean comparisons](../results/formal/temporal.json) cover 219 product histograms including examples and controls, and 2,308 epoch tail comparisons. The large pooled tables were checked for equality with the audited 0.23 tables. Executing test inputs in Lean supplements the general kernel proofs. The 0.24 project has 323 audited named declarations, 32 added at this stage. The test suite passed all 681 tests with warnings treated as errors. A second environment installed the wheel, created a random schedule, issued a temporal proof and reproduced the original pilot interval.
- A second run reproduced the bands, probabilities, paired counts, replay records, summary and independent audit byte for byte. Local environment used Windows AMD64, Python 3.12.10, NumPy 2.3.5, SciPy 1.17.0 and Lean 4.37.1. No physical measurements or remote services were used.

### Check the portable examples

Keep `standalone/temporal.py` and `standalone/verify.py` together. Both the original blank plan and the completed CSV are mandatory. The examples use fixed illustrative seeds and have separate outcomes for the three source settings. The checker validates the cycle and slot coordinates, labels, binary readouts, score multiplicities, digests and integer products. It cannot authenticate preparation, ordering in the laboratory, independence or randomization. The two verification flags for the physical model and randomness therefore stay false.

~~~sh
python -I -S standalone/temporal.py examples/temporal/ramp.json --schedule examples/temporal/plan.csv --observed examples/temporal/ramp.csv
python -I -S standalone/temporal.py examples/temporal/phase_up.json --schedule examples/temporal/plan.csv --observed examples/temporal/phase_up.csv
python -I -S standalone/temporal.py examples/temporal/alternating.json --schedule examples/temporal/plan.csv --observed examples/temporal/alternating.csv
~~~

Expected decisions are `above`, `inconclusive` and `at_or_below`. The first profile has x = 55%, the second 50% and the third 45%. These are examples of the verification procedure. They do not estimate probabilities.

### Generate a plan or reproduce the study

Use the [installed package](../README.md#recompute-from-counts). Run the first command before acquisition. Preserve the original file byte for byte. Collect the results in a copy with the final field set to 0 or 1. Each cycle uses two distinct random control positions sampled by `SystemRandom`. The second command operates on a completed copy and a fresh output path.

~~~sh
python -m axiom.temporal schedule --out plan.csv
python -m axiom.temporal issue --schedule plan.csv --observed completed.csv --out proof.json
python -I -S standalone/temporal.py proof.json --schedule plan.csv --observed completed.csv
~~~

Recompute the published study in comparison mode from the repository root. For a fresh output directory, replace `results/temporal` with a new directory and add `--record` to the first three commands. The last command requires the [pinned Lean setup](formal-verification.md#reproduce).

~~~sh
python -m experiments.temporal.run results/temporal
python -m experiments.temporal.audit results/temporal
python -I -S experiments/temporal/plot.py results/temporal
python -m experiments.temporal.examples examples/temporal
python -m pytest -q -W error --tb=short
python -I -S scripts/check_formal.py
~~~

## Next question

The fixed test waits for all 512 cycles. Can AXIOM stop early when evidence is strong while preserving the 5% risk limit? A next study should first formalize the conditional score-sign requirement and a time-uniform crossing inequality, then compare cost, errors and inconclusive runs against this fixed horizon. Include a response that depends on previous outcomes and a mechanism that anticipates control placement. The present product-measure proof alone does not cover those settings.

[AXIOM 0.25](sequential-stopping.md) now addresses this question with a finite history tree, an executable integer scanner and a paired simulation study.
