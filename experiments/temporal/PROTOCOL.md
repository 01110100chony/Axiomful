# AXIOM 0.24 · Time-varying response

Frozen before calculating the new outcomes. See protocol.json for the seed, design, endpoint grid and thresholds. The protocol and JSON are hashed together. Report every cell. Binary synthetic study. One final analysis, no adaptive acquisition, selection or optional stopping.

## Mechanism

Every run costs 5,120 binary observations. Four prespecified epochs contain 128 independent cycles of ten slots each. One prepared state 0 (A), one prepared state 1 (B), and eight unknowns (Q) per cycle. The unknown source probability x is constant throughout a run. The schedule is independent of the detector mechanism. In the randomized arms choose the ordered distinct positions of A and B uniformly among 90 possibilities anew for each cycle. In locked arms A is first and B last. Use the same realized counts across analyses of one schedule. Timing-independent assignments have the same law for epoch-constant profiles, so use a common count realization there.

Responses are fixed by time slot before assignment. Given the roles and positions, readouts are independent Bernoulli variables for readout 0. Baseline percentages give its probabilities for states 0 and 1. A positive signed change replaces the underlying state by state 0 before baseline readout with that probability. A negative sign denotes replacement toward 1. The ramp is a four-step progression. The jump is abrupt. Alternating reverses direction each epoch. The phase profiles repeat the same ten-slot pattern throughout and deliberately align unperturbed slots with the locked controls. Phase alignment is the negative control. The schedule has no effect on the physical response at a given slot.

## Five fixed rules

- Random and locked pool use the 0.23 paired projection on all counts, spending 0.015 on each main tail and 0.005 on each control tail. The locked pool is the static comparator. A heterogeneous sum may lack a binomial law, even when average responses agree.
- Random epochs uses the paired projection separately in four epochs. Allocate one quarter of each preceding tail budget per epoch. A single direction with at least one decisive vote and no opposite vote wins. Opposite decisions or any incompatible projected box give a conflict without a decision. All abstentions give an inconclusive report. Its binomial argument requires matching and stationarity inside each epoch.
- Random and locked product use s = Q - 4(A+B) per cycle, where each count is for readout 0. Multiply the factors 1+s/16 for above and 1-s/16 for at or below. At the fixed horizon use a threshold of 20 inclusive. Only one of these directions can be wrong at a fixed x, and both cannot cross. Each factor is nonnegative. Require the appropriate expected score sign for every cycle and independence across cycles. The randomized design is intended to ensure that sign under slot variation with nonnegative cycle-average contrast. The locked product is a negative control under phase alignment.

## Primary criteria and reporting

1. At x=50% in phase_up, require the simultaneous 99% Monte Carlo upper limit of the random product error to be below 5% and the lower limit of the locked product error to exceed 5%. Check the static comparator as well.
2. At x=55% on the ramp, require the lower limit on the gain in unconditional correct decisions of random product over random epochs to exceed five percentage points. Use the difference of simultaneous marginal endpoints. Report both discordant counts on the common paths.
3. The primary study passes only if both criteria hold. All other comparisons are secondary. Report the worst observed random product error and its uncertainty. Never promote a policy from this stress grid alone.

For every cell count correct, wrong, inconclusive and conflict as a partition of all runs. Any computational or verification failure stops generation. Use two-sided Clopper-Pearson intervals with a Bonferroni budget of 0.01 across all four proportions in all cells, including duplicates. These intervals describe Monte Carlo uncertainty and are separate from the decision guarantee. Retain paired gains, losses and ties for product versus the other randomized methods. No inference from action-conditioned samples.

## Reproducibility

Generate the finite joint law of (Q,A,B) exactly for each epoch by summing over assigned slots and readouts. Use a multinomial histogram of independent cycles to simulate each epoch with NumPy PCG64DXSM, seed sequence [seed, profile index, population percent, epoch index, schedule index], zero-based indices, randomized first. Use lexicographic order of (Q,A,B). Use exact integer product comparisons or rigorous enclosures with integer fallback. Check binomial endpoints with the portable tail verifier. Independently reconstruct the role-assignment law, check small paths and replay a deterministic subset of simulations using direct products and rational projections. Verify the examples in isolated Python. Include negative findings and distinguish single-run mathematical risk from estimated operating probabilities.
