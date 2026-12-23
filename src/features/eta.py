"""Validate the route series and align exact forecast horizons."""

from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

LOCAL_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
SYNTHETIC_SOURCE = "SYNTHETIC_FIXTURE"
ROUTE_COLUMNS = (
    "route_id", "observed_at", "eta_proxy_min", "label_source", "coverage_ratio"
)
FORECAST_COLUMNS = ["route_id", "target_at"]
LOCAL_ISO = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,9})?)?\+07:00"


def parse_local_time(values: pd.Series, name: str) -> pd.Series:
    """Require the contract's explicit local offset before parsing."""
    valid_format = values.astype("string").str.fullmatch(LOCAL_ISO, na=False)
    parsed = pd.to_datetime(values.where(valid_format), format="ISO8601", utc=True, errors="coerce")
    if parsed.isna().any():
        raise ValueError(f"{name}: {parsed.isna().sum()} missing or invalid timestamp(s); expected ISO 8601 +07:00")
    return parsed.dt.tz_convert(LOCAL_TZ)


def read_route_series(path: Path) -> pd.DataFrame:
    """Read one label source with complete route coverage."""
    series = pd.read_csv(path, dtype="string", keep_default_na=False)
    missing_columns = set(ROUTE_COLUMNS) - set(series.columns)
    if missing_columns:
        raise ValueError(f"Missing route-series columns: {', '.join(sorted(missing_columns))}")
    if series.empty:
        raise ValueError("Route series is empty")

    series = series.loc[:, list(ROUTE_COLUMNS)].copy()
    route_ids = series["route_id"]
    if (route_ids.eq("") | route_ids.ne(route_ids.str.strip())).any():
        raise ValueError("route_id must be nonempty and have no surrounding whitespace")
    series["observed_at"] = parse_local_time(series["observed_at"], "observed_at")
    duplicates = series.duplicated(["route_id", "observed_at"], keep=False)
    if duplicates.any():
        raise ValueError(f"{duplicates.sum()} rows have duplicate (route_id, observed_at) keys")

    eta = pd.to_numeric(series["eta_proxy_min"], errors="coerce").astype(float)
    invalid_eta = ~np.isfinite(eta) | (eta <= 0)
    if invalid_eta.any():
        raise ValueError(f"eta_proxy_min: {invalid_eta.sum()} missing or invalid positive minute value(s)")
    series["eta_proxy_min"] = eta

    coverage = pd.to_numeric(series["coverage_ratio"], errors="coerce")
    if not coverage.eq(1).fillna(False).all():
        raise ValueError("Every ETA proxy label requires coverage_ratio=1")

    sources = series["label_source"].unique()
    if len(sources) != 1 or sources[0] not in {"segment_speed_proxy", SYNTHETIC_SOURCE}:
        raise ValueError("Expected one label_source: segment_speed_proxy or SYNTHETIC_FIXTURE")
    return series.sort_values(["observed_at", "route_id"]).reset_index(drop=True)


def align_horizon(series: pd.DataFrame, horizon_min: int) -> tuple[pd.DataFrame, int]:
    """Join a label at the exact target instant on the same route."""
    if horizon_min <= 0:
        raise ValueError("horizon_min must be positive")

    forecast = series[["route_id", "observed_at"]].rename(columns={"observed_at": "issued_at"})
    forecast = forecast.assign(
        target_at=forecast["issued_at"] + pd.Timedelta(minutes=horizon_min),
        horizon_min=horizon_min,
    )
    labels = series[["route_id", "observed_at", "eta_proxy_min"]].rename(
        columns={"observed_at": "target_at", "eta_proxy_min": "target_eta_min"}
    )
    aligned = forecast.merge(labels, on=["route_id", "target_at"], how="inner", validate="one_to_one")
    return aligned, len(forecast) - len(aligned)


def temporal_split(
    aligned: pd.DataFrame, cutoff: pd.Timestamp, *, label_delay_min: int = 0
) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Keep only labels available strictly before the test cutoff."""
    if pd.isna(cutoff) or cutoff.tzinfo is None:
        raise ValueError("cutoff must be a timezone-aware timestamp")
    if label_delay_min < 0:
        raise ValueError("label_delay_min must be nonnegative")
    ordered = aligned.sort_values(["issued_at", "route_id"])
    before_cutoff = ordered["issued_at"] < cutoff
    label_available_at = ordered["target_at"] + pd.Timedelta(minutes=label_delay_min)
    train = ordered.loc[before_cutoff & (label_available_at < cutoff)].copy()
    test = ordered.loc[~before_cutoff].copy()
    if train.empty or test.empty:
        raise ValueError("Temporal split has an empty train or test set; check cutoff and horizon coverage")
    return train, test, int(before_cutoff.sum()) - len(train)
