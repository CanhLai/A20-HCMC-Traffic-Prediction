"""CPU XGBoost for ETA using only information known at issuance."""

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor

from src.features.eta import LOCAL_TZ


def calendar_features(forecast: pd.DataFrame) -> pd.DataFrame:
    """Create a fixed feature set from the route and planned target time."""
    local = forecast["target_at"].dt.tz_convert(LOCAL_TZ)
    weekday = local.dt.dayofweek
    return pd.DataFrame({
        "route_id": forecast["route_id"],
        "slot": local.dt.hour * 2 + local.dt.minute // 30,
        "weekday": weekday,
        "is_weekend": weekday.ge(5).astype(int),
    }, index=forecast.index)


class XGBoostETA:
    """Fit one small model per horizon, encoding routes from train only."""

    def __init__(self) -> None:
        encoder = ColumnTransformer(
            [("route", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["route_id"])],
            remainder="passthrough",
        )
        self.pipeline = Pipeline([
            ("encode", encoder),
            ("regressor", XGBRegressor(
                objective="reg:squarederror",
                device="cpu",
                tree_method="hist",
                n_estimators=100,
                max_depth=3,
                learning_rate=0.08,
                n_jobs=2,
                random_state=42,
            )),
        ])

    def fit(self, train: pd.DataFrame) -> "XGBoostETA":
        self.pipeline.fit(calendar_features(train), train["target_eta_min"])
        return self

    def predict(self, forecast: pd.DataFrame) -> pd.Series:
        values = self.pipeline.predict(calendar_features(forecast))
        return pd.Series(values, index=forecast.index, dtype=float, name="pred_eta_min").clip(lower=0)
