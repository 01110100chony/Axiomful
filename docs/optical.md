# Can one readout change a threshold decision?

In a held-out set of **713 handwritten digits**, the optical readout assigned **179** to zero. The labels identify **178** zeros. The corresponding fractions are 25.11% and 24.96%. A strict comparison of the raw readings to 25% crosses the threshold in the wrong direction for this cohort. AXIOM returned `inconclusive`, leaving the question open.

| Fixed analysis | Interval, rounded outward | Labelled fraction inside | Decision |
|---|---:|:---:|---|
| Four states and four outcomes | 18.3372% to 31.6412% | Yes | Inconclusive |
| Zero versus all other selected digits | 20.2852% to 30.7762% | Yes | Inconclusive |

The first analysis preserves the possible differences in response among digits 6, 8 and 9. Pooling them reduces the number of uncertain parameters and requires the effective response of the pooled class to transfer to the test set. Its narrower interval in this example does not establish that assumption. Both analyses use the uniform construction and a nominal 5% allowance each. No joint claim is made.

The archived study explicitly selects `--region uniform`. On the pooled 2 × 2 data the new [binary default](binary.md) gives [0.207304, 0.302412] rounded outward, still inconclusive at 0.25. This retrospective comparison reuses the same records. It adds no independent evidence of transfer or coverage. The full analysis is unchanged.

## Run the complete path

From the repository root, install the package in a Python 3.12 environment. Reserve an unused output directory. The first command after installation reads the event stream, constructs counts, infers a bound and writes a checked result. The second command rebuilds the counts and verifies the saved certificate and report without solving the optimization again.

~~~sh
python -m pip install .
python -m axiom analyze examples/optical/full/plan.json --events examples/optical/full/events.csv --state 0 --threshold 0.25 --out run/optical
python -m axiom check examples/optical/full/plan.json --events examples/optical/full/events.csv --state 0 --threshold 0.25 --from run/optical
python -I -S standalone/verify.py run/optical/certificate.json --counts run/optical/counts.json --threshold 0.25
python -m experiments.optical.run
~~~

The standalone step checks the arithmetic and the saved counts using standard-library Python. The last command runs both analyses and then opens the held-out label table to score them.

## Readout construction and transfer

We chose the four closed-loop classes 0, 6, 8 and 9. For each digit the first 80 training images fixed its centroid. Each subsequent reading is the nearest centroid in 64 dimensions, with integer arithmetic and deterministic ties. The remaining **1,195** training images form the calibration sample. The **713** eligible test images form the source. The two groups have different writers. The [protocol](../experiments/optical/PROTOCOL.md) was committed before computing the readout. Class totals were publicly visible and the study was not blind.

The rows below are readouts and the columns are true digits. Test labels are used to select the cohort and for scoring. They are absent from the source records passed to inference. Row indices indicate file order, without physical timing information.

| Readout | Calibration 0 / 6 / 8 / 9 | Held-out 0 / 6 / 8 / 9 |
|---|---|---|
| 0 | 293 / 1 / 0 / 0 | 178 / 1 / 0 / 0 |
| 6 | 0 / 293 / 2 / 0 | 0 / 177 / 1 / 0 |
| 8 | 0 / 3 / 292 / 7 | 0 / 3 / 160 / 6 |
| 9 | 3 / 0 / 6 / 295 | 0 / 0 / 13 / 174 |

Empirical total variation between each calibration column and its held-out counterpart is 3/296 (1.01 percentage points) for 0, 464/53757 (0.86) for 6, 119/2175 (5.47) for 8 and 23/2265 (1.02) for 9. The pooled nonzero column is 364/480965 (0.08). This diagnostic combines variation between writers with sampling noise. It cannot identify the cause. The study uses repeated measurements from individual writers, selected classes and a fixed cohort. Independence, a random source mixture and transferable calibration are unverified. This checks a data path against labelled records. One included fraction cannot establish statistical coverage or validate a physical instrument.

## Source and reproduction

E. Alpaydin and C. Kaynak (1998), [Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The derived files in [examples/optical](../examples/optical/) retain this attribution and license. The transformations are class selection, prototype fitting, prediction, removal of source labels, aggregation and pooling. The original archive is external.

Download the [UCI ZIP](https://archive.ics.uci.edu/static/public/80/optical+recognition+of+handwritten+digits.zip) as `run/optical.zip`. Rebuild and compare all five derived files with the repository using the standard library.

~~~sh
python -I -S experiments/optical/prepare.py run/optical.zip
~~~

The expected archive SHA-256 is `0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0`. A changed archive is rejected before opening. Use `--export` with a new directory to inspect regenerated files. The analysis commands above need no network or original images.
