"""Fetch public source evidence; never execute downloaded code or modify raw CSVs."""

import hashlib
import io
import json
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "source_evidence"
DATASET = "thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam"
COMMIT = "1e1e24f9a158d60595c439efc5fe7367f175d7a0"


def get(url):
    with urllib.request.urlopen(url, timeout=45) as response:
        return response.read()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    view_url = f"https://www.kaggle.com/api/v1/datasets/view/{DATASET}"
    metadata = json.loads(get(view_url))
    evidence = {
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_url": f"https://www.kaggle.com/datasets/{DATASET}",
        "metadata_url": view_url,
        "license": metadata["licenseName"],
        "current_version": metadata["currentVersionNumber"],
        "version_notes": [{k: v[k] for k in ("versionNumber", "creationDate", "versionNotes")}
                          for v in metadata["versions"]],
        "historical_files": [], "bktraffic_reference": [],
        "reference_limit": "Public BKTraffic snapshot; not proven to be the exact deployed code that generated the 2021 export.",
    }
    for name in ("columns_description.csv", "segment_reports.csv", "segments.csv"):
        url = f"https://www.kaggle.com/api/v1/datasets/download/{DATASET}/{name}?datasetVersionNumber=3"
        data = get(url)
        if data[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                data = archive.read(name)
        if data.lstrip().startswith(b"<"):
            raise ValueError(f"Expected CSV, received HTML: {name}")
        item = {"name": name, "url": url, "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest()}
        if name == "columns_description.csv":
            (OUT / "columns_description_v3.csv").write_bytes(data)
        else:
            local_name = "segment_status.csv" if name == "segment_reports.csv" else name
            local = (ROOT / "data" / "raw" / local_name).read_bytes()
            item.update({"local_file": f"data/raw/{local_name}",
                         "local_sha256": hashlib.sha256(local).hexdigest(),
                         "byte_identical": data == local})
            if data != local:
                raise ValueError(f"Historical file no longer matches local {local_name}")
        evidence["historical_files"].append(item)
    for path in ("src/state.js", "src/modules/map/models/segment.js",
                 "src/modules/map/services/segment.js", "src/modules/report/models/segment-report.js",
                 "src/modules/traffic-status/traffic-status.service.js", "src/core/utils.js"):
        url = f"https://raw.githubusercontent.com/duyhung311/bk-traffic-server/{COMMIT}/{path}"
        data = get(url)
        evidence["bktraffic_reference"].append({
            "path": path, "commit": COMMIT, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "download_url": url,
            "browse_url": f"https://github.com/duyhung311/bk-traffic-server/blob/{COMMIT}/{path}",
        })
    target = OUT / "source_verification.json"
    target.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Verified historical bytes against local raw; saved", target)


if __name__ == "__main__":
    main()
