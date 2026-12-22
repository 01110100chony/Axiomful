# AXIOM 0.9 · Conditional value of a measurement block

## Scientific estimand

A pending subject has an inconclusive interval after the [triage gate](triage-method.md), including any same-data refinement. It can receive either B new main observations (M) or B/4 new observations per prepared state (C). Both cost B units. Recalibration means more observations under the same detector response. Changes in the response would break this interpretation.

For a fixed potential extension a, let Yₐ = 1 if the final verified decision is decisive and correct for the simulated target, otherwise 0. The [protocol](../experiments/advantage/PROTOCOL.md) targets

```text
Δ(s) = E[Y_M − Y_C | pending, S = s].
```

Here S is a group determined before the additional observations. The decision problem concerns correctness at equal acquisition cost. A narrower interval may move across the threshold or may stay ambiguous. Forecasts of decisiveness do not directly observe correctness. In simulation, truth is revealed only to the evaluator.

The paired design uses the same initial counts and the same region for both potential extensions. The generator fixes all choices before drawing either block and draws both regardless of eligibility. Only pending subjects require both terminal solves. Simulated potential outcomes make the difference directly observable. A field dataset with a single selected action per subject would need its own identification strategy.

## What the selector can see

Every subject starts with N main counts and K total calibration counts. All four columns receive K/4 observations. The total N + K stays at 20,480 and N/K takes values 1/4, 1 and 4. The new block B is 4,096 or 16,384. For the empirical calibration matrix A, obtained by dividing each column by its own total, compute

```text
z = max_i | A[i,3] − (A[i,0] + A[i,1] + A[i,2])/3 |.
```

The twelve groups cross these three ratios and two budgets with z below 0.50 or at least 0.50. The maximum absolute contrast handles reversed responses and measured-row permutations. A single contrast can hide response geometry, such as whether mixture probabilities are distinguishable across several rows. Sampling error can move a subject across the cutoff. Group membership is empirical, even when the simulator knows the exact response.

The [frozen inputs](../experiments/advantage/protocol.json) contain six matrices for development and eight other matrices for validation. We chose challenging margins using intervals on deterministic rounded population means at θ = 0.25. For each subject the ratio, budget, response matrix, threshold side and one of three margin multipliers are independent uniform draws. The generator permutes measured rows uniformly. In particular, the response-specific margins vary with detector difficulty. The study targets these mixtures. It cannot isolate contrast from the full geometry and margin distribution.

A useful check on the pairing is that the budget affects neither the baseline counts nor the symmetric initial confidence level. The budget groups are independently sampled, so they can differ by sampling noise. Changing the starting ratio can also change which subjects need a block. Conditional effects in different groups must therefore be interpreted with their denominators.

## Fitting once, without a validation search

For each pending subject, let g be the [triage forecast](resolution-method.md) for measurement minus that for calibration, in probability units. Split each group into g < −0.10, |g| ≤ 0.10 and g > 0.10. For each of the 36 bins retain only the development sample size n and the sum d of paired differences. The score is

```text
estimate = (d + 20g) / (n + 20)
```

For n > 0 this averages the empirical difference d/n and the forecast g with weights n and 20. The choice of 20 is a prespecified smoothing weight. With more observations, the empirical difference has more influence. The current subject's forecast provides a continuous fallback. This is an interpolated ranking score. It has no individual uncertainty guarantee. For g = G/10¹² the sign is the sign of d × 10¹² + 20G. A positive sign selects measurement, a negative sign selects recalibration and zero follows triage. The [implementation](../experiments/advantage/design.py) uses integer and rational arithmetic. Neither the matrix name nor the target mass enters the rule.

The [development fit](../experiments/advantage/fit.py) runs under isolated Python on the independently checked records. It binds the protocol and all development data hashes. The validation audit reconstructs the complete table and compares it to the frozen model. No hyperparameter was selected by validation performance. The [lookup utility](../experiments/advantage/lookup.py) compares an existing verified triage plan with the corresponding synthetic cohort. It never modifies the plan, a certificate or an observation. A cohort interval is an average performance comparison, distinct from a confidence interval for a particular target.

## Simultaneous uncertainty

The 12 action contrasts and six whole-sample selector contrasts form one family. The latter compare the fitted rule with triage, the size heuristic and both fixed actions, then compare triage with each fixed action. The size heuristic measures when N ≤ K and recalibrates otherwise. Every policy shares the same stopping rule.

Conditional on the fixed development fit, validation subjects are independently drawn from the same mixture. Conditional on the number eligible for a contrast, each contribution is a draw from the corresponding conditional law with values +1, 0 or −1. Let W and L count wins and losses among n eligible subjects. Each count has a binomial marginal. The estimator (W − L)/n includes ties in n. The probability of either discordance is estimated using a Clopper–Pearson interval with 0.05/72 in each tail. If the two intervals are [a,b] and [c,d], then [a − d,b − c] covers the gain on their joint coverage event. This [integer tail calculation](../experiments/acquisition/summarize.py) rounds outwards on a 10⁻¹⁰ grid. A union bound over 4 × 18 tails gives at least 95% family coverage. No independence of contrasts or of W and L is required. A group with no eligible cases gives no estimate.

The signed map reports an advantage only if the corresponding interval excludes zero. A group marked unclear may have limited power. To compare two advantages with simultaneous intervals [L₁,U₁] and [L₂,U₂], subtract endpoints as [L₁ − U₂,U₁ − L₂]. This inherits the same joint coverage event and can be conservative. We use it for ratio extremes, budget changes and contrast changes. One significant group and one unclear group alone would not establish a difference between them.

The criterion for recommending the fitted rule requires a lower gain bound strictly above one percentage point against triage, strictly above zero against the three other controls, and no proof failures. The [study report](advantage-study.md) evaluates that criterion.

## Scientific validity and implementation limits

The [two-prefix cross proof](regions-method.md#finite-sample-argument) still applies. Row priorities are fixed for each stream from the other independent streams at baseline. The two fixed possible extensions each receive error level 0.025. Only verified outer endpoints can return a verdict. The same-data refinement and the score cannot alter those statistical boxes. Under the stipulated stationary model, the unconditional probability of a wrong decisive answer is bounded by 0.05. Conditioning on eligibility affects the performance analysis and conveys no new conditional coverage guarantee.

The [generator](../experiments/advantage/simulate.py) constructs R and q = R x as fractions before converting each entry once to binary64. The [numerical cross-check](../experiments/advantage/check.py) independently builds the same probabilities from integer numerators over 100 and 10⁹. This addresses the operation-order sensitivity found in [v0.8](choice-study.md). Exact replay can still depend on the random sampling implementation and numerical environment.

The rule is a research comparison at two fixed block sizes with one acquisition and equal unit prices. Changing the costs, taking repeated looks, selecting the most favorable confidence region, or reusing observations from a drifting detector is outside the design.
