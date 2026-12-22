# AXIOM 0.26 · Can hidden preparations expose selective response?

Freeze this file and protocol.json before simulation, hashing LF-normalized bytes in that order. One synthetic comparison. No data-dependent stopping of the study, tuning or extension. The five probabilities are percentages of true state 0. The question is strict x > 1/2.

## Design

Each record costs exactly 512 ten-slot cycles. In both arms randomize one visible state 0 (A) and one visible state 1 (B). In the baseline collect eight unknowns (Q). In the audited arm replace two Q with a hidden state 0 (C) and a hidden state 1 (D). All four positions are distinct and uniformly assigned. The nominal detector view labels C and D as Q. The analyst privately retains the labels. Count zero readouts.

For a score S retain the first crossing of a product of 1 ± S/16 at 20, testing after every complete cycle. The original sequential comparator uses S = Q − 4(A+B). Also test the original score at the last cycle alone for the equal-cost fixed comparator. Freeze the earlier sequential answer, recording how many cycles it would have used live. The audited score Q − 3(C+D) uses only the six real unknowns and two hidden preparations. An alert occurs at the first prefix where any of four products of 1 ± d/2 reaches 80, using both d = C−A and d = D−B. Continue the full audit even after a candidate decision. Withhold the verdict on any alert or absent independent support for the common hidden/unknown path. Otherwise release the frozen candidate at 512. No alert is never evidence of successful concealment by itself. Score the counterfactual that support is asserted in every condition, including where false. Unsupported always abstains.

## Generator and pairing

Given a cycle and its assigned roles, draw readouts independently. The two baseline percentages are probabilities of zero on states 0 and 1. Shared drift replaces every role toward state 0 at the specified percentages for successive 128-cycle epochs. Other replacements are selective. Positive values replace toward 0 and negative values toward 1 before baseline readout. Apply selective replacement to unknowns. Hidden preparations receive the same mechanism unless recognized, independently by slot at the indicated probability, in which case they receive only the baseline response. Visible preparations always escape selective replacement. A hidden-path assumption is valid only in the first seven profiles. The first three profiles have equal visible and hidden control responses.

Marginalize randomized positions since rates are constant within each cycle. Pair both arms by sharing six Q and both visible control outcomes. Use two more common uniform draws to couple the remaining baseline Q with C and D, respectively. Use PCG64DXSM and SeedSequence([seed, zero-based profile index, x percent]), five 53-bit uniforms per cycle in row-major path, cycle, draw order. Draw the six-Q count by ascending inverse CDF, then A, B and the two coupled slots by zero indicators. Round cutpoints down. Save the first and last paths, full path hashes, paired counts, mean baseline exposure, early versus late alerts and raw candidate errors.

## Quantities and criteria

For each of 45 cells count correct, wrong and inconclusive per run in three arms (original first, original fixed, audited with support asserted). Also count alerts, wrong hidden candidates before withholding, gains and losses in correctness against original first, and alerts strictly after a candidate. Split a 1% Monte Carlo family allowance across both tails of these 14 proportions per cell. Use outward Clopper–Pearson intervals with 10^-10 grid and add 10^-9 per bound for discretization, since at most 12 boundaries per cycle can differ. Bound paired net gains by subtracting opposite discordance endpoints. The two 5% theoretical budgets for wrong decisions and false alarms are separate.

Require all four criteria for a positive primary result.

1. At x = 50% under up, the alert lower bound exceeds 90%, original sequential error lower bound exceeds 90%, and audited wrong upper bound is below 5%.
2. All 15 clean, noisy and shared-drift false-alert upper bounds are below 5%.
3. At x = 55% under clean response, the lower paired correct-rate difference is above −2 percentage points.
4. At x = 50% under recognized, the alert upper bound is below 5% and the audited wrong lower bound with falsely asserted support exceeds 90%.

Report all failures unchanged. Partial recognition, small changes, delays, cost of losing two unknowns per cycle, real early-stop exposure and boundary behavior are secondary. The experiment does not authenticate equipment or establish that detector blinding is feasible.
