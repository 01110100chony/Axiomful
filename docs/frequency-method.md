# What information can improve an acquisition choice?

## A control for the value of frequencies

The question is whether baseline frequencies help choose the next block. Early stopping is a separate use of the baseline. Fix the threshold, target, sample sizes, prices, protection, budget and response dimensions. Use the **same stop rule** for each protected strategy. Let P denote an inconclusive baseline. On P let A be one if the policy chooses measurement and zero for calibration. Let Y_M and Y_C be the indicators of a correct decisive result from each potential protected continuation on that trial. The simulation generates both. The planner sees neither.

Define D = Y_M − Y_C. The policy's continuation reward is Y_C + A D. For any strategy that chooses measurement with constant probability p independently of the counts on P, expected reward conditional on P is

```text
E[Y_C | P] + p E[D | P].
```

This is affine in p. Its maximum over [0,1] occurs at an endpoint. Hence beating **both** protected constant actions on an identical distribution beats every count-independent randomization with the common stop. With equal baseline investments, the pre-existing balance rule is the measurement endpoint. A gain against balance alone could simply mean that recalibration is usually better. A fixed full-alpha strategy faces a different statistical problem because it never conditions collection on a baseline verdict.

## A control for the value of a particular sample

A population W specifies the instrument and true state probabilities. For each experimental unit generate an independent donor baseline from the same W. Condition on both baselines being pending. Apply the donor's action A′ to the subject's potential continuations. The donor contributes no observations to the subject's analysis. For each W the two actions have the same conditional distribution, while A′ is independent of the subject's D. Thus the expected paired difference within that W is

```text
E[(A − A′) D | W, both pending] = Cov(A, D | W, subject pending).
```

Positive covariance means fluctuations help the rule pick favorable continuations within a population. A rule that recognizes the population and always chooses its preferred branch can have zero covariance here while improving the mixed-population result. A negative value is possible when a rule responds to noise in the wrong direction.

The donor contrast weights W by Pr(W) Pr(P | W)² after normalization. The common-stop contrast weights each continuation by Pr(W) Pr(P | W) and includes stops in the denominator. The two effects cannot be subtracted to obtain a causal decomposition. A donor is a simulation control requiring a known population, unavailable as a general acquisition strategy. Practical equivalence of the average donor contrast also allows positive and negative effects in separate populations.

## A calibration-only rule

We added `--policy contrast` to test a simpler hypothesis. Information about response uncertainty may suffice for choosing the action. The baseline **decision** still uses both the measured vector and the calibration matrix. Only the action score on a pending baseline ignores measured frequencies. It uses the measured sample size.

Let j★ be the target and t the prespecified threshold. Assign nominal mass wⱼ★ = t and distribute 1−t equally over other states. Column j has sⱼ calibration observations. For each outcome i compute

```text
pᵢⱼ = (kᵢⱼ + 1/2)/(sⱼ + 1).
```

These are smoothed estimates for marginal binary events. For more than two outcomes their column sum need not be one. No such estimates are passed to the inference LP. Choose the row i with greatest absolute separation between the target and the unweighted mean of the other columns, taking the lowest index on ties. Set q = Σⱼ wⱼ pᵢⱼ. In a one-row approximation, the effect of a change in target mass on the measured frequency is proportional to this separation when other masses move in fixed proportions. The same separation would rescale both uncertainty contractions, so no division is needed. Even exact zero separation leaves a defined score, with little reason to expect it to predict well.

For main size N, additional budget B, calibration draw cost c and n columns, use h=floor(B/(nc)). Define

```text
ρ(s,r) = 1 − floor(10¹² sqrt(s/(s+r))) / 10¹²
d(p,s) = floor(10¹² sqrt(p(1−p)/s)) / 10¹²
M = ρ(N,B) d(q,N)
C = Σⱼ wⱼ ρ(sⱼ,h) d(pᵢⱼ,sⱼ).
```

These approximate how much one row's uncertainty radii contract if additional draws preserve the frequencies. Adding column radii linearly reflects the worst-case error of a weighted sum over a box. The exact LP imposes joint consistency and can change active rows or column masses. The score omits such changes, exact Clopper–Pearson asymmetry and differences in branch-specific confidence levels. In particular the experiment only evaluates symmetric protection. The two scores have frequency units. They are neither probabilities nor bounds on achievable improvement.

Choose the larger score. Break ties by investing in the stream with less prior spend, measuring on equality. Each square root uses integer arithmetic, via floor(sqrt(floor(x))) = floor(sqrt(x)) for x ≥ 0. All other operations and comparisons are rational. The request records the row and both exact fractions. A decisive baseline has no selected row, zero scores and no expense. This rule needs one baseline inference and no hypothetical LP solves. It has O(mn) scoring operations for m outcomes and n states, in addition to the shared baseline inference.

## Statistical contract and verification

The [two-prefix coverage argument](adaptive-method.md#simultaneous-proof) permits any measurable choice based on the initial observations, including selection of a row for scoring. The row is never substituted for the full inference problem. The target and question remain unchanged. The initial prefix uses min(α_M, α_C) and the terminal prefix uses the chosen allocation. Simultaneous protection bounds the unconditional chance of a wrong claim by α under the stated stationary-stream model. It supplies no conditional guarantee among pending cases, a particular action, or those that return an answer. Never choose the policy or branch protection from the observed outcomes.

The new version tags are `axiom/contrast-1` and `axiom/contrast-weighted-1`. They retain the baseline proof and design fields. The portable checker derives the action from that proof, checks every field of the request, and binds the terminal counts to the frozen plan. The measured frequencies affect the baseline stop, so replacing them can change the plan. Reusing a plan with different baseline data, repeated optional looks or pooling after a change of response violates the design. SHA-256 alone cannot establish timing, independence or authenticity.

[Study and limitations](frequency-study.md) · [Frozen protocol](../experiments/frequencies/PROTOCOL.md) · [Portable implementation](../standalone/verify.py)
