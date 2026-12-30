"""DK7.2 routing/prediction service layer wrapping the unmodified DK7.2 contract.

Phase 02 model mode accepts only S01..S10. Legacy mock modes (strictly separated, NEVER silently falling back between modes):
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

from shared.contract import FEATURE_PROFILE, MODES, VERSION, feature_keys, features, predict, when
from shared.route_adapter import MAX_SEGMENT_M, build_request
from tv3_web.vietmap_adapter import get_vietmap_payload
from tv3_web.vietmap_client import VietmapError, is_vietmap_configured

A20_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = A20_ROOT / "sample" / "route_geometry_fixture.json"
GENERATED_10_DIR = A20_ROOT / "sample" / "generated_10"
GENERATED_10_CATALOG_PATH = GENERATED_10_DIR / "catalog.json"
MODEL_LABEL = "Ước tính từ mô hình AI huấn luyện trên dữ liệu mô phỏng."
MODEL_WARNING = "Tuyến hình học giả định, không phải đường thật. Không sử dụng để dẫn đường."
ALLOWED_SCENARIO_IDS = frozenset(f"S{i:02d}" for i in range(1, 11))
SYNTHETIC_WARNING_TEXT = (
    "Đây là tuyến hình học giả định, không phải đường thật. "
    "ETA/ùn tắc chỉ minh họa, không dùng dẫn đường."
)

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
    backend = os.environ.get("DK_BACKEND", "mock")
    routing_configured = backend == "mock" and is_vietmap_configured()
    sample_available = FIXTURE_PATH.is_file()
    demo_routes_count = 0
    if GENERATED_10_CATALOG_PATH.is_file():
        try:
            raw_cat = json.loads(GENERATED_10_CATALOG_PATH.read_text(encoding="utf-8-sig"))
            demo_routes_count = len(raw_cat.get("scenarios", []))
        except (OSError, ValueError, TypeError):
            demo_routes_count = 0
    if backend == "model":
        sample_available = demo_routes_count == len(ALLOWED_SCENARIO_IDS)
    return {
        "stage": "PHASE02_SIMULATION" if backend == "model" else (
            "PHASE01_LIVE_ROUTE_PROBE" if routing_configured else "PHASE01_SAMPLE_ONLY"),
        "mode_availability": {
            "sample": sample_available,
            "live_route_probe": routing_configured,
        },
        "sample_available": sample_available,
        "demo_routes_count": demo_routes_count,
        "live_routing_enabled": routing_configured,
        "routing_configured": routing_configured,
        "route_provider": "VIETMAP Route API v4" if routing_configured else None,
        "backend": backend,
        "schema": VERSION,
        "feature_profile": FEATURE_PROFILE,
        "timezone": "Asia/Ho_Chi_Minh",
    }


def validate_scenario_id(scenario_id: Any) -> str | None:
    """Strictly allowlist synthetic demo scenarios S01..S10 (exact match, no paths)."""
    if scenario_id is None:
        return None
    if not isinstance(scenario_id, str) or scenario_id not in ALLOWED_SCENARIO_IDS:
        raise ClientInputError("Mã kịch bản mô phỏng không hợp lệ. Chỉ chấp nhận S01 đến S10.")
    return scenario_id


def get_demo_routes() -> dict[str, Any]:
    """Return read-only metadata for the 10 synthetic demo routes (no file paths or raw GeoJSON)."""
    if not GENERATED_10_CATALOG_PATH.is_file():
        raise RoutingProxyError(
            503,
            "DEMO_ROUTES_UNAVAILABLE",
            "Danh mục 10 tuyến mô phỏng chưa sẵn sàng.",
            "Không tìm thấy dữ liệu catalog mô phỏng trên máy chủ.",
            can_use_sample=False,
        )
    try:
        raw_cat = json.loads(GENERATED_10_CATALOG_PATH.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        raise RoutingProxyError(
            503,
            "DEMO_ROUTES_UNAVAILABLE",
            "Không đọc được danh mục 10 tuyến mô phỏng.",
            "Dữ liệu catalog trên máy chủ bị lỗi định dạng.",
            can_use_sample=False,
        ) from None

    if (
        not isinstance(raw_cat, dict)
        or raw_cat.get("schema") != VERSION
        or raw_cat.get("route_source_kind") != "fixture"
        or raw_cat.get("access_verified") is not False
        or raw_cat.get("navigation_safe") is not False
    ):
        raise RoutingProxyError(
            503,
            "DEMO_ROUTES_UNAVAILABLE",
            "Danh mục 10 tuyến mô phỏng không đạt kiểm tra hợp đồng DK7.2.",
            "Trạng thái nguồn fixture hoặc cờ an toàn trong catalog không hợp lệ.",
            can_use_sample=False,
        )

    raw_scenarios = raw_cat.get("scenarios")
    if not isinstance(raw_scenarios, list) or len(raw_scenarios) == 0:
        raise RoutingProxyError(
            503,
            "DEMO_ROUTES_UNAVAILABLE",
            "Danh mục 10 tuyến mô phỏng rỗng.",
            "Không có kịch bản nào trong catalog.",
            can_use_sample=False,
        )

    scenarios: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in raw_scenarios:
        if not isinstance(entry, dict):
            continue
        sid = entry.get("id")
        if not isinstance(sid, str) or sid not in ALLOWED_SCENARIO_IDS or sid in seen:
            continue
        seen.add(sid)
        scenarios.append(
            {
                "id": sid,
                "label": str(entry.get("label", "")),
                "origin": str(entry.get("origin", "")),
                "destination": str(entry.get("destination", "")),
                "synthetic_polyline_length_m": float(entry.get("synthetic_polyline_length_m", 0.0)),
                "not_actual_road": True,
            }
        )

    if len(scenarios) != len(ALLOWED_SCENARIO_IDS):
        raise RoutingProxyError(
            503,
            "DEMO_ROUTES_UNAVAILABLE",
            "Danh mục 10 tuyến mô phỏng chưa đầy đủ S01–S10.",
            "Kiểm tra lại bộ fixture mô phỏng trên máy chủ.",
            can_use_sample=False,
        )

    return {
        "catalog_id": str(raw_cat.get("catalog_id", "A20-SYNTHETIC-10-v1")),
        "schema": VERSION,
        "seed": raw_cat.get("seed"),
        "route_source_kind": "fixture",
        "access_verified": False,
        "navigation_safe": False,
        "warning": SYNTHETIC_WARNING_TEXT,
        "scenarios": scenarios,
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
        result = predict(dk_request)
        if backend == "model":
            from tv2_ai.guards import validate_response
            validate_response(dk_request, result, expected_source="synthetic")
        return result
    except (ImportError, OSError, ValueError, RuntimeError, ArithmeticError, TypeError, KeyError, AttributeError):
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


def _load_generated_scenario(scenario_id: str) -> dict[str, Any]:
    valid_sid = validate_scenario_id(scenario_id)
    if valid_sid is None:
        raise ClientInputError("Thiếu mã kịch bản mô phỏng.")
    base_dir = GENERATED_10_DIR.resolve()
    target = (base_dir / f"{valid_sid}.json").resolve()
    if not target.is_relative_to(base_dir) or not target.is_file():
        raise RoutingProxyError(
            503,
            "DEMO_ROUTES_UNAVAILABLE",
            "Không tìm thấy kịch bản mô phỏng được yêu cầu.",
            "Tệp dữ liệu mô phỏng chưa sẵn sàng trên máy chủ.",
            can_use_sample=False,
        )
    raw = json.loads(target.read_text(encoding="utf-8-sig"))
    meta = raw.get("demo_metadata")
    routes = raw.get("routes")
    if (
        not isinstance(raw, dict)
        or raw.get("schema") != VERSION
        or raw.get("source_kind") != "fixture"
        or not isinstance(meta, dict)
        or meta.get("scenario_id") != valid_sid
        or meta.get("not_actual_road") is not True
        or not isinstance(routes, list)
        or len(routes) != 1
        or routes[0].get("access_verified") is not False
    ):
        raise RuntimeError("Generated synthetic scenario failed provenance checks")
    return raw


def compare_fixture(
    mode: str,
    as_of: str,
    *,
    scenario_id: str | None = None,
) -> dict[str, Any]:
    """Build a DK7.2 request from the server fixture (legacy or S01..S10) and evaluate via DK_BACKEND."""
    valid_mode = validate_mode(mode)
    normalized_as_of = validate_as_of(as_of)
    valid_sid = validate_scenario_id(scenario_id)

    if os.environ.get("DK_BACKEND") == "model" and valid_sid is None:
        raise ClientInputError("Chọn một kịch bản từ S01 đến S10.")
    if valid_sid is not None:
        raw = _load_generated_scenario(valid_sid)
        routes = raw.get("routes", [])
        allowed_modes = routes[0].get("allowed_modes", [])
        if not isinstance(allowed_modes, list) or valid_mode not in allowed_modes:
            raise ClientInputError("Kịch bản mô phỏng không hỗ trợ phương tiện đã chọn.")
        dk_request = build_request(raw, mode=valid_mode, as_of=normalized_as_of)
        if not dk_request["edges"]:
            raise RuntimeError("Generated scenario produced empty edges")
        for edge in dk_request["edges"].values():
            if not (0.0 < float(edge["length_m"]) <= MAX_SEGMENT_M + 0.001):
                raise RuntimeError("Generated scenario edge exceeds 500 m")
        first_eid = dk_request["routes"][0]["edge_ids"][0]
        if tuple(features(dk_request["edges"][first_eid], dk_request["mode"], dk_request["as_of"])) != feature_keys():
            raise RuntimeError("Core feature order mismatch")

        dk_response = _run_prediction(dk_request)
        is_synthetic = dk_response.get("source") == "synthetic"
        meta = raw["demo_metadata"]
        origin_name = str(meta.get("origin_name", "Điểm A"))
        dest_name = str(meta.get("destination_name", "Điểm B"))
        return {
            "request_id": str(uuid.uuid4()),
            "input_type": "sample",
            "scenario_id": valid_sid,
            "mode": valid_mode,
            "scenario_meta": {
                "id": valid_sid,
                "label": f"{origin_name} → {dest_name}",
                "origin": origin_name,
                "destination": dest_name,
                "synthetic_polyline_length_m": float(meta.get("synthetic_polyline_length_m", 0.0)),
                "not_actual_road": True,
            },
            "ui_source": {
                "app_mode": "SAMPLE",
                "route_source_kind": "fixture",
                "route_source_label": f"Tuyến giả định {valid_sid} (fixture, không phải đường thật)",
                "prediction_source_label": (
                    MODEL_LABEL if is_synthetic else "Ước tính minh họa (mock)"
                ),
                "badge_text": "AI · synthetic" if is_synthetic else "Tuyến giả định · Giờ minh họa",
                "disclaimer_text": MODEL_WARNING if is_synthetic else SYNTHETIC_WARNING_TEXT,
                "is_verified_routing": False,
                "is_real_traffic": False,
            },
            "display_routes": _build_display_routes(routes),
            "dk72_response": dk_response,
        }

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

    if os.environ.get("DK_BACKEND", "mock") != "mock":
        raise RoutingProxyError(503, "BACKEND_UNAVAILABLE", "Chỉ hỗ trợ 10 tuyến mô phỏng",
                                "Hãy chọn kịch bản S01–S10 thay cho hai ghim tùy chọn.", can_use_sample=False)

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
