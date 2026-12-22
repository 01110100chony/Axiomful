# Predicting the exclusive winner · AXIOM 0.14

## What can be predicted?

Let B contain the observables available at the pending plan, including prices. Let M and C denote spending one equal-cost block on measurement or recalibration. Write Y_a = 1 for a correct decisive answer after action a and zero otherwise. A failure earns zero and blocks adoption. Define X = Y_M − Y_C and D = |X|. Within the middle range define

- p(B) = Pr(D = 1 | B), the chance that choosing well can change the reward.
- q(B) = Pr(X = 1 | D = 1, B), the probability of a measurement win given such a change.
- g(B) = E[X | B] = p(B)(2q(B) − 1), the expected gain of measurement.

The identity follows by subtracting the two exclusive probabilities. At p = 0, q is undefined and g = 0. No independence between action outcomes is needed. At positive p the two ideal rules agree in sign. For a selector a(B), its expected loss relative to the best baseline rule is E[|g(B)| 1{a chooses the inferior sign}]. Training on exclusive pairs weights the distribution of B by p. When pooling strata, the correct winner fraction is E[pq]/E[p]. For example, if 90 subjects produce six M-only wins and ten more subjects produce eight C-only wins with all remaining pairs tied, the pooled fraction is 6/14. Weighting the two within-stratum fractions by subject count instead would give 0.90 and recommend the opposite action.

There is no theorem that a fitted logistic direction will beat a fitted signed mean. The link, regularization, function class and observed labels differ. A rule trained only on D = 1 still has to choose **before** D is known. A predicted q of 0.8 may coincide with a very low chance of a decisive result. These labels require both potential outcomes in a simulator. An ordinary one-action experimental log cannot identify the joint distribution or q without additional assumptions about the pairing. Random assignment can identify the marginal gain under the usual consistency and overlap conditions.

## Frozen estimators

The [protocol](../experiments/winner/PROTOCOL.md) and [configuration](../experiments/winner/protocol.json) define the local holdout. The development set uses 0.12 and 0.13 audited first pairs. Among pending cases let m and c be the two triage resolution scores in units of 10⁻¹² converted to probabilities, u = (m+c)/2. For 0.20 ≤ u < 0.90 compute the following from the verified plan. L and U refer to the numerical interval after same-data refinement, T = 0.25. The response row r contains empirical column frequencies in the first priority row.

| Variable | Definition |
|---|---|
| t | 3(u − 0.5) |
| d | 5(m − c) |
| v | (m − c)/(m+c−2mc) |
| s | (N − 8192)/768 |
| l | (U+L−2T)/(U−L) |
| w | 20(U−L) − 3 |
| b | 8(r₃ − mean(r₀,r₁,r₂) − 2/3) |
| h | 15 times the observable non-target shift estimate from 0.12 |

Use (1,t,d,v,s,l,w,b,h,td,ts,th,ld,lh,bd) in this order. Round each entry to the nearest 10⁻⁴ with ties to even. The denominator of v is positive in the middle range because it vanishes only for m=c=0 or m=c=1. The normalized gap is a feature. Interpreting (1+v)/2 as a winner probability would require independent Bernoulli outcomes with the two stated success probabilities. Common unknown parameters and imperfect forecasts make that assumption questionable. The old table and this raw proxy are diagnostic comparators.

The conditional fit minimizes summed logistic loss on 860 exclusive labels (316 M, 544 C) plus 6 times the squared slope norm. The direct fit minimizes summed squared residuals of X on all 2,130 cases plus 48 times the squared slope norm. Both intercepts are free. Each objective is strictly convex here because the slopes have positive penalty and there is information on the intercept, with both classes represented. The [fitted coefficients](../experiments/winner/model.json) are rounded to 10⁻⁹. The signed integer dot product determines the action with exact ties falling back to triage. Probability display uses the logistic transform rounded to trillionths. The guarded variant requires at least 65% fitted confidence in the selected direction and otherwise uses triage. All three defer outside the middle. The conditional rule differed from direct, guarded and triage on 70, 124 and 125 development plans respectively. This checks that the test can distinguish the rules.

## Inference and interpretation

Condition on the sample size retained by the common eligibility event. Independent subjects with identical sampling law give binomial counts for binary events. For a paired difference in {−1,0,+1}, bound the probability of a nonzero difference and the positive fraction among nonzero differences separately by exact binomial inversion. Use [0,1] for the fraction if there are no differences. Take extrema of the product of the former and twice the latter minus one over the four corners of the rectangle. The family spends at most four tails per quantity at 0.05/80 across 20 quantities, without assuming independence of comparisons. A zero denominator gives no claim. The intervals cover sampling error under this simulator, conditional on frozen development and design. They do not capture model drift.

For rules that agree outside the middle, the empirical gain on all pending cases is exactly the middle-exclusive accuracy difference multiplied by the middle-exclusive fraction of pending cases. This follows because every other case contributes zero. It does not justify multiplying separate interval endpoints. Compute each interval in its own population.

The two pairs share the hidden scenario and baseline. Conditional on both, new increments are independent. If their conditional mean difference is δ, then E[X₁X₂] = E[δ²] and E[(X₁−X₂)²/2] = E[Var(X | scenario, B)]. Their sum equals E[D]. This distinguishes direction stability from resampling noise. The latent δ can exploit more information than B. Agreement among two exclusive pairs also selects cases with higher discordance probability. Neither statistic is a deployable accuracy ceiling. Only pair one enters the interval family.

See the [held-out study](winner-study.md) for counts, uncertainty and the reproducible decision.
