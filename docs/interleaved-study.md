# AXIOM 0.29 · Separate and interleaved challenge study

[Frozen protocol](../experiments/interleaved/PROTOCOL.md) · [Parameters](../experiments/interleaved/protocol.json) · [Summary](../results/interleaved/summary.json) · [Arm rates](../results/interleaved/rates.csv) · [Paired rates](../results/interleaved/paired.csv) · [Replay fingerprints](../results/interleaved/replay.json)

At the 50% threshold, a synthetic detector that recognized the separate
challenge phase caused 3,961 and 3,975 wrong decisions out of 4,096 per seed.
Interleaving removed that cue and produced no wrong decisions in either
replication. It also produced no correct decisions for that detector even at
60% because recognition in operation was 100%. With a perfectly informative
early cue or a route that could change after commitment, wrong decisions
persisted in both designs.

## Design

Both arms use 5,120 fresh observations per run, with 2,496 unknowns Q, 416 each
of A, B, C and D, and 320 each of TC, TD and P. The [0.28 separate challenge](calibrated-challenge.md)
measures probes in their own phase and uses randomized source cycles.
The interleaved challenge uses a private uniform role permutation. TC and
TD start with the same preparations as C and D. Intervention selection
stays private until the route is irrevocably committed. P is forced onto
the visible path after commitment. The controller generates the fair tag
after commitment and supplies an independent fair decoy on the ordinary path.

Both arms use the 0.28 split-320 bands, common recognition cap and source
projection. The two tag upper tails each spend 0.004 and the positive-control
lower tail spends 0.002. The source spends 0.040 across ten tails. Conditional
on the model, the per-run risk budget is 0.01 for an underestimated cap and
0.05 for joint failure. The interleaved premises include stationarity,
independence across events conditional on precursor, equality of operational
and probe routing for each hidden type, and positive-control copy fidelity at
most that of each routed probe. The source mixture must also hold. The
withheld arm leaves support unasserted. Other arms evaluate the consequences
of asserting it, including when an assumption fails. Strict arms reject on
any missing observation or tag.

The count law conditional on any schedule is the same in each specified
profile, so bulk simulation integrates over schedule order. Exact binomial
CDF cuts on a 53-bit grid turn common per-role uniforms into paired counts.
A separate event emulator draws an actual permutation and realizes precursors,
routes, tags, decoys and suppression. Its fingerprints include latent simulator
state. The simulations use 51 cells and two fixed seeds for 417,792 pairs.

## Supported profiles

The six profiles with equal laws produced identical paired counts and
decisions. The largest simultaneous upper limit on the absolute paired
change was 0.326 percentage points. Among all arms with supported laws,
including the interleaved phase-aware detector with no early cue, the
largest joint-error upper limits were 0.904% and 0.782%. The corresponding
largest upper limits on cap underestimation were 0.396% in both replications.
Both seeds met every frozen criterion.

At 60% with a distorted ordinary channel and zero recognition, both designs
gave 3,913 and 3,915 correct decisions out of 4,096, with no wrong decisions.
In the first seed at 60%, the 25% recognition profile gave 1,998 correct
decisions and the asymmetric 25%/75% profile gave six. With a chance-level
positive control, neither seed yielded a correct decision at 60%. A valid
cap can still leave the interval too wide for a directional answer.

## Failed premises at the 50% threshold

Each count below is out of 4,096. The interleaved result with a 25% cue already
contains wrong releases. At 50% cue sensitivity the interleaved wrong rate
was about 71% in both replications.

| Simulated behavior | Separate wrong, seeds 1 / 2 | Interleaved wrong, seeds 1 / 2 |
|---|---:|---:|
| Separate phase visible, no interleaved cue | 3,961 / 3,975 | 0 / 0 |
| Early cue on 25% of hidden probes | 3,943 / 3,934 | 26 / 16 |
| Early cue on 50% of hidden probes | 3,934 / 3,951 | 2,898 / 2,912 |
| Early cue on 75% of hidden probes | 3,931 / 3,955 | 3,791 / 3,836 |
| Early cue on every hidden probe | 3,929 / 3,939 | 3,929 / 3,939 |
| Response changed after commitment | 3,915 / 3,959 | 3,915 / 3,959 |

For phase awareness without an early cue, the paired change in wrong releases
was −96.70 and −97.05 percentage points. The simultaneous intervals were
[−97.85, −94.89] and [−98.12, −95.30] points. The complete early cue and the
deferred response passed completeness checks and still yielded errors when
support was asserted.

Both strict arms rejected every replicate under selective tag suppression
at all three tested source probabilities. Ignoring missing tags and computing
complete-case bounds produced 2,037 and 2,070 wrong releases at 50%.
Their simultaneous intervals were [46.08%, 53.38%] and [46.88%, 54.19%].
Retention depended on whether the tag matched, so those bounds describe a
selected response law.

The clean world at 55% and the perfect-cue world at 50% have the same
observable law in both designs. Each has source zero rates
$(0.55,1,0,1,0)$, independent fair decoys on hidden probes and perfect copy
on P. Their schedule laws also agree within each design. In the paired
identity check, 3,929 and 3,939 identical above-threshold releases were
correct in the clean world and wrong in the cue world. A complete log
cannot distinguish these two cases.

## Reproduce

Run from the repository root in a Python environment with this checkout
installed and the declared NumPy and SciPy versions.

~~~sh
python -m pip install -e ".[dev]"
python -m experiments.interleaved.run
python -m pytest -q tests/test_interleaved_study.py
~~~

The runner recomputes both seeds and verifies all saved files byte for byte.
Add `--write` to regenerate them. The LF-normalized protocol and parameters
were committed together at local commit `162aee3` before simulation, with
SHA-256 `bb73948074ce9e23a3abce02fcae2124a9bbe5b30f5c23e5e0ea03ccb51ba2cd`.
The freeze has no independent timestamp.

The two-sided Clopper–Pearson limits cover 3,216 event rates jointly at 99%,
with tail probability 1/643,200 and one extra $10^{-10}$ grid tick for
simulation error. Pairwise net bounds subtract opposite limits on gain and
loss. Divide count columns by 4,096 and grid interval limits by $10^{10}$.
The arm CSV's `open` count includes all runs without a decision.
The `miss`, `under` and `joint` columns count assessed failures on the
full denominator. The simulation omits cap and interval assessment for rejected and withheld
runs. On complete records the default software report still displays a
conditional cap for inspection and withholds the source interval and direction. An empty projected set counts
as noncoverage. Cap medians are the lower medians over analyzed runs.

Replay fingerprints cover observed counts, retained totals and classification
arrays. The 936 fixed sample checks compute the cap in rational arithmetic and
use the portable rational projection for interval membership, empty sets and
directional decisions. The scalar and vectorized paths share
Clopper–Pearson proposal and integer certification code.

## Exact check after the study

The [integer calculation](../scripts/check_early_cues.py) checks the wrong-direction
rates at the threshold for the phase-aware, early-cue and deferred profiles.
This supplemental analysis was designed after seeing the study. It shares
the archived grid limits with the verifier and computes the decision
probabilities without the simulation engine.

At a true source probability of 1/2 the zero count in Q has law
$\mathrm{Bin}(2496,11/20)$. A and C always emit zero, B and D always emit
one and P always copies. With cue probability $b$, the two independent
probe counts have law $\mathrm{Bin}(320,1-b/2)$. The separated phase and
the deferred response both correspond to $b=1$ here.

Let $k$ be the upper recognition bound and $d$ the D upper endpoint.
The largest compatible ordinary D rate is $D=\min(1,d/(1-k))$ for $k<1$
and 1 otherwise. The largest compatible ordinary C rate is 1.
The ordinary rates can always be 1 and 0, so every Q band is feasible.
An incorrect `above` occurs exactly when the Q lower endpoint exceeds
$(1+D)/2$. The script sums these Q tails by the larger tag count, omitting
pairs caught by the below-chance guard because they yield a full cap.

All 24 relevant simultaneous intervals contained their exact probabilities.
On a one-percentage-point grid the first wrong-direction rate exceeding 5%
occurred at 30% cue probability (5.9230%, up from 4.1270% at 29%). At 50%
it was 71.2903%. Any positive cue violates concealment. This crossing does
not establish a safe tolerance for leakage.

~~~sh
python -I -S scripts/check_early_cues.py
~~~

## Limits of the evidence

The early cues are independent and specific to hidden probes. Correlated or
position-dependent cues, drift, adaptive behavior, false cues on ordinary
hidden preparations and unequal fidelity by positive-control precursor
would require additional analysis. The unit observation charge leaves the
cost of installing and validating the apparatus unmeasured.

This study checks incompleteness through retained counts. Production
verification must validate the individual event and tag records against the
fixed plan. External evidence is required to establish route commitment,
private randomization and model support. The results use synthetic data.
