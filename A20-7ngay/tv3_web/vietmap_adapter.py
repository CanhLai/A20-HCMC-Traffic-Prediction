"""Convert VIETMAP Route API v4 output into provider-neutral DK7.2 probe payloads."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from shared.contract import MODES, VERSION, when
from shared.route_adapter import MAX_SEGMENT_M, build_request
from tv3_web.vietmap_client import get_route

MODE_TO_VIETMAP_VEHICLE: dict[str, str] = {
    "motorcycle": "motorcycle",
    "passenger": "car",
}
SOURCE_NAME = "VIETMAP Route API v4"
NETWORK_VERSION = "vietmap-route-v4-probe"
MAX_ROUTES = 3


def _validate_geojson_linestring(geometry: Any) -> list[list[float]]:
    if not isinstance(geometry, dict):
        raise ValueError("VIETMAP geometry is not GeoJSON")
    if geometry.get("type") != "LineString":
        raise ValueError("VIETMAP route must be a GeoJSON LineString")
    raw_coords = geometry.get("coordinates")
    if not isinstance(raw_coords, list) or len(raw_coords) < 2:
        raise ValueError("VIETMAP route has insufficient coordinates")
    coords: list[list[float]] = []
    for pt in raw_coords:
        if not isinstance(pt, (list, tuple)) or len(pt) != 2:
            raise ValueError("GeoJSON coordinate must be [lon, lat]")
        raw_lon, raw_lat = pt
        if isinstance(raw_lon, bool) or isinstance(raw_lat, bool):
            raise ValueError("GeoJSON coordinate must not be boolean")
        if not isinstance(raw_lon, (int, float)) or not isinstance(raw_lat, (int, float)):
            raise ValueError("GeoJSON coordinate must be numeric")
        lon, lat = float(raw_lon), float(raw_lat)
        if not (math.isfinite(lon) and math.isfinite(lat)):
            raise ValueError("GeoJSON coordinate must be finite")
        if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
            raise ValueError("GeoJSON coordinate out of range; expected [lon, lat]")
        coords.append([lon, lat])
    return coords


def _validate_distance_m(raw_distance: Any) -> float | None:
    if raw_distance is None:
        return None
    if isinstance(raw_distance, bool) or not isinstance(raw_distance, (int, float)):
        raise ValueError("VIETMAP distance_m must be numeric")
    dist = float(raw_distance)
    if not (math.isfinite(dist) and dist > 0):
        raise ValueError("VIETMAP distance_m must be positive and finite")
    return dist


def vietmap_response_to_payload(
    data: dict[str, Any],
    mode: str,
    as_of: str | None = None,
) -> dict[str, Any]:
    """Pure conversion from VIETMAP JSON response into a DK7.2 probe payload.

    Explicitly discards provider ETA (`path["time"]`) and keeps
    `source_kind="probe"` with `access_verified=False`.
    """
    if mode not in MODES:
        raise ValueError("Mode must be motorcycle or passenger")
    if not isinstance(data, dict) or data.get("code") != "OK":
        raise ValueError("VIETMAP response does not contain code OK")
    paths = data.get("paths")
    if not isinstance(paths, list) or len(paths) == 0:
        raise ValueError("VIETMAP response contains no route paths")

    if as_of is None:
        normalized_as_of = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(timespec="seconds")
    else:
        normalized_as_of = when(as_of).isoformat()

    routes: list[dict[str, Any]] = []
    for idx, path in enumerate(paths[:MAX_ROUTES]):
        if not isinstance(path, dict):
            raise ValueError("VIETMAP path entry must be an object")
        coords = _validate_geojson_linestring(path.get("points"))
        distance_m = _validate_distance_m(path.get("distance"))
        # NOTE: path.get("time") is intentionally discarded (never used as training label or ETA).
        route_entry: dict[str, Any] = {
            "route_id": f"R{idx}",
            "allowed_modes": [mode],
            "access_verified": False,
            "geometry": {
                "type": "LineString",
                "coordinates": coords,
            },
        }
        if distance_m is not None:
            route_entry["distance_m"] = distance_m
        routes.append(route_entry)

    return {
        "schema": VERSION,
        "source_kind": "probe",
        "source_name": SOURCE_NAME,
        "network_version": NETWORK_VERSION,
        "as_of": normalized_as_of,
        "mode": mode,
        "reference": "R0",
        "routes": routes,
    }


def get_vietmap_payload(
    origin: tuple[float, float],
    destination: tuple[float, float],
    mode: str,
    as_of: str | None = None,
) -> dict[str, Any]:
    """Fetch a live VIETMAP route for the exact mode and emit a DK7.2 probe payload."""
    if mode not in MODE_TO_VIETMAP_VEHICLE:
        raise ValueError("Mode must be motorcycle or passenger")
    vehicle = MODE_TO_VIETMAP_VEHICLE[mode]
    data = get_route(origin, destination, vehicle=vehicle)
    return vietmap_response_to_payload(data, mode=mode, as_of=as_of)


def build_vietmap_request(
    origin: tuple[float, float],
    destination: tuple[float, float],
    mode: str,
    as_of: str | None = None,
) -> dict[str, Any]:
    """Convert VIETMAP output into the validated DK7.2 AI request (<= 500 m segments)."""
    payload = get_vietmap_payload(origin, destination, mode=mode, as_of=as_of)
    request = build_request(payload)
    for edge in request["edges"].values():
        if not (0.0 < float(edge["length_m"]) <= MAX_SEGMENT_M):
            raise ValueError(f"Segmented edge exceeds {MAX_SEGMENT_M} m")
    return request
