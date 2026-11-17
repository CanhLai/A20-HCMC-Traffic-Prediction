# Porto OD-cell ETA V2 (integration draft)

This additive directory retains V1. Porto OD cells are origin/destination regions, not fixed street routes or HCMC roads. The scope change has lecturer approval; scientific limitations remain. The model estimates a nominal 15-second GPS sampling span for taxi trips, not ground-truth arrival time. Data is from 2013–2014 and has no live traffic/weather. Observed test periods were previously inspected; results are retrospective. No counterfactual savings or current-traffic claims are justified.

## Data attribution

Derived from Moreira-Matias, L., Ferreira, M., Mendes-Moreira, J., L., L., & J., J. (2013), Taxi Service Trajectory - Prediction Challenge, ECML PKDD 2015, UCI Machine Learning Repository, https://doi.org/10.24432/C55W25, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). V2 corrects OD endpoints, labels, quality filters and chronological splits. The cleaned dataset and raw archives are not included. The original handoff records the CC BY 4.0 terms; dataset redistribution and privacy review have not been completed for this integration, so obtain the data and corrected handoff separately.

## Khoa: inference

Selected model is the frozen Gate 01 Historical Median. `inference/src/eta_service.py` exposes `predict` and `compare_slots`; see `docs/gate03/KHOA_ML_HANDOFF.md`. The 1,669-byte fitted artifact is included solely for inference; only load the exact trusted SHA-256 checked by the module. Joblib deserialization may execute code, so never load untrusted artifacts. Example:

```powershell
python -m pip install -r v2/requirements.txt
python v2/inference/src/eta_service.py --od OD_MAIN --departure 2026-11-18T08:00:00+00:00 --horizon 30 --candidate 2026-11-18T10:00:00+00:00
```

## Reproduction and limitations

Data-engineering scripts under `data/scripts` are adapted from the handoff, but require original raw ZIPs and CSV, the prior prototype, candidate extracts and research/validation evidence. Configure every placeholder in `pipeline_config.json` and environment variables `PORTO_RESEARCH_ROOT` and `PORTO_VALIDATION_ROOT`. Scripts are not standalone and the adapted data build has not been executed here. See the original handoff for full configuration, acceptance tests, and reproducibility instructions. Never publish raw archives or personal paths.

For the isolated training copy, place the verified handoff CSV at `v2/ml/gate01/data/processed/cleaned_trips.csv` and run `python v2/ml/gate01/train.py --stage train`. Only train is available; the obsolete prepare path was removed. This creates local ignored output. Original Gate 01 results are under docs/gate01. Do not tune to historical test scores.

For the Gate 02 benchmark, set `PORTO_WORKSPACE` to the directory containing the original sibling `Thinh-Data-Handoff` and `Lai-ML-Retrain` workspaces, then run `python v2/ml/gate02/benchmark.py`. This writes only ignored local reports. Tests additionally require original `Lai-ML-Gate03/reports/slot_pairs.csv`: after running the benchmark, run `python -m unittest discover -s v2/tests -v`. This integration verified 15 tests and the benchmark against those original inputs; it does not claim a clean clone can reproduce the data build without them.

Gate 01 Historical Median test MAE 3.141382 min; Gate 02 walk-forward EWMA 3.649966 min, under different information regimes. See docs for methodology, uncertainty, leakage and application limitations.
