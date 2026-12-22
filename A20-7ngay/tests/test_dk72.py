"""Regression: one source of feature truth + geometry-only routing handoff."""
import json
import copy
import math
import unittest
from pathlib import Path
from shared.contract import (VERSION, FEATURE_PROFILE, features, feature_keys,
                             optional_coverage, mock_predict, rollout, when)
from shared.route_adapter import build_request

FIXTURE = Path(__file__).resolve().parent.parent/"sample"/"route_geometry_fixture.json"


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_version(self):
        self.assertEqual(VERSION, "DK7.2")
        self.assertEqual(FEATURE_PROFILE, "geometry_core")

    def test_geojson_to_response_for_two_modes(self):
        for mode in ("passenger", "motorcycle"):
            req = build_request(self.raw, mode=mode)
            out = mock_predict(req)
            self.assertEqual(out["source"], "mock")
            self.assertEqual(out["feature_profile"], FEATURE_PROFILE)
            self.assertEqual(len(out["results"]), 6)
            self.assertGreater(out["results"][0]["travel_s"], 0)
            self.assertLessEqual(out["results"][0]["heavy_s"],out["results"][0]["travel_s"])

    def test_core_works_when_all_optional_tags_absent(self):
        req = build_request(self.raw)
        edge = next(iter(req["edges"].values()))
        self.assertIsNone(edge["lanes"])
        self.assertIsNone(edge["maxspeed_kmh"])
        self.assertEqual(edge["road_class"], "unknown")
        feat = features(edge, req["mode"], req["as_of"])
        self.assertEqual(tuple(feat), feature_keys())
        self.assertEqual(len(feat), 8)
        self.assertTrue(all(math.isfinite(float(v)) for v in feat.values()))
        self.assertEqual(optional_coverage(req["edges"])["lanes"]["present"], 0)

    def test_optional_masking_does_not_change_core(self):
        base = {"length_m": 400, "mid_lat": 10.8, "mid_lon": 106.7,
                "road_class": "primary", "lanes": 3, "maxspeed_kmh": 50}
        masked = {"length_m": 400, "mid_lat": 10.8, "mid_lon": 106.7,
                  "road_class": "unknown", "lanes": None, "maxspeed_kmh": None}
        self.assertEqual(features(base,"motorcycle","2026-12-21T07:00:00+07:00"),
                         features(masked,"motorcycle","2026-12-21T07:00:00+07:00"))
        enriched = features(masked,"motorcycle","2026-12-21T07:00:00+07:00", "enriched_optional")
        self.assertEqual(enriched["lanes_missing"],1)
        self.assertEqual(enriched["road_unknown"],1)

    def test_geojson_lon_lat_swap_rejected(self):
        payload = copy.deepcopy(self.raw)
        payload["routes"][0]["geometry"]["coordinates"][0] = [10.8, 106.7]
        with self.assertRaises(ValueError):
            build_request(payload)

    def test_wrong_vehicle_rejected(self):
        payload = copy.deepcopy(self.raw)
        payload["routes"][0]["allowed_modes"] = ["passenger"]
        with self.assertRaises(ValueError):
            build_request(payload, mode="motorcycle")

    def test_verified_route_requires_evidence(self):
        payload = copy.deepcopy(self.raw)
        payload["source_kind"] = "verified"
        with self.assertRaises(ValueError):
            build_request(payload)
        payload["license_ref"] = "licensing documentation"
        payload["source_name"] = "a provider"
        payload["evidence_ref"] = "independent verification record"
        for r in payload["routes"]:
            r["access_verified"] = True
        result = build_request(payload)
        self.assertEqual(result["route_provenance"]["source_kind"], "verified")

    def test_empty_or_flat_geometry_rejected(self):
        payload = copy.deepcopy(self.raw)
        payload["routes"][0]["geometry"]["coordinates"] = [[106.68,10.8],[106.68,10.8]]
        with self.assertRaises(ValueError):
            build_request(payload)

    def test_mismatched_route_distance_rejected(self):
        payload = copy.deepcopy(self.raw)
        payload["routes"][0]["distance_m"] = 100000
        with self.assertRaises(ValueError):
            build_request(payload)

    def test_next_segment_uses_predicted_clock(self):
        req = build_request(self.raw)
        seen = []
        def estim(f):
            seen.append(f["time_sin"])
            return (301.5, 0)
        result = rollout(req, estim, source="fixture_model")
        self.assertEqual(len(result["results"]),6)
        self.assertFalse(math.isclose(seen[0], seen[1]))

    def test_profiles_not_allowed_to_silently_mismatch(self):
        req = build_request(self.raw)
        req["feature_profile"] = "nonexistent"
        with self.assertRaises(ValueError):
            mock_predict(req)

    def test_time_offset_is_required(self):
        with self.assertRaises(ValueError):
            when("2026-12-21T08:00:00")


if __name__ == "__main__":
    unittest.main()
