# Import experimental events for AXIOM inference

Use the event importer when your instrument records one outcome per observation and identifies the prepared state on calibration trials. It produces the `y` and `cal` object accepted by `axiom infer`. Keep the original plan, event log and import report with your analysis.

## Plan the run

Choose the measured categories, prepared calibration states, and sample sizes before acquisition. For inference, also fix the target state, error level and analysis region in advance. Use an experimental design that supports the fixed multinomial model and its shared response between calibration and source. [Inference model and coverage assumptions](mathematics.md)

The UTF-8 plan is a JSON object with four keys.

| Key | Meaning |
| --- | --- |
| `measured` | Ordered outcome labels. Position `i` names `y[i]` and row `i` of `cal`. |
| `states` | Ordered prepared-state labels. Position `j` names column `j` of `cal` and is the zero-based `--target` index. |
| `source_total` | Number of source observations. |
| `calibration_totals` | Planned count per state, in the same order as `states`. |

Use 2 to 8 labels in each list, with exact case-sensitive matching and no duplicates within a list. Labels must contain 1 to 64 printable ASCII characters, with spaces allowed inside a label. Use category codes and avoid identifiers such as names or instrument serial numbers. The two lists can have different lengths and can reuse the same labels across lists. Each total is a JSON integer from 1 to 32,768. The plan size limit is 256 KiB.

## Export the observations

Export a UTF-8 CSV with the header `event,prepared,observed` and one row per observation in acquisition order. Record canonical decimal event IDs from 1 without gaps or leading zeros. Leave `prepared` empty for a source observation. For a calibration observation, use its declared state label. Record the measured label in `observed` for every row. Use standard CSV quoting for commas or quotes in labels. Use LF or CRLF line endings. An initial UTF-8 BOM is accepted for CSV.

The importer reads one bounded row at a time and enforces the planned source and calibration totals. It rejects malformed rows, unknown labels, repeated or missing IDs, and extra rows. Keep the event IDs assigned at acquisition. Renumbering a filtered file removes evidence of gaps. Use only the three declared columns and record every observation.

## Analyze and check an experiment

Before collecting outcomes, record the planned totals, label order, true state of interest, strict threshold and alpha with the acquisition protocol. Preserve that original record independently. For a fixed study, the following commands run the complete path. Use a fresh directory for each independent study.

~~~sh
python -m axiom analyze examples/events/plan.json --events examples/events/events.csv --state reference_a --threshold 0.5 --alpha 0.05 --out run/example
python -m axiom check examples/events/plan.json --events examples/events/events.csv --state reference_a --threshold 0.5 --alpha 0.05 --from run/example
~~~

For exactly two measured categories and two states, `analyze` defaults to [binary projection](binary.md). Other shapes default to `uniform`. Use `--region binary` or `--region uniform` on both commands to pin the planned method. Without this option, `check` follows the method recorded in the certificate, including previously issued uniform results.

`--state` is a true-state label. Supply the same threshold text on replay. Keep `counts.json`, `certificate.json` and `report.json` together. Treat an interrupted export as incomplete. The check reconstructs the counts from the original files, verifies the fixed-sample certificate and compares the complete report with the recomputed answer. The plan and CSV hashes use raw bytes. Even a line-ending conversion changes that binding. The certificate hash covers canonical JSON. Keep external trusted copies of the original files. Hashes cannot authenticate a party that supplies all inputs.

Use one observation per event and the entire prespecified sample. Establish stable response probabilities, representative calibration columns and the [sampling assumptions](mathematics.md) independently. A passing check leaves `model_verified` false. Avoid pooling changing subgroups, stopping early, repeatedly adjusting the threshold or choosing which results to report after seeing the data. Those actions can change the statistical guarantee.

## Import and infer

This example has three measured categories, two calibration states and 21 observations. Its eight source observations give `y = [4, 3, 1]`. The two calibration columns contain six and seven observations. Run from the repository root with AXIOM installed.

```sh
python -m axiom.events --plan examples/events/plan.json --events examples/events/events.csv --out run/counts.json
python -m axiom infer run/counts.json --target 0 --alpha 0.05 --out run/certificate.json
python -I -S standalone/verify.py run/certificate.json --counts run/counts.json
```

The importer creates the output directory if needed and requires a fresh output path. It prints a JSON report with the ordered `states` and `measured` mappings and the raw input digests `plan_sha256` and `events_sha256`. Redirect stdout to a separate unused file to save the report. Digests identify the imported bytes. Acquisition completeness beyond the exported rows, authenticity, and model support require evidence from the experiment.

The imported counts match the reference fixture. With this small sample, the certified interval at alpha 0.05 is `[0, 1]`. [Reference counts](../examples/events/counts.json)

In Python, `load_events(plan, events)` returns the counts dictionary. Use `read_events(plan, events)` to receive `(counts, report)` from the same import. Both accept two `pathlib.Path` objects.
