# One-block predictive simulation · AXIOM 0.17

[Specification](../experiments/futures/PROTOCOL.md) · [Study](futures-study.md) · [Source](../experiments/futures)

## Two distinct experiments

The outer experiment draws a physical population, noisy baseline, and two fresh pairs of potential increments. Within each pair, measuring and calibrating share the population and baseline. They have independent new sampling noise. Success means a correct, decisive threshold statement after that one block. Only the first pair enters inference. The second tests whether the same phenomenon recurs if only future noise is changed. It is not a second independent subject. The certified public plan still binds the action. Counterfactual endpoints use the same frozen rows and prefix allocation. No analyst chooses a real branch after viewing both.

The inner experiment has only the observed counts, the plan and a random stream key. Let q denote measured probabilities and R the response with columns indexed by true state. For counts y and calibration columns Cⱼ, draw

- q from Dirichlet(y + 1/2)
- each Rⱼ independently from Dirichlet(Cⱼ + 1/2).

Reject draws unless Rx=q has a nonnegative normalized solution. The continuous proposal gives singular matrices probability zero. The numerical implementation uses a batched solve, nonnegativity, and maximum absolute normalization and residual tolerances of 1e−10. A solver error aborts generation. A shortage of accepted draws after 4,096 proposals causes abstention. Given success, rejection selects draws from the truncated law. Termination depends only on acceptance indicators. Each bank starts an independent stream keyed by shard, subject and bank, separate from the external generator.

This law is the posterior from independent half-count priors in observed coordinates conditioned on physical feasibility. It does **not** imply a flat prior on x. On simplex coordinates, q=Rx has volume factor |det R| since the linear map preserves the sum coordinate. Thus the induced joint prior density in (R,x) is proportional to |det R| times the product of inverse square roots of the entries of R and Rx. This can disfavor nearly singular responses. It also differs from the discrete outer generator, including near zero non-target mass. Treat the simulated probabilities as forecasts conditional on a working model.

For each accepted world sample a new main block of size B from q and independent new calibration columns of size B/(4p) from Rⱼ at price p. Add only the corresponding block in each branch. Do not resample baseline counts or change priority rows. In a bank, store one byte per world in hex. The byte is 16 times the indicator of x₃ ≤ 1/4 plus four times the measurement code plus the calibration code. Codes 0 through 3 mean inconclusive, above, at or below, and empty. Empty hypothetical regions earn no success. Actual endpoints always require portable verification.

## Why loss prediction alone is insufficient

For success indicators S of the selected action and A of its alternative, the conditional expected gain from switching is

    E[A − S] = P(A=1,S=0) − P(S=1,A=0).

The raw independence proxy uses (1−a)b for the first term, with a ≥ b the triage scores. Subtracting a(1−b) gives b−a ≤ 0. The proxy can locate losses while never recommending a switch. Simulating both branches with shared latent parameters estimates the two exclusive probabilities without this independence approximation. The marginal gain does not depend on how potential outcomes are coupled. The exclusive probabilities and the variability of their difference do.

The two exploratory choices compare empirical rewards at 32 and 256 worlds. The smaller set is a prefix, hence differences are paired. A tie retains triage. For the guarded choice let w and l count alternative-only and selected-only successes. Given d=w+l discordances, under nonpositive gain the alternative-only probability is at most 1/2. The upper tail at 1/2 is conservative for that composite null. The exact integer test requires

    40 × sum(comb(d,k), k=w…d) ≤ 2^d, with w > l.

This controls one conditional Monte Carlo decision at fixed size under the simulated law. It gives no such guarantee for the real population, repeated attempts or selection across seeds. Only bank zero can change an action. Bank one diagnoses sampling instability.

## Fast four-state classifier

For five streams use the frozen priority row for each stream. At prefix alpha 1/40 each tail receives 1/400 per stream. The priority row gets 3/1600 and each other row 1/4800. Tabulate inverse beta values for every count at each sample size. The lower grid value is the floor of 10¹⁰ times the beta quantile with shapes k and n+1−k, or zero at k=0. The upper bound uses the reflected lower lookup. Floating quantiles can round differently from the exact tail repair in the public path. Forecasts issue no certificates.

Given those integer boxes, the classification itself uses exact integer inequalities. Write l,u for the measured box and L,U for the response. Check the unit simplex intersects each individual box. For each nonempty proper set S of measured rows define

    cⱼ(S) = min( Σᵢ∈S Uᵢⱼ , 1 − Σᵢ∉S Lᵢⱼ )
    b(S)  = max( Σᵢ∈S lᵢ , 1 − Σᵢ∉S uᵢ ).

A simplex vector x is feasible precisely when c(S)·x ≥ b(S) for every such S. To see sufficiency, form a circulation from a hub to columns with fixed flow xⱼ, columns to rows with bounds xⱼ[Lᵢⱼ,Uᵢⱼ], and rows to the hub with bounds [lᵢ,uᵢ]. Subtract lower bounds, attach a super-source and super-sink to balance residual demands, and require saturation. By max-flow min-cut this is equivalent to incoming upper capacity covering outgoing lower flow on every node subset. Fix its rows S. With the hub outside, each column can contribute either its incoming fixed mass less lower flows to the complement or its upper flows into S. The smaller is xⱼcⱼ(S). Outgoing row demand is l(S). With the hub inside, moving its fixed obligations to the other side gives the same column minimum and demand 1−u(Sᶜ). Empty and full row sets follow from normalization. This proves both directions, including zero-mass columns.

Set x₃=t and x₂=1−x₀−x₁−t. Fourteen cut inequalities plus nonnegativity of x₀,x₁,x₂ give seventeen planes ax₀+bx₁+ct ≤ d. Intersect t with [0,1]. By Farkas' lemma, feasibility at fixed t requires and is implied by every nonnegative combination with vanishing planar normal satisfying its scalar inequality. Normalize nonzero weights to sum one. This polytope has three equality constraints at most, so its vertices have at most three positive weights. Enumerate zero normals, opposite pairs and triples whose cyclic determinants have identical strict sign. Absolute determinants supply the weights in the last case. Degenerate dependencies reduce to smaller supports.

With grid G=10¹⁰, absolute plane coefficients are bounded by G. Pair determinants are at most 2G². Scalar coefficients after elimination are at most 6G³ < 2¹⁰³. Signed 128-bit arithmetic suffices for them. Compare nonnegative rational endpoints using products split into 64-bit limbs with unsigned 128-bit intermediates. Each high input limb is below 2³⁹, so the cross-term sum with carry is below 2¹⁰⁴. Reject empty intersections. A lower endpoint strictly above 1/4 yields above. An upper endpoint equal to 1/4 or below yields at or below. Otherwise return inconclusive.

## External uncertainty and reproducibility

For each paired contrast estimate the discordance rate p and the conditional chance q of a win. The gain is p(2q−1). Compute outward Clopper–Pearson bounds on both proportions and project the four corners. With zero discordances use [0,1] for q. For each of the twelve predeclared quantities use tail 0.05/48. The union bound gives at least 95% simultaneous coverage under independent sampling of subjects from the stated design, without assuming independence across policies. Gating is fixed before collecting outcomes. Diagnostic differences in Brier loss use the empirical standard deviation of per-subject differences divided by the square root of the number of subjects. These standard errors and subgroup counts are descriptive.

The isolated audit checks proofs, budgets, assignments and compressed code consistency. Randomness cannot be certified from counts. Cross-checking separately reconstructs outer draws, tests decisions using SciPy binomial tails, verifies interval limits against beta quantiles, and compares sampled inner decisions to certified endpoints. A full second execution compares every uncompressed record, including internal codes, with the original. These checks address different errors. Identical reruns alone would reproduce a shared bug.

## Reproduction from the repository root

The core wheel retains its previous dependency set. Regeneration of the research study needs a checkout, Python 3.12, pinned NumPy and SciPy, and GCC supporting signed and unsigned 128-bit integers. The local build here used MSYS2 UCRT64 GCC 16.2.0. The shared library is built in the ignored run directory and is never imported by the portable verifier. Use trusted local source and a clean build directory. Set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1 before the commands. Output directories must be new. Use the local virtual environment.

~~~sh
python -m experiments.futures.kernel
python -m experiments.futures.simulate --out run/futures-a --workers 5
python -m experiments.futures.simulate --out run/futures-b --workers 3
python -I -S experiments/futures/audit.py run/futures-a --workers 4
python -I -S experiments/futures/summarize.py run/futures-a
python -m experiments.futures.check run/futures-a
python -I -S experiments/acquisition/compare.py run/futures-a run/futures-b > run/futures-a/reproduction.json
python -I -S experiments/futures/diagnostics.py run/futures-a
python -I -S experiments/futures/report.py run/futures-a
python -I -S experiments/futures/figure.py run/futures-a
python -m experiments.futures.examples run/futures-a run/futures-examples
~~~

Use UTF-8 for redirected JSON. The optional historical timing command `python -m experiments.futures.pilot` refreshes the machine-specific timing record. The archived report can be recomputed with `python -I -S experiments/futures/report.py` without compiling, solving or sampling. It checks consistency with the archived audit and rerun hashes. For independent proof verification run the audit command against a copy of results/futures. The audit recomputes the verified streams and audit metadata.

A separately timed 32-world run draws its own block of 32, whereas scored short decisions use the prefix of the primary bank. Both use the same law conditional on proposal success. They need not give the same realization or the same failure rate under a bounded proposal budget. Timings exclude compilation, cache construction, input verification and the diagnostic second bank. Lookup evaluates both banks to expose sensitivity. Use the shard number and replica in the example index to replay its diagnostic observation. Do not search keys for a favorable prediction.
