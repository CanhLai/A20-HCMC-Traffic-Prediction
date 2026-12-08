# Porto OD-cell ETA V2 (integration draft)

This additive directory retains V1. Porto OD cells are origin/destination regions, not fixed street routes or HCMC roads. The scope change has lecturer approval; scientific limitations remain. The model estimates a nominal 15-second GPS sampling span for taxi trips, not ground-truth arrival time. Data is from 2013–2014 and has no live traffic/weather. Observed test periods were previously inspected; results are retrospective. No counterfactual savings or current-traffic claims are justified.

## Data attribution

Derived from Moreira-Matias, L., Ferreira, M., Mendes-Moreira, J., L., L., & J., J. (2013), Taxi Service Trajectory - Prediction Challenge, ECML PKDD 2015, UCI Machine Learning Repository, https://doi.org/10.24432/C55W25, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). V2 corrects OD endpoints, labels, quality filters and chronological splits. The cleaned dataset and raw archives are not included. The original handoff records the CC BY 4.0 terms; dataset redistribution and privacy review have not been completed for this integration, so obtain the data and corrected handoff separately.

## Setup and standalone inference

Selected model is the frozen Gate 01 Historical Median. The bundled joblib artifact is hash-checked, but joblib can execute code: use only trusted artifacts. From the repository root with Python 3.13 and pip:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r v2\requirements.txt
.\.venv\Scripts\python.exe v2\inference\src\eta_service.py --od OD_MAIN --departure 2026-11-18T08:00:00+00:00 --horizon 30 --candidate 2026-11-18T10:00:00+00:00
.\.venv\Scripts\python.exe -m unittest discover -s v2\tests -v
```

The default discovery command runs self-contained inference tests only. No Porto data or personal workspace is needed. See `docs/gate03/KHOA_ML_HANDOFF.md` for the API and limitations.

## Optional historical integration tests

The historical tests are preserved in `v2/tests/integration/`; they are not discovered by the default command. They require an external workspace root containing `Thinh-Data-Handoff/data/final/final_cleaned_trips.csv`, `Lai-ML-Retrain/reports/test_predictions.csv`, `Lai-ML-Retrain/reports/metrics.csv`, `Lai-ML-Retrain/reports/validation_scores.csv`, `Lai-ML-Retrain/src/run_prototype.py`, and `Lai-ML-Gate03/reports/slot_pairs.csv`. The benchmark script also checks the official parquet hash. It creates local ignored `v2/ml/gate02/reports/` outputs required by the benchmark tests. With those existing inputs available, use:

```powershell
$env:PORTO_WORKSPACE = '<path-containing-the-three-workspaces>'
.\.venv\Scripts\python.exe v2\ml\gate02\benchmark.py
.\.venv\Scripts\python.exe -m unittest discover -s v2\tests\integration -v
```

These are historical data-dependent evaluations, not clean-clone smoke tests. They do not retrain Gate 01. Do not tune to the previously inspected test scores.

## Data pipeline and training reproduction

Data-engineering scripts under `data/scripts` require original raw ZIPs and CSV, prior prototype, candidate extracts and research/validation evidence. Configure placeholders in `pipeline_config.json` and environment variables `PORTO_RESEARCH_ROOT` and `PORTO_VALIDATION_ROOT`. The adapted build has not been verified in a clean checkout. See the original handoff for full configuration and tests; do not publish raw archives or personal paths.

For the isolated training copy, place the verified handoff CSV at `v2/ml/gate01/data/processed/cleaned_trips.csv` and run `python v2/ml/gate01/train.py --stage train`. Only train is available; the obsolete prepare path was removed. This creates ignored outputs. Original results are under `docs/gate01`.

Gate 01 Historical Median test MAE 3.141382 min; Gate 02 walk-forward EWMA 3.649966 min, under different information regimes. See docs for methodology, uncertainty, leakage and application limitations.
