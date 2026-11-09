"""Historical median using target calendar features available at issuance."""

import pandas as pd

from src.features.eta import FORECAST_COLUMNS, LOCAL_TZ


def _calendar_features(forecast: pd.DataFrame) -> pd.DataFrame:
    features = forecast.loc[:, FORECAST_COLUMNS].copy()
    local = features.pop("target_at").dt.tz_convert(LOCAL_TZ)
    return features.assign(weekday=local.dt.dayofweek, slot=local.dt.hour * 2 + local.dt.minute // 30)


class HistoricalMedian:
    """Fit a separate baseline per horizon on a temporal training partition."""

    def fit(self, train: pd.DataFrame) -> "HistoricalMedian":
        if train.empty:
            raise ValueError("Historical median requires training rows")
        features = _calendar_features(train).assign(eta=train["target_eta_min"])
        self._by_weekday_slot = features.groupby(["route_id", "weekday", "slot"])["eta"].median().to_dict()
        self._by_slot = features.groupby(["route_id", "slot"])["eta"].median().to_dict()
        self._by_route = features.groupby("route_id")["eta"].median().to_dict()
        self._global = float(features["eta"].median())
        return self

    def predict(self, forecast: pd.DataFrame) -> pd.Series:
        if not hasattr(self, "_global"):
            raise ValueError("Fit the historical median before predicting")

        # The fallback uses only statistics learned from the training partition.
        values = []
        for route, weekday, slot in _calendar_features(forecast).itertuples(index=False, name=None):
            route_median = self._by_route.get(route, self._global)
            slot_median = self._by_slot.get((route, slot), route_median)
            values.append(self._by_weekday_slot.get((route, weekday, slot), slot_median))
        return pd.Series(values, index=forecast.index, dtype=float, name="pred_eta_min")
