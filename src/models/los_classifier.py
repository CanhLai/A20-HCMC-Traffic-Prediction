"""Calendar-only LOS models and multiclass diagnostics."""

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

from src.features.eta import LOCAL_TZ
from src.features.los import LABELS

FEATURE_INPUT = ["segment_id", "target_at"]


def calendar_features(forecasts: pd.DataFrame) -> pd.DataFrame:
    target = forecasts["target_at"].dt.tz_convert(LOCAL_TZ)
    weekday = target.dt.dayofweek
    return pd.DataFrame({
        "segment_id": forecasts["segment_id"],
        "slot": target.dt.hour * 2 + target.dt.minute // 30,
        "weekday": weekday,
        "is_weekend": weekday.ge(5).astype(int),
    }, index=forecasts.index)


class LOSClassifier:
    """Map only classes seen in train to contiguous XGBoost class IDs."""

    def __init__(self) -> None:
        encode = ColumnTransformer(
            [("segment", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["segment_id"])],
            remainder="passthrough",
        )
        self.pipeline = Pipeline([
            ("encode", encode),
            ("classifier", XGBClassifier(
                device="cpu", tree_method="hist", n_estimators=100, max_depth=3,
                learning_rate=0.08, random_state=42, n_jobs=2,
            )),
        ])

    def fit(self, train: pd.DataFrame) -> "LOSClassifier":
        self.classes = sorted(train["target_los"].unique())
        if len(self.classes) < 2:
            raise ValueError("LOS classification requires at least two training classes")
        encoded = train["target_los"].map({label: i for i, label in enumerate(self.classes)})
        self.pipeline.fit(calendar_features(train), encoded)
        return self

    def predict(self, forecasts: pd.DataFrame) -> pd.Series:
        classes = self.pipeline.predict(calendar_features(forecasts))
        return pd.Series([self.classes[i] for i in classes], index=forecasts.index)


def evaluate_classification(actual: pd.Series, predicted: pd.Series) -> tuple[dict, pd.DataFrame]:
    if actual.empty or not actual.index.equals(predicted.index):
        raise ValueError("Classification requires aligned, nonempty evaluation rows")
    if not actual.isin(LABELS).all() or not predicted.isin(LABELS).all():
        raise ValueError("Classification labels must be A–F")
    metrics = {
        "accuracy": accuracy_score(actual, predicted),
        "macro_F1": f1_score(actual, predicted, labels=LABELS, average="macro", zero_division=0),
    }
    matrix = pd.DataFrame(confusion_matrix(actual, predicted, labels=LABELS),
                          index=pd.Index(LABELS, name="actual_los"), columns=LABELS)
    return metrics, matrix
