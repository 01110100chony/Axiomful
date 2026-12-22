# AXIOM 0.25 · First crossing versus a fixed horizon

Prospective local specification. Freeze this file and protocol.json before sampling. Hash their LF-normalized bytes in that order. No selection, pilot tuning or extension. Synthetic binary source with constant x, strict x > 1/2. The error event is a wrong decisive answer per run, including every abstention in the denominator.

## Arms and generator

Use one path for both analyses. At each of at most 512 cycles randomize A and B uniformly over distinct ordered slots, with eight Q elsewhere. Count zero readouts. S = Q − 4(A+B). Multiply each capital initially one by (16 ± S)/16. The sequential arm takes the first capital ≥ 20, retaining its direction and time. The fixed arm tests only at cycle 512. If neither passes when due, abstain. Ten observations per cycle. Complete the counterfactual trajectory even after a stop. A decisive reversal means opposite decisive signs across the two arms.

Use the parameters in protocol.json. Baseline percentages are P(readout zero | state 0 or 1). A signed change replaces the state by state 0 for positive values or state 1 for negative values with the stated absolute probability before readout. Epochs are 128 cycles. Slot changes repeat every cycle. Feedback uses +10% iff the preceding score was strictly positive, otherwise −10%, including cycle 1. The anticipating negative control sees the current assignment and replaces only Q toward state 0 at 10%, with pristine controls. Include all cells, excluding only the anticipating mechanism from model-valid claims.

Draw independently given current roles and history. Marginalize over all assignments and readouts exactly, draw scores in ascending order by inverse CDF with cutpoints rounded down on a 53-bit uniform grid. PCG64DXSM with SeedSequence([seed, zero-based profile index, x percent]), row-major full paths. Record the first two and last two trajectories in each cell, plus a hash of the full ordered score array. Compare products by exact integer arithmetic or proven enclosures with integer fallback.

## Inference and predeclared criteria

Each of 42 cells uses 32,768 independent replicate paths under the simulation model. Split a total Monte Carlo allowance of 0.01 equally over both tails of ten quantities per cell. Nine Bernoulli quantities use outward Clopper–Pearson limits on the 10^-10 grid. Count correct, wrong and inconclusive in each arm, reversals, and the two discordances in correctness (sequential only and fixed only). Bound paired correct-rate gain by subtraction of the discordance limits. The tenth quantity is the mean fraction of cycles saved in [0,1]. Use Hoeffding half-width 0.014, rounded outward. Add 10^-9 per marginal bound for CDF rounding (at most 16 cutpoints per cycle times 512 divided by 2^53). Treat empirical stopping quantiles as descriptive.

Require all three checks for the primary finding.

1. On ramp at x = 55%, the lower savings bound exceeds 25% and the lower paired correct-rate gain exceeds −1 percentage point.
2. All 35 valid sequential wrong-rate upper bounds fall below 5%. This is an intentionally stricter empirical diagnostic than the theorem and can be inconclusive at the boundary.
3. The anticipating sequential wrong-rate lower bound exceeds 5% at x = 50%.

Report negative and inconclusive results unchanged. No physical device, timing overhead, stationarity validation or benefit for an arbitrary action policy follows from these simulations.
