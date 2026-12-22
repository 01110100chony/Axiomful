# AXIOM 0.27 · Bounded recognition

Freeze this document followed by protocol.json, hashed with LF endings, before generating the sample. No adaptive tuning or extension. Synthetic binary experiments with x the probability of true state 0 and strict threshold 1/2. Use one final analysis at exactly 512 cycles of six source slots and one slot each for visible A/B and masked C/D. Preserve the same realized paths in every arm. No reuse of the simulation sample from 0.26.

## Model

A and B have zero rates a,b. Unrecognized hidden preparations share the source channel u,v. Q has rate x u + (1−x)v. On recognition the hidden preparation follows the corresponding visible rate. The hidden rates are c = (1−rC)u + rC a and d = (1−rD)v + rD b. Recognition probabilities and all rates in the configuration are percentages. Fixed probabilities, independent draws conditional on assignment. Positions are exchangeable within a cycle, so integrate them out. Use PCG64DXSM and SeedSequence([seed, zero-based profile index, x percent]), row-major replicate, cycle and five 53-bit uniform draws. Sample the six-Q count by ascending inverse CDF then zero indicators A,B,C,D. Floor all cuts on that grid. Save first and last path, plus a digest of each full stream.

## Arms

1. Withhold all decisions.
2. Apply the 0.26 first hidden candidate with full audit veto, assuming a common path. This premise may fail under recognition.
3. Use the simultaneous five-stream binomial confidence box at the six external recognition caps. The cap bounds each probability separately. Use the exact hull of all x consistent with the box and some admissible mixture weights. Issue above only for lower endpoint strictly above 1/2 and at or below only for upper endpoint at most 1/2. Incompatible boxes always abstain. Alerts are diagnostics in this arm. The bounded mixture replaces the zero-recognition premise of arm 2. Without support for a mixture cap, default to arm 1. A supplied cap of 100% still assumes the mixture model.

Preassign both tails on Q,A,B,C,D respectively as 12,1,1,3,3 units of 1/800 each. Verify outward Clopper–Pearson bounds on a 10^-10 probability grid. Use each cap on the same bands. Caps smaller than the true larger recognition rate are sensitivity tests only.

## Evaluation

For every base cell and all eight arms count correct, wrong and inconclusive per run. Count paired gains and losses in correctness versus arm 2. For each bounded arm also count noncoverage (including empty sets) and incompatibility. Use simultaneous two-sided Clopper–Pearson intervals, Bonferroni over 48 × (8 × 5 + 6 × 2) proportions with family allowance 0.01. Widen each marginal limit by 10^-9 for the at most ten grid cuts per cycle times 512. Bound the paired net gain by subtracting opposing discordance limits. Means of interval widths and illustrative tipping points are descriptive. A nested cap sequence may only enlarge the set. Check this per path.

Require all three prospective criteria.

1. In up at x = 60%, with cap 25%, the paired correct-rate gain lower bound against arm 2 exceeds 50 percentage points.
2. All bounded cells with valid caps have wrong and noncoverage upper bounds below 5%. This conservative empirical check can fail even when the theorem holds.
3. At x = 50% in recognized, the wrong lower bound with falsely asserted cap 0% exceeds 75%. At the valid 100% cap the upper bound is below 5%. Report intermediate caps and partial recognition without selecting a favorable cap.

Record failures and abstentions. No guarantee is claimed for an empirically fitted cap, drifting response, hardware secrecy, or a bound on realized counts alone.
