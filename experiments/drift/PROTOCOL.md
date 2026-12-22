# AXIOM 0.22 · Prospective finite drift stress test

Written before generating the decision maps or inspecting risks. [Parameters](protocol.json) fix all designs, targets, directions, levels and analysis choices. No random seed is needed. Generate all possible scalar counts. Do not tune a policy or the guard on these outputs.

## Data-generating intervention

Two prepared states, two readouts, target state 0. The response for all calibration observations is the identity. This intentionally degenerate calibration law isolates transfer error. In both the initial and additional main observations, independently replace the underlying state with a fixed destination with probability δ before readout. Thus the main target probability is (1−δ)x + δ y where y is 1 for destination 0 and 0 for destination 1. The true target x remains unchanged. This is a discrepancy between calibration and use, constant during the main stream. It does not model a midstream change, imperfect calibration labels or all possible perturbations. Both destinations coincide at zero and count as one control.

## Primary and secondary analyses

The primary test uses the large design at x = 0.50, destination 0. At the strict null boundary an above report is false. Ask whether a tested level through 30% produces unconditional error strictly above 0.05 while the matched stationary control is at most 0.05. Report the first grid crossing, with its preceding tested point, or none. Do not interpolate or assert a universal threshold. Compare the small and scarce designs on the identical grid. Also evaluate x = 0.48 and 0.52 and the opposite direction. Compare correct decisive, incorrect decisive, inconclusive and failed reports, keeping failures in the denominator. A failure is never an answer. Report action probabilities separately.

Keep the selected acquisition unchanged. For the predeclared guard ρ = 0.05 require the verified lower limit to exceed t + ρ(1−t) for above, or the upper limit to be at most (1−ρ)t for at or below. Otherwise abstain. Report its worst error on δ ≤ ρ, its first crossing on the full grid and its loss of decisions at stationarity. Do not extrapolate the guarantee beyond its assumed contamination budget.

## Exact evaluation

Use the public plan and finish operations and portable checks. Cache identical terminal pooled counts within one design and action because all inputs to the terminal solve coincide. Preserve the baseline rule for early stops and refinements. Compute probabilities with exact integer binomial weights for the initial and independent extension counts. For calibration the new calibration table is deterministic. Assert full mass, action and decision partitions and exact rational threshold comparisons. Compare both δ = 0 directions and independently replay selected boundary cases. Record any solver or checker failures and their affected probabilities. This is a finite controlled example, not a population estimate.
