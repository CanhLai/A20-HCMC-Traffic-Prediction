"""Audit and test the Gate C LOS prototype on explicitly scoped data."""

import argparse
import json
from pathlib import Path

import pandas as pd

from src.features.eta import parse_local_time
from src.features.los import (
    HORIZONS,
    PARTITIONS,
    SYNTHETIC_FLAG,
    align_los,
    feasibility,
    flag_present,
    read_observations,
    segment_inventory,
    temporal_partitions,
)
from src.models.los_classifier import FEATURE_INPUT, LOSClassifier, evaluate_classification

STATUS = {
    "synthetic": "SYNTHETIC — NOT FOR ACADEMIC EVALUATION",
    "retrospective": "EXPLORATORY RETROSPECTIVE — FORECAST NOT VALIDATED",
}
POLICIES = ("all", "reference_clean")
PREDICTION_COLUMNS = ["segment_id", "target_at", "model_name", "pred_los", "actual_los", "split"]
METRIC_COLUMNS = [
    "model_name", "mode", "horizon_min", "split", "metric_name",
    "metric_value", "unit", "n_samples", "result_status",
]


def audit_segments(data, validation_start, test_start, horizons, delays):
    inventory = segment_inventory(data)
    tables = []
    partitions = {}
    for horizon in horizons:
        pairs = align_los(data, horizon)
        for delay in delays:
            tagged = temporal_partitions(pairs, validation_start, test_start, label_delay_min=delay)
            partitions[horizon, delay] = tagged
            tables.append(feasibility(inventory, tagged, horizon_min=horizon, label_delay_min=delay))
    return pd.concat(tables, ignore_index=True), partitions


def sensitivity_summary(table: pd.DataFrame) -> pd.DataFrame:
    keys = ["horizon_min", "label_delay_min", "quality_policy"]
    minimum = table[[f"n_{split}" for split in PARTITIONS]].min(axis=1)
    eligible = table["train_classes"].ge(2)
    return pd.concat([
        table.assign(eligible=eligible & minimum.ge(threshold)).groupby(keys, as_index=False)
        .agg(eligible_segments=("eligible", "sum"), total_segments=("eligible", "size"))
        .assign(min_rows_per_split=threshold)
        for threshold in (1, 5, 10)
    ], ignore_index=True)


def compare_models(
    tagged: pd.DataFrame, horizon: int, result_status: str,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not set(PARTITIONS).issubset(tagged["split"]):
        raise ValueError("Empty train, validation or test partition after purge/quality filtering")
    train = tagged.loc[tagged["split"] == "train", [*FEATURE_INPUT, "target_los"]]
    if train["target_los"].nunique() < 2:
        raise ValueError("Training partition has fewer than two LOS classes")
    test = tagged.loc[tagged["split"] == "test"]
    actual = test["target_los"]
    forecast = test[FEATURE_INPUT]
    majority = train["target_los"].value_counts().sort_index().idxmax()
    classifier = LOSClassifier().fit(train)
    predictions = []
    metrics = []
    matrices = []
    for model_name, predicted in (
        ("majority_class", pd.Series(majority, index=forecast.index)),
        ("xgboost_classifier", classifier.predict(forecast)),
    ):
        predictions.append(forecast.assign(
            model_name=model_name, pred_los=predicted, actual_los=actual, split="test"
        )[PREDICTION_COLUMNS])
        scores, matrix = evaluate_classification(actual, predicted)
        metrics.extend(dict(
            model_name=model_name, mode="segment_los", horizon_min=horizon, split="test",
            metric_name=name, metric_value=value, unit="ratio", n_samples=len(actual),
            result_status=result_status,
        ) for name, value in scores.items())
        matrices.append(matrix.assign(support=matrix.sum(axis=1), model_name=model_name).reset_index())
    return pd.concat(predictions, ignore_index=True), pd.DataFrame(metrics, columns=METRIC_COLUMNS), pd.concat(
        matrices, ignore_index=True
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--data-kind", choices=STATUS, required=True)
    parser.add_argument("--validation-start", required=True, help="ISO 8601 with +07:00")
    parser.add_argument("--test-start", required=True, help="ISO 8601 with +07:00")
    parser.add_argument("--label-delay-min", type=int, required=True, help="Positive assumed minutes, not a verified delay")
    parser.add_argument("--sensitivity-delays", type=int, nargs="*", default=[])
    parser.add_argument("--horizons", type=int, choices=HORIZONS, nargs="+", default=list(HORIZONS))
    parser.add_argument("--quality-policy", choices=POLICIES, default="reference_clean")
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--segment-id", help="Preselected segment for model comparison")
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory for diagnostic outputs")
    args = parser.parse_args()
    if not args.audit_only and not args.segment_id:
        parser.error("Choose --audit-only or declare a preselected --segment-id")
    if len(set(args.horizons)) != len(args.horizons):
        parser.error("--horizons must be unique")
    delays = sorted({args.label_delay_min, *args.sensitivity_delays})
    if min(delays) <= 0:
        parser.error("Declare positive label delay assumptions in minutes")

    result_status = STATUS[args.data_kind]
    try:
        data = read_observations(args.input)
        is_synthetic = flag_present(data["data_quality_flag"], {SYNTHETIC_FLAG})
        if not is_synthetic.eq(args.data_kind == "synthetic").all():
            raise ValueError("Input synthetic flags do not match --data-kind")
        if args.segment_id and not data["segment_id"].eq(args.segment_id).any():
            raise ValueError(f"Unknown segment: {args.segment_id}")
        validation, test = parse_local_time(pd.Series([args.validation_start, args.test_start]), "cutoffs")
        ranked, partitions = audit_segments(data, validation, test, args.horizons, delays)
        args.output_dir.mkdir(parents=True)
        ranked.assign(result_status=result_status).to_csv(args.output_dir / "segment_feasibility.csv", index=False)
        sensitivity_summary(ranked).assign(result_status=result_status).to_csv(
            args.output_dir / "feasibility_sensitivity.csv", index=False
        )
        runs = {}
        print(result_status)
        if not args.audit_only:
            for horizon in args.horizons:
                scoped = partitions[horizon, args.label_delay_min]
                scoped = scoped.loc[scoped["segment_id"].eq(args.segment_id)]
                if args.quality_policy == "reference_clean":
                    scoped = scoped.loc[scoped["reference_clean"]]
                try:
                    predictions, metrics, matrix = compare_models(scoped, horizon, result_status)
                except ValueError as error:
                    runs[str(horizon)] = {"status": "BLOCKED", "reason": str(error)}
                    print(f"{horizon} min BLOCKED: {error}")
                    continue
                folder = args.output_dir / f"{args.data_kind}_{horizon}min"
                folder.mkdir()
                predictions["target_at"] = predictions["target_at"].map(lambda value: value.isoformat())
                predictions.to_csv(folder / "los_predictions.csv", index=False)
                metrics.to_csv(folder / "metrics.csv", index=False)
                matrix.assign(result_status=result_status).to_csv(folder / "confusion_support.csv", index=False)
                counts = scoped["split"].value_counts()
                runs[str(horizon)] = {"status": "PASS", "counts": {k: int(v) for k, v in counts.items()}}
                print(metrics.to_string(index=False))
        (args.output_dir / "run_status.json").write_text(json.dumps({
            "result_status": result_status,
            "data_kind": args.data_kind,
            "source_rows": len(data),
            "source_segments": int(data["segment_id"].nunique()),
            "observed_at_min": data["observed_at"].min().isoformat(),
            "observed_at_max": data["observed_at"].max().isoformat(),
            "label_counts": {k: int(v) for k, v in data["los"].value_counts().items()},
            "blank_speed": int(data["speed_kmh"].eq("").sum()),
            "blank_length": int(data["segment_length_km"].eq("").sum()),
            "data_quality_flag_counts": {
                k: int(v) for k, v in data["data_quality_flag"].str.split(";").explode().value_counts().items()
            },
            "label_delay_verified": False,
            "assumed_label_delay_min": args.label_delay_min,
            "sensitivity_delays_min": delays,
            "validation_start": validation.isoformat(),
            "test_start": test.isoformat(),
            "segment_id": args.segment_id,
            "quality_policy": args.quality_policy,
            "horizons": runs,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 2 if any(run["status"] == "BLOCKED" for run in runs.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
