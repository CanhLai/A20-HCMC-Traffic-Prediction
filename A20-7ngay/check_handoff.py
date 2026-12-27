"""GATE 01: prove Route Geometry -> Feature Core -> Prediction -> Response.

No network, routing service, or production ML model required for the fixture.
Usage:
 python check_handoff.py
 python check_handoff.py --route path/to/real_route_probe.json --mode motorcycle
 python check_handoff.py --backend fixture_model
 python check_handoff.py --backend model  # only AFTER TV2 has a real predictor
"""
import argparse
import json
import os
from pathlib import Path
from shared.route_adapter import build_request
from shared.contract import (feature_keys, features, optional_coverage,
                             mock_predict, rollout, predict, VERSION, FEATURE_PROFILE)


def fixture_model(req):
    """Fits on TEST FIXTURE, never usable to claim HCMC traffic accuracy."""
    from check_train import train_fixture
    estimate = train_fixture()
    return rollout(req, estimate, source="fixture_model")


def run(route, mode=None, backend="mock", output=None):
    raw = json.loads(Path(route).read_text(encoding="utf-8-sig"))
    req = build_request(raw, mode=mode)
    first = req["routes"][0]["edge_ids"][0]
    feat = features(req["edges"][first], req["mode"], req["as_of"])
    if tuple(feat) != feature_keys():
        raise AssertionError("Không khớp tên/thứ tự đặc trưng")
    if backend == "fixture_model":
        result = fixture_model(req)
    elif backend == "mock":
        result = mock_predict(req)
    elif backend == "model":
        os.environ["DK_BACKEND"] = "model"
        result = predict(req)
    else:
        raise ValueError("backend không hợp lệ")
    assert result["schema"] == VERSION
    assert result["feature_profile"] == FEATURE_PROFILE
    assert len(result["results"]) == len(req["routes"]) * 3
    assert all(0 <= x["heavy_s"] <= x["travel_s"] for x in result["results"])
    coverage = optional_coverage(req["edges"])
    report = dict(schema=VERSION, status="PASS_CONTRACT_ONLY",
                  route_source=raw.get("source_kind"), source_name=raw.get("source_name"),
                  routing_legality_verified=(raw.get("source_kind") == "verified"),
                  backend=result["source"], feature_profile=FEATURE_PROFILE,
                  feature_order=list(feat), feature_example=feat,
                  optional_coverage=coverage, mode=req["mode"],
                  route_count=len(req["routes"]), edge_count=len(req["edges"]),
                  results_count=len(result["results"]),
                  sample_result=result["results"][0],
                  limitation="PASS proves schema/plumbing, NOT ETA or congestion accuracy")
    if output:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--route", default="sample/route_geometry_fixture.json")
    parser.add_argument("--mode", choices=["motorcycle", "passenger"])
    parser.add_argument("--backend", choices=["mock", "fixture_model", "model"], default="mock")
    parser.add_argument("--out", help="Optional path to save handoff proof metadata")
    args = parser.parse_args()
    report = run(args.route, args.mode, args.backend, args.out)
    print(json.dumps(report, ensure_ascii=False, indent=2))
