"""Từ gốc dự án, chạy python -m tv2_ai.check_phase01 [--route FILE --mode MODE]."""

import argparse
import json
from pathlib import Path

from shared import contract as dk
from shared.route_adapter import build_request
from tv2_ai.guards import number, read_json, text_id, timestamp, validate_request
from tv2_ai.phase01 import KEYS, SAMPLE, fit_models, read_fixture, run_fixture, training_data


def mask(edges):
    return {eid: {k: v for k, v in edge.items() if k not in dk.OPTIONAL_KEYS}
            for eid, edge in edges.items()}


def probe_request(raw, mode):
    """Kiểm tệp bàn giao trước khi adapter có thể ghi đè mode từ dòng lệnh."""
    if not isinstance(raw, dict) or raw.get("source_kind") not in ("probe", "verified"):
        raise ValueError("Cần tệp probe/verified riêng của Khoa cho từng xe")
    if not text_id(raw.get("source_name")):
        raise ValueError("Thiếu nguồn tuyến")
    if mode not in dk.MODES or raw.get("mode") != mode:
        raise ValueError("mode trong tệp không khớp loại xe yêu cầu")
    if raw.get("feature_profile", dk.FEATURE_PROFILE) != dk.FEATURE_PROFILE:
        raise ValueError("Sai feature_profile")
    timestamp(raw.get("as_of"))
    if not text_id(raw.get("network_version")):
        raise ValueError("Thiếu network_version")
    if raw["source_kind"] == "verified" and not all(
            text_id(raw.get(k)) for k in ("license_ref", "evidence_ref")):
        raise ValueError("Thiếu tham chiếu bằng chứng hoặc giấy phép")
    if not isinstance(raw.get("routes"), list):
        raise ValueError("Thiếu danh sách routes")
    for route in raw["routes"]:
        if not isinstance(route, dict) or not text_id(route.get("route_id")):
            raise ValueError("Thiếu route_id")
        allowed = route.get("allowed_modes")
        if (not isinstance(allowed, list) or mode not in allowed
                or any(m not in dk.MODES for m in allowed)):
            raise ValueError("allowed_modes phải là danh sách mã xe DK7.2, có xe yêu cầu")
        if "access_verified" in route and type(route["access_verified"]) is not bool:
            raise ValueError("access_verified phải là boolean")
        geometry = route.get("geometry")
        if not isinstance(geometry, dict) or not isinstance(geometry.get("coordinates"), list):
            raise ValueError("Thiếu geometry.coordinates")
        for point in geometry["coordinates"]:
            if not isinstance(point, list) or len(point) != 2 or not all(map(number, point)):
                raise ValueError("Mỗi vị trí GeoJSON cần hai số [lon,lat]")
        if route.get("distance_m") is not None and not number(route["distance_m"]):
            raise ValueError("distance_m phải là số tính theo mét")
    return build_request(raw)


def check_request(req, models, *, observe=None):
    validate_request(req)
    edges = req.get("edges", {})
    masked = dict(req, edges=mask(edges))
    lengths = [float(e["length_m"]) for e in edges.values()]
    report = dict(mode=req["mode"], routes=len(req["routes"]), edges=len(lengths),
                  length_range_m=[min(lengths), max(lengths)] if lengths else None,
                  optional_coverage=dk.optional_coverage(edges), models={})
    for name, estimate in models.items():
        out = run_fixture(req, observe(name, estimate) if observe else estimate)
        if out != run_fixture(masked, estimate):
            raise AssertionError(f"{name} thay đổi dự báo khi xóa optional tags")
        rows = out["results"]
        report["models"][name] = dict(results=len(rows), unchanged_without_tags=True,
                                      source=out["source"])
        if rows and req.get("route_provenance", {}).get("source_kind") == "fixture":
            report["models"][name]["example"] = rows[0]
    return report


def check(route=None, mode=None):
    edges, train = read_fixture()
    x, y = training_data(edges, train)
    if (x, y) != training_data(mask(edges), train):
        raise AssertionError("Dữ liệu fit thay đổi khi xóa optional tags")
    models = fit_models(x, y)
    length_col = KEYS.index("length_m")
    lengths = [row[length_col] for row in x]
    report = dict(schema=dk.VERSION, feature_profile=dk.FEATURE_PROFILE,
                  feature_order=KEYS, train_rows=len(x), fit_source="fixture",
                  train_length_range_m=[min(lengths), max(lengths)] if lengths else None,
                  train_unchanged_without_tags=True, routing_legality_checked=False,
                  status="PASS_CONTRACT_ONLY", checks={})
    if route is not None:
        raw = read_json(route)
        req = probe_request(raw, mode)
        report["route_source"] = raw["source_kind"]
        report["checks"][mode] = check_request(req, models)
    else:
        raw = json.loads((SAMPLE / "route_geometry_fixture.json").read_text(encoding="utf-8"))
        tagged = json.loads((SAMPLE / "request.json").read_text(encoding="utf-8"))
        if raw["source_kind"] != "fixture":
            raise ValueError("Cần hình học fixture trong sample")
        report["route_source"] = "fixture"
        for vehicle in dk.MODES:
            report["checks"][f"geojson_{vehicle}"] = check_request(
                build_request(raw, mode=vehicle), models)
            report["checks"][f"tagged_{vehicle}"] = check_request(
                dict(tagged, mode=vehicle), models)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--route", type=Path, help="Tệp probe hoặc verified của Khoa")
    parser.add_argument("--mode", choices=dk.MODES)
    args = parser.parse_args()
    if (args.route is None) != (args.mode is None):
        parser.error("Cần truyền đồng thời --route và --mode")
    print(json.dumps(check(args.route, args.mode), indent=2, allow_nan=False))
