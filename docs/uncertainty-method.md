# AXIOM 0.16 · Can projected uncertainty warn of triage losses?

## Define the error before choosing a detector

Let B collect the baseline counts and precommitted design, including budget and price. Triage selects action A and leaves alternative C. Here C always denotes the other action, whichever that is. For a fixed pair of future increments, Y is one for a correct decisive answer and zero otherwise. Write D = Y_C − Y_A. A triage loss means D = +1. An exclusive triage win means D = −1. Both conclusive and correct or both unsuccessful give zero. A wrong declaration about the target is a separate safety outcome. A triage loss can occur with fully valid interval certificates.

Define ℓ(B) = Pr(D = +1 | B), w(B) = Pr(D = −1 | B) and q(B) = ℓ/(ℓ+w) wherever the denominator is positive. The expected benefit of switching is

    E[D | B] = ℓ − w = (ℓ + w)(2q − 1).

This [identity](winner-method.md) requires no independence between actions. High ℓ can indicate many consequential choices in both directions. A risk alert alone is insufficient to justify switching. For example, ℓ = 0.20 and w = 0.40 yield a substantial alert rate and an expected loss of 0.20 per reversal. No score has access to either future increment, latent truth, generating family or label.

## Two kinds of dispersion in a projected endpoint

The [triage forecasts](../standalone/verify.py) already use predicted variance. This study tests the extra value of exposing components of that calculation to an error detector. It does not compare uncertainty-aware inference with an inference method that ignores uncertainty.

Let L,U be the verified baseline limits after any same-data refinement, with threshold τ. Use the lower endpoint if L+U ≥ 2τ and the upper endpoint otherwise. This chooses the closer boundary for a pending plan. At each projected solution use the dual margin on that side, L′−τ or τ−U′. Freeze the projected gradient g with respect to category frequencies, computed from dual multipliers and projected witness masses. A calibration action has one such term per column. This is a local linearization. A switch of the active constraints can invalidate it as an approximation to the future optimum.

For one block of n observations across four categories, let αᵢ = nᵢ+1/2, H = n+2 and pᵢ = αᵢ/H. Use the same Dirichlet predictive surrogate as triage. For r new observations and deterministic projected increment h, the shift in the linearized margin has conditional mean correction gᵀ(rp−h)/(n+r). Add these corrections to the projected margin to obtain μ. Define V = diag(p) − ppᵀ. For latent proportions P the model gives Cov(P) = V/(H+1). The conditional covariance of future counts X given P is r[diag(P)−PPᵀ]. Taking expectation and then variance of the conditional mean gives

    E[Cov(X | P)] = rH V/(H+1)
    Cov(E[X | P]) = r² V/(H+1).

Project both onto g and divide by (n+r)². The first term is average future sampling variance vₙ and the second is latent rate variance vₗ. Their ratio is ρ = r/H. Sum contributions for independently calibrated columns. The ratio stays common because calibration is balanced. The standard deviation of the linearized margin is σ = √[(1+ρ)vₙ]. The separate cross-check uses explicit covariance matrices instead of the verifier's scalar weighted sums.

Under an additional normal approximation with fixed vₙ, the latent conditional standardized margin is approximately Gaussian with mean z = μ/√vₙ and variance ρ. Under independent latent block surrogates the probability that the alternative has the larger latent standardized margin is approximated by

    R = Φ[(z_C − z_A) / √(ρ_C + ρ_A)].

This is a rank reversal proxy for a single endpoint. It is neither a certified probability nor the probability of a realized triage loss. The physical model couples the true main distribution and calibration response. The proxy ignores that coupling, possible other-side decisions and heteroscedasticity of conditional noise. If either sampling standard deviation rounds to zero use a neutral R of one half and mark the fallback. No projection enters the final interval as a newly acquired observation.

## Frozen fits and alerts

Use the [0.15 archive](pricing-study.md) for development, first pair only. Its 2,817 pending baselines supply 8,451 menus with 569 losses and 1,694 exclusive labels. Give each menu weight 1/3 before restricting to the task's labels. This assigns total weight one per baseline in the full risk fit. Direction fitting naturally weights baselines by how often they have exclusive outcomes. Historical price rows are not independent validation units.

Let a ≥ b be the selected and rejected triage resolution scores. The independence approximation gives raw loss (1−a)b and raw win a(1−b). Use logit of the raw loss as offset for the risk fit and logit of the raw loss share among exclusive outcomes as offset for the direction fit. Use 1/2 for the share at zero discordance. Clip both offset arguments to [0.001,0.999]. Neither independence nor calibration of those scores is guaranteed. Regress each binary outcome using weighted logistic loss with 6 times the squared slope norm and a free intercept. The separately fitted risk and direction models need not form one coherent joint distribution. No joint probability is reconstructed from them.

With m = a+b−1, g = a−b, d = +1 for measurement and −1 for calibration, N the main count and c the relative price, the reduced vector is

    (1, m, 5g, m², d, (N−8192)/768, 3−4/c, dm).

Set u = 100σ_A, v = 100σ_C, z = 4R−1. Append (u, v, 4(u−v), z, zm, 4(u−v)m) for the full model. The contrast is deliberately rescaled. Before rounding it is redundant with u,v and changes the effective ridge penalty. Coefficients have no individual causal interpretation. The available budget affects scores and dispersion through the projected counts. Historical budgets were fixed at 16,384. Generalization to other budgets is tested, with no claim of having learned an independent budget coefficient.

Use grids of 10⁻¹² for standard deviations and probabilities, 10⁻⁴ for features, 10⁻⁹ for coefficients and 10⁻¹³ for log odds offsets. Square roots use integer comparisons including half-to-even rounding. The [frozen model](../experiments/uncertainty/model.json) stores all thresholds. Each detector flags values at least as high as the historical order statistic with zero-based index floor(0.8n). This includes ties. Each flagged 1,691 historical menus. New data are never ranked to enforce a quota. The raw rule uses (1−a)b, the closeness rule uses 1−g, and the reversal rule uses R. Closeness and reversal are rankings rather than estimates of ℓ.

The top-fifth alert and estimated q > 1/2 initially changed 71 historical decisions. This missed the planned 1% minimum for an intervention. Before fresh sampling, the design broadened intervention eligibility to estimated ℓ ≥ 0.10, still requiring estimated q > 1/2. The full rule then changed 106 decisions and the reduced rule 105. They differed on 29 menus. These are development decisions. The intervention need not be a subset of the alerts. Blind reversal changes every full alert and nothing else. The public triage request remains binding.

## Confirmatory inference and replay

The [local protocol](../experiments/uncertainty/PROTOCOL.md) fixes 26 quantities. Each subject supplies one primary pair. For a common selection event, condition on its realized sample size. Binary counts have a binomial sampling law under this iid design. For a paired difference in {−1,0,1}, use the [discordance rectangle](winner-method.md#inference-and-interpretation), including the uninformative fraction [0,1] if there are no discordances. Use exact binomial inversion with outward rounding, allocating 0.05/104 per tail. At most four tails per quantity give at least 95% simultaneous coverage by the union bound. Empty conditioning groups support no claim. Precision means probability of loss given an alert. Sensitivity means probability of an alert given a loss. A false positive here is an alert on a tie or a triage win.

For subjects randomized to budget 12,288 at unit price, lock another plan at 16,384 and price 4/3 before future draws. Both can purchase 12,288 additional calibration observations. Reuse that entire branch, append 4,096 observations to each main increment and compare measurement outcomes within subjects. This contrast isolates the effect of extra measurement draws in that group. It does not estimate the effect of price at fixed budget. Neither companions nor repeated draws enlarge the primary denominator.

## Repeat diagnostics

Let H include both the hidden scenario and B. Let Lⱼ = 1{Dⱼ = 1}, let f(B) be the full predicted risk and let π = E[Lⱼ | H]. Conditional independence of the two future pairs gives

    E[(L₁−f)(L₂−f)] = E[(π−f)²]
    E[(L₁−L₂)²/2] = E[π(1−π)].

The sample means add exactly to the average two-pair Brier loss. The first term contains latent heterogeneity unavailable from B as well as error in predicting E[π | B]. It is not purely reducible model error. A finite-sample cross-product may be negative and is never truncated. Similarly E[D₁D₂] = E[E[D | H]²]. The [descriptive diagnostics](../experiments/uncertainty/diagnostics.py) report these moments and overlaps separately from confirmatory evidence. Two pairs do not reveal the true best action for a single subject.

See the [study and reproduction commands](uncertainty-study.md).
