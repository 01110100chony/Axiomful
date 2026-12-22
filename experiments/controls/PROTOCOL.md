# AXIOM 0.23 · Can paired controls resolve calibration transfer?

Frozen before computing any new outcomes. All inputs appear in [protocol.json](protocol.json). Exact finite experiment, no random seeds, optimization over designs or fitted weights. Report all cases. Changes to this document or the parameters change the protocol digest.

## Comparison at a fixed cost

Use two true states and two readouts. The target is state 0. Ask whether its source probability x strictly exceeds 0.50. Each observation costs one unit. All designs spend exactly 5,120 units with a single final look. Each has n unknown draws and h controls of each state. In an interleaved run repeat a known state 0, n/h unknowns, and a known state 1, for h rounds. Offline runs collect the two control sets first. Each arm buys only its own controls. No additional free calibration or use of unobserved truth for inference. This isolates transfer from action selection. The 0.22 adaptive experiment has a different stopping rule.

Let a0,b0 be the baseline probabilities of readout 0 for states 0,1. Independently replace each underlying main state by the destination with probability d before the baseline readout. With r the baseline readout probability of the destination, the effective columns are a=(1-d)a0+d r and b=(1-d)b0+d r. Main draws have success probability q=x a+(1-x)b. Control draws are independent of one another and of the main draws. Probabilities are constant within each stream. The primary response is identity. The secondary response has a0=0.98 and b0=0.03. Both destinations coincide at zero, counted once.

| Arm | Control law | Decision |
|---|---|---|
| ordinary | Offline a0,b0 | Use fitted interval directly |
| fixed | Offline a0,b0 | Apply the 0.22 guard for up to 5% replacement |
| shared | Interleaved a,b | Use fitted interval directly |
| bypass | Interleaved but unaffected a0,b0 | Apply the shared rule, a deliberate negative control |

## Statistical contract

Reserve 0.03 for the main stream and 0.02 for controls. Use two-sided binomial intervals with one rate per tail of 0.015 for q and 0.005 each for the two columns. Count each binary success only once. Use outward proposals checked on the portable integer grid. Infer using the affine relation q = b + (a-b)x with simultaneous interval limits. Abstain when the positive ordering cannot be certified. Record incompatible boxes separately as no answer. Use strict lower and inclusive upper decision boundaries. For fixed, these boundaries are 0.525 and 0.475. The other arms use 0.50 for both. Preserve all cases in the denominator.

Report the interval for loss of contrast 1-a+b from the two controls. It measures replacement only under the identity baseline and matching paths. Report probability of a strictly positive lower limit and miscoverage of the effective main loss. A positive loss on a noisy detector does not establish transfer failure.

## Primary endpoints and negative control

Primary design balanced with 4,096 main draws and 512 controls per state. Match the 0.22 pair of x=0.52 at d=0 and x=0.50 at d=0.04 toward state 0. Success requires at least 0.05 absolute gain in unconditional correct decisions of shared over fixed on the clean member, error at most 0.05 on both members for shared, and no shared error above 0.05 across the frozen grid. Check the fixed guard within its assumed range. Test whether bypass exceeds 0.05 on the altered member while its observation law matches the clean member. Report negative results. No pooling over a prior, significance tests or interpolation.

Secondary endpoints include correct, incorrect, inconclusive and incompatible probabilities by arm, design, response and direction. Compare equal costs, changes with control fraction and error outside the fixed assumption. Compute exact integer probabilities by independent binomial counts and monotone main-count boundaries. Verify mass partitions and thresholds before rounding. Cross-check using an independent floating implementation on every row to absolute tolerance 3e-11, enumerating small cases directly. Verify boundary certificates with the portable checker. Treat unexpected numerical failures as a stopped experiment, never as silently removed outcomes.
