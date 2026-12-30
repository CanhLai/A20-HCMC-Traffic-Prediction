"""Phase 02 regression tests. Run after training or unpacking the trusted artifact."""
import copy
from datetime import timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from shared import contract as dk
from shared.route_adapter import build_request
from tv2_ai import predictor as model
from tv2_ai.development import check_groups
from tv2_ai.guards import read_json
from tv2_ai.train import fit
from tv2_ai.evaluate import fit_b0

ROOT = Path(__file__).resolve().parents[2]


class Isolation(unittest.TestCase):
    def test_no_cross_split_groups(self):
        windows = {"train": ["2026-01-05"], "val": ["2026-01-06"]}
        row = dict(split="train", run_id="a", pair_id="1", mode="passenger", depart_at="2026-01-05T00:00:00+07:00")
        valid = dict(row, split="val", run_id="b", pair_id="2", depart_at="2026-01-06T00:00:00+07:00")
        self.assertEqual(len(list(check_groups([row, valid], windows))), 2)
        for change in [dict(pair_id="1"), dict(run_id="a"), dict(depart_at=row["depart_at"]),
                       dict(split="test_time"), dict(split="test_area"), dict(split="stress")]:
            with self.assertRaises(ValueError):
                list(check_groups([row, dict(valid, **change)], windows))

    def test_fit_independent_of_validation(self):
        # No learned preprocessing. Perturb both validation targets and covariates.
        edge = dict(length_m=100, mid_lat=10.8, mid_lon=106.69)
        x = np.array([model.vector(dk.features(edge, mode, f"2026-01-05T{h:02}:00:00+07:00"))
                      for h in range(24) for mode in dk.MODES] * 5)
        y = np.stack((20 + x[:, 3], x[:, 3]), axis=1)
        parts = {"train": (x, y, None), "val": (x.copy(), y.copy(), None)}
        nodes, b0 = fit(parts), fit_b0(x, y)
        parts["val"][0][:] = 99
        parts["val"][1][:] = 1000
        self.assertEqual(fit(parts), nodes)
        self.assertEqual(fit_b0(*parts["train"][:2]), b0)

    def test_feature_boundary(self):
        expected = ("length_m", "mid_lat", "mid_lon", "motorcycle", "weekday", "is_weekend", "time_sin", "time_cos")
        self.assertEqual(dk.feature_keys(), expected)
        edge = dict(length_m=100, mid_lat=10.8, mid_lon=106.69)
        base = dk.features(edge, "passenger", "2026-01-05T08:00:00+07:00")
        for name in ("split", "edge_id", "route_id", "pair_id", "run_id", "seed", "traffic_state",
                     "travel_s", "heavy_s", "future_travel_s", *dk.OPTIONAL_KEYS):
            self.assertEqual(dk.features({**edge, name: 999}, "passenger", "2026-01-05T08:00:00+07:00"), base)
            with self.assertRaises(ValueError):
                model.vector({**base, name: 999})
        with self.assertRaises(ValueError):
            model.vector(dict(reversed(list(base.items()))))


class Inference(unittest.TestCase):
    def setUp(self):
        self.req = build_request(read_json(ROOT / "sample/generated_10/S06.json"))
        self.expected = model.predict(self.req)

    def test_no_labels_and_clock_rollout(self):
        req = copy.deepcopy(self.req)
        for e in req["edges"].values():
            for name in dk.OPTIONAL_KEYS:
                e.pop(name)
            e.update(run_id="X", pair_id="X", split="val", travel_s=999, heavy_s=999,
                     future_travel_s=100, entered_at="2099-01-01T00:00:00+07:00")
        req["routes"][0]["route_id"] = req["reference"] = "renamed"
        seen = []
        def record(nodes, f):
            seen.append(f)
            return 300., 0.
        with patch.object(model, "estimate", side_effect=record):
            model.predict(req)
        second = req["edges"][req["routes"][0]["edge_ids"][1]]
        self.assertEqual(seen[1], dk.features(second, req["mode"], dk.when(req["as_of"]) + timedelta(minutes=5)))
        with patch.object(Path, "read_bytes", side_effect=AssertionError("unexpected reload")):
            result = model.predict(req)
        for r in result["results"]:
            r["route_id"] = "R0"
        self.assertEqual(result, self.expected)

    def test_bad_input_or_output(self):
        for bad in (dict(mode="bike"), dict(schema="bad"), dict(feature_profile="enriched_optional")):
            with self.assertRaises(ValueError):
                model.predict(dict(self.req, **bad))
        for invalid in [(float("nan"), 0), (float("inf"), 0), (1, float("inf")), (-1, 0), (0, 0), (2, 3)]:
            with patch.object(model, "estimate", return_value=invalid), self.assertRaises(ValueError):
                model.predict(self.req)
        for invalid in ([], [[0, 0, 0, 1]], [[1, -1]], [[float("nan"), 0]]):
            with self.assertRaises(model.ModelError):
                model.validate_tree(invalid)

    def test_artifact_errors(self):
        data = (model.ARTIFACTS/"tree.json").read_bytes()
        meta = read_json(model.ARTIFACTS/"metadata.json")
        with TemporaryDirectory() as tmp, patch.object(model, "ARTIFACTS", Path(tmp)):
            root = Path(tmp)
            def reject():
                with self.assertRaises(model.ModelError):
                    model.predict(self.req)
            reject()
            (root/"metadata.json").write_text(json.dumps(meta), encoding="utf-8")
            reject()
            (root/"tree.json").write_bytes(data+b"broken")
            reject()
            (root/"tree.json").write_bytes(data)
            with patch.object(Path, "read_bytes", side_effect=PermissionError):
                reject()
            self.assertEqual(model.predict(self.req), self.expected)
            for change in [dict(feature_profile="wrong"), dict(feature_order=meta["feature_order"][::-1]),
                           dict(development_sha256="x"*64), dict(model_version="wrong")]:
                (root/"metadata.json").write_text(json.dumps(dict(meta, **change)), encoding="utf-8")
                reject()
