
"""Save a VIETMAP route as a DK7.2 probe fixture."""

import json
import sys
from pathlib import Path

from tv3_web.vietmap_adapter import get_vietmap_payload


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "motorcycle"

    if mode not in ("motorcycle", "passenger"):
        raise ValueError("Mode must be motorcycle or passenger")

    origin = (10.79628438955497, 106.70592293472612)
    destination = (10.801891047584164, 106.70660958023404)

    payload = get_vietmap_payload(
        origin,
        destination,
        mode=mode,
    )

    output = Path(__file__).with_name(
        f"route_probe_{mode}.json"
    )

    with output.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)

    print("SAVED:", output)
    print("Schema:", payload["schema"])
    print("Source:", payload["source_name"])
    print("Routes:", len(payload["routes"]))
    print("Mode:", payload["mode"])


if __name__ == "__main__":
    main()
