# Binary inference with finite calibration

[Frozen protocol](../experiments/comparison/PROTOCOL.md) · [Parameters](../experiments/comparison/protocol.json) · [Summary](../results/comparison/summary.json) · [Arm rates](../results/comparison/rates.csv) · [Paired differences](../results/comparison/paired.csv) · [Replay fingerprints](../results/comparison/replay.json)

This report preserves the original uniform benchmark. The [production correction and replication](binary.md) now implement the reference construction for fixed 2 × 2 samples. Use `--region uniform` to request the historical comparator.

In a well-separated synthetic channel with 32 calibration draws per state
and a true state-0 probability of 75%, the binary reference gave 2,557 correct
decisions in 4,096 runs. The uniform AXIOM projection gave 1,874 on the same
counts. With 256 calibration draws per state, both gave 4,096 correct
decisions in that cell. With a singular response, both almost always
abstained. The difference in the binary confidence regions comes from
how they allocate the same 5% error budget across complementary categories.

## Methods

Each hypothetical instrument has two states and two outcomes. Let $a$ and
$b$ be the probabilities of measured outcome 0 on calibrated states 0 and 1.
If $x$ is the unknown state-0 probability, the main stream has outcome-0
probability $q=xa+(1-x)b$. Every run uses 512 main observations and either 32
or 256 calibration observations per state. The study crosses those budgets
with five values of $x$ and five response profiles.

| Profile | $a$ | $b$ |
| --- | ---: | ---: |
| Strong | 90% | 10% |
| Reversed | 10% | 90% |
| Asymmetric | 88% | 32% |
| Weak | 57% | 43% |
| Singular | 50% | 50% |

Each method receives the identical three sampled binomial counts and their
complements in every run. Uniform AXIOM uses two-sided bands for six
outcome probabilities, at $0.05/12$ per tail. The binary reference uses
SciPy's `binomtest(k, n).proportion_ci(method="exact")` with confidence
level $1-0.05/3$ for each of the three distinct proportions. It verifies and
rounds the proposals independently with integer binomial tails. The
inversion in both arms checks whether the measured band intersects

$$
[xa_l+(1-x)b_l, xa_u+(1-x)b_u].
$$

The two resulting linear inequalities give the sharp interval in $x$ for
each set of bands. The 0/1 outcomes are complements, so the binary reference
can apply Bonferroni once per stream. Its boxes lie inside the uniform AXIOM
boxes, and so does its feasible set, whenever it is nonempty. This is a
comparison of confidence allocations for exactly two outcomes. The result
gives no confidence allocation for the general multinomial case.

## Results

There were 204,800 paired runs, with 4,096 fresh samples per cell. All frozen
criteria passed. The worst simultaneous lower coverage limit across both
methods and all cells was 99.57%. Neither method returned an empty set in the
random sample. The uniform projection made zero wrong directional releases.
The binary reference made one in the singular, 32-per-state cell at the 50%
threshold. The simultaneous wrong-rate upper limit was 0.30% in cells with zero
errors and 0.37% in that cell. The binary reference lost coverage in nine
paired runs that the uniform projection covered. The sparse errors do not
establish a meaningful general difference in error rates.

| Profile at $x=75\%$ | Calibration per state | AXIOM correct / 4,096 | Binary correct / 4,096 | AXIOM mean width | Binary mean width |
| --- | ---: | ---: | ---: | ---: | ---: |
| Strong | 256 | 4,096 | 4,096 | 26.92 pp | 24.42 pp |
| Strong | 32 | 1,874 | 2,557 | 50.34 pp | 46.93 pp |
| Asymmetric | 256 | 3,170 | 3,598 | 40.87 pp | 37.29 pp |
| Weak | 256 | 0 | 3 | 98.24 pp | 96.64 pp |
| Singular | 256 | 0 | 0 | 100.00 pp | 99.99 pp |

In the strong cell with 32 calibration draws per state, the paired gain in
correct decisions was 16.67 percentage points, with simultaneous limits
[13.88, 19.39]. In the weak cell with 256 draws per state, the limits for the
gain were [−0.30, 0.48] points. The observed width differences describe
the simulated pairs. The conservative Hoeffding intervals for the mean
width differences include zero in every cell. At the threshold, both arms
abstained in all 4,096 strong runs with 32 calibration draws per state.

## Verification and reproduction

The protocol was frozen in local commit `552f2ad` before simulation. The
LF-normalized protocol hash is
`c25dd0176b736e568c3b46c8c1d184ec6077adbd3873ff4f3d42d4f358a90dbd`.

The bulk AXIOM arm uses the exact binary projection of canonical uniform
grid boxes. The original `axiom infer` (now `--region uniform`) emitted certified bounds
with 32-bit dual quantization. Its inference function was called on 200
fixed sampled rows and 10 fixed edge cases. It certified 208 and declined
the two deliberately empty cases. Every certified interval contained the
sharp projection from its own certificate boxes and agreed within
$2\cdot10^{-5}$ per endpoint. The bulk AXIOM endpoints were within that
distance of the decision threshold in 43 runs and of the true probability
in zero runs. The subset audit does not establish the same production
solver error bound outside the checked rows.

With this checkout installed, run from the repository root.

~~~sh
python -m pip install ".[dev]"
python -m experiments.comparison.run
python -m pytest -q tests/test_comparison.py
~~~

The replay took about 25–35 seconds on the Windows development machine.
It compares the four saved outputs byte for byte. Add `--write` to
regenerate them. The replay hashes exact counts and rational projected
endpoints, using little-endian integer encodings. Exact binomial tail
checks resolve platform-dependent quantile rounding, and platform-sensitive
LP values are checked against tolerances. The Windows and Ubuntu validation jobs replay this study after installation.

The 99% Monte Carlo family covers 1,000 event rates and 150 mean widths
with probability $1/230000$ per tail. Clopper–Pearson intervals check rate
uncertainty and Hoeffding limits cover expected widths. Paired event
differences subtract the opposite limits of gains and losses. All event
counts have denominator 4,096. Divide grid-valued limits and mean widths
by $10^{10}$. Width means give an unavailable interval width 1 and
abstention includes unavailable intervals. Width sums are in grid ticks.
The simulation assumes independent, stationary streams and the specified
two-state response model. The study does not test model violations or
draw conclusions about real instruments.
