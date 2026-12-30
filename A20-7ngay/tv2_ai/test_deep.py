"""Các ca gãy tại biên TV1/TV2/TV3. Mọi dữ liệu thay đổi chỉ tồn tại trong test."""

import csv
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from shared import contract as dk
from shared.route_adapter import build_request
from tv2_ai import gate01
from tv2_ai.check_phase01 import check_request, probe_request
from tv2_ai.guards import read_json, validate_response
from tv2_ai.phase01 import (KEYS, SAMPLE, fit_models, read_dataset, read_fixture,
                            run_fixture, training_data, vector)
from verify import check as verify


class Boundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = read_json(SAMPLE / "route_geometry_fixture.json")
        cls.models = fit_models(*training_data(*read_fixture()))

    def one(self, length):
        req = build_request(self.raw)
        edge = dict(next(iter(req["edges"].values())), edge_id="x", length_m=length)
        req.update(edges={"x": edge}, routes=[dict(route_id="R0", edge_ids=["x"])])
        return req

    def test_csv_geojson_same_segment_and_frozen_order(self):
        # Giá trị CSV cố định độc lập với kết quả adapter, làm tròn theo DK7.2.
        self.assertEqual(KEYS, ("length_m", "mid_lat", "mid_lon", "motorcycle",
                                "weekday", "is_weekend", "time_sin", "time_cos"))
        csv_data = ",".join(dk.EDGE_COLS) + "\nfixture-geometry-1,A,E,490.243653,10.801,106.682,unknown,,\n"
        edge = next(csv.DictReader(io.StringIO(csv_data)))
        for mode in dk.MODES:
            req = build_request(self.raw, mode=mode)
            sample = dict(edge_id="E", mode=mode, entered_at=req["as_of"], split="train",
                          network_version=req["network_version"], travel_s="70", heavy_s="0")
            x, _ = training_data({"E": edge}, [sample])
            seen = []

            def record(f):
                seen.append(vector(f))
                return self.models["tree"](f)

            run_fixture(req, record)
            self.assertEqual(x[0], seen[0])

    def test_seconds_rounding_and_extreme_lengths(self):
        for estimate in self.models.values():
            for length in (0.01, 50000):
                out = run_fixture(self.one(length), estimate)
                self.assertEqual(len(out["results"]), 3)
                self.assertEqual(out["results"][0]["length_m"], length)
            for invalid in (0.001, 0, -1, float("nan"), float("inf"), True):
                with self.assertRaises(ValueError):
                    run_fixture(self.one(invalid), estimate)

    def test_wrong_ids_versions_types_and_empty_routes(self):
        req = self.one(100)
        for seq in ("xx", ["missing"], [False], []):
            req["routes"][0]["edge_ids"] = seq
            with self.assertRaises(ValueError):
                run_fixture(req, self.models["B0"])
        for changes in (dict(edge_id="other"), dict(network_version="old"),
                        dict(mid_lat=False), dict(mid_lon=181), dict(mid_lat="nan")):
            req = self.one(100)
            req["edges"]["x"].update(changes)
            with self.assertRaises(ValueError):
                run_fixture(req, self.models["B0"])
        req.update(routes=[], edges={})
        self.assertIsNone(check_request(req, self.models)["length_range_m"])
        for estimate in self.models.values():
            self.assertEqual(run_fixture(req, estimate)["status"], "unsupported")
        with self.assertRaises(ValueError):
            build_request(dict(self.raw, routes=[]))

    def test_many_close_and_repeated_midpoints(self):
        req = self.one(3)
        seq = [f"e{i}" for i in range(512)]
        req["routes"][0]["edge_ids"] = seq
        req["edges"] = {eid: dict(req["edges"]["x"], edge_id=eid,
                                   mid_lat=10.8 + (i % 2)*1e-8) for i, eid in enumerate(seq)}
        for estimate in self.models.values():
            result = run_fixture(req, estimate)
            self.assertEqual([r["length_m"] for r in result["results"]], [1536]*3)

    def test_time_leads_across_week_month_year(self):
        for date in ("2026-01-30", "2026-01-31", "2026-12-31"):
            req = dict(build_request(self.raw), as_of=date + "T23:59:58+07:00")
            for model in self.models.values():
                seen = []

                def record(f):
                    seen.append(f)
                    return model(f)

                out = run_fixture(req, record)
                self.assertEqual(len(seen), 18)
                index = 0
                for lead in (0, 15, 30):
                    for route in req["routes"]:
                        now = dk.when(req["as_of"]) + timedelta(minutes=lead)
                        for eid in route["edge_ids"]:
                            expected = dk.features(req["edges"][eid], req["mode"], now)
                            self.assertEqual(seen[index], expected)
                            now += timedelta(seconds=model(expected)[0])
                            index += 1
                        row = next(r for r in out["results"]
                                   if r["lead_min"] == lead and r["route_id"] == route["route_id"])
                        self.assertEqual(row["arrive_at"], now.isoformat())

    def test_invalid_time_or_vehicle(self):
        for suffix in ("", "Z", "+08:00", "+06:60", "+07:60"):
            with self.assertRaises(ValueError):
                run_fixture(dict(self.one(10), as_of="2026-01-01T10:00:00" + suffix),
                            self.models["tree"])
        for bad in ("car", "Motorcycle", 1, ["passenger"], None):
            with self.assertRaises(ValueError):
                run_fixture(dict(self.one(10), mode=bad), self.models["B0"])

    def test_probe_source_override_and_substring(self):
        raw = dict(deepcopy(self.raw), source_kind="probe")
        with self.assertRaises(ValueError):
            probe_request(raw, "passenger")
        with self.assertRaises(ValueError):
            probe_request(dict(raw, source_name="  "), "motorcycle")
        for bad in ("not_motorcycle", ["motorcycle", "car"], None):
            raw["routes"][0]["allowed_modes"] = bad
            with self.assertRaises(ValueError):
                probe_request(raw, "motorcycle")

    def test_geometry_rejects_malformed_points_and_distance(self):
        raw = dict(deepcopy(self.raw), source_kind="probe")
        for point in ([10.8, 106.68], [106, 91], [False, 10], ["106", 10],
                      [float("inf"), 10], [106]):
            raw["routes"][0]["geometry"]["coordinates"][0] = point
            with self.assertRaises(ValueError):
                probe_request(raw, "motorcycle")
        raw = dict(deepcopy(self.raw), source_kind="probe")
        raw["routes"][0]["distance_m"] = 1.039932
        with self.assertRaises(ValueError):
            probe_request(raw, "motorcycle")

    def test_bad_response_even_after_valid_rollout(self):
        req = self.one(250)
        baseline = run_fixture(req, self.models["B0"])
        for changes in (dict(arrive_at=req["as_of"]), dict(depart_at="2026-01-01T00:00:00+07:00"),
                        dict(travel_s=float("nan")), dict(heavy_s=9999), dict(heavy_s=-1),
                        dict(eta_low_s=0), dict(lead_min=15), dict(length_m=0.25)):
            out = deepcopy(baseline)
            out["results"][0].update(changes)
            with self.assertRaises(ValueError):
                validate_response(req, out)
        for changes in (dict(source="synthetic"), dict(schema="DK7.1"), dict(results=[]),
                        dict(feature_profile="enriched_optional"), dict(advice="R0")):
            with self.assertRaises(ValueError):
                validate_response(req, dict(baseline, **changes))

    def test_missing_official_model_does_not_fall_back_to_mock(self):
        with patch.dict(os.environ, DK_BACKEND="model"), patch.dict(
                "sys.modules", {"tv2_ai.predictor": None}):
            with self.assertRaises(ModuleNotFoundError):
                dk.predict(self.one(100))


class HandoffTests(unittest.TestCase):
    """Dữ liệu cực nhỏ cho kiểm thử bộ đọc, không phải pilot hoặc bằng chứng tuyến."""

    def setUp(self):
        tmp = TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        manifest = dict(schema=dk.VERSION, feature_profile=dk.FEATURE_PROFILE,
                        source="synthetic", fixture=False, network_version="unit-test", seed=1,
                        note="TEST ONLY", config={}, heavy_definition="always zero")
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.write("edges.csv", dk.EDGE_COLS, [
            ["unit-test", area, area, 100, 10.8, 106.7, "unknown", "", ""] for area in "AB"])
        self.data = []
        for i, split in enumerate(dk.SPLITS):
            ts = f"2026-01-0{i+1}T07:00:00+07:00"
            for mode in dk.MODES:
                self.data.append(["unit-test", str(i), split, str(i)+mode, mode, ts, "R0", 0,
                                  "B" if split == "test_area" else "A", ts, 12, 0])
        self.write("traversals.csv", dk.DATA_COLS, self.data)

    def write(self, name, fields, data):
        with (self.root / name).open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerows([fields, *data])

    def inputs(self):
        paths = []
        for mode in dk.MODES:
            p = self.root / (mode + ".json")
            raw = read_json(SAMPLE / "route_geometry_fixture.json")
            raw.update(source_kind="probe", source_name="UNIT TEST ONLY", mode=mode)
            # Đầu vào giả chỉ cho nhánh kiểm tệp. Không xuất file ra khỏi thư mục tạm.
            raw["routes"] = raw["routes"][:1]
            raw["routes"][0]["allowed_modes"] = [mode]
            raw["routes"][0]["geometry"]["coordinates"] = raw["routes"][0]["geometry"]["coordinates"][:2]
            p.write_text(json.dumps(raw), encoding="utf-8")
            paths.append(p)
        return paths

    def test_technical_success_never_approves_gate(self):
        result = gate01.run(self.root, *self.inputs())
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["gate"], "GATE01_BLOCKED")
        for mode in dk.MODES:
            report = result["checks"][mode]
            self.assertFalse(report["routing_legality_checked"])
            self.assertEqual(report["range_reference"], "pilot")
            self.assertEqual(report["models"]["B0"]["outside_train"]["length_m"], 3)
            self.assertEqual(report["models"]["tree"]["results"], 3)

    def test_failures_are_independent_and_no_fixture_substitution(self):
        bike, car = self.inputs()
        bike.write_text('{"mode":"passenger","mode":"motorcycle"}', encoding="utf-8")
        result = gate01.run(SAMPLE, bike, car)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("fixture", result["checks"]["pilot"]["reason"])
        self.assertIn("Trùng khóa", result["checks"]["motorcycle"]["reason"])
        self.assertEqual(result["checks"]["passenger"]["status"], "PASS")
        self.assertEqual(result["checks"]["passenger"]["range_reference"], "fixture")

    def test_label_overlaps_next_split_despite_valid_departure(self):
        self.data[0][5] = self.data[0][9] = "2026-01-01T23:59:59+07:00"
        self.write("traversals.csv", dk.DATA_COLS, self.data)
        with redirect_stdout(io.StringIO()):
            verify(self.root)  # kiểm tra chung chỉ xét ngày xuất phát
        with self.assertRaisesRegex(ValueError, "ranh giới"):
            read_dataset(self.root, fixture=False)

    def test_global_mode_coverage_does_not_prove_train_coverage(self):
        self.write("traversals.csv", dk.DATA_COLS, self.data[1:])
        with redirect_stdout(io.StringIO()):
            verify(self.root)
        with self.assertRaisesRegex(ValueError, "loại xe"):
            read_dataset(self.root, fixture=False)
