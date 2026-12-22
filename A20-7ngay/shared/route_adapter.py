"""Convert an approved GeoJSON route geometry into the DK7.2 AI request.

THIS IS NOT A ROUTING ENGINE. TV3 must first obtain legal/valid directions for
exactly the selected vehicle. The adapter never fabricates access rules, road
class, lane count, speed limit, traffic, or ETA.

Input is provider-neutral; see sample/route_geometry_fixture.json. All GeoJSON
coordinates must be [longitude, latitude] in WGS84.
"""
from datetime import datetime
from math import asin, cos, radians, sin, sqrt, ceil, isfinite
from shared.contract import VERSION, FEATURE_PROFILE, MODES, when

MAX_SEGMENT_M = 500.0


def _point(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("GeoJSON point phải có 2 tọa độ [lon,lat]")
    try:
        lon, lat = map(float, value)
    except (TypeError, ValueError):
        raise ValueError("Tọa độ không phải số") from None
    if not (isfinite(lon) and isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError("Tọa độ GeoJSON ngoài miền; kiểm tra thứ tự [lon,lat]")
    return lon, lat


def _haversine_m(a, b):
    lon1, lat1 = a; lon2, lat2 = b
    p1, p2 = radians(lat1), radians(lat2)
    dp = radians(lat2 - lat1)
    dl = radians(lon2 - lon1)
    x = sin(dp/2)**2 + cos(p1)*cos(p2)*sin(dl/2)**2
    return 12742000 * asin(sqrt(min(max(x, 0.0), 1.0)))


def build_request(raw, *, mode=None, as_of=None, max_segment_m=MAX_SEGMENT_M):
    """Normalize candidate (fixture/probe/verified) routing geometry.

    ``probe``: a real routing output being tested, NOT independently verified.
    ``verified``: route was separately checked for vehicle access, evidence,
      source and licensing; human verification remains the owner's duty.
    Fixture/probe inputs are NEVER proof of safe/valid navigation.
    """
    if raw.get("schema") != VERSION:
        raise ValueError("route payload cần schema DK7.2")
    kind = raw.get("source_kind")
    if kind not in ("fixture", "probe", "verified"):
        raise ValueError("source_kind cần fixture/probe/verified")
    selected = mode or raw.get("mode")
    if selected not in MODES:
        raise ValueError("Sai mode")
    timestamp = as_of or raw.get("as_of")
    when(timestamp)
    network_version = raw.get("network_version")
    if not isinstance(network_version, str) or not network_version:
        raise ValueError("Thiếu network_version")
    routes = raw.get("routes")
    if not isinstance(routes, list) or not (1 <= len(routes) <= 3):
        raise ValueError("Cần 1–3 routes có hình học")
    if not (0 < float(max_segment_m) <= 1000):
        raise ValueError("max_segment_m không hợp lệ")
    if kind == "verified" and (not raw.get("source_name") or not raw.get("license_ref")
                               or not raw.get("evidence_ref")):
        raise ValueError("Verified route cần nguồn, giấy phép và chứng cứ xác minh")
    edges = {}
    normalized_routes = []
    used_ids = set()
    for route in routes:
        rid = route.get("route_id")
        if not isinstance(rid, str) or not rid or rid in used_ids:
            raise ValueError("route_id thiếu hoặc trùng")
        used_ids.add(rid)
        if selected not in route.get("allowed_modes", []):
            raise ValueError(f"Tuyến {rid} chưa xác nhận hỗ trợ {selected}")
        if kind == "verified" and route.get("access_verified") is not True:
            raise ValueError(f"Tuyến {rid} chưa có bằng chứng xác minh quyền đi")
        geometry = route.get("geometry", {})
        if geometry.get("type") != "LineString":
            raise ValueError("Geometry bắt buộc GeoJSON LineString")
        coords = geometry.get("coordinates")
        if not isinstance(coords, list) or len(coords) < 2:
            raise ValueError("Tuyến phải có ít nhất 2 tọa độ")
        points = [_point(p) for p in coords]
        seq = []
        for start, end in zip(points, points[1:]):
            distance = _haversine_m(start, end)
            if distance < 0.01:
                continue
            n = ceil(distance / max_segment_m)
            for i in range(n):
                p = (start[0] + (end[0]-start[0])*i/n,
                     start[1] + (end[1]-start[1])*i/n)
                q = (start[0] + (end[0]-start[0])*(i+1)/n,
                     start[1] + (end[1]-start[1])*(i+1)/n)
                length = _haversine_m(p, q)
                eid = f"{rid}:seg{len(seq):04d}"
                seq.append(eid)
                edges[eid] = dict(network_version=network_version,
                                  area="unknown", edge_id=eid,
                                  length_m=round(length, 6),
                                  mid_lon=round((p[0]+q[0])/2, 8),
                                  mid_lat=round((p[1]+q[1])/2, 8),
                                  road_class="unknown", lanes=None,
                                  maxspeed_kmh=None)
        if not seq:
            raise ValueError(f"Tuyến {rid} có độ dài bằng 0")
        provider_length = route.get("distance_m")
        if provider_length is not None:
            try:
                provider_length = float(provider_length)
            except (TypeError, ValueError):
                raise ValueError(f"Tuyến {rid}: distance_m không hợp lệ") from None
            length_from_geometry = sum(edges[k]["length_m"] for k in seq)
            if (not isfinite(provider_length) or provider_length <= 0 or
                abs(provider_length-length_from_geometry) > max(50.0, 0.15*provider_length)):
                raise ValueError(f"Tuyến {rid}: hình học quá khác khoảng cách nhà cung cấp")
        normalized_routes.append(dict(route_id=rid, edge_ids=seq))
    reference = raw.get("reference")
    if reference not in used_ids:
        raise ValueError("reference phải thuộc các route_id")
    provenance = dict(source_kind=kind, source_name=raw.get("source_name", ""),
                      license_ref=raw.get("license_ref", ""),
                      evidence_ref=raw.get("evidence_ref", ""),
                      note=("CHỈ KIỂM TRA KẾT NỐI; không chứng minh đường hợp lệ"
                            if kind != "verified" else "Đã khai báo chứng cứ; cần đối chiếu bằng tay"))
    return dict(schema=VERSION, feature_profile=FEATURE_PROFILE,
                network_version=network_version, as_of=timestamp,
                mode=selected, reference=reference, edges=edges,
                routes=normalized_routes, route_provenance=provenance)
