# Prospective comparison of binary inference with finite calibration

Compare the uniform, target-0 AXIOM inference core at alpha 0.05 with an
independent binary specialization at the same nominal family level. Use the
same simulated source and calibration observations in both methods. Both
methods assume a fixed sample size and independent, stationary binomial
streams conditional on the specified data-generating law.

## Sampling and estimands

The unknown probability is x for true state 0. Write a and b for the
probabilities of observed outcome 0 given true states 0 and 1. In each cell
draw stream counts from three independent binomials with probabilities
x*a + (1-x)*b, a and b, and totals in protocol.json. Couple the methods by
passing those exact same counts, with the unmeasured-category counts supplied
as complements. Include both calibration budgets, all five response profiles
and all five values of x. The singular response is unidentified in the
population. The weak response is technically identified at known calibration
rates but has a small separation. The reversed profile tests a negative slope.

Use PCG64DXSM with seed sequences [seed, profile index, allocation index, x
in percent]. Sample using the high 53 bits of three raw words per replicate
and exact binomial CDF cuts floored on that grid. The coupling to ideal
continuous uniforms changes any run event probability or expectation of a
[0,1]-valued statistic by less than 10^-10. Run 4,096 replicates per cell.

## Analysis

- AXIOM uniform spends alpha/12 on each tail of the six measured
  proportions. For binary data, reflect the second outcome onto the first
  and intersect the complementary bands in each stream. The bulk
  computation uses the exact binary projection of these boxes, without
  approximating the LP with a floating-point solver. Put each endpoint
  on the tight conservative 10^-10 grid. Use the AXIOM interval and
  tail-checking code for this method.
- The binary reference calls SciPy
  `scipy.stats.binomtest(k,n).proportion_ci(confidence_level=1-alpha/3, method="exact")`
  for each independent stream's proportion of outcome 0. It spends alpha
  on three two-sided confidence intervals by Bonferroni. Use the same grid,
  snapping each proposal to the exact conservative grid boundary with an
  independent integer tail sum. The inversion uses only the three confidence
  intervals. The achievable measured interval at x is
  [x*a_low+(1-x)*b_low, x*a_high+(1-x)*b_high]. Intersection with the
  measured band yields two linear inequalities in x. Intersect both with
  [0,1]. Handle empty projections and reversed or zero slopes.
- The AXIOM result in bulk is the sharp binary projection at this grid,
  while `axiom infer` reports a certified outer interval from rounded LP
  duals. For the fixed audit rows in every cell and the deterministic
  edge tables, run the production `axiom.certificate.infer` used by the CLI,
  with the default 32-bit dual quantization. Compare the actual certified
  interval to a rational projection computed from the actual proof boxes.
  On feasible cases it must contain the sharp interval and differ by at
  most the endpoint tolerance. The actual boxes must match the canonical
  grid within the tick tolerance. Full certificates must verify. On
  infeasible cases the production path must decline, and feasible cases may
  not be dropped. Audit direction and coverage whenever they are invariant
  to the endpoint tolerance. Do not serialize raw dual coefficients or
  require identical float-generated certificates across operating systems.

Report coverage (interval exists and covers x), interval unavailability,
abstention (includes unavailable intervals), correct direction and wrong
direction, all on the full denominator. At x=1/2 the truth is at-or-below.
Use strict lower-endpoint >1/2 and upper-endpoint <=1/2, using exact rational
comparisons. Count paired gains and losses for each of the five indicators,
oriented as binary reference minus AXIOM. For mean width, assign width 1 to
unavailable intervals and average over all replicates. Compute width from
exact endpoints and round to the nearest grid tick with ties upward. Also
report mean reference-minus-AXIOM width. Count how often actual dual
rounding could matter, by proximity of the exact AXIOM endpoints to x or
1/2 within the audit tolerance. This diagnostic does not bound all
unobserved production solver behavior.

Use a 99% simultaneous Monte Carlo family spanning every arm's event rate
and mean width and each cell's paired event incidence rates and paired
mean width. Split the family error equally over both tails and all estimates.
Use exact Clopper-Pearson limits for event rates, and Hoeffding bounds with
range 1 for individual width means and range 2 for paired width differences.
Round outward to grid units and pad each bound by at least one tick for
the sampling and width rounding. Paired net event bounds subtract opposite
limits on the paired gains and losses.

## Criteria and reporting

Require all fixed production audits and exact nesting of the reference
feasible set inside the uniform AXIOM set. A reference-empty result only
says that its smaller boxes have no common mixture explanation. Apply all
numeric criteria in protocol.json to both methods separately. Scope the
coverage criterion to all cells, the strong decision criterion to the
specified single cell and the singular abstention criterion to both
allocations and every truth value in the singular profile. Report any
failed criterion with the same replication and uncertainty budget.
The comparison is descriptive. It does not preregister an expected
power advantage, establish superiority, or extrapolate to more outcomes.

Save a compact table of rates and paired changes, a summary, and stable
fingerprints of counts and exact projected run outcomes. Replay both
methods and production audits by default. Use standard-library hashing and
canonical serialization, with platform-sensitive floating solver details
restricted to tolerance checks.
