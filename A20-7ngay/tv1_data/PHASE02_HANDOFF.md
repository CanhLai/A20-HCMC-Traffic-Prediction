# TV1 Data — Phase 02 handoff

## Status

`PASS_SYNTHETIC_RELEASE` with seed `120`, generator version
`thinh-pilot-1`, schema `DK7.2`, and feature profile `geometry_core`.
This is a reproducible simulator release. It is not measured HCMC traffic
and must not be reported as real-world accuracy evidence.

## Artifacts

- `release/edges.csv`: 20 directed edges, 10 in development area A and 10 in
  held-out area B.
- `release/development.csv`: 3,528 rows from train/val/cal only. This is the
  pre-lock handoff for Lai.
- `release/traversals.csv`: 4,872 rows, including the private holdouts and
  stress split. Keep it on the Data side until the model and metrics are
  locked.
- `release/manifest.json`: source, seed, split windows, label definition and
  SHA-256 hashes.
- `release/qa.json`: replay, split, leakage, topology and optional-masking QA.
- `release/eda_hourly.csv` and `release/eda_summary.json`: development-only
  hourly EDA; holdouts are excluded.

## Split contract

| Split | Days | Rows | Use before model lock |
|---|---:|---:|---|
| train | 28 | 2,352 | fit |
| val | 7 | 588 | select hyperparameters |
| cal | 7 | 588 | calibration/thresholds |
| test_time | 7 | 588 | holdout |
| test_area | 7 | 588 | holdout on network B |
| stress | 2 | 168 | logic stress only |

All splits contain both `motorcycle` and `passenger`. `travel_s` is the
simulated integral of distance over speed; `heavy_s` is simulated seconds at
or below the heavy threshold. No routing-provider ETA is used as a label.

## Reproduction

```powershell
cd A20-7ngay
python -m tv1_data.generate --seed 120 --full --out tv1_data/release
python -m tv1_data.qa tv1_data/release --out tv1_data/release/qa.json
python -m tv1_data.eda tv1_data/release
python verify.py tv1_data/release
```

The Data owner should provide Lai `edges.csv`, `development.csv`, and
`manifest.json` before model lock. `test_time`, `test_area`, and `stress`
remain excluded from model selection.
