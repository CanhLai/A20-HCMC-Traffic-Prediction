"""Unit tests for TV3 VIETMAP client, adapter, DK7.2 segmentation, and secret redaction."""

from __future__ import annotations

import math
import os
import unittest
from unittest.mock import MagicMock, patch

import requests

from shared.contract import FEATURE_PROFILE, VERSION, feature_keys, features, mock_predict
from shared.route_adapter import MAX_SEGMENT_M, build_request
from tv3_web import probe_vietmap, save_route_probe
from tv3_web.vietmap_adapter import (
    MODE_TO_VIETMAP_VEHICLE,
    build_vietmap_request,
    get_vietmap_payload,
    vietmap_response_to_payload,
)
from tv3_web.vietmap_client import VietmapError, get_route, is_vietmap_configured

ORIGIN = (10.7725, 106.6980)
DESTINATION = (10.7850, 106.7050)
LONG_COORDS = [
    [106.6980, 10.7725],
    [106.7050, 10.7850],
]


def _make_mock_response(status_code: int = 200, json_data=None, json_raises: bool = False) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    if status_code >= 400:
        err = requests.exceptions.HTTPError(f"HTTP {status_code} for url?apikey=SENTINEL_SECRET_KEY_XYZ")
        err.response = resp
        resp.raise_for_status.side_effect = err
    else:
        resp.raise_for_status.return_value = None
    if json_raises:
        resp.json.side_effect = ValueError("not json")
    else:
        resp.json.return_value = json_data
    return resp


def _sample_vietmap_ok(coords=None, distance_m: float = 1587.0, time_ms: int = 999_999) -> dict:
    return {
        "code": "OK",
        "paths": [
            {
                "distance": distance_m,
                "time": time_ms,
                "points": {
                    "type": "LineString",
                    "coordinates": coords if coords is not None else LONG_COORDS,
                },
            }
        ],
    }


class VietmapClientAndAdapterTests(unittest.TestCase):
    def test_mode_mapping_is_strict(self) -> None:
        self.assertEqual(MODE_TO_VIETMAP_VEHICLE, {"motorcycle": "motorcycle", "passenger": "car"})

    def test_missing_api_key_blocked(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(is_vietmap_configured())
            with self.assertRaises(VietmapError) as ctx:
                get_route(ORIGIN, DESTINATION, vehicle="motorcycle")
            self.assertEqual(ctx.exception.code, "MISSING_API_KEY")
            self.assertEqual(probe_vietmap.main(["--mode", "both"]), 2)
            self.assertEqual(save_route_probe.main(["motorcycle"]), 2)

    def test_vehicle_passed_exactly_and_never_substituted(self) -> None:
        for mode, expected_vehicle in (("motorcycle", "motorcycle"), ("passenger", "car")):
            with self.subTest(mode=mode):
                with patch.dict(os.environ, {"VIETMAP_API_KEY": "DUMMY_TEST_KEY"}, clear=True):
                    with patch("tv3_web.vietmap_client.requests.get", return_value=_make_mock_response(200, _sample_vietmap_ok())) as mock_get:
                        payload = get_vietmap_payload(ORIGIN, DESTINATION, mode=mode, as_of="2026-12-28T07:30:00+07:00")
                        params = dict(mock_get.call_args.kwargs["params"])
                        self.assertEqual(params["vehicle"], expected_vehicle)
                        self.assertEqual(params["points_encoded"], "false")
                        self.assertEqual(payload["mode"], mode)
                        self.assertEqual(payload["source_kind"], "probe")
                        self.assertEqual(payload["routes"][0]["allowed_modes"], [mode])
                        self.assertFalse(payload["routes"][0]["access_verified"])
                        # Provider ETA must never leak into DK7.2 payload
                        self.assertNotIn("time", payload["routes"][0])
                        self.assertNotIn("eta", payload["routes"][0])

    def test_long_route_segmented_under_500m_and_dk72_handoff_passes(self) -> None:
        with patch.dict(os.environ, {"VIETMAP_API_KEY": "DUMMY_TEST_KEY"}, clear=True):
            with patch("tv3_web.vietmap_client.requests.get", return_value=_make_mock_response(200, _sample_vietmap_ok())):
                req = build_vietmap_request(ORIGIN, DESTINATION, mode="motorcycle", as_of="2026-12-28T17:00:00+07:00")
                self.assertEqual(req["schema"], VERSION)
                self.assertEqual(req["feature_profile"], FEATURE_PROFILE)
                self.assertGreater(len(req["edges"]), 3)
                for edge in req["edges"].values():
                    self.assertGreater(edge["length_m"], 0.0)
                    self.assertLessEqual(edge["length_m"], MAX_SEGMENT_M)
                    feat = features(edge, req["mode"], req["as_of"])
                    self.assertEqual(tuple(feat), feature_keys())
                out = mock_predict(req)
                self.assertEqual(out["source"], "mock")
                self.assertEqual(len(out["results"]), 3)
                self.assertTrue(all(0 <= r["heavy_s"] <= r["travel_s"] for r in out["results"]))

    def test_http_errors_and_secret_redaction(self) -> None:
        cases = [
            (401, "AUTH_ERROR"),
            (403, "AUTH_ERROR"),
            (429, "RATE_LIMITED"),
            (500, "UPSTREAM_ERROR"),
            (503, "UPSTREAM_ERROR"),
        ]
        sentinel = "SENTINEL_SECRET_KEY_XYZ"
        with patch.dict(os.environ, {"VIETMAP_API_KEY": sentinel}, clear=True):
            for status_code, expected_code in cases:
                with self.subTest(status=status_code):
                    with patch("tv3_web.vietmap_client.requests.get", return_value=_make_mock_response(status_code)):
                        with self.assertRaises(VietmapError) as ctx:
                            get_route(ORIGIN, DESTINATION, vehicle="motorcycle")
                        self.assertEqual(ctx.exception.code, expected_code)
                        self.assertEqual(ctx.exception.http_status, status_code)
                        self.assertNotIn(sentinel, str(ctx.exception))

            with patch(
                "tv3_web.vietmap_client.requests.get",
                side_effect=requests.exceptions.Timeout(f"timeout https://maps.vietmap.vn?apikey={sentinel}"),
            ):
                with self.assertRaises(VietmapError) as ctx:
                    get_route(ORIGIN, DESTINATION, vehicle="motorcycle")
                self.assertEqual(ctx.exception.code, "TIMEOUT")
                self.assertNotIn(sentinel, str(ctx.exception))

            with patch(
                "tv3_web.vietmap_client.requests.get",
                side_effect=requests.exceptions.ConnectionError(f"failed url?apikey={sentinel}"),
            ):
                with self.assertRaises(VietmapError) as ctx:
                    get_route(ORIGIN, DESTINATION, vehicle="motorcycle")
                self.assertEqual(ctx.exception.code, "NETWORK_ERROR")
                self.assertNotIn(sentinel, str(ctx.exception))

            with patch(
                "tv3_web.vietmap_client.requests.get",
                return_value=_make_mock_response(200, json_raises=True),
            ):
                with self.assertRaises(VietmapError) as ctx:
                    get_route(ORIGIN, DESTINATION, vehicle="motorcycle")
                self.assertEqual(ctx.exception.code, "INVALID_RESPONSE")

            for bad_data in ({"code": "ERROR", "paths": []}, {"code": "OK", "paths": []}, ["bad"]):
                with self.subTest(bad_data=bad_data):
                    with patch("tv3_web.vietmap_client.requests.get", return_value=_make_mock_response(200, bad_data)):
                        with self.assertRaises(VietmapError) as ctx:
                            get_route(ORIGIN, DESTINATION, vehicle="motorcycle")
                        self.assertIn(ctx.exception.code, ("NO_ROUTE", "INVALID_RESPONSE"))

    def test_invalid_inputs_and_geometries_rejected(self) -> None:
        with patch.dict(os.environ, {"VIETMAP_API_KEY": "DUMMY_TEST_KEY"}, clear=True):
            for bad_origin, bad_dest, bad_vehicle in (
                ((True, 106.7), DESTINATION, "motorcycle"),
                ((math.nan, 106.7), DESTINATION, "motorcycle"),
                ((10.7725, 106.6980), (10.7725, 106.69805), "motorcycle"),  # < 30 m
                (ORIGIN, DESTINATION, "bicycle"),
            ):
                with self.subTest(origin=bad_origin, dest=bad_dest, vehicle=bad_vehicle):
                    with self.assertRaises(VietmapError):
                        get_route(bad_origin, bad_dest, vehicle=bad_vehicle)

        # Swapped [lat, lon] fails [-90, 90] latitude check on 106.698
        with self.assertRaises(ValueError):
            vietmap_response_to_payload(_sample_vietmap_ok(coords=[[10.7725, 106.6980], [10.7850, 106.7050]]), "motorcycle")
        # Non-LineString geometry
        with self.assertRaises(ValueError):
            vietmap_response_to_payload(
                {"code": "OK", "paths": [{"points": {"type": "Point", "coordinates": [106.7, 10.8]}}]},
                "motorcycle",
            )
        # Fewer than 2 coordinates
        with self.assertRaises(ValueError):
            vietmap_response_to_payload(_sample_vietmap_ok(coords=[[106.7, 10.8]]), "motorcycle")
        # Boolean coordinate
        with self.assertRaises(ValueError):
            vietmap_response_to_payload(_sample_vietmap_ok(coords=[[True, 10.8], [106.7, 10.8]]), "motorcycle")
        # Zero-length geometry fails build_request
        zero_payload = vietmap_response_to_payload(_sample_vietmap_ok(coords=[[106.7, 10.8], [106.7, 10.8]], distance_m=None), "motorcycle")
        with self.assertRaises(ValueError):
            build_request(zero_payload)
        # Distance mismatch > 15% and > 50 m fails build_request
        mismatch_payload = vietmap_response_to_payload(_sample_vietmap_ok(distance_m=9999.0), "motorcycle")
        with self.assertRaises(ValueError):
            build_request(mismatch_payload)


if __name__ == "__main__":
    unittest.main()
