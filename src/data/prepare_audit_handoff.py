"""Export traceable REAL audit samples, without assuming units or LOS timezone.

Run from repo: py -X utf8 src/data/prepare_audit_handoff.py
Requires matplotlib for the EDA figure. Never modifies raw files.
"""

import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
LOCAL = timezone(timedelta(hours=7))
SELECTED = "69363"


def read(name):
    with (RAW / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No rows for {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def raw_slot(row):
    match = re.fullmatch(r"period_(\d{1,2})_(00|30)", row["period"])
    if not match or not 0 <= int(match[1]) <= 23:
        raise ValueError(f"Invalid period: {row['period']}")
    day = datetime.strptime(row["date"], "%Y-%m-%d")
    if day.weekday() != int(row["weekday"]):
        raise ValueError(f"weekday mismatch for {row['_id']}")
    return day + timedelta(hours=int(match[1]), minutes=int(match[2]))


def floor30(stamp):
    return stamp.replace(minute=stamp.minute // 30 * 30, second=0, microsecond=0)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    segments = read("segments.csv")
    metadata = {r["_id"]: r for r in segments}
    if len(metadata) != len(segments):
        raise ValueError("Duplicate segment metadata ID")
    status = read("segment_status.csv")
    train = read("train.csv")
    status_bins_utc, status_bins_local = set(), set()
    chosen, counts_daily = [], Counter()
    duplicate_keys = Counter()
    for row in status:
        stamp = datetime.fromisoformat(row["updated_at"])
        if stamp.utcoffset() is None:
            raise ValueError("Missing timestamp offset")
        velocity = float(row["velocity"])
        if not math.isfinite(velocity):
            raise ValueError("Nonfinite velocity")
        duplicate_keys[(row["segment_id"], stamp)] += 1
        status_bins_utc.add((row["segment_id"], floor30(stamp.astimezone(timezone.utc)).replace(tzinfo=None)))
        status_bins_local.add((row["segment_id"], floor30(stamp.astimezone(LOCAL)).replace(tzinfo=None)))
        if row["segment_id"] != SELECTED:
            continue
        local = stamp.astimezone(LOCAL)
        counts_daily[local.date()] += 1
        meta = metadata[SELECTED]
        flags = ["velocity_unit_unverified", "length_unit_unverified", "updated_at_semantics_unverified"]
        if velocity <= 0:
            flags.append("nonpositive_velocity")
        chosen.append({
            "source_row_id": row["_id"], "segment_id": SELECTED,
            "source_updated_at": row["updated_at"], "updated_at_local": local.isoformat(),
            "velocity_raw": row["velocity"], "length_raw": meta["length"],
            "street_name": meta["street_name"], "start_node_id": meta["s_node_id"],
            "end_node_id": meta["e_node_id"], "source_file": "segment_status.csv",
            "metadata_source_file": "segments.csv", "data_origin": "REAL_SOURCE_EXTRACT",
            "data_quality_flag": ";".join(flags),
        })
    chosen.sort(key=lambda r: (r["updated_at_local"], r["source_row_id"]))
    if len({r["source_row_id"] for r in chosen}) != len(chosen):
        raise ValueError("Duplicate source row ID in sample")

    groups = defaultdict(list)
    label_counts = Counter()
    keys = set()
    utc_matches = local_matches = 0
    for row in train:
        slot = raw_slot(row)
        key = (row["segment_id"], slot)
        if key in keys:
            raise ValueError(f"Duplicate LOS key: {key}")
        keys.add(key)
        if row["LOS"] not in "ABCDEF" or len(row["LOS"]) != 1:
            raise ValueError(f"Unexpected LOS: {row['LOS']}")
        label_counts[row["LOS"]] += 1
        groups[row["segment_id"]].append((slot, row))
        utc_matches += key in status_bins_utc
        local_matches += key in status_bins_local
    ranking = []
    for segment_id, group in groups.items():
        slots = {t for t, _ in group}
        first, last = min(slots), max(slots)
        denominator = int((last - first).total_seconds() / 1800) + 1
        ranking.append({
            "segment_id": segment_id, "street_name": group[0][1]["street_name"],
            "rows": len(group), "days_source_calendar": len({t.date() for t in slots}),
            "first_slot_timezone_unverified": first.isoformat(),
            "last_slot_timezone_unverified": last.isoformat(),
            "pairs_30min": sum(t + timedelta(minutes=30) in slots for t in slots),
            "pairs_60min": sum(t + timedelta(minutes=60) in slots for t in slots),
            "occupied_bin_fraction": round(len(slots) / denominator, 6),
        })
    ranking.sort(key=lambda r: (-r["pairs_30min"], -r["rows"], r["segment_id"]))
    los_sample = []
    for _, row in sorted(groups[SELECTED], key=lambda item: item[0]):
        los_sample.append({
            "source_row_id": row["_id"], "segment_id": row["segment_id"],
            "date_raw": row["date"], "period_raw": row["period"],
            "weekday_raw": row["weekday"], "los": row["LOS"],
            "source_file": "train.csv", "data_origin": "REAL_SOURCE_EXTRACT",
            "data_quality_flag": "timezone_unverified;aggregation_semantics_unverified",
        })

    needed = {metadata[SELECTED][k] for k in ("s_node_id", "e_node_id")}
    nodes = {r["_id"]: r for r in read("nodes.csv") if r["_id"] in needed}
    if len(nodes) != len(needed):
        raise ValueError("Missing endpoint node")
    coords = {k: nodes[metadata[SELECTED][k]] for k in ("s_node_id", "e_node_id")}
    status_path = OUT / f"segment_{SELECTED}_status_audit_sample.csv"
    los_path = OUT / f"segment_{SELECTED}_los_audit_sample.csv"
    write_csv(status_path, chosen)
    write_csv(los_path, los_sample)
    write_csv(REPORTS / "los_candidates.csv", ranking[:20])

    # Preserve newer handoff files when rerunning the original Day 1 audit.
    manifest_paths = {*RAW.glob("*.csv"), status_path, los_path}
    manifest_file = REPORTS / "data_manifest.csv"
    if manifest_file.exists():
        with manifest_file.open(encoding="utf-8-sig", newline="") as handle:
            manifest_paths.update(ROOT / row["path"] for row in csv.DictReader(handle)
                                  if (ROOT / row["path"]).is_file())
    manifest = []
    for path in sorted(manifest_paths):
        with path.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        manifest.append({"path": path.relative_to(ROOT).as_posix(),
                         "bytes": path.stat().st_size,
                         "sha256": digest})
    write_csv(REPORTS / "data_manifest.csv", manifest)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    dates = [min(counts_daily) + timedelta(days=i)
             for i in range((max(counts_daily) - min(counts_daily)).days + 1)]
    axes[0].bar(dates, [counts_daily[d] for d in dates], color="#247BA0")
    axes[0].set_title(f"Raw status records per day — segment {SELECTED}")
    axes[0].set_ylabel("Number of records")
    axes[0].set_xlabel("Date in UTC+07:00 (updated_at)")
    axes[0].tick_params(axis="x", labelrotation=45)
    sample_labels = Counter(r["los"] for r in los_sample)
    axes[1].bar(list("ABCDEF"), [sample_labels[x] for x in "ABCDEF"], color="#E09F3E")
    axes[1].set_title(f"Source LOS labels — segment {SELECTED}")
    axes[1].set_ylabel("Number of source rows")
    axes[1].set_xlabel("LOS category (source labels preserved)")
    fig.suptitle("REAL historical data — audit only; no ETA labels or forecasts", fontsize=13)
    fig.tight_layout()
    figure = REPORTS / "figures" / "eda_candidate_69363.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=160)
    plt.close(fig)
    summary = {
        "selected_segment": SELECTED, "status_sample_rows": len(chosen),
        "los_sample_rows": len(los_sample), "los_total_rows": len(train),
        "los_segments": len(groups), "los_label_counts": dict(sorted(label_counts.items())),
        "status_duplicate_key_extra_rows": sum(n - 1 for n in duplicate_keys.values()),
        "los_rows_matching_utc_status_bin": utc_matches,
        "los_rows_matching_local_status_bin": local_matches,
        "timezone_note": "Bin matches are evidence of alignment, not source documentation of timezone.",
        "best_los_candidate_by_pairs": ranking[0], "selected_segment_endpoints": coords,
        "sample_los_counts": dict(sorted(sample_labels.items())),
        "gate": "BLOCKED_PENDING_SOURCE_VALIDATION",
    }
    decision_file = REPORTS / "data_gate_decision.json"
    if decision_file.exists():
        decision = json.loads(decision_file.read_text(encoding="utf-8"))
        summary.update({"gate": decision["gate"],
                        "current_gate_decision_file": "reports/data_gate_decision.json",
                        "sample_scope": "Day 1 raw audit samples retained unchanged; current schema in reports/schema_mapping.md",
                        "real_forecast_training_status": decision["real_forecast_training_status"]})
    (REPORTS / "audit_handoff_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("Wrote REAL audit samples, candidate ranking, manifest and EDA. No ETA labels.")


if __name__ == "__main__":
    main()
