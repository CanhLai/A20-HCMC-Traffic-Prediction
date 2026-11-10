"""Validate period alignment, report values and geometry; export Gate C LOS.

No speed targets, ETA labels, imputation, train/test choice or metric fitting.
The export uses source LOS as categorical labels, with provenance/quality flags.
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
UTC = timezone.utc
LOCAL = timezone(timedelta(hours=7))
STEP = timedelta(minutes=30)
HEADER = ["segment_id", "observed_at", "speed_kmh", "segment_length_km", "los", "source_file", "data_quality_flag"]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, header=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=header or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def slot_start_utc(day, period):
    match = re.fullmatch(r"period_(\d{1,2})_(00|30)", period)
    if not match or int(match[1]) > 23:
        raise ValueError(f"Invalid period {period}")
    return datetime.strptime(day, "%Y-%m-%d").replace(
        hour=int(match[1]), minute=int(match[2]), tzinfo=UTC)


def bin_start(stamp):
    return stamp.replace(minute=stamp.minute // 30 * 30, second=0, microsecond=0)


def label_end_local(day, period):
    return (slot_start_utc(day, period) + STEP).astimezone(LOCAL)


def distance_m(a, b):
    lat1, lat2 = math.radians(float(a["lat"])), math.radians(float(b["lat"]))
    dlat = lat2 - lat1
    dlon = math.radians(float(b["long"]) - float(a["long"]))
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(min(1, max(0, h))))


def main():
    raw = ROOT / "data" / "raw"
    reports = ROOT / "reports"
    evidence = json.loads((reports / "source_evidence" / "source_verification.json").read_text(encoding="utf-8"))
    for item in evidence["historical_files"]:
        if "local_file" in item:
            digest = hashlib.sha256((ROOT / item["local_file"]).read_bytes()).hexdigest()
            if not item["byte_identical"] or digest != item["local_sha256"]:
                raise ValueError("Raw changed since source validation")
    meta_rows = read_csv(raw / "segments.csv")
    meta = {r["_id"]: r for r in meta_rows}
    if len(meta) != len(meta_rows):
        raise ValueError("Duplicate segment metadata")
    statuses = read_csv(raw / "segment_status.csv")
    train = read_csv(raw / "train.csv")
    bins = defaultdict(list)
    hypotheses = {name: set() for name in ("UTC_start", "UTC_end", "UTC+07_start", "UTC+07_end")}
    values = defaultdict(list)
    for row in statuses:
        stamp = datetime.fromisoformat(row["updated_at"])
        if stamp.utcoffset() is None:
            raise ValueError("Missing offset")
        stamp = stamp.astimezone(UTC)
        velocity = float(row["velocity"])
        if not math.isfinite(velocity):
            raise ValueError("Nonfinite velocity")
        sid = row["segment_id"]
        bins[(sid, bin_start(stamp))].append(row)
        values[velocity].append(row)
        for zone_name, zone in (("UTC", UTC), ("UTC+07", LOCAL)):
            start = bin_start(stamp.astimezone(zone)).replace(tzinfo=None)
            hypotheses[zone_name + "_start"].add((sid, start))
            hypotheses[zone_name + "_end"].add((sid, start + STEP))

    output, lineage = [], []
    source_keys, output_keys = set(), set()
    by_segment = defaultdict(list)
    rows_outside_reference_range = 0
    invalid_length_rows = 0
    for row in train:
        sid = row["segment_id"]
        start = slot_start_utc(row["date"], row["period"])
        source_key = (sid, start.replace(tzinfo=None))
        if source_key in source_keys or row["LOS"] not in set("ABCDEF"):
            raise ValueError("Duplicate LOS key or invalid label")
        source_keys.add(source_key)
        if start.weekday() != int(row["weekday"]):
            raise ValueError("Weekday mismatch")
        underlying = bins.get((sid, start))
        if not underlying or sid not in meta:
            raise ValueError("LOS bin or metadata missing")
        length_m = float(meta[sid]["length"])
        valid_length = math.isfinite(length_m) and length_m > 0
        invalid_length_rows += not valid_length
        stamp = label_end_local(row["date"], row["period"])
        key = (sid, stamp)
        if key in output_keys:
            raise ValueError("Duplicate export key")
        output_keys.add(key)
        suspect = sum(not 5 <= float(r["velocity"]) <= 80 for r in underlying)
        rows_outside_reference_range += bool(suspect)
        flags = ["source_los", "reported_not_sensor_verified", "availability_unknown"]
        if not valid_length:
            flags.append("invalid_length")
        if suspect:
            flags.append("has_report_outside_reference_5_80")
        output.append(dict(zip(HEADER, [sid, stamp.isoformat(), "", f"{length_m / 1000:.9g}" if valid_length else "",
                                       row["LOS"], "train.csv", ";".join(flags)])))
        lineage.append({"source_row_id": row["_id"], "segment_id": sid,
                        "date_raw": row["date"], "period_raw": row["period"],
                        "bin_start_utc": start.isoformat(), "bin_end_local": stamp.isoformat(),
                        "source_status_rows": len(underlying), "outside_reference_5_80": suspect})
        by_segment[sid].append((stamp, row["LOS"], bool(suspect)))

    comparisons = [{"hypothesis": name, "matched_source_rows": len(source_keys & keys),
                    "source_rows": len(train), "hypothesis_unique_keys": len(keys),
                    "set_equal": source_keys == keys} for name, keys in hypotheses.items()]
    if source_keys != hypotheses["UTC_start"]:
        raise ValueError("Full UTC-start key equality failed; do not export timestamps")
    candidate_rows = []
    for sid, items in by_segment.items():
        times = {t for t, _, _ in items}
        reference_supported = {t for t, _, suspect in items if not suspect}
        labels = Counter(label for _, label, _ in items)
        candidate_rows.append({
            "segment_id": sid, "street_name": meta[sid]["street_name"], "rows": len(items),
            "pairs_30min": sum(t + STEP in times for t in times),
            "pairs_60min": sum(t + 2 * STEP in times for t in times),
            "pairs_30min_both_within_reference_range": sum(t + STEP in reference_supported for t in reference_supported),
            "bins_with_report_outside_reference_range": sum(s for _, _, s in items),
            "first_label_end_local": min(times).isoformat(), "last_label_end_local": max(times).isoformat(),
            "distinct_labels": len(labels), "label_counts": json.dumps(dict(sorted(labels.items()))),
        })
    candidate_rows.sort(key=lambda r: (-r["pairs_30min"], -r["rows"], r["segment_id"]))
    output.sort(key=lambda r: (r["observed_at"], r["segment_id"]))
    out = ROOT / "data" / "processed"
    write_csv(out / "segment_observations.csv", output, HEADER)
    write_csv(out / "los_source_lineage.csv", lineage)
    write_csv(reports / "period_hypothesis_checks.csv", comparisons)
    write_csv(reports / "los_gate_candidates.csv", candidate_rows[:20])
    value_audit = []
    for v in (0, 1, 197):
        rows = values[float(v)]
        value_audit.append({"velocity_raw": v, "rows": len(rows),
                            "segments": len({r["segment_id"] for r in rows}),
                            "utc_dates": len({r["updated_at"][:10] for r in rows}),
                            "selected_69363_rows": sum(r["segment_id"] == "69363" for r in rows)})
    write_csv(reports / "velocity_value_checks.csv", value_audit)
    needed = {meta["69363"][k] for k in ("s_node_id", "e_node_id")}
    nodes = {r["_id"]: r for r in read_csv(raw / "nodes.csv") if r["_id"] in needed}
    geometry = {"segment_id": "69363", "length_m": float(meta["69363"]["length"]),
                "endpoint_great_circle_m": distance_m(nodes[meta["69363"]["s_node_id"]], nodes[meta["69363"]["e_node_id"]])}
    selected_status = [r for r in statuses if r["segment_id"] == "69363"]
    summary = {
        "gate": "C", "mode": "segment_los", "readiness": "retrospective_source_label_prototype_only",
        "eta_proxy_approved": False, "speed_target_approved": False,
        "measurement_truth_verified": False, "source_release_latency_verified": False,
        "label_delay_min": None,
        "real_forecast_training_status": "BLOCKED_UNKNOWN_LABEL_DELAY_AND_LABEL_QUALITY",
        "source_velocity_unit": "km/h supported by BKTraffic reference code; exact historical deployment not proven",
        "period_interpretation": "UTC interval start; full key-set equality against raw Z timestamps",
        "observed_at": "UTC interval start + 30 minutes, converted to +07:00; label endpoint, not proven release time",
        "source_rows": len(train), "output_rows": len(output), "segments": len(by_segment),
        "rows_with_reference_range_flag": rows_outside_reference_range,
        "rows_with_invalid_length_blank_in_export": invalid_length_rows,
        "total_pairs_30min": sum(r["pairs_30min"] for r in candidate_rows),
        "total_pairs_60min": sum(r["pairs_60min"] for r in candidate_rows),
        "period_hypotheses": comparisons, "value_checks": value_audit, "geometry_check": geometry,
        "selected_69363": {"status_rows": len(selected_status),
                            "ones": sum(r["velocity"] == "1" for r in selected_status),
                            "rows_on_2020_12_06_utc": sum(r["updated_at"].startswith("2020-12-06") for r in selected_status)},
        "top_los_candidate": candidate_rows[0],
        "limitations": ["Source LOS labels preserved, aggregation and measurement reliability unverified",
                        "5-80 is a reference-code screening flag, not a universal physical or legal limit",
                        "Flagged bins retained; no automatic relabeling or imputation",
                        "Use calendar-only features for initial retrospective prototype; do not assume lag availability",
                        "Freeze temporal cutoff and quality policy before evaluation; very few pairs per fixed segment"],
    }
    (reports / "data_gate_decision.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest_path = reports / "data_manifest.csv"
    paths = {r["path"] for r in read_csv(manifest_path)}
    paths.update({"data/processed/segment_observations.csv", "data/processed/los_source_lineage.csv"})
    manifest = []
    for name in sorted(paths):
        path = ROOT / name
        with path.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        manifest.append({"path": name, "bytes": path.stat().st_size, "sha256": digest})
    write_csv(manifest_path, manifest)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
