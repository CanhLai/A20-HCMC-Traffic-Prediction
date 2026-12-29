"""Integration after training. Spin up a real HTTP handler, forbid provider and mock."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mobile_demo.api import m1_fixture_service as service
from mobile_demo.api.m1_server import create_handler
from shared import contract as dk
from shared.route_adapter import build_request
from tv2_ai import predictor
from tv2_ai.guards import read_json


def start():
    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(Path(__file__).resolve().parents[1]/"web/dist"))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{server.server_port}"


def post(base, payload):
    req = Request(base+"/api/compare", json.dumps(payload).encode(), {"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=10) as resp:
            return resp.status, json.load(resp)
    except HTTPError as exc:
        return exc.code, json.load(exc)


class ModelIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server, cls.thread, cls.base = start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        for guard in (patch.dict(os.environ, DK_BACKEND="model"),
                      patch.object(dk, "mock_predict", side_effect=AssertionError("unexpected mock")),
                      patch.object(service, "get_vietmap_payload", side_effect=AssertionError("unexpected provider"))):
            guard.start()
            self.addCleanup(guard.stop)
        self.payload = dict(input_type="sample", scenario_id="S01", mode="motorcycle", as_of="2026-12-28T17:00:00+07:00")

    def test_json_parity(self):
        n = 0
        for sid in sorted(service.ALLOWED_SCENARIO_IDS):
            raw = read_json(service.GENERATED_10_DIR / f"{sid}.json")
            for mode in dk.MODES:
                for hhmm in ("07:30", "12:00", "17:00", "23:50"):
                    t = f"2026-12-28T{hhmm}:00+07:00"
                    req = build_request(raw, mode=mode, as_of=t)
                    expected = dk.predict(req)
                    self.assertEqual(expected, predictor.predict(req))
                    status, response = post(self.base, dict(self.payload, scenario_id=sid, mode=mode, as_of=t))
                    self.assertEqual(status, 200)
                    self.assertEqual(response["dk72_response"], expected)
                    self.assertEqual((response["scenario_id"], response["mode"]), (sid, mode))
                    self.assertEqual(expected["source"], "synthetic")
                    self.assertEqual(expected["status"], "single_route")
                    self.assertEqual([(r["route_id"], r["lead_min"]) for r in expected["results"]],
                                     [("R0", 0), ("R0", 15), ("R0", 30)])
                    self.assertFalse(response["ui_source"]["is_real_traffic"])
                    n += len(expected["results"])
        print(f"Parity: {n} rows, all JSON values before UI formatting.")
        self.assertEqual(n, 240)

    def test_expected_failures(self):
        for changes in (dict(mode="bike"), dict(scenario_id="S11"), dict(scenario_id=None),
                        dict(model_path="local"), dict(scenario_id="../S01")):
            self.assertEqual(post(self.base, dict(self.payload, **changes))[0], 400)
        for value in ("", "unknown"):
            with patch.dict(os.environ, DK_BACKEND=value):
                self.assertUnavailable()
        with TemporaryDirectory() as folder:
            root = Path(folder)
            meta = read_json(predictor.ARTIFACTS/"metadata.json")
            tree = (predictor.ARTIFACTS/"tree.json").read_bytes()
            with patch.object(predictor, "ARTIFACTS", root):
                self.assertUnavailable()
                (root/"metadata.json").write_text(json.dumps(meta))
                (root/"tree.json").write_bytes(b"bad")
                self.assertUnavailable()
                (root/"tree.json").write_bytes(tree)
                meta["feature_profile"] = "wrong"
                (root/"metadata.json").write_text(json.dumps(meta))
                self.assertUnavailable()
        with patch.object(predictor, "estimate", return_value=(float("nan"), 1)):
            self.assertUnavailable()
        with patch.object(service, "predict", return_value={"source": "mock"}):
            self.assertUnavailable()
        with patch.object(service, "_load_generated_scenario", side_effect=RuntimeError("private sentinel")):
            status, body = post(self.base, self.payload)
            self.assertEqual(status, 500)
            self.assertNotIn("sentinel", str(body))
            self.assertNotIn("dk72_response", body)

    def assertUnavailable(self):
        status, body = post(self.base, self.payload)
        self.assertEqual((status, body["code"], body["can_use_sample"]), (503, "BACKEND_UNAVAILABLE", False))
        self.assertNotIn("dk72_response", body)
        self.assertNotIn(str(predictor.ARTIFACTS), str(body))
