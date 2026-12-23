import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from src.features.eta import LOCAL_TZ
from src.features.los import LABELS, OBS_COLUMNS, align_los, read_observations, temporal_partitions
from src.models.los_classifier import LOSClassifier, calendar_features, evaluate_classification
from src.models.train_los import METRIC_COLUMNS, PREDICTION_COLUMNS, STATUS, audit_segments, compare_models

FIXTURE = Path(__file__).parent / "fixtures" / "segment_los_synthetic.csv"
VALIDATION = pd.Timestamp("2026-10-12T00:00:00", tz=LOCAL_TZ)
TEST = pd.Timestamp("2026-10-16T00:00:00", tz=LOCAL_TZ)


@pytest.mark.parametrize(("column", "value", "message"), [
    ("los", "7", "LOS must be one of"),
    ("observed_at", "2026-10-01T00:00:00", "invalid timestamp"),
    ("observed_at", "2026-10-01T00:05:00+07:00", "window end"),
    ("source_file", "", "Missing source_file"),
    ("speed_kmh", "inf", "Invalid optional speed"),
    ("segment_length_km", "0", "Invalid optional segment_length"),
])
def test_schema_values(tmp_path, column, value, message):
    frame = pd.read_csv(FIXTURE, dtype=str, keep_default_na=False).head(4)
    frame.loc[0, column] = value
    path = tmp_path / "input.csv"
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError, match=message):
        read_observations(path)


def test_schema_requires_columns_and_rejects_duplicate_keys(tmp_path):
    frame = pd.read_csv(FIXTURE, dtype=str, keep_default_na=False).head(4)
    path = tmp_path / "input.csv"
    frame.drop(columns="los").to_csv(path, index=False)
    with pytest.raises(ValueError, match="Missing LOS columns: los"):
        read_observations(path)
    pd.concat([frame, frame.iloc[:1]]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Duplicate"):
        read_observations(path)


@pytest.mark.parametrize("horizon", [30, 60])
def test_exact_pairs_are_same_segment_even_with_gaps(horizon):
    frame = read_observations(FIXTURE)
    assert list(frame) == OBS_COLUMNS
    frame = frame.drop(index=frame.index[1])
    tagged = align_los(frame, horizon)
    source = frame.set_index(["segment_id", "observed_at"])["los"]
    assert (tagged["target_at"] - tagged["issued_at"]).eq(pd.Timedelta(minutes=horizon)).all()
    for row in tagged.itertuples():
        assert row.target_los == source[row.segment_id, row.target_at]
    first = frame.iloc[0]
    remaining = tagged.loc[tagged["segment_id"].eq(first.segment_id), "issued_at"]
    assert (first.observed_at in set(remaining)) == (horizon == 60)


def test_cutoffs_purge_equal_availability_and_never_default_delay():
    data = read_observations(FIXTURE)
    pairs = align_los(data, 60)
    tagged = temporal_partitions(pairs, VALIDATION, TEST, label_delay_min=30)
    train = tagged[tagged["split"] == "train"]
    validation = tagged[tagged["split"] == "validation"]
    test = tagged[tagged["split"] == "test"]
    assert train["label_available_at"].max() < VALIDATION
    assert validation["issued_at"].min() >= VALIDATION
    assert validation["label_available_at"].max() < TEST
    assert test["issued_at"].min() >= TEST
    assert tagged.loc[tagged["label_available_at"].isin([VALIDATION, TEST]), "split"].eq("purged").all()
    with pytest.raises(ValueError, match="positive"):
        temporal_partitions(pairs, VALIDATION, TEST, label_delay_min=0)


def test_segment_rank_and_sensitivity_keep_quality_and_split_counts_separate():
    data = read_observations(FIXTURE)
    table, _ = audit_segments(data, VALIDATION, TEST, [30, 60], [15, 60])
    selected = table[table["segment_id"].eq("SYN_LOS_A")]
    all_rows = selected[selected["quality_policy"].eq("all")]
    clean_rows = selected[selected["quality_policy"].eq("reference_clean")]
    assert (all_rows["exact_pairs"].to_numpy() > clean_rows["pairs_after_quality"].to_numpy()).all()
    assert set(table["label_delay_min"]) == {15, 60}
    assert (selected[["n_train", "n_validation", "n_test", "n_purged"]].sum(axis=1)
            == selected["pairs_after_quality"]).all()


def test_xgboost_supports_unseen_test_class_and_ignores_future_columns():
    data = read_observations(FIXTURE)
    pairs = align_los(data, 30)
    tagged = temporal_partitions(pairs[pairs["segment_id"] == "SYN_LOS_A"], VALIDATION, TEST, label_delay_min=30)
    train = tagged[(tagged["split"] == "train") & (tagged["target_los"].isin(["A", "C"]))]
    classifier = LOSClassifier().fit(train)
    future = tagged[tagged["split"] == "test"].head(8)
    changed = future.assign(target_los="F", speed_kmh=1000, future_los="B")
    assert list(calendar_features(changed)) == ["segment_id", "slot", "weekday", "is_weekend"]
    predicted = classifier.predict(future)
    pd.testing.assert_series_equal(predicted, classifier.predict(changed))
    assert set(predicted) <= {"A", "C"}
    scores, matrix = evaluate_classification(changed["target_los"], predicted)
    assert scores["accuracy"] == 0
    assert matrix.loc["F"].sum() == len(future)


def test_replacing_validation_test_and_purged_labels_does_not_change_predictions():
    data = read_observations(FIXTURE)
    pairs = align_los(data[data["segment_id"] == "SYN_LOS_A"], 30)
    tagged = temporal_partitions(pairs, VALIDATION, TEST, label_delay_min=30)
    first, _, _ = compare_models(tagged, 30, STATUS["synthetic"])
    changed = tagged.copy()
    changed.loc[changed["split"].ne("train"), "target_los"] = "F"
    second, _, _ = compare_models(changed, 30, STATUS["synthetic"])
    pd.testing.assert_series_equal(first["pred_los"], second["pred_los"])
    keys = ["segment_id", "target_at", "actual_los", "split"]
    pd.testing.assert_frame_equal(
        *(group[keys].reset_index(drop=True) for _, group in first.groupby("model_name"))
    )


def test_metrics_fixed_label_order_and_zero_support():
    scores, matrix = evaluate_classification(pd.Series(["A", "A", "F"]), pd.Series(["A", "B", "F"]))
    assert scores == {"accuracy": pytest.approx(2 / 3), "macro_F1": pytest.approx((2 / 3 + 1) / 6)}
    assert list(matrix.index) == list(matrix.columns) == list(LABELS)
    assert matrix.sum(axis=1).tolist() == [2, 0, 0, 0, 0, 1]


def cli(output, segment, *extra):
    return subprocess.run([
        sys.executable, "-X", "utf8", "-m", "src.models.train_los",
        "--input", str(FIXTURE), "--data-kind", "synthetic",
        "--validation-start", VALIDATION.isoformat(), "--test-start", TEST.isoformat(),
        "--label-delay-min", "30", "--segment-id", segment, "--output-dir", str(output), *extra,
    ], capture_output=True, encoding="utf-8", cwd=FIXTURE.parents[2])


def test_cli_exports_predictions_metrics_and_support_by_horizon(tmp_path):
    out = tmp_path / "runs"
    result = cli(out, "SYN_LOS_A", "--sensitivity-delays", "15", "60")
    assert result.returncode == 0, result.stderr
    for h in (30, 60):
        folder = out / f"synthetic_{h}min"
        predictions = pd.read_csv(folder / "los_predictions.csv")
        metrics = pd.read_csv(folder / "metrics.csv")
        support = pd.read_csv(folder / "confusion_support.csv")
        assert list(predictions) == PREDICTION_COLUMNS
        assert list(metrics) == METRIC_COLUMNS
        assert set(metrics["metric_name"]) == {"accuracy", "macro_F1"}
        assert metrics["horizon_min"].eq(h).all()
        assert metrics["result_status"].eq(STATUS["synthetic"]).all()
        assert metrics["n_samples"].eq(len(predictions) // 2).all()
        assert support.groupby("model_name")["support"].sum().eq(len(predictions) // 2).all()
    assert set(pd.read_csv(out / "feasibility_sensitivity.csv")["label_delay_min"]) == {15, 30, 60}


def test_cli_blocks_sparse_segment_and_source_kind_mismatch(tmp_path):
    out = tmp_path / "blocked"
    result = cli(out, "SYN_LOS_SPARSE")
    assert result.returncode == 2
    status = json.loads((out / "run_status.json").read_text(encoding="utf-8"))
    assert {run["status"] for run in status["horizons"].values()} == {"BLOCKED"}
    assert not list(out.rglob("metrics.csv"))
    mismatch = cli(tmp_path / "wrong_kind", "SYN_LOS_A", "--data-kind", "retrospective")
    assert mismatch.returncode == 2 and "flags do not match" in mismatch.stderr
