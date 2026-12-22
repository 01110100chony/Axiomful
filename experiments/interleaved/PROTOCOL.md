# Prospective interleaved challenge study

Compare the separate 0.28 split at 320 and the interleaved split at 320. Both
allocate 5,120 fresh observations with the fixed totals in [protocol.json](protocol.json).
The separate design uses 960 probes in a distinct phase and then 416 randomized
source cycles. The interleaved design uses one private uniform permutation of the
fixed role multiset. TC and TD have the same precursors as C and D. P has a fair
C/D precursor in the emulator and is forced onto the visible path after commitment.
This choice of P precursor mix does not affect its rate because its copy
fidelity in each cell is precursor independent.

Under support, the detector has no advance access to intervention selection,
position, tags or any correlated signals. Routing and responses are stationary
and independent across events conditional on precursor. The controller draws a
fresh fair tag after commitment and supplies the ordinary path with an independent
fair decoy. For both hidden types, operational routing equals probe routing, and
the positive control is at most as faithful as either routed probe.

## Laws and comparisons

- The six supported profiles have identical laws in the two designs. Exact
  agreement of coupled counts and decisions is a control for implementation
  differences. Use the five fixed source probabilities in the parameter file,
  including the threshold (classified as at or below).
- In the phase stress, the detector recognizes the separate phase and chooses
  ordinary routing on both tagged hidden roles. In interleaving the same
  detector routes as it does in operation, except when it independently
  receives a perfectly specific early cue at the stated fraction of tagged
  hidden events. The cue makes it choose ordinary routing on that event.
  Use the same three stress probabilities for every cue strength.
- In the deferred stress, the detector initially routes to the visible path
  and uses the ordinary response after observing intervention. This gives
  chance matches in both designs even though operational routing is full.
  The completed log has neither a trusted route trace nor an independent
  indication of this breach.
- In the suppression stress the tags would have 95% matching on all three
  probe roles. Independently drop the specified fraction of hidden-probe
  matches after observing the pair. Both strict arms reject on any missing
  observation or tag. The counterfactual interleaved complete-case arm uses
  the retained denominators and the original tail levels. It is a deliberate
  unsupported stress control. A separate withheld arm with no grant of
  protocol support rejects incomplete runs and otherwise releases no result.
- The clean world at 55% and the perfect-cue world at 50% have the same
  observable law within each design. The source rates are (0.55,1,0,1,0),
  hidden-probe outputs are fair independent decoys, and P copies perfectly.
  Compare the complete supported and perfect-cue sampled observables in both
  designs using identical uniforms, and check the reversal of the truth label.

The exact conditional count law given a schedule is a product of binomials.
The phase cue probability, copy fidelity and suppression are constant within
each final role and arm. Conditional on the fixed totals the law is invariant to
schedule order, so the bulk simulation integrates out the schedule. For selective
deletion, draw the original matches and then a binomial number of dropped matches
conditional on that count. Use the same eight independent 53-bit uniforms for
the two arms for inverse-CDF counts, with two additional shared uniforms for
deletions. Share the source counts and share every probe count with equal
probabilities within the cell. Pair the identity worlds with the same stream
key as clean at 55%. All other cells have separate seed keys by profile index
and source probability. Use PCG64DXSM with seed sequences `[seed, index, x]`.
Use integer binomial CDF cuts floored at scale 2^53. A paired event changes in
probability by at most `2*(5120+640)/2^53 < 10^-10` in the grid coupling.
An event-level check with a separate fixed seed will explicitly realize the
interleaved role permutation, precursor, route, intervention, tag and response.

Use the 0.28 split-320 grid, bands, cap and projection without changing the
tail allocation. Count correct, wrong, open, rejected, withheld, incompatible,
cap underestimation, source noncoverage and their joint error (including any
wrong direction). An unavailable source interval or cap after rejection or
withholding contributes no evaluated failure. An empty projected set in an
analyzed run is noncoverage. Also count paired gains and losses for both
correct and wrong releases, always comparing interleaved to split within
each cell and seed. All rates use all repetitions as the denominator.

Report both seeds, each with 4,096 replicates per cell, without pooling.
Use two-sided Clopper–Pearson Monte Carlo limits at 99% simultaneous coverage
across all emitted event counts in both seeds, using total error 0.01 divided
equally across both tails and all event rates. Round limits outward at 10^-10
and add one grid tick for the simulation approximation. Paired net limits
subtract opposite limits of gain and loss. Report counts, limits, cap medians
among analyzed runs, and count/decision stream digests for deterministic replay.
Check fixed sample rows in all arms with rational projection and a rational
cap computed from certified bands. Replay the generated files on demand.

Evaluate every numeric criterion in the parameter file separately in both
seeds. Apply the supported criteria to both strict designs in all supported
cells, and the paired margin to both paired correct and paired wrong rates.
In biased at 60%, check both designs. Require exact equality for both identity
controls (equal designs under support and equal observed worlds), rejection of
every strict suppression replicate, and no direction for the withheld arm.
Report failures as well as successes. The partial-cue grid is descriptive and
has no monotonicity criterion. These results apply to the specified synthetic
laws. The premises, physical randomization and hardware commitment require
evidence from the apparatus. The design is unable to detect silent
commitment failure from the logged observations alone.
