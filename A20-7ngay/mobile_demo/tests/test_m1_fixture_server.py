"""Unit tests for M1.1 fixture-only API service and HTTP server (U09 parity + strict input validation)."""
from __future__ import annotations

import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

A20_ROOT = Path(__file__).resolve().parents[2]
if str(A20_ROOT) not in sys.path:
    sys.path.insert(0, str(A20_ROOT))

from mobile_demo.api.m1_fixture_service import FIXTURE_PATH, compare_fixture, get_capabilities  # noqa: E402
from mobile_demo.api.m1_server import create_handler  # noqa: E402
from shared.contract import FEATURE_PROFILE, VERSION, mock_predict  # noqa: E402
from shared.route_adapter import build_request  # noqa: E402


class M1FixtureServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        dist_dir = Path(__file__).resolve().parents[1] / "web" / "dist"
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(dist_dir))
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def _get_json(self, path: str) -> tuple[int, dict]:
        try:
            with urllib.request.urlopen(self.base_url + path, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def _post_json(self, path: str, body: dict | str) -> tuple[int, dict]:
        raw = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            self.base_url + path,
            data=raw,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def test_capabilities_safe_and_honest(self) -> None:
        status, data = self._get_json("/api/capabilities")
        self.assertEqual(status, 200)
        self.assertEqual(data["stage"], "PHASE01_SAMPLE_ONLY")
        self.assertTrue(data["sample_available"])
        self.assertFalse(data["live_routing_enabled"])
        self.assertFalse(data["routing_configured"])
        self.assertIsNone(data["route_provider"])
        self.assertEqual(data["mode_availability"], {"sample": True, "live_route_probe": False})
        self.assertEqual(data["backend"], "mock")
        self.assertEqual(data["schema"], VERSION)
        self.assertEqual(data["feature_profile"], FEATURE_PROFILE)
        self.assertEqual(data["timezone"], "Asia/Ho_Chi_Minh")
        text = json.dumps(data)
        self.assertNotIn("apikey", text.lower())
        self.assertNotIn("vietmap_api_key", text.lower())
        self.assertNotIn("D:\\", text)
        self.assertEqual(data, get_capabilities())

    def test_sample_compare_matches_python_contract_exactly(self) -> None:
        raw_fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8-sig"))
        for mode in ("motorcycle", "passenger"):
            for as_of in (
                "2026-12-21T07:30:00+07:00",
                "2026-12-21T16:45:00+07:00",
                "2026-12-21T17:00:00+07:00",
                "2026-12-21T23:50:00+07:00",
            ):
                with self.subTest(mode=mode, as_of=as_of):
                    expected = mock_predict(build_request(raw_fixture, mode=mode, as_of=as_of))
                    status, body = self._post_json(
                        "/api/compare",
                        {"input_type": "sample", "mode": mode, "as_of": as_of},
                    )
                    self.assertEqual(status, 200)
                    self.assertEqual(body["input_type"], "sample")
                    self.assertEqual(body["ui_source"]["route_source_kind"], "fixture")
                    self.assertFalse(body["ui_source"]["is_verified_routing"])
                    self.assertFalse(body["ui_source"]["is_real_traffic"])
                    self.assertTrue(body["request_id"])
                    self.assertEqual(body["dk72_response"], expected)

                    exp_map = {(r["route_id"], r["lead_min"]): r for r in expected["results"]}
                    act_map = {(r["route_id"], r["lead_min"]): r for r in body["dk72_response"]["results"]}
                    self.assertEqual(set(act_map.keys()), set(exp_map.keys()))
                    self.assertEqual(len(act_map), 6)
                    for key, erow in exp_map.items():
                        arow = act_map[key]
                        self.assertEqual(arow["travel_s"], erow["travel_s"])
                        self.assertEqual(arow["heavy_s"], erow["heavy_s"])
                        self.assertEqual(arow["depart_at"], erow["depart_at"])
                        self.assertEqual(arow["arrive_at"], erow["arrive_at"])
                        self.assertIsNone(arow["eta_low_s"])
                        self.assertIsNone(arow["eta_high_s"])

                    routes = body["display_routes"]
                    self.assertEqual(len(routes), 2)
                    self.assertEqual(routes[0]["origin"], routes[1]["origin"])
                    self.assertEqual(routes[0]["destination"], routes[1]["destination"])
                    self.assertGreater(routes[0]["coordinates"][0][0], 100.0)
                    self.assertLess(routes[0]["coordinates"][0][1], 20.0)

    def test_custom_returns_503_without_sample_fallback(self) -> None:
        status, body = self._post_json(
            "/api/compare",
            {
                "input_type": "custom",
                "mode": "motorcycle",
                "as_of": "2026-12-21T17:00:00+07:00",
                "origin": {"lat": 10.7725, "lon": 106.6980},
                "destination": {"lat": 10.8014, "lon": 106.7111},
            },
        )
        self.assertEqual(status, 503)
        self.assertEqual(body["code"], "ROUTING_NOT_CONFIGURED")
        self.assertTrue(body["can_use_sample"])
        self.assertNotIn("display_routes", body)
        self.assertNotIn("dk72_response", body)

    def test_invalid_inputs_rejected_with_400_before_branching(self) -> None:
        cases = [
            # Missing +07:00 offset
            {"input_type": "sample", "mode": "motorcycle", "as_of": "2026-12-21T17:00:00"},
            # Wrong offset
            {"input_type": "sample", "mode": "motorcycle", "as_of": "2026-12-21T17:00:00+00:00"},
            # Malformed offset +06:60 (M1.1 regression from Codex review)
            {"input_type": "sample", "mode": "motorcycle", "as_of": "2026-12-21T17:00:00+06:60"},
            # Custom with invalid as_of MUST return 400, NOT 503 (M1.1 regression)
            {
                "input_type": "custom",
                "mode": "motorcycle",
                "as_of": "bad",
                "origin": {"lat": 10.7725, "lon": 106.6980},
                "destination": {"lat": 10.8014, "lon": 106.7111},
            },
            # Custom with boolean coordinate MUST return 400, NOT 503 (M1.1 regression)
            {
                "input_type": "custom",
                "mode": "motorcycle",
                "as_of": "2026-12-21T17:00:00+07:00",
                "origin": {"lat": True, "lon": 106.6980},
                "destination": {"lat": 10.8014, "lon": 106.7111},
            },
            {
                "input_type": "custom",
                "mode": "motorcycle",
                "as_of": "2026-12-21T17:00:00+07:00",
                "origin": {"lat": 10.7725, "lon": False},
                "destination": {"lat": 10.8014, "lon": 106.7111},
            },
            # Invalid string coordinate
            {
                "input_type": "custom",
                "mode": "motorcycle",
                "as_of": "2026-12-21T17:00:00+07:00",
                "origin": {"lat": "10.7725", "lon": 106.6980},
                "destination": {"lat": 10.8014, "lon": 106.7111},
            },
            # Invalid vehicle mode
            {"input_type": "sample", "mode": "car", "as_of": "2026-12-21T17:00:00+07:00"},
            {
                "input_type": "custom",
                "mode": "bus",
                "as_of": "2026-12-21T17:00:00+07:00",
                "origin": {"lat": 10.7725, "lon": 106.6980},
                "destination": {"lat": 10.8014, "lon": 106.7111},
            },
            # Forbidden extra fields
            {
                "input_type": "sample",
                "mode": "motorcycle",
                "as_of": "2026-12-21T17:00:00+07:00",
                "path": "C:/secret",
            },
            # Identical A and B
            {
                "input_type": "custom",
                "mode": "motorcycle",
                "as_of": "2026-12-21T17:00:00+07:00",
                "origin": {"lat": 10.7725, "lon": 106.6980},
                "destination": {"lat": 10.7725, "lon": 106.6980},
            },
            # Invalid input_type
            {"input_type": "live", "mode": "motorcycle", "as_of": "2026-12-21T17:00:00+07:00"},
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                status, body = self._post_json("/api/compare", payload)
                self.assertEqual(status, 400)
                self.assertEqual(body["code"], "INVALID_REQUEST")
                serialized = json.dumps(body, ensure_ascii=False)
                self.assertNotIn("Traceback", serialized)
                self.assertNotIn("ValueError", serialized)

        status, body = self._post_json("/api/compare", "{invalid json")
        self.assertEqual(status, 400)
        self.assertEqual(body["code"], "INVALID_REQUEST")

    def test_direct_service_call(self) -> None:
        out = compare_fixture("passenger", "2026-12-21T17:00:00+07:00")
        self.assertEqual(out["dk72_response"]["schema"], "DK7.2")
        self.assertEqual(out["dk72_response"]["source"], "mock")
        self.assertEqual(len(out["dk72_response"]["results"]), 6)


if __name__ == "__main__":
    unittest.main()
