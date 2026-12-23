"""Run ETA models on a shared temporal holdout."""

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
XGBOOST_NAME = "xgboost"
MODEL_NAMES = (MODEL_NAME, XGBOOST_NAME)
PREDICTION_COLUMNS = [
    "route_id", "issued_at", "target_at", "horizon_min", "model_name",
    "pred_eta_min", "actual_eta_min", "split", "label_source",
]
METRIC_COLUMNS = [
    "model_name", "mode", "horizon_min", "split", "metric_name", "metric_value", "unit", "n_samples",
]


def _make_model(name: str):
    if name == MODEL_NAME:
        return HistoricalMedian()
    if name == XGBOOST_NAME:
        try:
            from src.models.xgboost_regressor import XGBoostETA
        except ImportError as error:
            raise ValueError("XGBoost unavailable. Install requirements-ml.txt in the current environment.") from error
        return XGBoostETA()
    raise ValueError(f"Unknown ETA model: {name}")


def run_models(
    series: pd.DataFrame, cutoff: pd.Timestamp, horizon_min: int, mode: str,
    model_names: tuple[str, ...], *, label_delay_min: int = 0,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    aligned, missing_labels = align_horizon(series, horizon_min)
    train, test, purged = temporal_split(aligned, cutoff, label_delay_min=label_delay_min)
    training_rows = train[[*FORECAST_COLUMNS, "target_eta_min"]]
    forecast = test[FORECAST_COLUMNS]
    counts = {
        "train": len(train),
        "test": len(test),
        "missing_labels": missing_labels,
        "purged_at_cutoff": purged,
    }

    prediction_frames = []
    metric_frames = []
    for name in model_names:
        model = _make_model(name).fit(training_rows)
        predictions = test.rename(columns={"target_eta_min": "actual_eta_min"}).assign(
            model_name=name,
            pred_eta_min=model.predict(forecast),
            split="test",
            label_source=series["label_source"].iloc[0],
        )[PREDICTION_COLUMNS]
        metrics = pd.DataFrame(evaluate_eta(predictions)).assign(
            model_name=name, mode=mode, horizon_min=horizon_min, split="test"
        )[METRIC_COLUMNS]
        prediction_frames.append(predictions)
        metric_frames.append(metrics)

    return pd.concat(prediction_frames, ignore_index=True), pd.concat(metric_frames, ignore_index=True), counts


def run_baseline(
    series: pd.DataFrame, cutoff: pd.Timestamp, horizon_min: int, mode: str
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    return run_models(series, cutoff, horizon_min, mode, (MODEL_NAME,))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="UTF-8 route-series CSV")
    parser.add_argument("--cutoff", required=True, help="First test instant, ISO 8601 with +07:00")
    parser.add_argument("--horizons", nargs="+", type=int, choices=(15, 30, 60), default=[30, 60])
    parser.add_argument("--mode", choices=("route_eta_proxy", "segment_eta_proxy"), default="route_eta_proxy")
    parser.add_argument("--models", nargs="+", choices=MODEL_NAMES, default=[MODEL_NAME])
    parser.add_argument("--label-delay-min", type=int, help="Verified upper bound on label delay, required for real data")
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory for CSV outputs")
    args = parser.parse_args()
    if len(set(args.horizons)) != len(args.horizons):
        parser.error("--horizons must be unique")
    if len(set(args.models)) != len(args.models):
        parser.error("--models must be unique")
    if args.label_delay_min is not None and args.label_delay_min < 0:
        parser.error("--label-delay-min must be nonnegative")

    try:
        series = read_route_series(args.input)
        cutoff = parse_local_time(pd.Series([args.cutoff]), "cutoff").iloc[0]
        synthetic = series["label_source"].iloc[0] == SYNTHETIC_SOURCE
        if not synthetic and args.label_delay_min is None:
            parser.error("Real ETA proxy requires a verified --label-delay-min (use 0 only if confirmed)")
        label_delay = args.label_delay_min or 0
        runs = [
            run_models(series, cutoff, horizon, args.mode, tuple(args.models), label_delay_min=label_delay)
            for horizon in args.horizons
        ]
        args.output_dir.mkdir(parents=True)
        prefix = "synthetic_" if synthetic else ""
        predictions = pd.concat([run[0] for run in runs], ignore_index=True)
        for column in ("issued_at", "target_at"):
            predictions[column] = predictions[column].map(lambda time: time.isoformat())
        predictions.to_csv(args.output_dir / f"{prefix}predictions.csv", index=False, mode="x")
        metrics = pd.concat([run[1] for run in runs], ignore_index=True)
        if synthetic:
            metrics["result_status"] = (
                "SYNTHETIC — NOT FOR EVALUATION" if XGBOOST_NAME in args.models else "SYNTHETIC TEST RESULT"
            )
        metrics.to_csv(args.output_dir / f"{prefix}metrics.csv", index=False, mode="x")
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print("SYNTHETIC TEST RESULT — NOT FOR EVALUATION" if synthetic else f"ETA proxy holdout ({args.mode})")
    print(f"cutoff={cutoff.isoformat()} source_rows={len(series)} label_delay_min={label_delay}")
    for horizon, (_, _, counts) in zip(args.horizons, runs):
        print(f"{horizon} min: {counts}")
    print(metrics.to_string(index=False, na_rep="N/A"))
    print(f"Outputs: {args.output_dir}")


if __name__ == "__main__":
    main()
