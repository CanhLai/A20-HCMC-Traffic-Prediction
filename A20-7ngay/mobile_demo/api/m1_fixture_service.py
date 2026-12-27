"""M1.1 fixture-only service layer wrapping the unmodified DK7.2 contract.

Hard boundaries:
- Reads ONLY A20-7ngay/sample/route_geometry_fixture.json (fixed server path).
- NEVER imports tv3_web.vietmap_client or makes external network calls.
- NEVER duplicates forecast math or mutates the DK7.2 response dictionary.
"""
from __future__ import annotations

import json
import math
import re
import uuid
from pathlib import Path
from typing import Any

from shared.contract import FEATURE_PROFILE, MODES, VERSION, mock_predict, when
from shared.route_adapter import build_request

A20_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = A20_ROOT / "sample" / "route_geometry_fixture.json"

MIN_POINT_DISTANCE_M = 30.0
EARTH_RADIUS_M = 6_371_000.0

# Reject malformed offsets such as "+06:60" that timedelta arithmetic may accidentally match.
_ISO_HCMC_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?\+07:00$"
)


class ClientInputError(ValueError):
    """Raised for safe, user-facing validation errors on client inputs."""


def get_capabilities() -> dict[str, Any]:
    """Return server capabilities without secrets, local paths, or keys."""
    return {
        "stage": "M1_FIXTURE_ONLY",
        "sample_available": FIXTURE_PATH.is_file(),
        "live_routing_enabled": False,
        "routing_configured": False,
        "backend": "mock",
        "schema": VERSION,
        "feature_profile": FEATURE_PROFILE,
        "timezone": "Asia/Ho_Chi_Minh",
    }


def validate_mode(mode: Any) -> str:
    if not isinstance(mode, str) or mode not in MODES:
        raise ClientInputError("Phương tiện phải là Xe máy (motorcycle) hoặc Ô tô (passenger).")
    return mode


def validate_as_of(as_of: Any) -> str:
    if not isinstance(as_of, str) or not as_of.strip():
        raise ClientInputError("Thiếu mốc giờ xuất phát định dạng ISO 8601 (+07:00).")
    candidate = as_of.strip()
    if not _ISO_HCMC_RE.match(candidate):
        raise ClientInputError("Mốc giờ xuất phát cần định dạng ISO 8601 có múi giờ +07:00 hợp lệ.")
    try:
        parsed = when(candidate)
    except ValueError:
        raise ClientInputError("Mốc giờ xuất phát không hợp lệ theo múi giờ +07:00.") from None
    return parsed.isoformat()


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(max(0.0, h))))


def validate_lat_lon(point: Any, label: str) -> tuple[float, float]:
    if not isinstance(point, dict):
        raise ClientInputError(f"Điểm {label} cần có tọa độ lat và lon hợp lệ.")
    if set(point.keys()) - {"lat", "lon"}:
        raise ClientInputError(f"Điểm {label} chỉ chấp nhận trường lat và lon.")
    if "lat" not in point or "lon" not in point:
        raise ClientInputError(f"Điểm {label} thiếu tọa độ lat hoặc lon.")
    raw_lat = point["lat"]
    raw_lon = point["lon"]
    # Explicitly reject booleans (in Python bool is a subclass of int).
    if isinstance(raw_lat, bool) or isinstance(raw_lon, bool):
        raise ClientInputError(f"Tọa độ điểm {label} không được là giá trị đúng/sai.")
    if not isinstance(raw_lat, (int, float)) or not isinstance(raw_lon, (int, float)):
        raise ClientInputError(f"Tọa độ điểm {label} phải là số hữu hạn.")
    lat = float(raw_lat)
    lon = float(raw_lon)
    if not (math.isfinite(lat) and math.isfinite(lon)):
        raise ClientInputError(f"Tọa độ điểm {label} phải là số hữu hạn.")
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        raise ClientInputError(f"Tọa độ điểm {label} nằm ngoài phạm vi hợp lệ.")
    return lat, lon


def validate_custom_points(origin: Any, destination: Any) -> tuple[tuple[float, float], tuple[float, float]]:
    a = validate_lat_lon(origin, "A")
    b = validate_lat_lon(destination, "B")
    if _haversine_m(a[0], a[1], b[0], b[1]) < MIN_POINT_DISTANCE_M:
        raise ClientInputError("Điểm A và điểm B đang trùng hoặc quá gần nhau. Vui lòng chọn hai điểm khác nhau.")
    return a, b


def _load_fixture() -> dict[str, Any]:
    if not FIXTURE_PATH.is_file():
        raise RuntimeError("Fixture file missing")
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8-sig"))


def _validate_shared_endpoints(routes: list[dict[str, Any]]) -> None:
    if not routes:
        raise RuntimeError("Fixture has no routes")
    first_coords = routes[0]["geometry"]["coordinates"]
    start_ref = tuple(first_coords[0])
    end_ref = tuple(first_coords[-1])
    for route in routes[1:]:
        coords = route["geometry"]["coordinates"]
        if tuple(coords[0]) != start_ref or tuple(coords[-1]) != end_ref:
            raise RuntimeError("Sample routes R0/R1 must share identical A/B endpoints")


def compare_fixture(mode: str, as_of: str) -> dict[str, Any]:
    """Build a DK7.2 request from the server fixture and evaluate via mock_predict."""
    valid_mode = validate_mode(mode)
    normalized_as_of = validate_as_of(as_of)

    raw = _load_fixture()
    routes = raw.get("routes", [])
    _validate_shared_endpoints(routes)

    dk_request = build_request(raw, mode=valid_mode, as_of=normalized_as_of)
    dk_response = mock_predict(dk_request)

    display_routes: list[dict[str, Any]] = []
    for route in routes:
        coords = route["geometry"]["coordinates"]
        origin_lon, origin_lat = float(coords[0][0]), float(coords[0][1])
        dest_lon, dest_lat = float(coords[-1][0]), float(coords[-1][1])
        display_routes.append(
            {
                "route_id": route["route_id"],
                "allowed_modes": list(route.get("allowed_modes", [])),
                "access_verified": bool(route.get("access_verified", False)),
                # Preserve GeoJSON [lon, lat] order exactly; frontend converts once for Leaflet.
                "coordinates": [[float(pt[0]), float(pt[1])] for pt in coords],
                "origin": {"lat": origin_lat, "lon": origin_lon},
                "destination": {"lat": dest_lat, "lon": dest_lon},
            }
        )

    return {
        "request_id": str(uuid.uuid4()),
        "input_type": "sample",
        "ui_source": {
            "route_source_kind": "fixture",
            "route_source_label": "Tuyến mẫu",
            "prediction_source_label": "Thời gian minh họa",
            "badge_text": "Tuyến mẫu · Giờ minh họa",
            "is_verified_routing": False,
            "is_real_traffic": False,
        },
        "display_routes": display_routes,
        # Exact unmodified return dict from shared.contract.mock_predict.
        "dk72_response": dk_response,
    }
