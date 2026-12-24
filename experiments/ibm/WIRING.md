# Physical layout check after the nominal results

The Zenodo README describes register names as lists of physical qubits.
An extra check against the actual measurement instructions found that
ibm_kingston/d11_r11/job_6 uses different qubits for the two logical
commands despite identical register names. The original analyses by
register name remain available for reproducibility.

For all 704 QASM files, reconstruct the data and syndrome maps in order of
classical bit index. For every chain, compare the data map to even offsets
of the nominal list and the syndrome map to odd offsets repeated per
round. Require both commands to agree with the nominal chain to count a
snapshot as layout-confirmed. Record all deviations. Preserve the original
selection and pairing, never substitute another chain. Evaluate all original
summaries restricted to confirmed snapshots, requiring both endpoints of
a transfer pair to pass. Report empty groups as unavailable. A map match
alone does not imply identical gates, simultaneous neighbours or noise.
Recompute each majority from raw records by median as a separate check.

This secondary restriction follows discovery of a metadata discrepancy.
It is not a new independent sample. The unconditional command-label
description can retain different maps, since circuit identity is part of
the channel. Any claim about transfer on the same physical chain must use
the checked subset.
