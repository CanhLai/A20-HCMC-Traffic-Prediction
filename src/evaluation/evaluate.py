"""Evaluate minute-based ETA proxy predictions."""

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

from src.features.eta import LOCAL_TZ

DEFAULT_PEAK_WINDOWS = ((7 * 60, 9 * 60), (17 * 60, 19 * 60))


def mae_minutes(actual: pd.Series, predicted: pd.Series, *, unit: str = "minutes") -> dict:
    if unit != "minutes":
        raise ValueError("ETA MAE requires unit=minutes")
    if not actual.index.equals(predicted.index):
        raise ValueError("Actual and predicted samples must have matching indexes")

    observed = pd.to_numeric(actual, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
    estimated = pd.to_numeric(predicted, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
    for name, values in (("actual", observed), ("predicted", estimated)):
        invalid = ~np.isfinite(values) | (values < 0)
        if invalid.any():
            raise ValueError(f"{name}: {invalid.sum()} missing or invalid minute value(s)")
    return {
        "metric_value": float(mean_absolute_error(observed, estimated)) if len(observed) else None,
        "unit": unit,
        "n_samples": len(observed),
    }


def evaluate_eta(
    predictions: pd.DataFrame,
    peak_windows: tuple[tuple[int, int], ...] = DEFAULT_PEAK_WINDOWS,
) -> list[dict]:
    actual = predictions["actual_eta_min"]
    predicted = predictions["pred_eta_min"]
    overall = mae_minutes(actual, predicted)
    local = predictions["target_at"].dt.tz_convert(LOCAL_TZ)
    if local.isna().any():
        raise ValueError("target_at is required for peak-hour evaluation")
    local_minutes = local.dt.hour * 60 + local.dt.minute
    peak = pd.Series(False, index=predictions.index)
    for start, end in peak_windows:
        if not 0 <= start < end <= 1440:
            raise ValueError("Peak windows must be [start, end) in local minutes since midnight")
        peak |= local_minutes.ge(start) & local_minutes.lt(end)

    return [
        {"metric_name": "MAE", **overall},
        {"metric_name": "peak_hour_MAE", **mae_minutes(actual.loc[peak], predicted.loc[peak])},
    ]
