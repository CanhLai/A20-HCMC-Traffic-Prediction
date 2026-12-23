import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from src.features.eta import LOCAL_TZ, align_horizon, read_route_series, temporal_split
from src.models.train import METRIC_COLUMNS, MODEL_NAMES, PREDICTION_COLUMNS, run_models
from src.models.xgboost_regressor import XGBoostETA, calendar_features

FIXTURE = Path(__file__).parent / "fixtures" / "route_timeseries_synthetic.csv"
CUTOFF = pd.Timestamp("2026-10-15T00:00:00", tz=LOCAL_TZ)
MODE = "route_eta_proxy"


def test_xgboost_ignores_future_observations_and_fits_route_encoder_on_train():
    series = read_route_series(FIXTURE)
    aligned, _ = align_horizon(series, 30)
    train, test, _ = temporal_split(aligned, CUTOFF)
    model = XGBoostETA().fit(train)
    forecast = test.assign(route_id="UNSEEN_ROUTE")
    expected = model.predict(forecast)
    mutated = forecast.assign(target_eta_min=-1234, future_eta=1234, rolling_future=4321)
    assert calendar_features(mutated).columns.tolist() == ["route_id", "slot", "weekday", "is_weekend"]
    pd.testing.assert_series_equal(expected, model.predict(mutated))
    categories = model.pipeline.named_steps["encode"].named_transformers_["route"].categories_[0]
    assert categories.tolist() == ["R_SYNTHETIC"]


@pytest.mark.parametrize("horizon", [30, 60])
def test_both_models_share_holdout_and_ignore_test_labels(horizon):
    series = read_route_series(FIXTURE)
    original, metrics, counts = run_models(series, CUTOFF, horizon, MODE, MODEL_NAMES)
    keys = ["route_id", "issued_at", "target_at", "horizon_min", "actual_eta_min"]
    median, xgb = (original.loc[original["model_name"] == name, keys].reset_index(drop=True) for name in MODEL_NAMES)
    pd.testing.assert_frame_equal(median, xgb)
    assert len(median) == counts["test"]
    assert metrics.groupby("metric_name")["n_samples"].nunique().eq(1).all()

    changed = series.copy()
    changed.loc[changed["observed_at"] >= CUTOFF, "eta_proxy_min"] += 1000
    rerun, _, _ = run_models(changed, CUTOFF, horizon, MODE, MODEL_NAMES)
    pd.testing.assert_series_equal(original["pred_eta_min"], rerun["pred_eta_min"])
    assert (rerun["actual_eta_min"] - original["actual_eta_min"]).round(6).eq(1000).all()


def test_delay_removes_labels_at_cutoff_and_ignores_them_during_fit():
    series = read_route_series(FIXTURE)
    delay = pd.Timedelta(minutes=30)
    aligned, _ = align_horizon(series, 60)
    train, test, purged = temporal_split(aligned, CUTOFF, label_delay_min=30)
    assert (train["target_at"] + delay).max() < CUTOFF == test["issued_at"].min()
    assert purged == 3

    original, _, _ = run_models(series, CUTOFF, 60, MODE, MODEL_NAMES, label_delay_min=30)
    series.loc[series["observed_at"] + delay >= CUTOFF, "eta_proxy_min"] += 1000
    changed, _, _ = run_models(series, CUTOFF, 60, MODE, MODEL_NAMES, label_delay_min=30)
    pd.testing.assert_series_equal(original["pred_eta_min"], changed["pred_eta_min"])


def run_cli(path, output):
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "src.models.train", "--input", str(path),
         "--cutoff", CUTOFF.isoformat(), "--models", *MODEL_NAMES, "--horizons", "30", "60",
         "--output-dir", str(output)],
        cwd=FIXTURE.parents[2], capture_output=True, encoding="utf-8",
    )


def test_comparison_cli_exports_consistent_synthetic_artifacts(tmp_path):
    output = tmp_path / "comparison"
    result = run_cli(FIXTURE, output)
    assert result.returncode == 0, result.stderr
    predictions = pd.read_csv(output / "synthetic_predictions.csv")
    metrics = pd.read_csv(output / "synthetic_metrics.csv")
    assert list(predictions.columns) == PREDICTION_COLUMNS
    assert list(metrics.columns) == [*METRIC_COLUMNS, "result_status"]
    assert set(predictions["model_name"]) == set(MODEL_NAMES)
    assert set(predictions["horizon_min"]) == {30, 60}
    assert len(predictions) == 2 * (335 + 334)
    assert len(metrics) == 8
    assert predictions["label_source"].eq("SYNTHETIC_FIXTURE").all()
    assert metrics["result_status"].eq("SYNTHETIC — NOT FOR EVALUATION").all()
    assert metrics["unit"].eq("minutes").all()
    assert metrics["metric_value"].ge(0).all()


def test_cli_missing_file_and_unverified_label_delay_fail_before_export(tmp_path):
    output = tmp_path / "no-outputs"
    missing = run_cli(tmp_path / "missing.csv", output)
    assert missing.returncode != 0 and "missing.csv" in missing.stderr
    real_path = tmp_path / "route_timeseries.csv"
    series = pd.read_csv(FIXTURE).assign(label_source="segment_speed_proxy")
    series.to_csv(real_path, index=False)
    missing_delay = run_cli(real_path, output)
    assert missing_delay.returncode != 0 and "requires a verified --label-delay-min" in missing_delay.stderr
    assert not output.exists()
