"""Integration tests for GET /api/demo-routes and POST /api/compare with S01..S10."""
from __future__ import annotations

import io
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

A20_ROOT = Path(__file__).resolve().parents[2]
if str(A20_ROOT) not in sys.path:
    sys.path.insert(0, str(A20_ROOT))

from mobile_demo.api.m1_fixture_service import GENERATED_10_DIR, SYNTHETIC_WARNING_TEXT  # noqa: E402
from mobile_demo.api.m1_server import create_handler  # noqa: E402
from shared.contract import FEATURE_PROFILE, VERSION, feature_keys, features, predict  # noqa: E402
from shared.route_adapter import MAX_SEGMENT_M, build_request  # noqa: E402
from tv3_web.vietmap_client import VietmapError  # noqa: E402


class DemoRoutes10Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        dist_dir = Path(__file__).resolve().parents[1] / "web" / "dist"
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(dist_dir))
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def _get_json(self, path: str) -> tuple[int, dict, dict]:
        try:
            with urllib.request.urlopen(self.base_url + path, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8")), dict(resp.headers)
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8")), dict(exc.headers)

    def _post_json(self, path: str, body: dict) -> tuple[int, dict, dict]:
        req = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8")), dict(resp.headers)
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8")), dict(exc.headers)

    def test_get_demo_routes_safe_and_complete(self) -> None:
        status, data, _ = self._get_json("/api/demo-routes")
        self.assertEqual(status, 200)
        self.assertEqual(data["schema"], VERSION)
        self.assertEqual(data["route_source_kind"], "fixture")
        self.assertFalse(data["access_verified"])
        self.assertFalse(data["navigation_safe"])
        self.assertEqual(data["warning"], SYNTHETIC_WARNING_TEXT)
        scenarios = data["scenarios"]
        self.assertEqual(len(scenarios), 10)
        self.assertEqual([s["id"] for s in scenarios], [f"S{i:02d}" for i in range(1, 11)])
        raw_text = json.dumps(data, ensure_ascii=False)
        for forbidden in ("D:\\", "sample/generated_10", "coordinates", "LineString", ".json", "apikey"):
            self.assertNotIn(forbidden, raw_text)
        for sc in scenarios:
            self.assertEqual(
                set(sc.keys()),
                {"id", "label", "origin", "destination", "synthetic_polyline_length_m", "not_actual_road"},
            )
            self.assertTrue(sc["not_actual_road"])

    def test_all_10_scenarios_x_2_modes_x_3_leads_match_python_contract(self) -> None:
        total_rows = 0
        for idx in range(1, 11):
            sid = f"S{idx:02d}"
            raw = json.loads((GENERATED_10_DIR / f"{sid}.json").read_text(encoding="utf-8"))
            for mode in ("motorcycle", "passenger"):
                as_of = "2026-12-28T23:50:00+07:00" if idx == 10 else "2026-12-28T17:00:00+07:00"
                with self.subTest(scenario_id=sid, mode=mode, as_of=as_of):
                    expected_req = build_request(raw, mode=mode, as_of=as_of)
                    for edge in expected_req["edges"].values():
                        self.assertLessEqual(edge["length_m"], MAX_SEGMENT_M + 0.001)
                    first_eid = expected_req["routes"][0]["edge_ids"][0]
                    self.assertEqual(
                        tuple(features(expected_req["edges"][first_eid], mode, as_of)),
                        feature_keys(),
                    )
                    expected = predict(expected_req)

                    status, body, _ = self._post_json(
                        "/api/compare",
                        {
                            "input_type": "sample",
                            "scenario_id": sid,
                            "mode": mode,
                            "as_of": as_of,
                        },
                    )
                    self.assertEqual(status, 200)
                    self.assertEqual(body["input_type"], "sample")
                    self.assertEqual(body["scenario_id"], sid)
                    self.assertEqual(body["scenario_meta"]["id"], sid)
                    self.assertTrue(body["scenario_meta"]["not_actual_road"])
                    self.assertEqual(body["ui_source"]["app_mode"], "SAMPLE")
                    self.assertEqual(body["ui_source"]["route_source_kind"], "fixture")
                    self.assertEqual(body["ui_source"]["disclaimer_text"], SYNTHETIC_WARNING_TEXT)
                    self.assertFalse(body["ui_source"]["is_verified_routing"])
                    self.assertFalse(body["ui_source"]["is_real_traffic"])
                    self.assertEqual(len(body["display_routes"]), 1)
                    self.assertFalse(body["display_routes"][0]["access_verified"])
                    self.assertEqual(body["dk72_response"], expected)
                    self.assertEqual(body["dk72_response"]["schema"], VERSION)
                    self.assertEqual(body["dk72_response"]["feature_profile"], FEATURE_PROFILE)
                    self.assertEqual([r["lead_min"] for r in body["dk72_response"]["results"]], [0, 15, 30])
                    if idx == 10:
                        self.assertTrue(body["dk72_response"]["results"][1]["depart_at"].startswith("2026-12-29T00:05:00"))
                    total_rows += len(body["dk72_response"]["results"])
        self.assertEqual(total_rows, 60)

    def test_invalid_scenario_ids_and_forbidden_fields_rejected(self) -> None:
        invalid_sids = ["S00", "S11", "S01.json", "../route_geometry_fixture", "", "S01 ", 123, True, ["S01"], {"id": "S01"}]
        for bad_sid in invalid_sids:
            with self.subTest(bad_sid=bad_sid):
                status, body, _ = self._post_json(
                    "/api/compare",
                    {
                        "input_type": "sample",
                        "scenario_id": bad_sid,
                        "mode": "motorcycle",
                        "as_of": "2026-12-28T17:00:00+07:00",
                    },
                )
                self.assertEqual(status, 400)
                self.assertEqual(body["code"], "INVALID_REQUEST")

        for extra_key, extra_val in (
            ("path", "sample/generated_10/S01.json"),
            ("file", "S01.json"),
            ("url", "https://example.com/route.json"),
            ("geometry", {"type": "LineString", "coordinates": []}),
            ("geojson", {}),
            ("apikey", "SECRET"),
        ):
            with self.subTest(extra_key=extra_key):
                status, body, _ = self._post_json(
                    "/api/compare",
                    {
                        "input_type": "sample",
                        "scenario_id": "S01",
                        "mode": "motorcycle",
                        "as_of": "2026-12-28T17:00:00+07:00",
                        extra_key: extra_val,
                    },
                )
                self.assertEqual(status, 400)
                self.assertEqual(body["code"], "INVALID_REQUEST")

    def test_no_mode_mixing_and_no_fallback_from_live_failure(self) -> None:
        status, body, _ = self._post_json(
            "/api/compare",
            {
                "input_type": "custom",
                "scenario_id": "S01",
                "mode": "motorcycle",
                "as_of": "2026-12-28T17:00:00+07:00",
                "origin": {"lat": 10.7725, "lon": 106.6980},
                "destination": {"lat": 10.7850, "lon": 106.7050},
            },
        )
        self.assertEqual(status, 400)
        self.assertEqual(body["code"], "INVALID_REQUEST")

        dist_dir = Path(__file__).resolve().parents[1] / "web" / "dist"
        def fail_upstream(*_a, **_k):
            raise VietmapError("HTTP 503", code="UPSTREAM_ERROR", http_status=503)

        srv = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(dist_dir, route_fetcher=fail_upstream))
        thr = threading.Thread(target=srv.serve_forever, daemon=True)
        thr.start()
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{srv.server_address[1]}/api/compare",
                data=json.dumps({
                    "input_type": "custom",
                    "mode": "motorcycle",
                    "as_of": "2026-12-28T17:00:00+07:00",
                    "origin": {"lat": 10.7725, "lon": 106.6980},
                    "destination": {"lat": 10.7850, "lon": 106.7050},
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=5)
            self.assertEqual(ctx.exception.code, 502)
            payload = json.loads(ctx.exception.read().decode("utf-8"))
            self.assertEqual(payload["code"], "UPSTREAM_ERROR")
            self.assertNotIn("scenario_id", payload)
            self.assertNotIn("dk72_response", payload)
        finally:
            srv.shutdown()
            srv.server_close()
            thr.join(timeout=3)

    def test_no_secret_leak_in_demo_routes_or_compare(self) -> None:
        sentinel = "SENTINEL_SYNTHETIC_LEAK_CHECK_42"
        buf = io.StringIO()
        with patch.dict(os.environ, {"VIETMAP_API_KEY": sentinel}, clear=False), redirect_stderr(buf):
            s1, d1, h1 = self._get_json("/api/demo-routes")
            s2, d2, h2 = self._post_json(
                "/api/compare",
                {
                    "input_type": "sample",
                    "scenario_id": "S03",
                    "mode": "passenger",
                    "as_of": "2026-12-28T17:00:00+07:00",
                },
            )
        self.assertEqual(s1, 200)
        self.assertEqual(s2, 200)
        for blob in (json.dumps(d1), json.dumps(h1), json.dumps(d2), json.dumps(h2), buf.getvalue()):
            self.assertNotIn(sentinel, blob)


if __name__ == "__main__":
    unittest.main()
