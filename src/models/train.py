"""Run a temporal holdout for the historical median ETA baseline."""

import argparse
from pathlib import Path

import pandas as pd

from src.evaluation.evaluate import evaluate_eta
from src.features.eta import (
    FORECAST_COLUMNS,
    SYNTHETIC_SOURCE,
    align_horizon,
    parse_local_time,
    read_route_series,
    temporal_split,
)
from src.models.historical_median import HistoricalMedian

MODEL_NAME = "historical_median"
PREDICTION_COLUMNS = [
    "route_id", "issued_at", "target_at", "horizon_min", "model_name",
    "pred_eta_min", "actual_eta_min", "split", "label_source",
]
METRIC_COLUMNS = [
    "model_name", "mode", "horizon_min", "split", "metric_name", "metric_value", "unit", "n_samples",
]


def run_baseline(
    series: pd.DataFrame, cutoff: pd.Timestamp, horizon_min: int, mode: str
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    aligned, missing_labels = align_horizon(series, horizon_min)
    train, test, purged = temporal_split(aligned, cutoff)

    model = HistoricalMedian().fit(train)
    predicted = model.predict(test[FORECAST_COLUMNS])
    predictions = test.rename(columns={"target_eta_min": "actual_eta_min"}).assign(
        model_name=MODEL_NAME,
        pred_eta_min=predicted,
        split="test",
        label_source=series["label_source"].iloc[0],
    )[PREDICTION_COLUMNS]
    metrics = pd.DataFrame(evaluate_eta(predictions)).assign(
        model_name=MODEL_NAME, mode=mode, horizon_min=horizon_min, split="test"
    )[METRIC_COLUMNS]
    counts = {
        "train": len(train),
        "test": len(test),
        "missing_labels": missing_labels,
        "purged_at_cutoff": purged,
    }
    return predictions, metrics, counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="UTF-8 route-series CSV")
    parser.add_argument("--cutoff", required=True, help="First test instant, ISO 8601 with +07:00")
    parser.add_argument("--horizons", nargs="+", type=int, choices=(15, 30, 60), default=[30, 60])
    parser.add_argument("--mode", choices=("route_eta_proxy", "segment_eta_proxy"), default="route_eta_proxy")
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory for CSV outputs")
    args = parser.parse_args()
    if len(set(args.horizons)) != len(args.horizons):
        parser.error("--horizons must be unique")

    try:
        series = read_route_series(args.input)
        cutoff = parse_local_time(pd.Series([args.cutoff]), "cutoff").iloc[0]
        synthetic = series["label_source"].iloc[0] == SYNTHETIC_SOURCE
        runs = [run_baseline(series, cutoff, horizon, args.mode) for horizon in args.horizons]
        args.output_dir.mkdir(parents=True)
        prefix = "synthetic_" if synthetic else ""
        predictions = pd.concat([run[0] for run in runs], ignore_index=True)
        for column in ("issued_at", "target_at"):
            predictions[column] = predictions[column].map(lambda time: time.isoformat())
        predictions.to_csv(args.output_dir / f"{prefix}predictions.csv", index=False, mode="x")
        metrics = pd.concat([run[1] for run in runs], ignore_index=True)
        if synthetic:
            metrics["result_status"] = "SYNTHETIC TEST RESULT"
        metrics.to_csv(args.output_dir / f"{prefix}metrics.csv", index=False, mode="x")
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print("SYNTHETIC TEST RESULT — NOT FOR EVALUATION" if synthetic else f"ETA proxy holdout ({args.mode})")
    print(f"cutoff={cutoff.isoformat()} source_rows={len(series)}")
    for horizon, (_, _, counts) in zip(args.horizons, runs):
        print(f"{horizon} min: {counts}")
    print(metrics.to_string(index=False, na_rep="N/A"))
    print(f"Outputs: {args.output_dir}")


if __name__ == "__main__":
    main()
