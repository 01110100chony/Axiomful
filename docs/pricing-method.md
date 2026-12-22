# AXIOM 0.15 · What extra information does price provide?

## Two routes from price to a decision

Let the cost of one new measurement be one. For a fixed budget B and calibration price r, the two possible sample counts are B and B/r. The latter must split evenly over d prepared states. With symmetric allocation of the error budget the baseline interval, stopping criterion, projected measurement and potential measurement outcome are identical across prices. The recalibration forecast and outcome depend on the number available per state. Triage compares the two projected resolution scores m and c at equal total spending.

A common pitfall is to emulate price by setting a smaller spending cap with unit cost one. The resulting request ranks c/(B/r) against m/B. This favors recalibration by a spurious factor r relative to equal spending. For example, with m = 0.6, c = 0.5 and r = 4/3, the capped comparison selects recalibration because 2/3 > 0.6. With equal expenditure measurement wins because 0.6 > 0.5. The cap experiment answers a different question.

The new portable plan version `axiom/triage-ratio-1` takes a reduced positive nonintegral price string `a/b` and retains integer spending. Both terms are bounded by 32,768. The verifier computes k = floor(cap × b/(d × a)) and requires k > 0, d × k × a = B × b and all prefix limits. This also forces cap = B. Floating point inputs, alternate text representations and unsupported versions are rejected. The verifier reconstructs the projections, scores, tie handling, action and final increment. Existing integer formats keep their previous semantics. In the new format protection is symmetric and both prefix rates are α/2. The [simultaneous proof](adaptive-method.md#simultaneous-proof) uses fixed sample sizes and remains unchanged. Prices and sample sizes must be fixed before data collection. Comparing three potential menus in simulation does not license choosing a price post hoc in a physical experiment.

## Comparators and fitting

Write X = Y_M − Y_C for the difference between correct decisive indicators. A new draw has an exclusive winner when |X| = 1. The [winner identity](winner-method.md) gives the sign of the ideal action from q = Pr(X = 1 given the baseline and |X| = 1). An **approximation** assuming independent Bernoulli decisions with success probabilities m,c is

    q_raw = m(1−c) / [m(1−c) + c(1−m)].

Then q_raw − 1/2 has the sign of m−c wherever defined. Take 1/2 for equal scores, including the two undefined corners. At the study sizes triage breaks ties toward measurement. The raw proxy and triage have one action column. Neither true independence conditional on counts nor calibration of the projected scores follows from the proof of interval coverage.

A fit using both m,c and r can learn how to correct a biased approximation. Because B is fixed, r is perfectly recoverable from B/r. The study measures the incremental value of an explicit price feature in specified models. It cannot identify a separate causal channel for a price label when the attainable sample count is held fixed.

The training data are the first audited pairs from 0.14 at prices 1 and 2. Define t = 3 − 4/r. This linear coordinate on available calibration counts maps training prices to −1 and +1. Test values are −0.75, 0 and +0.5. All solutions minimize the sum of logistic losses plus 6 times the squared slope norm. Intercepts are unpenalized. No weights correct the previous mixture of prices. All models are frozen before the 0.15 sample.

| Code | Predictors for the log odds of a measurement win |
|---|---|
| price | Intercept and t alone, using all 1,009 historical pending exclusive pairs |
| triage | Raw proxy with no fitted correction |
| shift | Raw log odds plus intercept and t |
| case | Raw log odds plus intercept and observable case features |
| case_price | Same terms as case plus t, with all coefficients refitted |
| legacy | Frozen 0.14 conditional logistic regression |
| measure, calibrate | Fixed actions on all pending cases |

The three corrections use the same 725 historical middle exclusive labels. Use logit of the proxy clipped to [0.005, 0.995] as the offset. Inputs follow the [0.14 feature definitions](winner-method.md#frozen-estimators), in the order midpoint, size, location, width, contrast and non-target shift. Apply all corrections and legacy only for 0.20 ≤ (m+c)/2 < 0.90. Defer to triage elsewhere. The price-only model has no such gate. Stop and any same-data refinement precede every rule.

Store the offset on a grid of 10⁻¹³, predictors on 10⁻⁴ and coefficients on 10⁻⁹. The integer sum determines the action. Positive selects measurement and negative recalibration. A zero defers to triage, except that price-only ties choose measurement. Display probabilities on a grid of 10⁻¹². The [model](../experiments/pricing/model.json) includes a digest of training inputs. Code uses an independent nonlinear root solver and alternative calculation of baseline features to check the Newton fit.

### Why a better probability may leave the action unchanged

If z is the reduced model logit and Δ is the difference after adding a term and refitting, a change of sign requires |z| ≤ |Δ|. Also |sigmoid(z+Δ) − sigmoid(z)| ≤ |Δ|/4 since the maximum derivative is 1/4. For the full model the historical coefficient of t was −0.017674639. Holding its other coefficients fixed, the largest shift relative to t = 0 at these three test prices is bounded by 0.003315 in probability. This bound excludes changes from refitting and from changes to the projected scores. The case_price versus case contrast includes refitting. Their historical choices differed only seven times in 4,726 pending plans.

## Matched inference

For each pending baseline draw two future pairs independently conditional on the true scenario and baseline. Within each pair share one measurement block and draw independent calibration chunks of 2,560, 512 and 768 observations **per state**. Use their cumulative sums for prices 8/5, 4/3 and 16/15 respectively. The sum of independent multinomials with the same probability vector is multinomial, as follows by multiplying their probability generating functions. Each price has the intended marginal distribution. The coupling affects the precision of comparisons and the frequency of individual reversals. More data need not improve a realized verdict monotonically.

Within a price, each paired advantage has values −1,0,+1. Across prices the same holds for the difference of the two recalibration rewards. Subjects are independent. The stopping event is price invariant. For each contrast use the [two binomial inversions](winner-method.md#inference-and-interpretation) for nonzero probability and positive fraction among nonzero differences. The family contains 3 × (7 operational + 1 fixed action comparison + 2 conditional) + 3 cross-price comparisons. At 0.05/132 per tail, a union bound gives simultaneous coverage of at least 95% under the sampling model. No interval relies on independence across price levels or across selectors.

Given simultaneous bounds [L_j,U_j], any fixed convex average of effects lies in [Σw_j L_j, Σw_j U_j] on the same coverage event. The operational target uses equal price weights and the same pending population for all prices. A conditional comparison at each price selects a different population. Even the common middle can have different realized exclusive winners at different prices. Rates on those subsets describe prospective rules evaluated retrospectively. All Brier losses, paired standard errors, AUC values (half credit for tied ranks), family summaries and repeats are descriptive.

See the [study and replay instructions](pricing-study.md).
