"""DK7.2 — Shared schema and feature extraction for Data, AI, and App.

The baseline model uses only ``geometry_core``; optional OSM tags are never
silently required. This module deliberately has *no* external dependencies.
"""
from datetime import datetime, timedelta
from math import sin, cos, pi, sqrt, asin, radians, isfinite
import os

VERSION = "DK7.2"
MODES = ("motorcycle", "passenger")
CLASSES = ("motorway", "trunk", "primary", "secondary", "tertiary", "local", "unknown")
FEATURE_PROFILE = "geometry_core"  # FREEZE in Gate 01 for the main deliverable.
FEATURE_PROFILES = (FEATURE_PROFILE, "enriched_optional")
CORE_FEATURE_KEYS = ("length_m", "mid_lat", "mid_lon", "motorcycle", "weekday",
                     "is_weekend", "time_sin", "time_cos")
OPTIONAL_KEYS = ("lanes", "maxspeed_kmh", "road_class")
EDGE_COLS = "network_version area edge_id length_m mid_lat mid_lon road_class lanes maxspeed_kmh".split()
DATA_COLS = "network_version run_id split pair_id mode depart_at route_id seq edge_id entered_at travel_s heavy_s".split()
SPLITS = ("train", "val", "cal", "test_time", "test_area", "stress")


def when(s):
    d = datetime.fromisoformat(s) if isinstance(s, str) else s
    if not isinstance(d, datetime) or d.utcoffset() != timedelta(hours=7):
        raise ValueError("Cần thời gian ISO 8601 có +07:00")
    return d


def _finite_float(v, name, *, positive=False):
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ValueError(f"{name} không hợp lệ") from None
    if not isfinite(x) or (positive and x <= 0):
        raise ValueError(f"{name} không hợp lệ")
    return x


def _optional_positive(v):
    if v is None or v == "":
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if isfinite(x) and x > 0 else None


def distance_km(lat, lon):
    """Only a geographic context feature; not a model-supported coverage claim."""
    a, b, x, y = map(radians, [float(lat), float(lon), 10.775, 106.700])
    h = sin((a-x)/2)**2 + cos(a)*cos(x)*sin((b-y)/2)**2
    return 12742*asin(sqrt(min(max(h, 0.0), 1.0)))


def feature_keys(profile=FEATURE_PROFILE):
    if profile not in FEATURE_PROFILES:
        raise ValueError(f"Unknown feature_profile: {profile}")
    if profile == FEATURE_PROFILE:
        return CORE_FEATURE_KEYS
    return CORE_FEATURE_KEYS + ("lanes", "lanes_missing", "maxspeed_kmh",
                                "maxspeed_kmh_missing") + tuple("road_"+c for c in CLASSES)


def features(edge, mode, entry, profile=FEATURE_PROFILE):
    """Single definition called at TRAIN and INFERENCE.

    geometry_core requires only len, midpoint, time, and vehicle. Optional
    tags may be unavailable from an actual routing provider. Do NOT silently
    switch to the enriched model if the app has only a route polyline.
    """
    if mode not in MODES:
        raise ValueError("Sai mode")
    if profile not in FEATURE_PROFILES:
        raise ValueError("Sai feature_profile")
    t = when(entry)
    length = _finite_float(edge.get("length_m"), "length_m", positive=True)
    lat = _finite_float(edge.get("mid_lat"), "mid_lat")
    lon = _finite_float(edge.get("mid_lon"), "mid_lon")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Tọa độ ngoài miền")
    angle = 2*pi*(t.hour*60+t.minute+t.second/60)/1440
    f = dict(length_m=length, mid_lat=lat, mid_lon=lon,
             motorcycle=int(mode == "motorcycle"), weekday=t.weekday(),
             is_weekend=int(t.weekday() >= 5),
             time_sin=sin(angle), time_cos=cos(angle))
    if profile == "enriched_optional":
        for key in ("lanes", "maxspeed_kmh"):
            x = _optional_positive(edge.get(key))
            f[key] = -1.0 if x is None else x
            f[key+"_missing"] = int(x is None)
        road = edge.get("road_class") or "unknown"
        if road not in CLASSES:
            raise ValueError("road_class ngoài miền")
        for c in CLASSES:
            f["road_"+c] = int(road == c)
    assert tuple(f) == feature_keys(profile)
    return f


def optional_coverage(edges):
    """Report data availability only; never claim predictive accuracy."""
    values = list(edges.values()) if isinstance(edges, dict) else list(edges)
    n = len(values)
    if not n:
        return {k: {"present": 0, "total": 0} for k in OPTIONAL_KEYS}
    return {
        "lanes": {"present": sum(_optional_positive(e.get("lanes")) is not None for e in values), "total": n},
        "maxspeed_kmh": {"present": sum(_optional_positive(e.get("maxspeed_kmh")) is not None for e in values), "total": n},
        "road_class": {"present": sum((e.get("road_class") or "unknown") not in ("unknown", "") for e in values), "total": n},
    }


def rollout(request, estimate, source="synthetic", interval=None):
    """estimate(features) -> (travel_s, heavy_s); strictly bounded output.

    A route's next edge time is the *predicted* arrival at that edge, not a
    timestamp read from synthetic traversal labels.
    """
    if request.get("schema") != VERSION or request.get("mode") not in MODES:
        raise ValueError("Sai phiên bản hoặc loại xe")
    profile = request.get("feature_profile", FEATURE_PROFILE)
    if profile not in FEATURE_PROFILES:
        raise ValueError("Sai feature_profile")
    mode = request["mode"]
    t0 = when(request["as_of"])
    route_list = request.get("routes", [])
    ids = [r["route_id"] for r in route_list]
    if len(ids) > 3 or len(set(ids)) != len(ids):
        raise ValueError("Cần 0–3 route_id khác nhau")
    if not ids:
        return {"schema": VERSION, "source": source, "feature_profile": profile,
                "status": "unsupported", "advice": None, "results": []}
    if request.get("reference") not in ids:
        raise ValueError("Thiếu tuyến đối chiếu")
    edges = request.get("edges", {})
    results = []
    for lead in (0, 15, 30):
        dep = t0 + timedelta(minutes=lead)
        for r in route_list:
            now = dep
            travel = heavy = length = 0.0
            if not r.get("edge_ids"):
                raise ValueError("Tuyến rỗng")
            for eid in r["edge_ids"]:
                if eid not in edges:
                    raise ValueError("Thiếu edge_id: " + eid)
                e = edges[eid]
                a, b = map(float, estimate(features(e, mode, now, profile)))
                if not (isfinite(a) and isfinite(b) and a > 0 and 0 <= b <= a):
                    raise ValueError("Cần 0 <= heavy_s <= travel_s và travel_s > 0")
                now += timedelta(seconds=a)
                travel += a
                heavy += b
                length += float(e["length_m"])
            low = high = None
            bounds = interval(travel, mode, lead) if interval else None
            if bounds is not None:
                low, high = map(float, bounds)
                if not (isfinite(low) and isfinite(high) and 0 <= low <= travel <= high):
                    raise ValueError("Khoảng dự báo sai")
            results.append(dict(route_id=r["route_id"], lead_min=lead,
                                depart_at=dep.isoformat(), arrive_at=now.isoformat(),
                                length_m=round(length, 3), travel_s=round(travel, 3),
                                heavy_s=round(heavy, 3), eta_low_s=low, eta_high_s=high))
    return dict(schema=VERSION, source=source, feature_profile=profile,
                status="single_route" if len(ids) == 1 else "compare_only",
                advice=None, results=results)


def mock_predict(request):
    def fake(f):
        # ONLY for UI integration. Not a model and not a performance benchmark.
        peak = max(0., -f["time_sin"])
        t = f["length_m"]*(1+peak*.5)/(8.0+f["motorcycle"])
        return t, t*.25*peak
    return rollout(request, fake, source="mock")


def predict(request):
    backend = os.environ.get("DK_BACKEND", "mock")
    if backend == "mock":
        return mock_predict(request)
    if backend == "model":
        from tv2_ai.predictor import predict as real
        result = real(request)
        if result.get("source") != "synthetic" or result.get("schema") != VERSION:
            raise ValueError("Sai nguồn hoặc phiên bản kết quả")
        if result.get("feature_profile") != request.get("feature_profile", FEATURE_PROFILE):
            raise ValueError("Feature profile không khớp giữa app và mô hình")
        return result
    raise ValueError("DK_BACKEND phải là mock hoặc model")
