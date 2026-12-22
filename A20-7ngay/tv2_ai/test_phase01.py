"""Test bổ sung của TV2. Dùng duy nhất dữ liệu giả trong sample/."""

import copy
import json
import unittest
from datetime import timedelta

from shared import contract as dk
from shared.route_adapter import build_request
from tv2_ai.check_phase01 import check_request, mask, probe_request
from tv2_ai.phase01 import (KEYS, SAMPLE, fit_models, hour_of_day, read_fixture,
                            run_fixture, training_data, vector)
from verify import rows


class Phase01Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((SAMPLE / "route_geometry_fixture.json").read_text(encoding="utf-8"))
        cls.tagged = json.loads((SAMPLE / "request.json").read_text(encoding="utf-8"))
        cls.edges, cls.train = read_fixture()
        cls.x, cls.y = training_data(cls.edges, cls.train)
        cls.models = fit_models(cls.x, cls.y)

    def test_fit_equals_rollout_on_same_first_edge(self):
        self.assertEqual(KEYS, dk.feature_keys("geometry_core"))
        self.assertEqual(len(KEYS), 8)
        for mode in dk.MODES:
            i = next(i for i, r in enumerate(self.train) if r["mode"] == mode)
            row = self.train[i]
            req = dict(self.tagged, mode=mode, as_of=row["entered_at"])
            self.assertEqual(req["routes"][0]["edge_ids"][0], row["edge_id"])
            seen = []

            def record(f):
                seen.append(vector(f))
                return self.models["B0"](f)

            run_fixture(req, record)
            self.assertEqual(seen[0], self.x[i])
            self.assertEqual(seen[0][KEYS.index("motorcycle")], int(mode == "motorcycle"))

    def test_ids_labels_future_and_optional_tags_cannot_change_x(self):
        self.assertEqual(training_data(mask(self.edges), self.train), (self.x, self.y))
        r = dict(self.train[0], run_id="other", route_id="other", pair_id="other",
                 edge_id="new", seq=9, travel_s=101, heavy_s=99)
        edge = dict(self.edges[self.train[0]["edge_id"]], edge_id="new", future_speed=12,
                    travel_s=777, heavy_s=555, seed=999)
        x, y = training_data({"new": edge}, [r])
        self.assertEqual(x, self.x[:1])
        self.assertNotEqual(y, self.y[:1])

    def test_holdout_rows_and_bad_targets_refused(self):
        self.assertEqual(len(self.train), 5040)
        for split in set(dk.SPLITS) - {"train"}:
            with self.assertRaises(ValueError):
                training_data(self.edges, [dict(self.train[0], split=split)])
        for t, h in [(0, 0), (10, 11), (1, -1), (10, "nan"), ("inf", 0)]:
            with self.assertRaises(ValueError):
                training_data(self.edges, [dict(self.train[0], travel_s=t, heavy_s=h)])

    def test_dates_runs_pairs_and_area_are_separate(self):
        ownership = {}
        dates = {k: set() for k in ("train", "val", "cal", "test_time")}
        for r in rows(SAMPLE / "traversals.csv", dk.DATA_COLS):
            split = r["split"]
            for key in ("pair_id", "run_id"):
                self.assertEqual(ownership.setdefault((key, r[key]), split), split)
            area = self.edges[r["edge_id"]]["area"]
            self.assertEqual(area == "B", split == "test_area")
            if split in dates:
                dates[split].add(dk.when(r["depart_at"]).date())
                dates[split].add(dk.when(r["entered_at"]).date())
        windows = list(dates.values())
        for earlier, later in zip(windows, windows[1:]):
            self.assertLess(max(earlier), min(later))

    def test_b0_weighting_vehicle_hour_and_unseen_hour(self):
        def sample(length, hour, mode="motorcycle"):
            e = dict(self.edges["As0"], length_m=length)
            return dk.features(e, mode, f"2026-01-06T{hour:02d}:00:00+07:00")

        for hour in range(24):
            self.assertEqual(hour_of_day(sample(100, hour)), hour)
        x = [vector(sample(100, 7)), vector(sample(300, 7)), vector(sample(100, 8)),
             vector(sample(100, 7, "passenger"))]
        b0 = fit_models(x, [(10, 0), (70, 20), (70, 30), (50, 0)])["B0"]
        self.assertEqual(b0(sample(200, 7)), (40, 10))
        self.assertEqual(b0(sample(200, 8)), (140, 60))
        self.assertEqual(b0(sample(200, 23)), (60, 20))
        self.assertEqual(b0(sample(200, 7, "passenger")), (100, 0))

    def test_missing_tags_both_modes_both_models(self):
        for mode in dk.MODES:
            geo = build_request(self.raw, mode=mode)
            for req in [geo, dict(self.tagged, mode=mode)]:
                report = check_request(req, self.models)
                self.assertEqual(set(report["models"]), {"B0", "tree"})
                for result in report["models"].values():
                    self.assertEqual(result["results"], 6)
                    self.assertEqual(result["source"], "fixture_model")
                    self.assertTrue(result["unchanged_without_tags"])

    def test_rollout_predicted_clock_across_midnight(self):
        req = dict(self.tagged, as_of="2026-01-11T23:59:59+07:00")
        for estimate in self.models.values():
            seen = []

            def record(f):
                result = estimate(f)
                seen.append((f, result))
                return result

            out = run_fixture(req, record)
            entered = dk.when(req["as_of"]) + timedelta(seconds=seen[0][1][0])
            edge = req["edges"][req["routes"][0]["edge_ids"][1]]
            self.assertEqual(seen[1][0], dk.features(edge, req["mode"], entered))
            self.assertEqual(seen[1][0]["weekday"], 0)
            self.assertIsNone(out["advice"])
            for row in out["results"]:
                self.assertIsNone(row["eta_low_s"])
                self.assertIsNone(row["eta_high_s"])
                elapsed = dk.when(row["arrive_at"]) - dk.when(row["depart_at"])
                self.assertAlmostEqual(elapsed.total_seconds(), row["travel_s"], delta=0.001)

    def test_new_pair_and_ids_without_tags(self):
        # Đổi cặp điểm trên hình học giả bằng cách bỏ điểm đầu của tuyến thứ hai.
        raw = copy.deepcopy(self.raw)
        route = raw["routes"][1]
        route["geometry"]["coordinates"].pop(0)
        route["route_id"] = "fixture_new"
        raw.update(routes=[route], reference=route["route_id"])
        for mode in dk.MODES:
            req = build_request(raw, mode=mode)
            req["edges"] = mask(req["edges"])
            for estimate in self.models.values():
                out = run_fixture(req, estimate)
                self.assertEqual(out["status"], "single_route")
                self.assertEqual([r["lead_min"] for r in out["results"]], [0, 15, 30])
                self.assertTrue(all(r["route_id"] == "fixture_new" for r in out["results"]))

    def test_bad_request_rejected(self):
        for override in (dict(schema="DK7.1"), dict(feature_profile="enriched_optional"),
                         dict(as_of="2026-01-05T17:00:00Z"), dict(mode="car")):
            with self.assertRaises(ValueError):
                run_fixture(dict(self.tagged, **override), self.models["tree"])
        with self.assertRaises(ValueError):
            vector(dict.fromkeys(reversed(KEYS), 1))

    def test_probe_preflight_rejects_fixture_and_inconsistent_metadata(self):
        with self.assertRaises(ValueError):
            probe_request(self.raw, "motorcycle")
        # Thử đầu vào sai trong RAM, không tạo tệp probe.
        raw = copy.deepcopy(self.raw)
        raw["source_kind"] = "probe"
        with self.assertRaises(ValueError):
            probe_request(raw, "passenger")
        with self.assertRaises(ValueError):
            probe_request(dict(raw, source_name=" "), "motorcycle")
        raw["routes"][0]["allowed_modes"] = "not_motorcycle"
        with self.assertRaises(ValueError):
            probe_request(raw, "motorcycle")
