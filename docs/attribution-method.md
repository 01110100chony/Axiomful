# Attributing a decision to the two observed streams

The [previous study](frequency-study.md) found that matching an action to the particular subject could help. Comparing the calibration-only contrast rule with resolution also changed the scoring equation. This experiment holds the resolution score fixed. It asks how much each **subject-specific realization** helps compared with independent observations of the same underlying population.

## Four paired interventions on the score

Write Y for the subject's main counts and K for its calibration counts. A second independent realization Y′, K′ has the same true state probabilities, response and sample sizes. Precommit one threshold, target, protection and action menu for every arm. Let P denote a pending subject baseline. Compute P from Y and K once. On P use the ordinary [resolution continuation](resolution-method.md) on four tables.

| Name | Main vector in the score | Calibration in the score | Actual counts in a terminal proof |
|---|---|---|---|
| own | Y | K | Y, K and the chosen increment |
| main | Y | K′ | Y, K and the chosen increment |
| cal | Y′ | K | Y, K and the chosen increment |
| donor | Y′ | K′ | Y, K and the chosen increment |

The names indicate which subject streams are retained. For example, replacing calibration leaves the **main** arm. More than one arm may select the same action. Each such arm receives the same subject outcome. Arms are dependent observations within one trial.

The three substitutions are experimental controls requiring an independent draw from the same population. They do not represent reduced-data production policies. The comparison measures the benefit of matching a particular sample after holding the population fixed. A donor retains population information, including how noisy the instrument is. It cannot measure the effect of dropping a stream from inference.

## Eligibility, failure handling and validity

Sample the population independently for every subject, then draw two conditionally independent baselines. Under the model the main and calibration streams are independent conditional on population. Thus the mixed tables have the original marginal law within a population before conditioning on P. Conditioning on a pending subject changes their joint distribution. The experiment keeps **all** pending subjects for all four scores. A decisive donor cannot veto a continuation, and no hybrid baseline is tested to permit or exclude a trial.

On P the code computes both projections and ranks them using the ordinary scoring implementation. Equal costs, sample sizes and error allocations imply a measurement choice on a tie. If a projection fails, the archive must record the failure and the prespecified balance action for descriptive accounting. Any such event suppresses confirmatory conclusions. A failed scientific proof cannot give a decision. We never resample a difficult unit. In an actual experiment where resolution fails, the public planner still raises an error.

The optional replication restricts attention to P and the donor also pending. Conditional on population W with baseline pending chance p(W), the main comparison weights W in proportion to Pr(W) p(W). The replication instead weights W in proportion to Pr(W) p(W)². It also conditions the donor. These are distinct estimands. No results from prior runs enter either estimate.

The [two-prefix guarantee](adaptive-method.md#simultaneous-proof) applies to the original subject. Each policy shares the same protected baseline and two fixed potential terminal intervals. On the simultaneous coverage event any choice among those intervals contains the subject's target. The hypothetical projections never enter that event. The guarantee under stationary sampling is unconditional. Neither P nor the matched subset inherits a conditional coverage claim.

## Effect definitions

Let R_M and R_C be the indicators of a correct conclusive subject answer after measurement or recalibration respectively. For each input table b, let a_b be one if the score chooses measurement and zero otherwise. The observed paired reward and the gain from using b instead of c obey

```text
R_b = R_C + a_b (R_M − R_C)
R_b − R_c = (a_b − a_c) (R_M − R_C).
```

Switching the action has value only on trials where the two continuations differ in success. A count of changed choices alone cannot answer the question. Write V_b = E[R_b | P]. The paired total is G = V_own − V_donor. Restoring one stream can change the value of restoring the other. The two orders give four incremental effects.

| Restored stream | Restored first | Restored last |
|---|---|---|
| Main | m₁ = V_main − V_donor | m₂ = V_own − V_cal |
| Calibration | c₁ = V_cal − V_donor | c₂ = V_own − V_main |

We give equal weight to the two possible restoration orders. This is the two-input Shapley decomposition of the specified reward function. It is an allocation convention. Other allocations of the interaction are possible. We report the components in percentage points.

```text
M = (m₁ + m₂)/2          C = (c₁ + c₂)/2
M + C = G               M − C = V_main − V_cal = D
I = m₂ − m₁ = c₂ − c₁ = V_own − V_main − V_cal + V_donor
```

The interaction I is the change in incremental benefit when the other subject stream is already present. The same identities hold per subject, so the sample standard deviation of the per-subject combination captures the covariance of the two paths. Each Monte Carlo standard error divides that standard deviation by the square root of the number of eligible subjects. Comparing M and C directly uses D. Comparing two separate significance labels is insufficient.

## Simultaneous uncertainty

A paired reward difference takes values −1, 0 and +1. Its expectation equals the probability of +1 minus the probability of −1. Conditional on the eligible sample size, independent identically distributed units yield binomial marginal counts for wins and losses. We invert each exact binomial tail with error 0.05/(4 × 7). Each difference interval subtracts opposite endpoints for these two probabilities. A union bound over the four tails of the seven prespecified contrasts gives at least 95% simultaneous coverage without requiring independence between comparisons. Bounds are outward on a 10⁻¹⁰ grid. Exact fractions determine all criteria.

On this same coverage event, intervals for M, C and I follow by interval arithmetic. For example, intersect (interval(m₁)+interval(m₂))/2 with (interval(G)+interval(D))/2. Use G−D for C, and intersect the two last-minus-first intervals for I. Each construction contains its target on the simultaneous event, so intersection preserves the guarantee. These derived intervals may be conservative. Empty intersections suppress conclusions. The numerical diagnostic independently evaluates the components by matrix multiplication on the four binary rewards.

A positive result requires a lower endpoint strictly above zero. A practically useful gain requires a lower endpoint strictly above two percentage points. An interval strictly inside ±2 points supports practical equivalence. A small or uncertain average cannot establish dispensability. Both restoration paths must individually meet the equivalence criterion. The conclusions are specific to the policy, mixture, threshold and budget.

[Study results](attribution-study.md) · [Protocol](../experiments/attribution/PROTOCOL.md) · [Simulation](../experiments/attribution/simulate.py) · [Audit](../experiments/attribution/audit.py) · [Statistical implementation](../experiments/attribution/summarize.py)
