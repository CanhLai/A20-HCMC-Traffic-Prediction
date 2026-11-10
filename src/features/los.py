"""Validate Gate C observations and construct retrospective LOS samples."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.features.eta import parse_local_time

LABELS = tuple("ABCDEF")
OBS_COLUMNS = [
    "segment_id", "observed_at", "speed_kmh", "segment_length_km",
    "los", "source_file", "data_quality_flag",
]
HORIZONS = (30, 60)
PARTITIONS = ("train", "validation", "test")
SCREEN_FLAGS = {"invalid", "has_report_outside_reference_5_80"}
SYNTHETIC_FLAG = "synthetic_fixture"


def read_observations(path: Path) -> pd.DataFrame:
    """Read the shared segment schema without interpreting LOS as minutes."""
    data = pd.read_csv(path, dtype="string", keep_default_na=False)
    missing = set(OBS_COLUMNS) - set(data)
    if missing:
        raise ValueError(f"Missing LOS columns: {', '.join(sorted(missing))}")
    if data.empty:
        raise ValueError("LOS observations are empty")
    data = data[OBS_COLUMNS].copy()
    for name in ("segment_id", "source_file", "data_quality_flag"):
        if data[name].str.strip().eq("").any():
            raise ValueError(f"Missing {name}")
    if data["segment_id"].ne(data["segment_id"].str.strip()).any():
        raise ValueError("segment_id contains surrounding whitespace")

    data["observed_at"] = parse_local_time(data["observed_at"], "observed_at")
    if not data["observed_at"].eq(data["observed_at"].dt.floor("30min")).all():
        raise ValueError("LOS observed_at must be a 30-minute window end")
    if data.duplicated(["segment_id", "observed_at"]).any():
        raise ValueError("Duplicate (segment_id, observed_at) key")
    if not data["los"].isin(LABELS).all():
        raise ValueError("LOS must be one of A–F")
    for name in ("speed_kmh", "segment_length_km"):
        present = data[name].ne("")
        numeric = pd.to_numeric(data.loc[present, name], errors="coerce").astype(float)
        invalid_range = numeric.lt(0) if name == "speed_kmh" else numeric.le(0)
        if (~np.isfinite(numeric) | invalid_range).any():
            raise ValueError(f"Invalid optional {name}")
    return data.sort_values(["segment_id", "observed_at"]).reset_index(drop=True)


def flag_present(flags: pd.Series, names: set[str]) -> pd.Series:
    return flags.str.split(";").map(lambda values: not names.isdisjoint(values))


def align_los(data: pd.DataFrame, horizon_min: int) -> pd.DataFrame:
    """Join an exact target window on the same segment; no forward fill."""
    if horizon_min not in HORIZONS:
        raise ValueError("LOS horizon must be 30 or 60 minutes")
    keys = data[["segment_id", "observed_at"]].assign(
        reference_flag=flag_present(data["data_quality_flag"], SCREEN_FLAGS)
    )
    issued = keys.rename(columns={"observed_at": "issued_at", "reference_flag": "issue_flag"})
    issued["target_at"] = issued["issued_at"] + pd.Timedelta(minutes=horizon_min)
    targets = keys.rename(columns={"observed_at": "target_at", "reference_flag": "target_flag"})
    targets["target_los"] = data["los"]
    pairs = issued.merge(targets, on=["segment_id", "target_at"], validate="one_to_one")
    return pairs.assign(reference_clean=~(pairs.pop("issue_flag") | pairs.pop("target_flag")))


def temporal_partitions(
    pairs: pd.DataFrame, validation_start: pd.Timestamp, test_start: pd.Timestamp,
    *, label_delay_min: int,
) -> pd.DataFrame:
    """Use a shared calendar cutoff and purge labels not yet available at boundaries."""
    if not (validation_start.tzinfo and test_start.tzinfo and validation_start < test_start):
        raise ValueError("Timezone-aware validation_start must precede test_start")
    if label_delay_min <= 0:
        raise ValueError("Declare a positive assumed label delay in minutes")
    issued = pairs["issued_at"]
    available = pairs["target_at"] + pd.Timedelta(minutes=label_delay_min)
    split = np.select(
        [
            (issued < validation_start) & (available < validation_start),
            (issued >= validation_start) & (issued < test_start) & (available < test_start),
            issued >= test_start,
        ],
        PARTITIONS,
        default="purged",
    )
    return pairs.assign(label_available_at=available, split=split)


def _class_counts(labels: pd.Series) -> str:
    counts = labels.value_counts().reindex(LABELS, fill_value=0)
    return json.dumps({label: int(count) for label, count in counts.items()})


def segment_inventory(data: pd.DataFrame) -> pd.DataFrame:
    inventory = data.assign(day=data["observed_at"].dt.date).groupby("segment_id").agg(
        windows=("observed_at", "size"),
        days=("day", "nunique"),
        label_counts=("los", _class_counts),
    )
    ordered = data.sort_values(["segment_id", "observed_at"])
    starts = ordered.groupby("segment_id")["observed_at"].diff().ne(pd.Timedelta(minutes=30))
    streaks = ordered.groupby([ordered["segment_id"], starts.cumsum()]).size()
    return inventory.assign(longest_30min_streak=streaks.groupby(level=0).max())


def feasibility(
    inventory: pd.DataFrame, tagged: pd.DataFrame, *, horizon_min: int, label_delay_min: int,
) -> pd.DataFrame:
    """Audit all segments with and without quality screening, including empty splits."""
    tables = []
    for policy, subset in (("all", tagged), ("reference_clean", tagged.loc[tagged["reference_clean"]])):
        table = inventory.copy()
        table["exact_pairs"] = tagged.groupby("segment_id").size().reindex(table.index, fill_value=0)
        table["pairs_after_quality"] = subset.groupby("segment_id").size().reindex(table.index, fill_value=0)
        for split in (*PARTITIONS, "purged"):
            group = subset.loc[subset["split"] == split].groupby("segment_id")["target_los"]
            table[f"n_{split}"] = group.size().reindex(table.index, fill_value=0)
            if split in PARTITIONS:
                table[f"{split}_classes"] = group.nunique().reindex(table.index, fill_value=0)
                table[f"{split}_label_counts"] = group.agg(_class_counts).reindex(
                    table.index, fill_value=_class_counts(pd.Series(dtype="string"))
                )
        # Order by development evidence only; test counts are diagnostic.
        table["development_min"] = table[["n_train", "n_validation"]].min(axis=1)
        table = table.sort_values(
            ["train_classes", "development_min", "longest_30min_streak", "n_train"],
            ascending=False, kind="stable",
        )
        tables.append(table.assign(
            horizon_min=horizon_min, label_delay_min=label_delay_min, quality_policy=policy,
            rank=range(1, len(table) + 1),
        ).reset_index())
    return pd.concat(tables, ignore_index=True)
