"""HTTP proxy integration tests for SAMPLE vs LIVE_ROUTE_PROBE (offline mocked upstream)."""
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

from mobile_demo.api.m1_fixture_service import get_capabilities  # noqa: E402
from mobile_demo.api.m1_server import create_handler  # noqa: E402
from shared.contract import FEATURE_PROFILE, VERSION  # noqa: E402
from tv3_web.vietmap_client import VietmapError  # noqa: E402

ORIGIN = {"lat": 10.7725, "lon": 106.6980}
DEST = {"lat": 10.7850, "lon": 106.7050}
PROBE_COORDS = [
    [106.6980, 10.7725],
    [106.7015, 10.7790],
    [106.7050, 10.7850],
]


def _probe_payload(mode: str, as_of: str, *, source_kind: str = "probe", allowed_modes=None, access_verified: bool = False, coords=None) -> dict:
    return {
        "schema": VERSION,
        "source_kind": source_kind,
        "source_name": "VIETMAP Route API v4",
        "network_version": "vietmap-route-v4-probe",
        "as_of": as_of,
        "mode": mode,
        "reference": "R0",
        "routes": [
            {
                "route_id": "R0",
                "allowed_modes": [mode] if allowed_modes is None else allowed_modes,
                "access_verified": access_verified,
                "geometry": {
                    "type": "LineString",
                    "coordinates": PROBE_COORDS if coords is None else coords,
                },
            }
        ],
    }


def _serve_with_fetcher(route_fetcher):
    dist_dir = Path(__file__).resolve().parents[1] / "web" / "dist"
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        create_handler(dist_dir, route_fetcher=route_fetcher),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{server.server_address[1]}"


def _post_compare(base_url: str, body: dict) -> tuple[int, dict, dict]:
    req = urllib.request.Request(
        base_url + "/api/compare",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8")), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8")), dict(exc.headers)


class LiveRouteProxyTests(unittest.TestCase):
    def test_capabilities_reflect_configured_key_without_leaking(self) -> None:
        sentinel = "TOP_SECRET_VIETMAP_TOKEN_987654"
        with patch.dict(os.environ, {"VIETMAP_API_KEY": sentinel, "DK_BACKEND": "mock"}, clear=False):
            caps = get_capabilities()
            self.assertEqual(caps["stage"], "PHASE01_LIVE_ROUTE_PROBE")
            self.assertTrue(caps["live_routing_enabled"])
            self.assertTrue(caps["routing_configured"])
            self.assertEqual(caps["route_provider"], "VIETMAP Route API v4")
            self.assertEqual(caps["mode_availability"], {"sample": True, "live_route_probe": True})
            self.assertNotIn(sentinel, json.dumps(caps))

    def test_live_route_probe_motorcycle_passenger_and_overnight(self) -> None:
        calls: list[str] = []

        def fake_fetcher(origin, dest, *, mode, as_of):
            calls.append(mode)
            return _probe_payload(mode, as_of)

        server, thread, base_url = _serve_with_fetcher(fake_fetcher)
        try:
            for mode in ("motorcycle", "passenger"):
                for as_of in ("2026-12-28T07:30:00+07:00", "2026-12-28T23:50:00+07:00"):
                    with self.subTest(mode=mode, as_of=as_of):
                        status, data, _ = _post_compare(
                            base_url,
                            {
                                "input_type": "custom",
                                "mode": mode,
                                "as_of": as_of,
                                "origin": ORIGIN,
                                "destination": DEST,
                            },
                        )
                        self.assertEqual(status, 200)
                        self.assertEqual(data["input_type"], "custom")
                        src = data["ui_source"]
                        self.assertEqual(src["app_mode"], "LIVE_ROUTE_PROBE")
                        self.assertEqual(src["route_source_kind"], "probe")
                        self.assertFalse(src["is_verified_routing"])
                        self.assertFalse(src["is_real_traffic"])
                        self.assertIn("probe", src["badge_text"].lower())
                        self.assertIn("mock", src["disclaimer_text"].lower())
                        dk = data["dk72_response"]
                        self.assertEqual(dk["schema"], VERSION)
                        self.assertEqual(dk["feature_profile"], FEATURE_PROFILE)
                        self.assertEqual(dk["source"], "mock")
                        self.assertEqual(len(dk["results"]), 3)
                        self.assertEqual([r["lead_min"] for r in dk["results"]], [0, 15, 30])
                        self.assertTrue(all(0 <= r["heavy_s"] <= r["travel_s"] for r in dk["results"]))
                        if as_of.endswith("23:50:00+07:00"):
                            self.assertTrue(dk["results"][1]["depart_at"].startswith("2026-12-29T00:05:00"))
                            self.assertTrue(dk["results"][2]["depart_at"].startswith("2026-12-29T00:20:00"))
            self.assertEqual(calls, ["motorcycle", "motorcycle", "passenger", "passenger"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_upstream_errors_never_fallback_to_sample_and_redact_secret(self) -> None:
        sentinel = "LEAK_GUARD_APIKEY_ABC123"
        error_cases = [
            (VietmapError("Missing key", code="MISSING_API_KEY"), 503, "ROUTING_NOT_CONFIGURED"),
            (VietmapError("HTTP 401", code="AUTH_ERROR", http_status=401), 502, "AUTH_ERROR"),
            (VietmapError("HTTP 403", code="AUTH_ERROR", http_status=403), 502, "AUTH_ERROR"),
            (VietmapError("HTTP 429", code="RATE_LIMITED", http_status=429), 429, "RATE_LIMITED"),
            (VietmapError("HTTP 500", code="UPSTREAM_ERROR", http_status=500), 502, "UPSTREAM_ERROR"),
            (VietmapError("HTTP 503", code="UPSTREAM_ERROR", http_status=503), 502, "UPSTREAM_ERROR"),
            (VietmapError("Timeout", code="TIMEOUT"), 504, "TIMEOUT"),
            (VietmapError("No route", code="NO_ROUTE"), 422, "NO_ROUTE_FOR_MODE"),
            (VietmapError("Invalid JSON", code="INVALID_RESPONSE"), 502, "INVALID_ROUTE_GEOMETRY"),
            (VietmapError(f"Conn err {sentinel}", code="NETWORK_ERROR"), 502, "UPSTREAM_ERROR"),
        ]
        stderr_buf = io.StringIO()
        with redirect_stderr(stderr_buf):
            for exc, expected_status, expected_code in error_cases:
                with self.subTest(expected_code=expected_code, msg=str(exc)):
                    def failing_fetcher(*_args, _exc=exc, **_kwargs):
                        raise _exc

                    server, thread, base_url = _serve_with_fetcher(failing_fetcher)
                    try:
                        status, data, headers = _post_compare(
                            base_url,
                            {
                                "input_type": "custom",
                                "mode": "motorcycle",
                                "as_of": "2026-12-28T17:00:00+07:00",
                                "origin": ORIGIN,
                                "destination": DEST,
                            },
                        )
                        self.assertEqual(status, expected_status)
                        self.assertEqual(data["code"], expected_code)
                        self.assertNotIn("display_routes", data)
                        self.assertNotIn("dk72_response", data)
                        self.assertNotIn(sentinel, json.dumps(data, ensure_ascii=False))
                        self.assertNotIn(sentinel, json.dumps(headers, ensure_ascii=False))
                    finally:
                        server.shutdown()
                        server.server_close()
                        thread.join(timeout=3)
        self.assertNotIn(sentinel, stderr_buf.getvalue())

    def test_rejects_fixture_spoofing_disallowed_mode_and_bad_geojson(self) -> None:
        bad_payloads = [
            ("fixture spoof", _probe_payload("motorcycle", "2026-12-28T17:00:00+07:00", source_kind="fixture"), 502, "INVALID_ROUTE_GEOMETRY"),
            ("probe access_verified true", _probe_payload("motorcycle", "2026-12-28T17:00:00+07:00", access_verified=True), 502, "INVALID_ROUTE_GEOMETRY"),
            ("wrong allowed_modes", _probe_payload("motorcycle", "2026-12-28T17:00:00+07:00", allowed_modes=["passenger"]), 422, "NO_ROUTE_FOR_MODE"),
            ("swapped coords", _probe_payload("motorcycle", "2026-12-28T17:00:00+07:00", coords=[[10.77, 106.70], [10.78, 106.71]]), 502, "INVALID_ROUTE_GEOMETRY"),
        ]
        for label, bad_payload, expected_status, expected_code in bad_payloads:
            with self.subTest(label=label):
                server, thread, base_url = _serve_with_fetcher(lambda *_a, _p=bad_payload, **_k: _p)
                try:
                    status, data, _ = _post_compare(
                        base_url,
                        {
                            "input_type": "custom",
                            "mode": "motorcycle",
                            "as_of": "2026-12-28T17:00:00+07:00",
                            "origin": ORIGIN,
                            "destination": DEST,
                        },
                    )
                    self.assertEqual(status, expected_status)
                    self.assertEqual(data["code"], expected_code)
                    self.assertNotIn("dk72_response", data)
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=3)

    def test_model_backend_failure_never_falls_back_to_mock(self) -> None:
        server, thread, base_url = _serve_with_fetcher(
            lambda _o, _d, *, mode, as_of: _probe_payload(mode, as_of)
        )
        try:
            with patch.dict(os.environ, {"DK_BACKEND": "model"}, clear=False):
                status, data, _ = _post_compare(
                    base_url,
                    {
                        "input_type": "custom",
                        "mode": "motorcycle",
                        "as_of": "2026-12-28T17:00:00+07:00",
                        "origin": ORIGIN,
                        "destination": DEST,
                    },
                )
                self.assertEqual(status, 503)
                self.assertEqual(data["code"], "BACKEND_UNAVAILABLE")
                self.assertFalse(data["can_use_sample"])
                self.assertNotIn("dk72_response", data)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_points_too_close_rejected_with_400(self) -> None:
        called = False

        def should_not_call(*_a, **_k):
            nonlocal called
            called = True
            return _probe_payload("motorcycle", "2026-12-28T17:00:00+07:00")

        server, thread, base_url = _serve_with_fetcher(should_not_call)
        try:
            status, data, _ = _post_compare(
                base_url,
                {
                    "input_type": "custom",
                    "mode": "motorcycle",
                    "as_of": "2026-12-28T17:00:00+07:00",
                    "origin": {"lat": 10.7725, "lon": 106.6980},
                    "destination": {"lat": 10.7725, "lon": 106.69805},
                },
            )
            self.assertEqual(status, 400)
            self.assertEqual(data["code"], "INVALID_REQUEST")
            self.assertFalse(called)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
