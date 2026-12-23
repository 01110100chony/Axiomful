# AXIOM 0.29.0rc1 · Portable verification

Extract this directory and use Python 3.12 from its root. No package installation, network, solver or Lean toolchain is required. Keep the standalone modules together. The records are synthetic.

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

## Inspect the same interleaved record twice

~~~sh
python -I -S standalone/interleaved.py examples/interleaved/down/proof.json --plan examples/interleaved/down/plan.csv --observed examples/interleaved/down/observed.csv
python -I -S standalone/interleaved.py examples/interleaved/down/proof.json --plan examples/interleaved/down/plan.csv --observed examples/interleaved/down/observed.csv --assume-commitment
~~~

The first check withholds the decision. The second explicitly asserts the physical and statistical assumptions for this example. A verified record cannot establish the timing, secrecy or irreversibility of a detector's routing decision. See [the operating protocol](docs/interleaved.md) and [the mathematical scope](docs/interleaved-proof.md) before using this option.

`SHA256SUMS.txt` lists the other files in the archive. It checks local integrity only. The protocol guides include links and commands for the full source checkout. Only the standalone verification commands above are intended for this kit. The source repository contains the proof project, executable experiments and development tests. See `CITATION.cff` for citation metadata and `LICENSE` and `NOTICE` for redistribution terms.
