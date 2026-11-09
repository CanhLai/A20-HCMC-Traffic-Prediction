"""Rank raw segment candidates; 30-minute bins are coverage diagnostics only.

No interpolation, speed conversion, ETA labels or ML-ready data are produced.
Times are converted from the explicit source offset to UTC+07:00.
"""

import csv
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[2]
LOCAL = timezone(timedelta(hours=7))


def read_rows(name):
    with (ROOT / "data" / "raw" / name).open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def summarize(segment_id, rows, metadata):
    stamp_set = {stamp for stamp, _ in rows}
    stamps = sorted(stamp_set)
    days = sorted({stamp.date() for stamp in stamps})
    bins = {stamp.replace(minute=stamp.minute // 30 * 30, second=0, microsecond=0)
            for stamp in stamps}
    window_bins = int((max(bins) - min(bins)).total_seconds() / 1800) + 1
    gaps = [(b - a).total_seconds() / 60 for a, b in zip(stamps, stamps[1:])]
    run = longest = 1
    for a, b in zip(days, days[1:]):
        run = run + 1 if (b - a).days == 1 else 1
        longest = max(longest, run)
    meta = metadata.get(segment_id, {})
    return {
        "segment_id": segment_id,
        "metadata_found": bool(meta),
        "street_name": meta.get("street_name", ""),
        "start_node_id": meta.get("s_node_id", ""),
        "end_node_id": meta.get("e_node_id", ""),
        "length_raw_unit_unverified": meta.get("length", ""),
        "rows": len(rows),
        "unique_timestamps": len(stamps),
        "duplicate_timestamp_rows": len(rows) - len(stamps),
        "first_at_local": stamps[0].isoformat(),
        "last_at_local": stamps[-1].isoformat(),
        "days_with_records_local": len(days),
        "longest_consecutive_days": longest,
        "median_gap_minutes": round(median(gaps), 4) if gaps else "",
        "max_gap_hours": round(max(gaps) / 60, 4) if gaps else "",
        "occupied_30min_bins": len(bins),
        "window_30min_bins": window_bins,
        "occupied_bin_fraction": round(len(bins) / window_bins, 6),
        "pairs_of_occupied_bins_30min_apart": sum(b + timedelta(minutes=30) in bins for b in bins),
        "exact_timestamp_pairs_30min_apart": sum(t + timedelta(minutes=30) in stamp_set for t in stamps),
        "zero_velocity_rows": sum(v == 0 for _, v in rows),
        "negative_velocity_rows": sum(v < 0 for _, v in rows),
        "velocity_raw_min": min(v for _, v in rows),
        "velocity_raw_max": max(v for _, v in rows),
    }


def main():
    metadata = {}
    for row in read_rows("segments.csv"):
        if row["_id"] in metadata:
            raise ValueError(f"Duplicate segments._id: {row['_id']}")
        metadata[row["_id"]] = row
    groups = defaultdict(list)
    for row in read_rows("segment_status.csv"):
        stamp = datetime.fromisoformat(row["updated_at"])
        if stamp.utcoffset() is None:
            raise ValueError("Timestamp has no source offset")
        groups[row["segment_id"]].append((stamp.astimezone(LOCAL), float(row["velocity"])))
    ranked = sorted(groups, key=lambda key: (-len({t for t, _ in groups[key]}), key))[:20]
    candidates = [summarize(key, groups[key], metadata) for key in ranked]
    target = ROOT / "reports" / "segment_candidates.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(candidates[0]))
        writer.writeheader()
        writer.writerows(candidates)
    print("Candidates ranked by unique timestamps, not suitability for forecasting.")
    print("Coverage includes all raw velocities; occupied bins are NOT valid ETA labels.")
    print("SEGMENT | STREET | ROWS | LOCAL DAYS | 30-MIN BINS | COVERAGE | EXACT 30-MIN PAIRS")
    for row in candidates[:10]:
        print(row["segment_id"], row["street_name"], row["rows"],
              row["days_with_records_local"], row["occupied_30min_bins"],
              row["occupied_bin_fraction"], row["exact_timestamp_pairs_30min_apart"], sep=" | ")
    print("Output:", target)


if __name__ == "__main__":
    main()
