# Discordance and repeatability of an acquisition choice

[Study and commands](discordance-study.md) · [Frozen protocol](../experiments/discordance/PROTOCOL.md) · [Exact example](../results/discordance/exact.json)

## Three questions for a pending baseline

Hold the complete baseline and its generating population fixed, including the true side of the threshold. Denote this information by H. The controller sees only the baseline. Draw one measurement increment and one independent calibration increment from that population. For each action a let Yₐ be one for a correct decisive answer and zero otherwise. Write m = E[Y_M | H], c = E[Y_C | H], and X = Y_M − Y_C. Then

    Pr(only measurement succeeds | H) = m(1−c)
    Pr(only calibration succeeds | H) = c(1−m)
    Pr(the scores differ | H) = m + c − 2mc
    E[X | H] = m − c.

The first three identities use conditional independence. The signed advantage holds under any coupling of the two future streams with these marginals. A different coupling can change the discordance rate. For example with equal success probabilities of one half, independence gives 50% discordance and identical draws of a common success indicator give zero. We use independent future blocks throughout. The selected branch of a real experiment would reveal only one potential outcome.

The categorical decision can also differ without a change in success, such as one wrong answer paired with one inconclusive answer. We count both events separately. In this test no wrong answers occurred.

## Why repeat the paired experiment?

Generate a fresh independent pair under the **same H**. Call the two signed contrasts X₁ and X₂. Neither second increment includes any first increment. Conditional independence gives

    E[X₁ X₂ | H] = (m − c)²
    E[(X₁ − X₂)² / 2 | H] = Var(X | H) = m(1−m) + c(1−c)
    (X₁² + X₂²) / 2 = X₁ X₂ + (X₁ − X₂)² / 2.

The last identity holds on each record. For binary scores X² = |X|. Thus the mean discordance across the two pairs decomposes exactly into an estimate of the mean squared conditional success gap and an estimate of the variation due to new draws. Same exclusive winners contribute +1 to X₁ X₂, opposite winners −1, and ties in either pair zero. We retain negative sample estimates where they occur. The population mean square is nonnegative. This quantity has squared probability units. It is neither a fraction of subjects with an individual effect nor the expected gain from choosing a policy.

Conditional on H, repeat disagreement for measurement alone has probability 2m(1−m), and similarly for calibration. Half the sum of those disagreements provides another estimate of the noise component. The two sample calculations need not agree exactly. Distinct H values can have opposite preferred actions even if their mean signed gain is zero. A positive second moment alone does not imply that a controller can tell which action to take from available observations.

### A counterexample for a single pair

Consider two abstract binary success laws with identical visible baseline features. In one, m = c = 1/2 for every subject. In the other, a hidden context fixes (m,c) uniformly at one of (0,0), (0,1), (1,0), (1,1). Both give probability 1/4 to each first-pair result. Their mean squared conditional gaps are respectively 0 and 1/2. Their first-pair discordance rates are both 1/2. Only the second population has a persistent exclusive winner whenever the first pair disagrees. The [exact enumerator](../experiments/discordance/exact.py) sums all binary outcomes with rational weights. This is an identification example for success laws, separate from the four response matrices in the simulation.

## A rule using counts before data collection

The baseline [triage plan](triage-method.md) supplies integer resolution scores for the hypothetical endpoints. Write u for their average divided by 10¹². They are scores from projections, without an assumed probability calibration. On the historical 0.12 archive, use seven bins with lower edges 0, 0.04, 0.20, 0.40, 0.60, 0.80 and 0.90. Equality starts the higher bin, with 1 in the last. All comparisons use scaled integers.

* In each bin fit p̂ = (d+1)/(n+2), where d of n historical pending cases had an exclusive winner.
* Within the same bin, initial N and triage action, fit q̂ = (w+1)/(d′+2) where w of d′ historical discordances favored measuring.
* The unrestricted rule selects measurement for q̂ > 1/2 and calibration below 1/2. Ties, including empty cells, defer to triage. The gated rule defers to triage whenever p̂ < 1/4.

For exact conditional probabilities given the same information B, E[X | B] = Pr(|X|=1 | B) (2 Pr(X=1 | |X|=1,B) − 1). The two fitted tables use **different levels of pooling**. Their product p̂(2q̂−1) is a heuristic gain score. The sign requires only the winner model when p̂ is positive. A gate helps only if it changes some choices and those changes improve the expected outcome.

The [cell enumeration](../experiments/discordance/diagnostics.py) visits one representative for each of the 7 × 2 × 2 possible table keys. Since both rules are constant within each key, this checks equivalence over the entire supported input domain. All three keys overriding triage already fall in a high-discordance bin. For the frozen fit the two selectors are mathematically identical on this domain. The empirical paired comparison is retained as planned. No benefit can be attributed to this gate.

## Inference and limits

Each independent subject contributes once to each statistic. For operational contrasts and the discordance rate use only pair one. For repeatability use the product of the two contrasts. Risk groups are fixed by observable counts before both pairs. Conditional on the size of such a group, retained subjects have the corresponding conditional law. The two pairs share the baseline and population and cannot be counted as two independent subjects.

For each of the [17 planned quantities](../experiments/discordance/PROTOCOL.md) use the [exact binomial method](mixture-method.md#main-performance-intervals) with tail probability 0.05/68 and outward rounding. A single probability uses two tails. A signed variable in {−1,0,1} uses four, via the nonzero rate and conditional positive probability. At most 68 tails are used, so the family has at least 95% simultaneous coverage. For a difference subtract opposite endpoints. Empty groups carry no claim. The performance family conditions on the historical fit and does not cover later exploratory analyses. It is separate from proof coverage for the scientific threshold.

The AUC is the fraction of discordant versus tied case pairs ordered correctly by p̂, giving half credit to tied scores. The Brier loss is the mean squared probability error for |X₁|. Descriptive comparisons use the historical discordance proportion and the proxy s_M + s_C − 2s_M s_C for the two uncalibrated resolution scores. Neither model outputs nor simulated alternatives modify a binding request. Only a single authorized action under the verified plan has the original two-branch protection. No simultaneous four-endpoint coverage claim is made.
