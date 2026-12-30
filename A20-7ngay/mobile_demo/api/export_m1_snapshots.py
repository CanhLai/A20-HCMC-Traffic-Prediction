"""Generate verified Python mock snapshots for frontend Vitest parity tests."""
from __future__ import annotations

import json
import sys
from pathlib import Path

A20_ROOT = Path(__file__).resolve().parents[2]
if str(A20_ROOT) not in sys.path:
    sys.path.insert(0, str(A20_ROOT))

from mobile_demo.api.m1_fixture_service import compare_fixture  # noqa: E402

MODES = ("motorcycle", "passenger")
TIMESTAMPS = (
    "2026-12-21T16:45:00+07:00",
    "2026-12-21T17:00:00+07:00",
    "2026-12-21T23:50:00+07:00",
)

OUT_PATH = Path(__file__).resolve().parents[1] / "web" / "src" / "data" / "m1PythonSnapshots.json"


def main() -> None:
    snapshots: dict[str, dict] = {}
    for mode in MODES:
        for ts in TIMESTAMPS:
            key = f"{mode}|{ts}"
            data = compare_fixture(mode=mode, as_of=ts)
            # Keep deterministic key for snapshot file reproducibility.
            data["request_id"] = f"snapshot-{mode}-{ts}"
            snapshots[key] = data

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(snapshots, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE {len(snapshots)} snapshots to {OUT_PATH}")


if __name__ == "__main__":
    main()
