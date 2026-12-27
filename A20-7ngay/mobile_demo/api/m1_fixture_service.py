"""Phase 01 routing/prediction service layer wrapping the unmodified DK7.2 contract.

Modes (strictly separated, NEVER silently falling back between modes):
- SAMPLE: reads ONLY A20-7ngay/sample/route_geometry_fixture.json (fixed path).
- LIVE_ROUTE_PROBE: fetches real geometry via server-side VIETMAP adapter,
  converts to DK7.2 with source_kind="probe" and access_verified=False, and
  evaluates through shared.contract.predict() (DK_BACKEND=mock or model).
"""
from __future__ import annotations

import json
import math
import os
import re
import uuid
from pathlib import Path
from typing import Any, Callable

from shared.contract import FEATURE_PROFILE, MODES, VERSION, predict, when
from shared.route_adapter import MAX_SEGMENT_M, build_request
from tv3_web.vietmap_adapter import get_vietmap_payload
from tv3_web.vietmap_client import VietmapError, is_vietmap_configured

A20_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = A20_ROOT / "sample" / "route_geometry_fixture.json"

MIN_POINT_DISTANCE_M = 30.0
EARTH_RADIUS_M = 6_371_000.0

# Reject malformed offsets such as "+06:60" that timedelta arithmetic may accidentally match.
_ISO_HCMC_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?\+07:00$"
)

RouteFetcher = Callable[..., dict[str, Any]]


class ClientInputError(ValueError):
    """Raised for safe, user-facing validation errors on client inputs."""


class RoutingProxyError(RuntimeError):
    """Structured error returned safely to the frontend without leaking secrets or internals."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        detail: str,
        *,
        can_use_sample: bool = True,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.detail = detail
        self.can_use_sample = can_use_sample


def get_capabilities() -> dict[str, Any]:
    """Return server capabilities without secrets, local paths, or keys."""
    routing_configured = is_vietmap_configured()
    backend = os.environ.get("DK_BACKEND", "mock")
    sample_available = FIXTURE_PATH.is_file()
    return {
        "stage": "PHASE01_LIVE_ROUTE_PROBE" if routing_configured else "PHASE01_SAMPLE_ONLY",
        "mode_availability": {
            "sample": sample_available,
            "live_route_probe": routing_configured,
        },
        "sample_available": sample_available,
        "live_routing_enabled": routing_configured,
        "routing_configured": routing_configured,
        "route_provider": "VIETMAP Route API v4" if routing_configured else None,
        "backend": backend,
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


def _run_prediction(dk_request: dict[str, Any]) -> dict[str, Any]:
    backend = os.environ.get("DK_BACKEND", "mock")
    try:
        return predict(dk_request)
    except (ModuleNotFoundError, FileNotFoundError, ValueError, RuntimeError):
        if backend != "mock":
            raise RoutingProxyError(
                503,
                "BACKEND_UNAVAILABLE",
                "Chưa sẵn sàng mô hình AI dự báo",
                "Backend mô hình (DK_BACKEND=model) chưa khả dụng hoặc gặp lỗi. Ứng dụng không tự chuyển về mock.",
                can_use_sample=False,
            ) from None
        raise


def _build_display_routes(routes: list[dict[str, Any]]) -> list[dict[str, Any]]:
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
    return display_routes


def _map_vietmap_error(exc: VietmapError) -> RoutingProxyError:
    code = getattr(exc, "code", "UPSTREAM_ERROR")
    if code == "MISSING_API_KEY":
        return RoutingProxyError(
            503,
            "ROUTING_NOT_CONFIGURED",
            "Chưa thể kết nối dịch vụ tìm đường",
            "Máy chủ chưa cấu hình VIETMAP_API_KEY. Bạn có thể giữ điểm để sửa hoặc xác nhận chuyển sang tuyến mẫu minh họa.",
            can_use_sample=True,
        )
    if code == "AUTH_ERROR":
        return RoutingProxyError(
            502,
            "AUTH_ERROR",
            "Chưa thể xác thực dịch vụ tìm đường",
            "Máy chủ bị từ chối truy cập dịch vụ định tuyến (HTTP 401/403). Không tự chuyển sang tuyến mẫu.",
            can_use_sample=True,
        )
    if code == "RATE_LIMITED":
        return RoutingProxyError(
            429,
            "RATE_LIMITED",
            "Dịch vụ đang tạm giới hạn lượt gọi",
            "Dịch vụ định tuyến trả HTTP 429. Vui lòng chờ ít giây rồi thử lại.",
            can_use_sample=True,
        )
    if code == "TIMEOUT":
        return RoutingProxyError(
            504,
            "TIMEOUT",
            "Dịch vụ tìm đường phản hồi quá lâu",
            "Yêu cầu định tuyến bị hết thời gian chờ. Không tự chuyển sang tuyến mẫu.",
            can_use_sample=True,
        )
    if code == "NO_ROUTE":
        return RoutingProxyError(
            422,
            "NO_ROUTE_FOR_MODE",
            "Không tìm thấy tuyến cho phương tiện này",
            "Dịch vụ định tuyến không trả tuyến hợp lệ cho phương tiện đã chọn. Ứng dụng không tự đổi loại xe.",
            can_use_sample=True,
        )
    if code == "INVALID_RESPONSE":
        return RoutingProxyError(
            502,
            "INVALID_ROUTE_GEOMETRY",
            "Dữ liệu tuyến trả về không hợp lệ",
            "Phản hồi từ dịch vụ định tuyến sai định dạng JSON hoặc GeoJSON. Không tự chuyển sang tuyến mẫu.",
            can_use_sample=True,
        )
    return RoutingProxyError(
        502,
        "UPSTREAM_ERROR",
        "Không thể lấy tuyến từ dịch vụ tìm đường",
        "Dịch vụ định tuyến gặp sự cố tạm thời. Bạn có thể thử lại hoặc tự chọn mở tuyến mẫu minh họa.",
        can_use_sample=True,
    )


def _validate_live_payload_provenance(payload: Any, expected_mode: str) -> None:
    if not isinstance(payload, dict):
        raise RoutingProxyError(
            502,
            "INVALID_ROUTE_GEOMETRY",
            "Dữ liệu tuyến trả về không hợp lệ",
            "Payload tuyến đường không phải đối tượng hợp lệ.",
            can_use_sample=True,
        )
    source_kind = payload.get("source_kind")
    if source_kind not in ("probe", "verified"):
        raise RoutingProxyError(
            502,
            "INVALID_ROUTE_GEOMETRY",
            "Nguồn tuyến không hợp lệ cho chế độ LIVE_ROUTE_PROBE",
            "Chế độ LIVE_ROUTE_PROBE không chấp nhận dữ liệu fixture làm tuyến thật.",
            can_use_sample=True,
        )
    if payload.get("mode") != expected_mode:
        raise RoutingProxyError(
            422,
            "NO_ROUTE_FOR_MODE",
            "Tuyến trả về không khớp phương tiện đã chọn",
            "Ứng dụng không dùng tuyến của phương tiện khác thay thế.",
            can_use_sample=True,
        )
    routes = payload.get("routes")
    if not isinstance(routes, list) or len(routes) == 0:
        raise RoutingProxyError(
            422,
            "NO_ROUTE_FOR_MODE",
            "Không tìm thấy tuyến cho phương tiện này",
            "Không có tuyến hợp lệ trong phản hồi định tuyến.",
            can_use_sample=True,
        )
    for route in routes:
        if not isinstance(route, dict):
            raise RoutingProxyError(
                502,
                "INVALID_ROUTE_GEOMETRY",
                "Dữ liệu tuyến trả về không hợp lệ",
                "Mục tuyến đường trong phản hồi sai định dạng.",
                can_use_sample=True,
            )
        if source_kind == "probe" and route.get("access_verified") is True:
            raise RoutingProxyError(
                502,
                "INVALID_ROUTE_GEOMETRY",
                "Cờ xác minh tuyến probe không hợp lệ",
                "Tuyến probe chưa được xác minh độc lập không được đặt access_verified=true.",
                can_use_sample=True,
            )
        allowed = route.get("allowed_modes")
        if (
            not isinstance(allowed, list)
            or expected_mode not in allowed
            or any(m not in MODES for m in allowed)
        ):
            raise RoutingProxyError(
                422,
                "NO_ROUTE_FOR_MODE",
                "Tuyến không được phép cho phương tiện đã chọn",
                "Tuyến trả về thiếu quyền hợp lệ cho loại xe đã chọn. Ứng dụng không tự đổi phương tiện.",
                can_use_sample=True,
            )


def compare_fixture(mode: str, as_of: str) -> dict[str, Any]:
    """Build a DK7.2 request from the server fixture and evaluate via DK_BACKEND."""
    valid_mode = validate_mode(mode)
    normalized_as_of = validate_as_of(as_of)

    raw = _load_fixture()
    routes = raw.get("routes", [])
    _validate_shared_endpoints(routes)

    dk_request = build_request(raw, mode=valid_mode, as_of=normalized_as_of)
    dk_response = _run_prediction(dk_request)
    is_synthetic = dk_response.get("source") == "synthetic"

    return {
        "request_id": str(uuid.uuid4()),
        "input_type": "sample",
        "ui_source": {
            "app_mode": "SAMPLE",
            "route_source_kind": "fixture",
            "route_source_label": "Tuyến mẫu (fixture)",
            "prediction_source_label": (
                "Ước tính từ mô phỏng (synthetic)" if is_synthetic else "Ước tính minh họa (mock)"
            ),
            "badge_text": "Tuyến mẫu · Giờ minh họa",
            "disclaimer_text": (
                "Chế độ SAMPLE: tuyến fixture minh họa, thời gian chỉ là ước tính thử (mock), "
                "chưa phải AI đã huấn luyện."
                if not is_synthetic
                else "Chế độ SAMPLE: tuyến fixture minh họa, dự báo từ mô hình synthetic."
            ),
            "is_verified_routing": False,
            "is_real_traffic": False,
        },
        "display_routes": _build_display_routes(routes),
        "dk72_response": dk_response,
    }


def compare_live_route_probe(
    origin: Any,
    destination: Any,
    mode: str,
    as_of: str,
    *,
    route_fetcher: RouteFetcher | None = None,
) -> dict[str, Any]:
    """Fetch real route geometry server-side, convert to DK7.2 probe, and evaluate via DK_BACKEND.

    NEVER falls back silently to sample fixtures on any routing or prediction failure.
    """
    valid_mode = validate_mode(mode)
    normalized_as_of = validate_as_of(as_of)
    valid_origin, valid_dest = validate_custom_points(origin, destination)

    if route_fetcher is None and not is_vietmap_configured():
        raise RoutingProxyError(
            503,
            "ROUTING_NOT_CONFIGURED",
            "Chưa thể kết nối dịch vụ tìm đường",
            (
                "Máy chủ chưa cấu hình VIETMAP_API_KEY. "
                "Bạn có thể giữ điểm để sửa hoặc xác nhận chuyển sang tuyến mẫu minh họa."
            ),
            can_use_sample=True,
        )

    fetcher = route_fetcher or get_vietmap_payload
    try:
        payload = fetcher(valid_origin, valid_dest, mode=valid_mode, as_of=normalized_as_of)
    except VietmapError as exc:
        raise _map_vietmap_error(exc) from None
    except ValueError as exc:
        msg = str(exc)
        if "chưa xác nhận hỗ trợ" in msg or "allowed_modes" in msg:
            raise RoutingProxyError(
                422,
                "NO_ROUTE_FOR_MODE",
                "Tuyến không được phép cho phương tiện đã chọn",
                "Không có tuyến hợp lệ cho loại xe đã chọn. Ứng dụng không tự đổi phương tiện.",
                can_use_sample=True,
            ) from None
        raise RoutingProxyError(
            502,
            "INVALID_ROUTE_GEOMETRY",
            "Dữ liệu tuyến trả về không hợp lệ",
            "Hình học GeoJSON từ dịch vụ định tuyến không đạt kiểm tra DK7.2.",
            can_use_sample=True,
        ) from None

    _validate_live_payload_provenance(payload, valid_mode)

    try:
        dk_request = build_request(payload, mode=valid_mode, as_of=normalized_as_of)
        for edge in dk_request["edges"].values():
            if not (0.0 < float(edge["length_m"]) <= MAX_SEGMENT_M):
                raise ValueError("Segment exceeds 500 m")
    except ValueError as exc:
        msg = str(exc)
        if "chưa xác nhận hỗ trợ" in msg or "allowed_modes" in msg:
            raise RoutingProxyError(
                422,
                "NO_ROUTE_FOR_MODE",
                "Tuyến không được phép cho phương tiện đã chọn",
                "Tuyến không đáp ứng điều kiện phương tiện DK7.2.",
                can_use_sample=True,
            ) from None
        raise RoutingProxyError(
            502,
            "INVALID_ROUTE_GEOMETRY",
            "Dữ liệu tuyến trả về không hợp lệ",
            "Hình học GeoJSON từ dịch vụ định tuyến không vượt qua kiểm tra DK7.2.",
            can_use_sample=True,
        ) from None

    dk_response = _run_prediction(dk_request)
    is_synthetic = dk_response.get("source") == "synthetic"
    source_kind = payload["source_kind"]

    return {
        "request_id": str(uuid.uuid4()),
        "input_type": "custom",
        "ui_source": {
            "app_mode": "LIVE_ROUTE_PROBE",
            "route_source_kind": source_kind,
            "route_source_label": "Tuyến thật VIETMAP (probe)",
            "prediction_source_label": (
                "Ước tính từ mô phỏng (synthetic)" if is_synthetic else "Mô phỏng thử (mock)"
            ),
            "badge_text": "Tuyến thật (probe) · Giờ thử",
            "disclaimer_text": (
                "Chế độ LIVE_ROUTE_PROBE: tuyến thật lấy từ VIETMAP (probe, chưa xác minh quyền đi). "
                "Thời gian chỉ là mô phỏng thử (mock), chưa phải AI đã huấn luyện."
                if not is_synthetic
                else "Chế độ LIVE_ROUTE_PROBE: tuyến thật (probe, chưa xác minh quyền đi), dự báo từ mô hình synthetic."
            ),
            "is_verified_routing": False,
            "is_real_traffic": False,
        },
        "display_routes": _build_display_routes(payload["routes"]),
        "dk72_response": dk_response,
    }
