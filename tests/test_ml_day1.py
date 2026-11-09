import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from src.evaluation.evaluate import evaluate_eta, mae_minutes
from src.features.eta import LOCAL_TZ, align_horizon, read_route_series, temporal_split
from src.models.historical_median import HistoricalMedian
from src.models.train import METRIC_COLUMNS, PREDICTION_COLUMNS, run_baseline

FIXTURE = Path(__file__).parent / "fixtures" / "route_timeseries_synthetic.csv"
CUTOFF = pd.Timestamp("2026-10-15T00:00:00", tz=LOCAL_TZ)


def test_median_and_fallback_order():
    train = pd.DataFrame({
        "route_id": ["R1", "R1", "R1", "R1", "R2"],
        "target_at": pd.DatetimeIndex([
            "2026-10-05 07:00", "2026-10-12 07:00", "2026-10-06 07:00",
            "2026-10-05 07:30", "2026-10-05 07:00",
        ], tz=LOCAL_TZ),
        "target_eta_min": [10, 14, 50, 60, 100],
    })
    forecast = pd.DataFrame({
        "route_id": ["R1", "R1", "R1", "R1", "UNKNOWN"],
        "target_at": pd.DatetimeIndex([
            "2026-10-19 07:00", "2026-10-20 07:00", "2026-10-21 07:00",
            "2026-10-19 10:00", "2026-10-19 07:00",
        ], tz=LOCAL_TZ),
        "target_eta_min": [999] * 5,
    })
    assert HistoricalMedian().fit(train).predict(forecast).tolist() == [12, 50, 14, 32, 50]


@pytest.mark.parametrize("horizon, expected_missing, expected_purged", [(30, 1, 1), (60, 2, 2)])
def test_exact_alignment_and_temporal_split(horizon, expected_missing, expected_purged):
    observations = read_route_series(FIXTURE)
    aligned, missing = align_horizon(observations.iloc[::-1], horizon)
    train, test, purged = temporal_split(aligned, CUTOFF)

    assert missing == expected_missing
    assert purged == expected_purged
    assert train["issued_at"].is_monotonic_increasing
    assert test["issued_at"].is_monotonic_increasing
    assert train["target_at"].max() < CUTOFF == test["issued_at"].min()
    assert (aligned["target_at"] - aligned["issued_at"]).eq(pd.Timedelta(minutes=horizon)).all()
    first_test = test.iloc[0]
    observed_at_target = observations.set_index("observed_at").loc[first_test["target_at"], "eta_proxy_min"]
    assert first_test["target_eta_min"] == observed_at_target


def test_missing_exact_target_drops_only_affected_rows():
    observations = read_route_series(FIXTURE).iloc[[0, 2, 3]].copy()
    aligned, missing = align_horizon(observations, 30)
    assert missing == 2
    assert aligned["issued_at"].tolist() == [observations.iloc[1]["observed_at"]]
    assert aligned["target_eta_min"].tolist() == [observations.iloc[2]["eta_proxy_min"]]


@pytest.mark.parametrize(("column", "value", "message"), [
    ("observed_at", "", "missing or invalid timestamp"),
    ("observed_at", "2026-10-01T00:00:00", "missing or invalid timestamp"),
    ("observed_at", "2026-10-01T00:00:00+00:00", "missing or invalid timestamp"),
    ("eta_proxy_min", "", "invalid positive minute"),
    ("eta_proxy_min", "inf", "invalid positive minute"),
    ("coverage_ratio", "0.8", "coverage_ratio=1"),
    ("label_source", "segment_speed_proxy", "Expected one label_source"),
])
def test_invalid_input_is_rejected(tmp_path, column, value, message):
    observations = pd.read_csv(FIXTURE, dtype=str).head(3)
    observations.loc[0, column] = value
    path = tmp_path / "observations.csv"
    observations.to_csv(path, index=False)
    with pytest.raises(ValueError, match=message):
        read_route_series(path)


def test_duplicate_keys_are_rejected(tmp_path):
    observations = pd.read_csv(FIXTURE, dtype=str).head(3)
    path = tmp_path / "observations.csv"
    pd.concat([observations, observations.iloc[[0]]]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="duplicate"):
        read_route_series(path)


def test_test_labels_cannot_affect_fitted_predictions():
    observations = read_route_series(FIXTURE)
    original, _, _ = run_baseline(observations, CUTOFF, 60, "route_eta_proxy")
    changed = observations.copy()
    changed.loc[changed["observed_at"] >= CUTOFF, "eta_proxy_min"] += 1000
    rerun, _, _ = run_baseline(changed, CUTOFF, 60, "route_eta_proxy")
    pd.testing.assert_series_equal(original["pred_eta_min"], rerun["pred_eta_min"])
    assert (rerun["actual_eta_min"] - original["actual_eta_min"]).round(6).eq(1000).all()


def test_mae_and_configurable_peak_window():
    predictions = pd.DataFrame({
        "target_at": pd.DatetimeIndex(
            ["2026-10-01 07:00", "2026-10-01 08:30", "2026-10-01 09:00"], tz=LOCAL_TZ
        ),
        "actual_eta_min": [10, 20, 30],
        "pred_eta_min": [8, 24, 42],
    })
    overall, peak = evaluate_eta(predictions)
    assert overall == {"metric_name": "MAE", "metric_value": 6.0, "unit": "minutes", "n_samples": 3}
    assert peak["metric_value"] == 3.0
    assert peak["n_samples"] == 2
    _, empty_peak = evaluate_eta(predictions, peak_windows=((0, 60),))
    assert empty_peak["metric_value"] is None and empty_peak["n_samples"] == 0


@pytest.mark.parametrize("bad_value", [None, float("inf"), -1, "invalid"])
def test_mae_rejects_invalid_minute_values(bad_value):
    with pytest.raises(ValueError, match="invalid minute"):
        mae_minutes(pd.Series([10]), pd.Series([bad_value]))


def test_mae_rejects_wrong_unit_and_misaligned_rows():
    values = pd.Series([10])
    with pytest.raises(ValueError, match="unit=minutes"):
        mae_minutes(values, values, unit="km/h")
    with pytest.raises(ValueError, match="matching indexes"):
        mae_minutes(values, pd.Series([10], index=[1]))


def test_baseline_cli_exports_only_marked_synthetic_outputs(tmp_path):
    output = tmp_path / "ml-run"
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "src.models.train", "--input", str(FIXTURE),
         "--cutoff", CUTOFF.isoformat(), "--horizons", "30", "60", "--output-dir", str(output)],
        check=True, capture_output=True, encoding="utf-8",
        cwd=FIXTURE.parents[2],
    )
    assert "SYNTHETIC TEST RESULT" in result.stdout
    assert {file.name for file in output.iterdir()} == {"synthetic_predictions.csv", "synthetic_metrics.csv"}
    predictions = pd.read_csv(output / "synthetic_predictions.csv")
    metrics = pd.read_csv(output / "synthetic_metrics.csv")
    assert list(predictions.columns) == PREDICTION_COLUMNS
    assert list(metrics.columns) == [*METRIC_COLUMNS, "result_status"]
    assert set(predictions["horizon_min"]) == {30, 60}
    assert predictions["target_at"].str.endswith("+07:00").all()
    assert predictions["pred_eta_min"].notna().all()
    assert predictions["label_source"].eq("SYNTHETIC_FIXTURE").all()
    assert metrics["metric_value"].ge(0).all()
    assert metrics["result_status"].eq("SYNTHETIC TEST RESULT").all()
