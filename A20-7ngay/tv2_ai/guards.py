"""Kiểm biên của TV2. DK7.2 vẫn tạo đặc trưng, điều phối đồng hồ và dựng phản hồi."""

import json
from datetime import timedelta
from math import isfinite

from shared import contract as dk


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Trùng khóa JSON {key}")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError(f"Số JSON không hợp lệ {value}")

    return json.loads(path.read_text(encoding="utf-8-sig"),
                      object_pairs_hook=unique, parse_constant=invalid)


def text_id(value):
    return isinstance(value, str) and bool(value.strip())


def number(value):
    return type(value) in (int, float) and isfinite(value)


def timestamp(value):
    # fromisoformat tự chuẩn hóa cả offset sai như +06:60.
    if not isinstance(value, str) or not value.endswith("+07:00"):
        raise ValueError("Cần thời điểm ISO 8601 với hậu tố +07:00")
    return dk.when(value)


def validate_request(req):
    if not isinstance(req, dict) or req.get("schema") != dk.VERSION or req.get("mode") not in dk.MODES:
        raise ValueError("Sai schema hoặc mode")
    if req.get("feature_profile", dk.FEATURE_PROFILE) != dk.FEATURE_PROFILE:
        raise ValueError("Chỉ hỗ trợ geometry_core")
    timestamp(req.get("as_of"))
    routes, edges = req.get("routes"), req.get("edges", {})
    if not isinstance(routes, list) or len(routes) > 3 or not isinstance(edges, dict):
        raise ValueError("Cần danh sách 0–3 tuyến và bảng edges")
    if not routes:
        return
    ids = set()
    for route in routes:
        if not isinstance(route, dict) or not text_id(route.get("route_id")):
            raise ValueError("route_id phải là chuỗi có nội dung")
        rid = route["route_id"]
        if rid in ids:
            raise ValueError("Trùng route_id")
        ids.add(rid)
        seq = route.get("edge_ids")
        if not isinstance(seq, list) or not seq:
            raise ValueError(f"{rid} cần danh sách edge_ids không rỗng")
        for eid in seq:
            if not text_id(eid) or not isinstance(edges.get(eid), dict):
                raise ValueError(f"{rid} thiếu cạnh hợp lệ")
            edge = edges[eid]
            if edge.get("edge_id", eid) != eid:
                raise ValueError("edge_id không khớp khóa cạnh")
            if any(isinstance(edge.get(k), bool) for k in ("length_m", "mid_lat", "mid_lon")):
                raise ValueError("Chiều dài và tọa độ không nhận boolean")
    versions = {req.get("network_version")} if text_id(req.get("network_version")) else set()
    for edge in edges.values():
        if not isinstance(edge, dict):
            raise ValueError("Cạnh không phải object")
        if "network_version" in edge:
            if not text_id(edge["network_version"]):
                raise ValueError("network_version cạnh trống")
            versions.add(edge["network_version"])
    if len(versions) > 1 or ("network_version" in req and not text_id(req["network_version"])):
        raise ValueError("network_version không đồng nhất trong request")
    if not text_id(req.get("reference")) or req["reference"] not in ids:
        raise ValueError("Sai tuyến đối chiếu")


def validate_response(req, out, *, expected_source="fixture_model"):
    """Kiểm dữ liệu đã làm tròn mà bên nhận thực sự đọc được."""
    if expected_source not in ("fixture_model", "synthetic"):
        raise ValueError("Sai nguồn mô hình thử nghiệm")
    routes = {route["route_id"]: route["edge_ids"] for route in req["routes"]}
    status = ("unsupported", "single_route", "compare_only", "compare_only")[len(routes)]
    meta = dict(schema=dk.VERSION, feature_profile=dk.FEATURE_PROFILE,
                status=status, source=expected_source, advice=None)
    if (not isinstance(out, dict) or set(out) != set(meta) | {"results"}
            or any(out[k] != v for k, v in meta.items()) or not isinstance(out["results"], list)):
        raise ValueError("Sai metadata phản hồi DK7.2 thử nghiệm")
    remaining = {(rid, lead) for rid in routes for lead in (0, 15, 30)}
    fields = {"route_id", "lead_min", "depart_at", "arrive_at", "length_m",
              "travel_s", "heavy_s", "eta_low_s", "eta_high_s"}
    for row in out["results"]:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("Sai trường kết quả DK7.2")
        rid, lead = row["route_id"], row["lead_min"]
        if not text_id(rid) or type(lead) is not int or (rid, lead) not in remaining:
            raise ValueError("Sai hoặc trùng tuyến và mốc khởi hành")
        remaining.remove((rid, lead))
        t, h, length = row["travel_s"], row["heavy_s"], row["length_m"]
        if not (all(map(number, (t, h, length))) and t > 0 and 0 <= h <= t and length > 0):
            raise ValueError("Thời lượng hoặc chiều dài không hợp lệ sau làm tròn")
        seq = routes[rid]
        total = sum(float(req["edges"][k]["length_m"]) for k in seq)
        if length != round(total, 3):
            raise ValueError("Tổng chiều dài sai")
        dep, arr = timestamp(row["depart_at"]), timestamp(row["arrive_at"])
        if dep != timestamp(req["as_of"]) + timedelta(minutes=lead):
            raise ValueError("Sai giờ khởi hành")
        # Làm tròn tổng đến ms và timedelta từng đoạn đến µs.
        if arr <= dep or abs((arr - dep).total_seconds() - t) > .000501 + len(seq) * .0000005:
            raise ValueError("Giờ đến không khớp travel_s")
        if row["eta_low_s"] is not None or row["eta_high_s"] is not None:
            raise ValueError("Phase 01 chưa hiệu chuẩn khoảng ETA")
    if remaining:
        raise ValueError("Thiếu tuyến hoặc mốc dự báo")
    json.dumps(out, allow_nan=False)
