"""Inspect raw CSVs without modifying them or assuming speed/length units."""

import csv
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    paths = sorted((root / "data" / "raw").rglob("*.csv"))
    if not paths:
        raise SystemExit("No CSV files found in data/raw")

    for path in paths:
        print(f"\nFILE: {path.relative_to(root)} | bytes={path.stat().st_size}")
        missing = Counter()
        segments = defaultdict(list)
        dates = []
        invalid_times = 0
        speed_counts = Counter()
        count = 0
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            print("COLUMNS:", reader.fieldnames)
            for row in reader:
                count += 1
                missing.update(k for k, v in row.items() if v is None or not v.strip())
                if count <= 2:
                    print("SAMPLE:", row)
                if path.name == "segment_status.csv":
                    try:
                        stamp = datetime.fromisoformat(row["updated_at"])
                        segments[row["segment_id"]].append(stamp)
                    except (ValueError, TypeError):
                        invalid_times += 1
                    speed_counts[row["velocity"]] += 1
                if path.name == "train.csv" and row.get("date"):
                    dates.append(row["date"])
        print("ROWS:", count)
        print("MISSING (empty cells only):", dict(missing))
        if segments:
            stamps = [t for values in segments.values() for t in values]
            print("STATUS TIME RANGE:", min(stamps).isoformat(), max(stamps).isoformat())
            print("INVALID TIMESTAMPS:", invalid_times)
            print("SEGMENTS WITH VALID TIMESTAMPS:", len(segments))
            print("RAW VELOCITY COUNTS:", speed_counts.most_common())
            print("TOP SEGMENTS BY UNIQUE TIMESTAMP COUNT (UTC days):")
            ranked = sorted(segments.items(), key=lambda item: len(set(item[1])), reverse=True)
            for segment_id, values in ranked[:10]:
                times = sorted(set(values))
                print(segment_id, "rows=", len(values), "unique_times=", len(times),
                      "days=", len({t.date() for t in times}),
                      "first=", times[0].isoformat(), "last=", times[-1].isoformat())
        if dates:
            print("RAW DATE RANGE:", min(dates), max(dates), "unique_dates=", len(set(dates)))


if __name__ == "__main__":
    main()
