# Diagnosing predictive misspecification · AXIOM 0.18

[Protocol](../experiments/misspecification/PROTOCOL.md) · [Study](misspecification-study.md) · [Implementation](../experiments/misspecification)

## Statistical target

Let B contain the observed counts, budget, price and verified triage plan. Let Z be the true response and composition. For a single additional block define D as the success indicator for the alternative minus that for triage. Success requires a correct decisive answer. Inconclusive and incorrect answers earn zero. A tie contributes zero. The two potential outcomes share B and Z and have independent new counts. Each pending action uses the same spend. There is no choice after observing either outcome.

There are two meaningful conditional advantages.

- μ(B,Z) = E[D | B,Z] holds a physical subject fixed and averages new experimental noise. Repeated external sampling estimates this quantity.
- m(B) = E[μ(B,Z) | B] averages over latent populations still possible given B. This quantity determines the best expected action available to a baseline-only decision maker under the design.

An excellent estimate of m need not predict the winner for each Z. For any baseline forecast f, the mean squared distance from μ decomposes into E[(f−m)²] + E[Var(μ | B)] by conditional centering. Conditioning on our fixed gate does not change this identity because eligibility is a function of B. In contrast, the single-pair squared prediction error adds E[Var(D | B,Z)]. An individual surprising result does not establish model error.

## Four working laws

The [0.17 construction](futures-method.md) proposes q and each response column independently with posterior parameters equal to observed counts plus 1/2. The solve Rx=q must pass nonnegativity, normalization and residual checks. Current is this law conditioned on compatibility. All comparisons apply the same frozen priority rows and threshold classifier. All methods use the baseline alone plus their declared prior information.

**Flat.** Replace the prior on q by the uniform law on the physical simplex x, independent of the response prior. Conditional on R the change of variables from x to q contributes |det R|, because a column-stochastic map preserves the sum coordinate. In physical coordinates the current joint density is proportional to

    L(y,C | Rx,R) × p(R) × |det R| × ∏ᵢ qᵢ^(−1/2).

The new density removes the last two factors. On the very same accepted worlds, weight outcomes by sqrt(∏ᵢ qᵢ)/|det R| and normalize within a bank. The estimator is a ratio of random sums, so finite-bank bias is possible. Independent banks estimate the performance of that finite procedure. Their cross-product does not eliminate ratio bias. Record 1/Σw² for normalized weights w and the largest weight. Near singularity even good empirical effective sample sizes do not guarantee safe extrapolation.

**Catalogue.** Put uniform mass on the four known response families and all 24 measured row permutations. Propose a response with probabilities proportional to exp(Σ Cᵢⱼ log Rᵢⱼ). Propose q from the current posterior and reject the entire pair if incompatible. This retains the prior in observed coordinates subject to compatibility, with a discrete response prior. It does not give equal conditional weight to each response after rejection.

**Matched.** Keep the catalogue and use the exact discrete design distribution of x. There are 102 possible target fractions and 901 non-target shares. Given a catalogue entry r and composition x, the unnormalized posterior mass is

    exp(Σ Cᵢⱼ log rᵢⱼ + Σ yᵢ log (rx)ᵢ).

All 8,822,592 index combinations carry equal original mass. The sampled indices and row order are hidden from the forecast. Evaluate log probabilities for canonical row orders and apply the inverse permutation to the observed y. Visit response candidates in decreasing calibration log likelihood. The maximum unrestricted main log likelihood is Σ yᵢ log(yᵢ / Σ y). Given a best evaluated log weight b, skip the remaining candidates only if the current calibration log likelihood plus this upper bound plus log(8,822,592) is below b−45. Even counting all combinations, the omitted mass divided by the retained mass is then below exp(−45) in exact arithmetic. Log weights, sampling and the inverse CDF use floating arithmetic. A regression test compares a permuted historical observation against exhaustive enumeration without pruning.

These last two controls are privileged. The matched model has the correct prior for this generator. It is an approximate numerical reference for m under the fast classifier. Neither control knows which response or composition generated a given subject. Learned response families, a changing detector or a different composition distribution could yield different results.

## Separating the errors

For each eligible subject there are M=1,024 fresh independent external draws of D, their mean y and unbiased sample variance v. They are separate from the single certified pair. The first two independent internal banks give f and g. The same definitions apply to probabilities of the event D=1. Compute

    single-bank error   = (f−y)² − v/M
    simulation variance = (f−g)² / 2
    residual error      = (f−y)(g−y) − v/M.

Condition on B,Z. Write h=E[f|B]=E[g|B]. Independence gives E[(f−y)(g−y)] = (h−μ)² + Var(y|B,Z). The term v/M estimates that final variance without bias. Likewise the expected half squared bank difference equals Var(f|B). The expected single-bank error is their sum after noise correction. The identity is in expectation. Sample averages need not add exactly because the single-bank term uses only bank zero. Negative estimates are retained. With the matched posterior, the residual estimates the latent uncertainty term up to numerical error. A paired excess over that residual estimates the part potentially recoverable by better prior information within this generator.

For each rule the external action gain is y times its locked switch indicator. A subject is one unit of analysis regardless of repeats. Ten paired differences are averaged over the same eligible subjects. Approximate simultaneous intervals use the sample standard deviation of subject differences divided by √n, multiplied by the two-sided Student critical value at 0.05/10 family allocation. No finite-sample coverage guarantee follows for nonnormal differences. Sparse contrasts remain descriptive. An independent SciPy calculation checks both estimates and endpoints. Subsets, probability diagnostics and certified first-pair counts are descriptive.

## Verification boundary

The public plan, frozen prefix certificates and isolated verifier are unchanged. The first external pair for each pending subject uses the original solver. Repeat and internal forecasts use numerical beta tables followed by integer cut classification. The repeat target therefore refers to this very close computational proxy. Agreement checks do not constitute a proof of equality on unsampled inputs. The isolated audit validates the plan, counts, declared bank structure, assignments and all first-pair proofs. Bank histograms and digests cannot by themselves establish the random draws or importance weights. A second complete simulation regenerates them. A separate outer replay reconstructs every increment, compares the fast classifier with all first-pair verdicts, and verifies selected repeat endpoints with the original solver.

## Local reproduction

From the repository root install the dependencies in README.md. Use Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and GCC supporting 128-bit integers for the research kernel. The numerical experiments use one BLAS and OpenMP thread per process. Set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to 1. Use fresh directories and UTF-8 redirection.

~~~sh
python -m experiments.futures.kernel
python -m experiments.misspecification.simulate --out run/model-a --workers 4
python -m experiments.misspecification.simulate --out run/model-b --workers 3
python -I -S experiments/misspecification/audit.py run/model-a --workers 4
python -I -S experiments/misspecification/summarize.py run/model-a
python -m experiments.misspecification.check run/model-a
python -I -S experiments/acquisition/compare.py run/model-a run/model-b > run/model-a/reproduction.json
python -I -S experiments/misspecification/report.py run/model-a
python -m experiments.misspecification.identification run/model-a
python -m experiments.misspecification.examples run/model-a run/model-examples
python -I -S experiments/misspecification/figure.py run/model-a
~~~

The short report needs only the standard library and the archived checkout. It recalculates statistics from the verified streams and checks recorded hashes. To redo independent proof verification, run the audit on a copy of the archive. No network, credentials or hardware acquisition are required for the experiments.
