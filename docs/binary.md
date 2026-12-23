# Fixed binary inference with finite calibration

[Protocol](../experiments/binary/PROTOCOL.md) · [Original comparison](comparison.md) · [Replication summary](../results/binary/summary.json) · [Model probabilities](../results/binary/exact.csv) · [Paired changes](../results/binary/exact_paired.csv)

**What changed.** With exactly two true states, two measured categories and fixed sample sizes, AXIOM now uses three binomial intervals and solves two linear inequalities. The previous uniform construction was valid but conservative. It budgeted two failure events for the same tail because a success in the first category is a failure in the second. This implementation uses the standard Clopper–Pearson construction and the same allocation as the independent reference in our earlier comparison.

## Derivation

Write $x=P(\text{state }0)$ and let $a,b$ be the probabilities of reading zero in states zero and one. Assume complete recording and a stable response shared between calibration and measurement. Each of the three zero counts must have the binomial marginal at its planned size, with respective parameters $q=xa+(1-x)b$, $a$ and $b$. Preparation labels must be reliable. Counting only retained detections can break the mixture relation.

A lower tail failure for one probability is exactly the reflected upper tail failure for its complement when the endpoints are reflected. In the 2 × 2 uniform design the per-tail allowance was $\alpha/12$. With one interval per stream, six tails at $\alpha/6$ suffice by a union bound. Dependence **between** the three counts does not affect this bound. Independence **is** used in the model calculations below.

On the grid $D=10^{10}$, for $k>0$ choose the largest integer $j$ with $P_{\mathrm{Bin}(n,j/D)}(X\ge k)\le \alpha/6$. Set the lower tick to zero for $k=0$. The upper tick is $D$ minus the lower tick for $n-k$. The [producer](../src/axiom/binary.py) searches by bisection with a bounded cache. The [portable checker](../standalone/verify.py) tests the endpoints and rejects a band if a one-tick inward change would still be valid. See [integer tail tests](mathematics.md#integer-tail-test) for the directed bounds and exact fallback.

For any $x\in[0,1]$ the possible readout probabilities fill the interval $[xa_L+(1-x)b_L,xa_U+(1-x)b_U]$. Its intersection with $[q_L,q_U]$ is nonempty precisely when both constraints hold.

$$
(a_L-b_L)x \le q_U-b_L,\qquad
(b_U-a_U)x \le b_U-q_L.
$$

Clip [0,1] by each half-line with rational arithmetic. A zero slope either rules out every point or imposes no constraint. Reversed and overlapping calibration bands are allowed. Reflect the result to $[1-U,1-L]$ for target one. The result is sharp **for these boxes**. This does not establish a shortest possible confidence interval. The wider tail allowance makes the new feasible set a subset of the uniform projection. A nonempty subset preserves a previously decisive answer. An empty subset forces a refusal.

For a strict question $x>t$, decide `above` for $L>t$, `at_or_below` for $U\le t$, otherwise `inconclusive`. A wrong direction implies a missed band. The probability of issuing a wrong direction is at most $\alpha$ per planned analysis, unconditionally. The same simultaneous event covers both targets and all thresholds of this design. It does not bound the fraction of wrong answers among decisive results, justify repeated looks, or protect selection across methods.

For error rates **among issued decisions**, see [selective risk](selective.md). Its validation route filters this fixed binary rule. Its separated route uses a distinct contrast rule with explicit design assumptions.

## Implementation and proof boundary

- Fixed `infer` and `analyze` select by shape before using the outcome values. Pin `--region binary` to require this design or `--region uniform` to reproduce the historical method. Do not select a method after seeing results. For `check`, a supplied method must match the certificate. Unpinned replay accepts either fixed method.
- The new `axiom/binary` JSON discriminator identifies a certificate format. It keeps counts, digest, design, target, alpha and both rows of `q` and `R`. The checker reconstructs the projection and needs no LP witness or dual vectors. Use a current verifier. Older `axiom/1` certificates remain supported. No package version change is required to reproduce this source tree.
- `--precision` only affects LP inference. Empty binary projections give an inference error (CLI exit 3) without an export or a retry with wider intervals. Other shapes, explicit priority regions, fresh-pilot inference, `infer_with_witnesses` and adaptive plans retain their previous constructions.
- [Binary.lean](../formal/Axiom/Binary.lean) proves projection equivalence, monotonicity and the risk bound `Axiom.Binary.simultaneous` assuming the marginal laws, valid boxes and checked tails for issued reports. [BinaryGrid.lean](../formal/Axiom/BinaryGrid.lean) proves the grid maximality criterion and band nesting. [BinaryExample.lean](../formal/Axiom/BinaryExample.lean) checks the concrete projection and decision. Python still handles parsing, the link between files and proof terms, and the experimental code. Lean does not certify the physical model.

## Paired replication

The known strong-channel result motivated this change. We froze the [intervention](../experiments/binary/PROTOCOL.md) at `06fc684` before running the correction. We retained the [original design](../experiments/comparison/protocol.json), including 512 main observations, 32 or 256 per calibration column, five responses and five true probabilities. For each of the 50 cells and each seed, both methods received the same 4,096 count triples. The target was state zero, $t=1/2$ and $\alpha=0.05$.

For **all 409,600 triples**, the new production API and the portable checker with external counts matched the rational reference endpoints exactly. The reference used SciPy quantiles corrected by independent integer sums. We checked all 803 possible counts for the three sample sizes and 20 deterministic edge runs over both targets, including four required refusals. The baseline was the exact projection of the uniform grid boxes. The original experiment separately exercises the floating-point LP on 210 inputs. The first seed also reproduced its archived count and endpoint fingerprints.

Correct decisions for $a=0.90$, $b=0.10$, $x=0.75$, 32 calibration observations per state follow. Gains and simultaneous bounds are in percentage points.

| Seed | Uniform | Binary | Net gain | Simultaneous bounds |
|---|---:|---:|---:|---:|
| 1820369443, replay | 1,874 | 2,557 | +16.67 | [13.88, 19.39] |
| 3764910201, new | 1,896 | 2,558 | +16.16 | [13.40, 18.85] |

Bounds in the table are rounded outward. The lower limit in the new seed exceeded zero as required. In each seed both arms passed all prespecified coverage, strong balanced decision and singular abstention criteria. The Monte Carlo family covers 1,150 estimates at 99% **per seed**. The two families have no combined 99% promise. The [original report](comparison.md) describes the simultaneous tail allocation and width bounds.

| All 409,600 pairs | Uniform | Binary |
|---|---:|---:|
| Correct direction | 60,428 | 68,462 |
| Wrong direction | 0 | 1 |
| Inconclusive | 349,172 | 341,137 |
| Missed truth | 5 | 22 |
| Empty set | 0 | 0 |

The additional wrong direction occurred at $x=0.50$ with identical columns and 32 calibrations per state. The combined counts weight the chosen grid equally. They are descriptive and cannot predict performance for an unspecified population. In the [pooled optical example](optical.md) the narrower interval still straddled 25%.

## Supplementary exact calculation

After the simulations we integrated the independent binomial product law for every cell. This was a post-study diagnostic. No seed, fitted probabilities or Monte Carlo error enter the calculation. It uses ideal binomial draws. The simulation inverts a CDF using finite 53-bit uniforms.

For each pair of calibration counts, [exact.py](../experiments/binary/exact.py) determines contiguous ranges of source counts for which the feasible set intersects $[0,1]$, the truth, $[0,1/2]$ and $(1/2,1]$. Monotone band endpoints permit two binary searches per range. At the open end we exclude equality only for extrema attained solely at one half. Integer binomial prefix sums integrate each range. Subtracting the left and right ranges from all feasible counts yields the two directions. Intersecting uniform releases with binary feasibility yields the joint releases by nesting. This also counts losses due to empty sets. The [tests](../tests/test_binary_study.py) compare the resulting masses to direct enumeration, including point bands, reversed responses and empty sets.

The [exact arm](../results/binary/exact.csv) and [paired](../results/binary/exact_paired.csv) records give lower and upper ticks at resolution $10^{-10}$, plus a fingerprint of each full rational vector in column order. All [2,500 comparisons](../results/binary/crosscheck.json) lay inside their simultaneous Monte Carlo bounds. Per seed these cover 500 arm rates, 500 gains or losses and 250 derived net changes. Widths were not integrated.

| Quantity under the stated model | Uniform | Binary |
|---|---:|---:|
| Correct, strong, 32 per state, $x=0.75$ | 46.57944% | 62.78364% |
| Coverage in that cell | 99.99984% | 99.99885% |
| Abstention, weak, 32 per state, $x=0.75$ | 99.99813% | 99.98995% |
| Wrong, singular, 32 per state, $x=0.50$ | 0.000162% | 0.001014% |

In the focal cell the gain is **16.20420 percentage points**. The lowest corrected coverage across the 50 cells exceeds 99.9758%. The highest unconditional wrong-direction probability is below 0.004874%. These extrema only describe this finite grid. For identical response columns the law of the observations is independent of $x$. In the singular example above each direction occurs with probability about 0.001014% under binary inference. Among the rare decisions, about half are wrong. Even exact computation cannot identify the mixture in that channel.

## Explore all 50 cells

Run `python -I -S experiments/binary/explore.py --out binary.html` from the repository root and open the new file locally. This self-contained view reads the recorded results at export time. Select a metric, budget and cell to compare both methods and the two seeds. The heat map rescales by the largest absolute change in the current view. For rare events, inspect the numerical rates and the bounds before interpreting the colors.

## Reproduce

Run from the repository root with Python 3.12. The experiment commands compare the saved files byte for byte. Use `--write` only when deliberately regenerating a study.

~~~sh
python -m pip install ".[dev]"
python -m pytest -q -W error tests/test_binary.py tests/test_binary_study.py
python -m experiments.comparison.run
python -m experiments.binary.run
python -m experiments.binary.exact
python -I -S standalone/verify.py examples/binary/certificate.json --counts examples/binary/counts.json --threshold 0.5
python -I -S scripts/formal.py
~~~

See [arm rates](../results/binary/rates.csv), [paired changes](../results/binary/paired.csv) and [stream fingerprints](../results/binary/replay.json). The [small example](../examples/binary/counts.json) was selected to illustrate a changed decision. It gives [0.507033, 0.885483] rounded outward versus [0.482606, 0.911420] with the previous LP. This selected example is excluded from claims of independent replication. For the full proof audit, use the [pinned Lean environment](formal-verification.md) and `python -I -S scripts/check_formal.py`.
