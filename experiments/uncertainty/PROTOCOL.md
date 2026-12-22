# AXIOM 0.16 · Predicting triage losses

Local freeze before generating any new outcomes. A loss is a pending case where only the alternative produces a correct decisive answer. A win is the converse. Both correct and neither correct are ties. A wrong threshold declaration is recorded separately. The target is a prospective loss probability at one additional block. No claim about a uniquely optimal action for an individual latent scenario.

## Development and hypotheses

Use only the first audited pairs of 0.15. Each of 2,817 pending baselines contributes three menus, each with weight 1/3. Use two ridge logistic corrections with two feature sets. The first fits loss on all menus, offset logit of (1−a)b where a and b are the selected and rejected resolution scores. The second fits loss given an exclusive winner, offset logit of (1−a)b / [(1−a)b+a(1−b)] with neutral fallback at zero denominator. Clip offset probabilities to [0.001, 0.999]. Use the sum of weighted losses plus 6 times squared slope norm and a free intercept. Quantize predictors, coefficients, offsets and probabilities as specified in design.py.

The reduced model uses both scores, curvature, orientation of the choice, main size, price and an interaction. The full model adds the local predictive standard deviations of the selected and rejected projected endpoints nearest the threshold in the baseline direction, their contrast, a Gaussian rank reversal approximation and interactions. Evaluate both against the raw loss proxy, a small score gap and standalone rank reversal. Freeze the historical upper fifth cutoff for each detector individually, including ties. No quota is enforced on the test set. Evaluate all pending cases even outside the old intermediate range.

An initial intervention restricted to full alerts changed 71/8451 development choices, below the 1% design minimum. Before fresh sampling separate the screening and intervention thresholds. Switch only if estimated loss risk is at least 10% and conditional probability that the alternative alone wins exceeds one half. Apply to full and reduced fits. Record the development switch rate. The other comparators are triage, blindly reversing every full alert and both fixed actions. All methods keep common stops. A change of policy requires at least 1% development switches, no proof failures, a simultaneous lower gain above one percentage point versus triage and positive lower gains versus every other comparator.

## Independent test

Use 20 PCG64 child streams of 300 independent subjects with seed 691420357. Draw independent uniform indices for N, budget, price, non-target share h in 0 through 900, response family, side and integer absolute margin in thousandths, in that order. Permute measured rows uniformly. Use the 0.14 population construction with non-target fractions (900−h,h,100)/1000. Convert rational probabilities once. Draw N main counts and 20480−N balanced calibrations. Symmetric cross triage for state 3 strictly above 0.25 at alpha 0.05, frozen priority rows and one block exhausting the budget. Cross three budgets with three prices. For the 12288 budget at unit price, also lock a companion 16384 plan at 4/3. This retains exactly 12288 calibration draws. Share that whole branch and append 4096 new main draws to the original main block in the companion. Do not include companions as primary subjects.

Lock all predictions before either of two independent pairs of future samples. Draw main, calibration and any extra main block in that order for each pair, even at stops. Solve only pending endpoints. Use only first pairs for confirmatory quantities. Repeat and companion use the same baseline. No retries or exclusions. Failures count as zero reward and preclude positive claims. Reject incomplete runs.

## Inference

One simultaneous 95% family of 26 quantities using inherited exact binomial inversion, at most four tails per quantity, 0.05/104 per tail. Paired differences use the rectangle for discordance probability and its positive fraction. Use no inference at empty denominators.

1. Loss probability among alerts and sensitivity among losses, each for all five detectors (10), plus loss probability among nonalerts for the full detector (1). The primary screening question compares the full high and low probabilities using their simultaneous bounds.
2. Paired sensitivity gains of full versus the four other detectors among losses (4), and paired false positive rate changes versus reduced and raw among nonlosses (2). Claim incremental detection over reduced only if sensitivity gain has positive lower bound and the false positive increase has upper bound below one percentage point.
3. Loss probability conditional on an exclusive winner for full alerts and nonalerts (2). This separates detecting a consequential choice from predicting its direction.
4. Paired gains of the full selective policy versus each of the five controls on all pending cases (5), blind reversal versus triage (1), and the matched larger minus smaller measurement success rate on pending companion cases (1).

Report Brier loss and paired standard errors, ranking AUC, forecast calibration, alert coverage, transitions across repeats, actions, failures, widths, coverage, spend and price, budget and matrix splits descriptively. Check the no-change and reversal cases explicitly. Independently reconstruct features, fits, draws, assignments, outcomes and bounds. Compare all compressed archives by uncompressed proof records on a second execution.
