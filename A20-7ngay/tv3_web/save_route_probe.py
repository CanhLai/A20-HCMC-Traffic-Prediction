"""Save a real VIETMAP route as a gitignored DK7.2 probe file."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from shared.route_adapter import MAX_SEGMENT_M, build_request
from tv3_web.vietmap_adapter import get_vietmap_payload
from tv3_web.vietmap_client import VietmapError, is_vietmap_configured

DEFAULT_ORIGIN = (10.79628438955497, 106.70592293472612)
DEFAULT_DESTINATION = (10.801891047584164, 106.70660958023404)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        nargs="?",
        choices=("motorcycle", "passenger"),
        default="motorcycle",
        help="Vehicle mode to fetch and save (motorcycle or passenger)",
    )
    args = parser.parse_args(argv)

    if not is_vietmap_configured():
        print("BLOCKED: Missing VIETMAP_API_KEY in environment or A20-7ngay/.env.", flush=True)
        print("No probe file was written.", flush=True)
        return 2

    try:
        payload = get_vietmap_payload(DEFAULT_ORIGIN, DEFAULT_DESTINATION, mode=args.mode)
        request = build_request(payload)
        max_len = max(float(e["length_m"]) for e in request["edges"].values())
        if max_len > MAX_SEGMENT_M:
            raise ValueError(f"Segmented edge exceeds {MAX_SEGMENT_M} m: {max_len}")
    except (VietmapError, ValueError, KeyError, TypeError) as exc:
        print(f"FAILED: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        return 1

    output = Path(__file__).with_name(f"route_probe_{args.mode}.json")
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("SAVED:", output)
    print("Schema:", payload["schema"])
    print("Source:", payload["source_name"])
    print("Source kind:", payload["source_kind"])
    print("Routes:", len(payload["routes"]))
    print("Mode:", payload["mode"])
    print(f"DK7.2 edges: {len(request['edges'])} (max_segment_m={max_len:.3f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
