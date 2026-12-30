"""Check VIETMAP Route API v4 connectivity for motorcycle and/or passenger."""

from __future__ import annotations

import argparse
import sys

from shared.route_adapter import MAX_SEGMENT_M, build_request
from tv3_web.vietmap_adapter import MODE_TO_VIETMAP_VEHICLE, get_vietmap_payload
from tv3_web.vietmap_client import VietmapError, is_vietmap_configured

DEFAULT_ORIGIN = (10.79628438955497, 106.70592293472612)
DEFAULT_DESTINATION = (10.801891047584164, 106.70660958023404)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode",
        choices=("motorcycle", "passenger", "both"),
        default="both",
        help="Vehicle mode to probe (default: both)",
    )
    args = parser.parse_args(argv)

    if not is_vietmap_configured():
        print("BLOCKED: Missing VIETMAP_API_KEY in environment or A20-7ngay/.env.", flush=True)
        print("No API request was sent and no probe file was created.", flush=True)
        return 2

    modes = ("motorcycle", "passenger") if args.mode == "both" else (args.mode,)
    failed = False
    for mode in modes:
        vehicle = MODE_TO_VIETMAP_VEHICLE[mode]
        print(f"Probing VIETMAP ({mode} -> vehicle={vehicle})...", flush=True)
        try:
            payload = get_vietmap_payload(DEFAULT_ORIGIN, DEFAULT_DESTINATION, mode=mode)
            request = build_request(payload)
            route = payload["routes"][0]
            coords = route["geometry"]["coordinates"]
            max_len = max(float(e["length_m"]) for e in request["edges"].values())
            if max_len > MAX_SEGMENT_M:
                raise ValueError(f"Edge exceeds {MAX_SEGMENT_M} m: {max_len}")
            print(f"  STATUS: PASS (source_kind={payload['source_kind']}, access_verified=False)")
            print(f"  distance_m: {route.get('distance_m')}")
            print(f"  coordinate_count: {len(coords)}")
            print(f"  first_lon_lat: {coords[0]}")
            print(f"  last_lon_lat: {coords[-1]}")
            print(f"  dk72_edges: {len(request['edges'])} (max_segment_m={max_len:.3f})")
        except (VietmapError, KeyError, TypeError, ValueError) as exc:
            failed = True
            print(f"  STATUS: FAILED ({type(exc).__name__}: {exc})", flush=True)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
