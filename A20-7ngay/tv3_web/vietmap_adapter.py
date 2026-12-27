
"""Convert VIETMAP Route API output into the DK7.2 request."""

from datetime import datetime
from zoneinfo import ZoneInfo

from tv3_web.vietmap_client import get_route
from shared.route_adapter import build_request
from shared.contract import VERSION, MODES


def get_vietmap_payload(origin, destination, mode, as_of=None):
    """Create a provider-neutral DK7.2 route payload."""

    if mode not in MODES:
        raise ValueError("Mode must be motorcycle or passenger")

    vehicle = "motorcycle" if mode == "motorcycle" else "car"

    data = get_route(
        origin,
        destination,
        vehicle=vehicle,
    )

    path = data["paths"][0]
    geometry = path.get("points")

    if not isinstance(geometry, dict):
        raise ValueError("VIETMAP geometry is not GeoJSON")

    if geometry.get("type") != "LineString":
        raise ValueError("VIETMAP route must be a LineString")

    coordinates = geometry.get("coordinates")

    if not isinstance(coordinates, list) or len(coordinates) < 2:
        raise ValueError("Route has insufficient coordinates")

    if as_of is None:
        as_of = datetime.now(
            ZoneInfo("Asia/Ho_Chi_Minh")
        ).isoformat(timespec="seconds")

    return {
        "schema": VERSION,
        "source_kind": "probe",
        "source_name": "VIETMAP Route API v4",
        "network_version": "vietmap-route-v4-probe",
        "as_of": as_of,
        "mode": mode,
        "reference": "R0",
        "routes": [
            {
                "route_id": "R0",
                "allowed_modes": [mode],
                "access_verified": False,
                "distance_m": path.get("distance"),
                "geometry": {
                    "type": "LineString",
                    "coordinates": coordinates,
                },
            }
        ],
    }


def build_vietmap_request(origin, destination, mode, as_of=None):
    """Convert VIETMAP output into the shared AI request."""

    payload = get_vietmap_payload(
        origin,
        destination,
        mode,
        as_of,
    )

    return build_request(payload)
