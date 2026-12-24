# AXIOM

**Does a state probability exceed a threshold when the detector calibration is itself uncertain?** AXIOM computes an interval from source and calibration counts. It returns a direction only when the interval resolves the question. A second program checks the result using integer and rational arithmetic without running the optimizer.

[Guia em português](docs/inicio.md) · [Input format](docs/events.md) · [Mathematics](docs/mathematics.md) · [Research guide](RESEARCH.md) · [Release checks](docs/release-readiness.md)

## First run

Use a fresh Python 3.12 environment. From this checkout run the following commands. If you received a wheel, install that file instead of the dot. The demo works from any directory.

~~~sh
python -m pip install .
axiom --version
axiom demo --out sample
axiom verify sample/certificate.json --counts sample/counts.json --target 3 --alpha 0.05 --threshold 0.45
~~~

The demo writes the synthetic counts, certificate and report into a new directory. In this example 6,342 of 16,384 readings are in row 3. The interval for the probability of underlying state 3 is **[0.442579, 0.507053]**, rounded outward. The 0.45 question is inconclusive. Recheck the same interval with a different threshold to see the decision rule.

| Threshold | Answer | Reason |
|---:|---|---|
| 0.44 | `above` | The lower bound exceeds 0.44 |
| 0.45 | `inconclusive` | The interval includes 0.45 |
| 0.51 | `at_or_below` | The upper bound is at most 0.51 |

The console command and `python -m axiom` are equivalent. For an independent offline check, copy **standalone/verify.py** and the files you want to check. No package installation is needed.

~~~sh
python -I -S standalone/verify.py sample/certificate.json --counts sample/counts.json --target 3 --alpha 0.05 --threshold 0.45
~~~

## Recompute from counts

Rows are measured outcomes. Each calibration column represents one prepared state. Indices start at zero. For example, save the following as **input.json**.

~~~json
{"y":[790,210],"cal":[[960,40],[40,960]]}
~~~

~~~sh
axiom infer input.json --target 0 --alpha 0.05 --threshold 0.5 --out proof.json
axiom verify proof.json --counts input.json --target 0 --alpha 0.05 --threshold 0.5
~~~

Use a new output path. Choose the question, method and sample sizes before inspecting the data. Fixed 2 × 2 tables use the [binary calculation](docs/binary.md). Larger and rectangular tables default to the [uniform construction](docs/mathematics.md). Use trusted original counts when checking a certificate. The checks confirm arithmetic and consistency with supplied inputs. They cannot authenticate measurements.

## Choose a workflow

| Starting point | Commands | Scope |
|---|---|---|
| Source and calibration counts | `infer` → `verify` | Fixed-sample inference |
| Labelled plan and CSV readings | `analyze` → `check` | [Event-level replay](docs/events.md) including labels and question |
| Changing controls | `guard` | [Binary calibration comparison](docs/guard.md) with one optional extra block |
| Independent reference labels | `verification draw` → `verification audit` | [Ordinary event audit](docs/verification.md) of the acquisition itself |
| Error among issued decisions | `size-selective` and `selective` | [Separate validation or separation assumptions](docs/selective.md) |
| Adaptive allocation or masked probes | `plan`, `finish`, `interleaved` | [Experimental designs](RESEARCH.md#autonomous-acquisition) |

Use `axiom --help` and `axiom COMMAND --help` for individual contracts. Successful execution can return an inconclusive decision. Bad inputs and failed verification exit with code 2. Numerical inference failure exits with code 3.

## What the evidence supports

The fixed design assumes representative calibration and the specified sampling model. Its error budget applies per planned experiment. The fraction of errors among decisions can be much higher. [Lean proofs](docs/formal-verification.md) cover mathematical implications under explicit assumptions. Python parsing, hardware behavior and provenance require separate checks.

In [archived IBM records](docs/ibm.md), changing the calibration led to four wrong directions in 80 constructed mixtures. All four certificates passed numerical checks. The [verification experiment](docs/verification.md) measures discrepancies using independent labels. It cannot recover an unknown quantum state or certify a future device. The [handwriting example](docs/optical.md) provides a second labelled application.

The [release notes](CHANGELOG.md) distinguish the supported research workflows from experimental policies. The [research guide](RESEARCH.md) contains the historical benchmarks, reproduction instructions and limitations. Full study archives account for most of the checkout size. The demo needs only the installed package.

## License and citation

[Apache 2.0](LICENSE) · [Attribution and dataset licenses](NOTICE) · [Citation metadata](CITATION.cff). Cite the exact commit and protocol used. The original pilot archive and private project brief are excluded.
