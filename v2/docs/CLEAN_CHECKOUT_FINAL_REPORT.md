# Clean checkout final report

Status: READY_FOR_KHOA for the frozen inference interface, subject to the historical-model limitations below. The clean-checkout smoke tests are self-contained; the historical integration suite remains separate.

## Previous three errors

1. Benchmark test class setup attempted to load `Thinh-Data-Handoff/data/final/final_cleaned_trips.csv`; after that it also needs locally generated `v2/ml/gate02/reports/timeseries_test_predictions.csv` and metrics.
2. Saved prediction agreement needed `Lai-ML-Retrain/reports/test_predictions.csv` (2,312 rows).
3. The observed distinct-slot comparison needed `Lai-ML-Gate03/reports/slot_pairs.csv`.

These files are intentionally absent from a clean clone. Data-dependent assertions were moved intact into `v2/tests/integration/`; they are not represented as passing smoke tests. The tied comparison assertion remains in the smoke suite, and a distinct comparison using the bundled model was added independently. No synthetic training data or observations were introduced.

## Changes and results

- `v2/tests/test_inference.py`: self-contained default smoke tests, including all four ODs and horizons, DST, validation, deterministic outputs, tied/distinct comparisons and artifact checks.
- `v2/tests/test_benchmark_legacy.py` moved to `v2/tests/integration/test_benchmark_legacy.py`; its assertions remain intact, with the root path adjusted.
- `v2/tests/integration/test_inference_integration.py`: preserves the two external-evidence assertions.
- `v2/README.md`: setup, inference, smoke and optional historical integration commands.
- `v2/docs/CLEAN_CHECKOUT_FINAL_REPORT.md`: this report.

Default smoke tests: **9 passed**, 0 failed, run in an isolated local-object checkout of `93939f0` with these uncommitted test changes overlaid. An explicit Python audit hook denied reads from the four original project workspaces and `PORTO_WORKSPACE` pointed at a nonexistent path. The model and support assets came from the checked-out commit; dependencies came from the separate clean verification environment. Remote cloning was not tested.

Historical integration tests: **9 passed**, 0 failed, in the integration workspace with historical data and previously generated benchmark outputs available. They were **not run in the isolated checkout** because that data was intentionally absent. This is a separate result, not a clean-clone claim. No model was trained.

## Reproduce

See `v2/README.md` for exact setup, standalone inference, default `python -m unittest discover -s v2/tests -v`, and opt-in `python -m unittest discover -s v2/tests/integration -v`, including `PORTO_WORKSPACE` and generated benchmark prerequisites. A local-object checkout with uncommitted changes overlaid was tested; the changes must be committed and pushed before a new remote checkout can contain them.

The estimator uses historical Porto taxi data from 2013–2014, OD cells rather than fixed roads, and no live traffic/weather. Predictions across horizons are identical for the same planned departure. Slot differences are not demonstrated real-world savings; shorter duration need not mean earlier arrival. Historical MAE is not an individual confidence interval. The adapted raw-data pipeline has not been independently reproduced here.
