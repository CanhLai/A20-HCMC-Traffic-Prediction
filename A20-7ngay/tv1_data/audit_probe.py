"""Audit exactly the supplied TV3 payload; never invent or relabel a route."""
import argparse
import json
from pathlib import Path

from shared.contract import features, feature_keys, optional_coverage
from shared.route_adapter import build_request
from tv1_data.generate import digest, save_json


def audit_probe(path, mode=None):
    path = Path(path)
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if mode and mode != raw.get("mode"):
        raise ValueError("Requested mode differs from payload; request the correct probe from Khoa")
    request = build_request(raw)
    coverage = optional_coverage(request["edges"])
    for value in coverage.values():
        value["missing"] = value["total"] - value["present"]
        value["missing_pct"] = round(100 * value["missing"] / value["total"], 2)
    for edge in request["edges"].values():
        if tuple(features(edge, request["mode"], request["as_of"])) != feature_keys():
            raise ValueError("Core feature mismatch")
    missing = [name for name in ("source_name", "license_ref", "evidence_ref") if not raw.get(name)]
    return dict(status="PASS_CONTRACT_ONLY", input_filename=path.name, input_sha256=digest(path),
                source_kind=raw["source_kind"], mode=request["mode"],
                source_name=raw.get("source_name"), license_ref=raw.get("license_ref"),
                evidence_ref=raw.get("evidence_ref"), missing_provenance_fields=missing,
                route_count=len(request["routes"]), edge_count=len(request["edges"]),
                measurement_scope="Normalized inference segments; adapter discards optional provider tags",
                raw_provider_optional_coverage="Not measurable: DK7.2 geometry payload has no per-edge tag table",
                optional_coverage=coverage, feature_order=list(feature_keys()),
                human_verification="Pending independent review; this tool does not approve vehicle access or licensing",
                limitation="Fixture is not a real probe. No raw geometry or API ETA copied to this report.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--route", required=True, type=Path)
    parser.add_argument("--mode", choices=("motorcycle", "passenger"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = audit_probe(args.route, args.mode)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        save_json(args.out, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
