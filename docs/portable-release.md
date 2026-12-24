# AXIOM 0.29.0 · Portable verification

Extract this directory and use Python 3.12 from its root. No package installation, network, solver or Lean toolchain is required. Keep the standalone modules together. The calibration guard and verification use an offline mixture of archived IBM records. The other examples are synthetic.

## Verify ordinary acquisition events

~~~sh
python -I -S standalone/verification.py audit results/verification/record.json results/verification/request.json results/verification/labels.json --assume-random-audit --check results/verification/report.json
~~~

The audit assumes a locked record, a single uniform sample without replacement within each readout and correct supplied labels. Omit the assertion and saved report check to validate the input structure alone. This Kingston example uses 512 labels to bound the maximum difference between realized response columns and the transferred calibration. Its lower limit exceeds five percentage points. The reported prevalence concerns the realized fraction of zero commands. The process model is left off. The sample cannot certify subsequent acquisitions.

For a new study use the example record schema with the ordered binary readouts, two [zero count, total] calibration pairs, per-readout budget, threshold and tolerance fixed before sampling. Retain a stable mapping from stream positions to original event identifiers.

~~~sh
python -I -S standalone/verification.py draw record.json --out request.json
python -I -S scripts/verification_labels.py record.json request.json --out lookup.csv
~~~

Fill the command column in lookup.csv from the original reference only, preserving the one-based positions, order and request digest. Enter 0, 1 or ? for an unknown label. Keep a record of the original draw and do not resample.

~~~sh
python -I -S scripts/verification_labels.py record.json request.json --filled lookup.csv --out labels.json
python -I -S standalone/verification.py audit record.json request.json labels.json --assume-random-audit --out report.json
~~~

## Check calibration before issuing a direction

~~~sh
python -I -S standalone/guard.py results/guard/plan.json results/guard/counts.json
python -I -S standalone/guard.py results/guard/plan.json results/guard/counts.json --assume-model --check results/guard/pilot.json
python -I -S standalone/guard.py results/guard/plan.json results/guard/counts.json --assume-model --increment results/guard/increment.json --check results/guard/final.json
~~~

The first command withholds the decision. The next two reproduce the conditional calculation for a constructed Kingston mixture. The pilot calls for 3,968 additional controls per state. The final interval crosses 50%. The flag assumes preplanned binomial marginals, common current rates across looks, trustworthy labels and the declared maximum response gap between controls and source. It cannot verify these assumptions. The 5% budget is per experiment. Risk among decisions can be much higher.

The guard counts are derived from [Samuel Stein, Zenodo 20768087](https://doi.org/10.5281/zenodo.20768087), CC BY 4.0. See NOTICE.

## Verify a saved interval

~~~sh
python -I -S standalone/verify.py examples/certificate.json --counts examples/counts.json --threshold 0.44
~~~

The verified interval, rounded outward, is [0.442579, 0.507053]. At 0.44 the answer is `above`. At 0.45 it is `inconclusive`. At 0.51 it is `at_or_below`.

## Check the binary complement calculation

~~~sh
python -I -S standalone/verify.py examples/binary/certificate.json --counts examples/binary/counts.json --threshold 0.5
~~~

The interval is [0.507033, 0.885483] rounded outward. The method is `binary` and the answer is `above`. The checker verifies the six binomial tails, the grid boundaries and their reflected complements before deriving the exact projection. The 5% risk allowance presumes fixed multinomial sampling and a transferable calibration.

## Check risk among released decisions

~~~sh
python -I -S standalone/selective.py check examples/selective/validation/plan.json --certificate examples/selective/validation/certificate.json --validation examples/selective/validation/validation.csv
python -I -S standalone/selective.py apply examples/selective/validation/plan.json --certificate examples/selective/validation/certificate.json --validation examples/selective/validation/validation.csv --counts examples/selective/validation/counts.json
python -I -S standalone/selective.py apply examples/selective/separated/plan.json --certificate examples/selective/separated/certificate.json --counts examples/selective/separated/counts.json
~~~

Both applications withhold the decision by default. In the first synthetic study `--assume-population` asserts independent labelled validation and future experiments from the same law. At 95% simultaneous confidence the error rate for each enabled direction is bounded by 5% in that population. In the second example `--assume-separation` asserts independent binomial sampling, transferable response, a true contrast of at least 0.70 in absolute value and a true probability at least 0.20 away from 0.50. Under those restrictions the error among decisions is at most 5% for each eligible model. With their respective premises asserted both examples return `above`. No computation verifies these external claims. Keep `verify.py` next to `selective.py`.

## Inspect the same interleaved record twice

~~~sh
python -I -S standalone/interleaved.py examples/interleaved/down/proof.json --plan examples/interleaved/down/plan.csv --observed examples/interleaved/down/observed.csv
python -I -S standalone/interleaved.py examples/interleaved/down/proof.json --plan examples/interleaved/down/plan.csv --observed examples/interleaved/down/observed.csv --assume-commitment
~~~

The first check withholds the decision. The second explicitly asserts the physical and statistical assumptions for this example. A verified record cannot establish the timing, secrecy or irreversibility of a detector's routing decision. Before using this option read the operating protocol in docs/interleaved.md and the mathematical scope in docs/interleaved-proof.md inside the extracted kit.

`SHA256SUMS.txt` lists the other files in the archive. It checks local integrity only. The protocol guides include links and commands for the full source checkout. Only the standalone verification commands above are intended for this kit. The source repository contains the proof project, executable experiments and development tests. See `CITATION.cff` for citation metadata and `LICENSE` and `NOTICE` for redistribution terms.
