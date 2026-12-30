"""Create deterministic Phase 02 EDA artifacts from a generated dataset."""
import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

from tv1_data.generate import digest, save_json


def read_rows(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def summarize(folder):
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    development = folder / "development.csv"
    if digest(development) != manifest["sha256"]["development.csv"]:
        raise ValueError("Development checksum mismatch")
    rows = read_rows(development)
    if not rows:
        raise ValueError("Empty development dataset")
    groups = defaultdict(list)
    for row in rows:
        if row["split"] not in {"train", "val", "cal"}:
            raise ValueError("Unexpected split in development")
        groups[(row["split"], row["mode"], int(row["entered_at"][11:13]))].append(row)
    summary = []
    for (split, mode, hour), values in sorted(groups.items()):
        travel = [float(r["travel_s"]) for r in values]
        heavy = [float(r["heavy_s"]) for r in values]
        summary.append({
            "split": split, "mode": mode, "hour": hour, "rows": len(values),
            "travel_mean_s": round(statistics.fmean(travel), 6),
            "travel_p95_s": round(sorted(travel)[max(0, int(.95 * len(travel)) - 1)], 6),
            "heavy_mean_s": round(statistics.fmean(heavy), 6),
            "heavy_nonzero_pct": round(100 * sum(v > 0 for v in heavy) / len(heavy), 4),
        })
    out = folder / "eda_hourly.csv"
    fields = list(summary[0]) if summary else ["split", "mode", "hour", "rows"]
    with out.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    report = {
        "status": "PASS_SYNTHETIC_EDA",
        "source": manifest["source"],
        "feature_profile": manifest["feature_profile"],
        "included_splits": ["train", "val", "cal"],
        "excluded_splits": ["test_time", "test_area", "stress"],
        "rows": sum(r["rows"] for r in summary),
        "groups": len(summary),
        "artifacts": {"eda_hourly.csv": digest(out)},
        "interpretation": "Synthetic simulator coverage and label distribution only; no observed HCMC traffic claim.",
    }
    save_json(folder / "eda_summary.json", report)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.folder), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
