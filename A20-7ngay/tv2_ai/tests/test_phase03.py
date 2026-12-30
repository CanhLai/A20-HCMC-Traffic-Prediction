"""Phase 03 regression, lock-integrity, holdout-governance, and calibration tests.

Does NOT require ``tv1_data/demo_release/`` or any private holdout CSV on disk.
Runs in both Windows and Ubuntu CI after ``scripts/demo.py setup``.
"""
from __future__ import annotations

import copy
import csv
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
from tv2_ai import phase03_calibration as cal
from tv2_ai import phase03_evaluate as p3
from tv2_ai.guards import read_json

ROOT = Path(__file__).resolve().parents[2]
LOCK_PATH = ROOT / "handoff" / "phase03_evidence" / "model_lock.json"


class LockIntegrity(unittest.TestCase):
    def test_tracked_lock_matches_local_artifacts(self):
        lock = read_json(LOCK_PATH)
        self.assertEqual(lock["status"], "LOCKED_AWAITING_THINH_HOLDOUT_HANDOFF")
        self.assertFalse(lock["holdout_accessed_during_lock"])
        self.assertEqual(lock["dataset"]["feature_order"], list(model.ORDER))
        self.assertEqual(len(lock["dataset"]["feature_order"]), 8)
        self.assertEqual(lock["model"]["node_count"], 1009)
        self.assertEqual(lock["baseline_b0"]["buckets_count"], 48)
        self.assertIsNone(lock["model"]["eta_interval_policy"]["eta_low_s"])
        self.assertIsNone(lock["model"]["eta_interval_policy"]["eta_high_s"])
        self.assertIsNone(lock["model"]["eta_interval_policy"]["advice"])

        nodes, meta = p3.verify_lock_against_artifacts(lock, model.ARTIFACTS)
        self.assertEqual(len(nodes), 1009)
        self.assertEqual(meta["model_version"], "dk72-demo-tree-v1")
        self.assertEqual(p3.nodes_sha256(nodes), lock["model"]["nodes_sha256"])

    def test_lock_rejects_tampered_artifact_and_manifest(self):
        lock = read_json(LOCK_PATH)
        tree_obj = json.loads((model.ARTIFACTS / "tree.json").read_text(encoding="utf-8"))
        meta = read_json(model.ARTIFACTS / "metadata.json")

        # Tamper a leaf value (still valid tree topology + matching internal metadata)
        tampered_tree = copy.deepcopy(tree_obj)
        for node in tampered_tree["nodes"]:
            if len(node) == 2:
                node[0] = round(node[0] + 0.001, 8)
                break
        tampered_bytes = model.encode(tampered_tree)
        from hashlib import sha256

        tampered_meta = copy.deepcopy(meta)
        tampered_meta["artifact_sha256"] = sha256(tampered_bytes).hexdigest()

        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "tree.json").write_bytes(tampered_bytes)
            (tdir / "metadata.json").write_bytes(model.encode(tampered_meta))
            with self.assertRaises(p3.LockViolationError):
                p3.verify_lock_against_artifacts(lock, tdir)

        for field_path in ("feature_order", "nodes_sha256", "lock_sha256"):
            bad_lock = copy.deepcopy(lock)
            if field_path == "feature_order":
                bad_lock["dataset"]["feature_order"] = list(reversed(model.ORDER))
            elif field_path == "nodes_sha256":
                bad_lock["model"]["nodes_sha256"] = "0" * 64
            else:
                bad_lock["lock_sha256"] = "f" * 64
            with self.assertRaises(p3.LockViolationError):
                p3.verify_lock_against_artifacts(bad_lock, model.ARTIFACTS)


class HoldoutGovernance(unittest.TestCase):
    def test_official_holdout_blocked_without_receipt_and_never_opens_traversals(self):
        with TemporaryDirectory() as tmp:
            fake_dir = Path(tmp)
            # Even if traversals.csv exists, missing receipt MUST NOT open it.
            trav = fake_dir / "traversals.csv"
            trav.write_text("should never be opened", encoding="utf-8")

            real_open = Path.open

            def guarded_open(path_obj, *args, **kwargs):
                if Path(path_obj).name == "traversals.csv":
                    raise AssertionError("traversals.csv must never be opened while blocked")
                return real_open(path_obj, *args, **kwargs)

            with patch.object(Path, "open", guarded_open):
                res = p3.evaluate_official_holdout(
                    fake_dir, LOCK_PATH, handoff_receipt_path=None, strict=False
                )
            self.assertEqual(res["status"], "BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF")
            self.assertTrue(res["model_locked"])
            self.assertFalse(res["holdout_files_opened"])
            self.assertIn("handoff_receipt.json", res["missing"])

            with patch.object(Path, "open", guarded_open):
                with self.assertRaises(p3.HoldoutBlockedError):
                    p3.evaluate_official_holdout(
                        fake_dir, LOCK_PATH, handoff_receipt_path=None, strict=True
                    )

    def test_fixture_mode_rejects_non_fixture_manifest(self):
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            manifest = {
                "schema": dk.VERSION,
                "feature_profile": dk.FEATURE_PROFILE,
                "source": "synthetic",
                "fixture": False,
                "network_version": "a20-synthetic-10-v1",
            }
            (tdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                p3.load_holdout_splits(tdir, mode="fixture")

    def test_tampered_receipt_hash_is_rejected(self):
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "traversals.csv").write_text("dummy", encoding="utf-8")
            receipt = {
                "sender": "Thinh",
                "handoff_date": "2026-12-31",
                "schema": dk.VERSION,
                "network_version": "a20-synthetic-10-v1",
                "traversals_sha256": "a" * 64,
            }
            receipt_path = tdir / "handoff_receipt.json"
            receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
            with self.assertRaises(ValueError):
                p3.evaluate_official_holdout(
                    tdir, LOCK_PATH, handoff_receipt_path=receipt_path, strict=True
                )


class FixtureEvaluationPipeline(unittest.TestCase):
    def test_fixture_dry_run_produces_complete_structure(self):
        report = p3.run_fixture_dry_run(ROOT / "sample")
        self.assertEqual(report["status"], "PASS_FIXTURE_DRY_RUN_ONLY")
        self.assertTrue(report["is_fixture_dry_run"])
        self.assertTrue(report["not_real_holdout_performance"])
        self.assertEqual(list(report["splits"]), ["test_time", "test_area", "stress"])

        for split_name, block in report["splits"].items():
            self.assertEqual(block["split"], split_name)
            self.assertEqual(block["unit"], "seconds")
            self.assertEqual(block["lead_min_evaluated"], [0])
            self.assertFalse(block["plus15_plus30_evaluated"])
            self.assertGreater(block["edge_rows"], 0)
            self.assertGreater(block["trip_count"], 0)
            self.assertIn("drift_vs_fixture_val", block)
            self.assertIn("failure_cases", block)
            self.assertIn("motorcycle", block["edge_groups"])
            self.assertIn("passenger", block["edge_groups"])
            self.assertIn(
                "area:B" if split_name == "test_area" else "area:A",
                block["edge_groups"],
            )
            self.assertEqual(len(block["failure_cases"]["trip_plus0"]["worst_travel_s"]), 5)

    def test_score_split_records_tree_losses_honestly(self):
        edges = {
            "S01:e0": {
                "network_version": "test-v1",
                "area": "A",
                "edge_id": "S01:e0",
                "length_m": "200",
                "mid_lat": "10.78",
                "mid_lon": "106.70",
                "road_class": "unknown",
                "lanes": "",
                "maxspeed_kmh": "",
            }
        }
        rows = [
            {
                "network_version": "test-v1",
                "run_id": "r1",
                "split": "test_time",
                "pair_id": "p1",
                "mode": "motorcycle",
                "depart_at": "2026-02-02T12:00:00+07:00",
                "route_id": "R0",
                "seq": "0",
                "edge_id": "S01:e0",
                "entered_at": "2026-02-02T12:00:00+07:00",
                "travel_s": "25",
                "heavy_s": "0",
            },
            {
                "network_version": "test-v1",
                "run_id": "r1",
                "split": "test_time",
                "pair_id": "p2",
                "mode": "passenger",
                "depart_at": "2026-02-02T12:00:00+07:00",
                "route_id": "R0",
                "seq": "0",
                "edge_id": "S01:e0",
                "entered_at": "2026-02-02T12:00:00+07:00",
                "travel_s": "25",
                "heavy_s": "0",
            },
        ]
        res = p3.score_split(
            "test_time",
            edges,
            rows,
            tree_fn=lambda _f: (40.0, 5.0),
            b0_fn=lambda _f: (25.0, 0.0),
            model_version="degraded-test",
            top_k=2,
        )
        self.assertGreater(len(res["tree_losses_vs_b0"]), 0)
        self.assertTrue(
            any(
                x["level"] == "edge"
                and x["group"] == "hour:other"
                and x["target"] == "travel_s"
                and x["metric"] == "mae"
                for x in res["tree_losses_vs_b0"]
            )
        )
        self.assertIn("all_optional_missing", res["edge_groups"])

    def test_load_holdout_splits_detects_cross_split_leakage(self):
        sample_dir = ROOT / "sample"
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            for fname in ("manifest.json", "edges.csv"):
                (tdir / fname).write_bytes((sample_dir / fname).read_bytes())
            with (sample_dir / "traversals.csv").open(encoding="utf-8-sig", newline="") as src:
                reader = csv.DictReader(src)
                fieldnames = reader.fieldnames
                all_rows = list(reader)
            # Duplicate first train row's run_id into a val row (breaks isolation).
            train_run = all_rows[0]["run_id"]
            for row in all_rows:
                if row["split"] == "val":
                    row["run_id"] = train_run
                    break
            with (tdir / "traversals.csv").open("w", encoding="utf-8", newline="") as dst:
                writer = csv.DictWriter(dst, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(all_rows)
            with self.assertRaisesRegex(ValueError, "run_id"):
                p3._parse_splits(read_json(tdir / "manifest.json"), (tdir / "edges.csv").read_bytes(),
                                 (tdir / "traversals.csv").read_bytes())


class CalibrationAndContractInvariants(unittest.TestCase):
    def test_audit_calibration_lodo_and_keep_null_decision(self):
        edges = {
            "S01:e0": {
                "network_version": "a20-synthetic-10-v1",
                "area": "A",
                "edge_id": "S01:e0",
                "length_m": "300",
                "mid_lat": "10.78",
                "mid_lon": "106.70",
                "road_class": "unknown",
                "lanes": "",
                "maxspeed_kmh": "",
            }
        }

        def make_part(start_day_offset: int, n_days: int):
            xs, ys, info = [], [], []
            base = dk.when("2026-01-05T00:00:00+07:00")
            for d in range(n_days):
                day = base + timedelta(days=start_day_offset + d)
                for hour in (7, 8, 12, 13):
                    for mode in dk.MODES:
                        dep = (day + timedelta(hours=hour)).isoformat()
                        f = dk.features(edges["S01:e0"], mode, dep)
                        t = 120.0 + (20.0 if hour == 7 else 2.0) + (5.0 * (d % 3))
                        h = 30.0 if hour == 7 else 0.0
                        xs.append(model.vector(f))
                        ys.append((t, h))
                        info.append((f"p:{d}:{hour}:{mode}", mode, dep, "S01:e0"))
            return np.asarray(xs), np.asarray(ys), info

        train_part = make_part(0, 7)
        val_part = make_part(7, 7)
        cal_part = make_part(14, 7)
        b0 = {(0, h): (120.0 / 300.0, 0.0) for h in range(24)}
        b0.update({(1, h): (120.0 / 300.0, 0.0) for h in range(24)})
        # Simple constant-rate leaf tree for fast unit test
        nodes = [[125.0 / 300.0, 5.0 / 300.0]]
        report = cal.audit_calibration(
            edges,
            train_part,
            val_part,
            cal_part,
            nodes,
            b0_dict=b0,
            model_version="test-tree",
            nodes_sha="0" * 64,
        )
        self.assertEqual(report["split"], "cal")
        self.assertFalse(report["is_holdout"])
        self.assertEqual(report["cal_trip_count"], 56)
        self.assertEqual(
            report["deployment_decision"]["decision"],
            "KEEP_NULL_PENDING_HOLDOUT_VERIFICATION",
        )
        self.assertIsNone(report["deployment_decision"]["eta_low_s"])
        self.assertIsNone(report["deployment_decision"]["eta_high_s"])
        self.assertIsNone(report["deployment_decision"]["advice"])
        for nominal in ("nominal_80", "nominal_90"):
            for method in ("global_symmetric_abs", "stratified_mode_peak_rel"):
                cov = report["lodo_conformal_cv"][nominal][method]["empirical_coverage"]
                self.assertGreaterEqual(cov, 0.0)
                self.assertLessEqual(cov, 1.0)

    def test_load_dev_with_cal_rejects_holdout_split_rows(self):
        with TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            edges_text = (
                "network_version,area,edge_id,length_m,mid_lat,mid_lon,road_class,lanes,maxspeed_kmh\n"
                "a20-synthetic-10-v1,A,S01:e0,200,10.78,106.70,unknown,,\n"
            )
            dev_text = (
                "network_version,run_id,split,pair_id,mode,depart_at,route_id,seq,edge_id,entered_at,travel_s,heavy_s\n"
                "a20-synthetic-10-v1,120:2026-02-02,test_time,p1,motorcycle,2026-02-02T07:00:00+07:00,R0,0,S01:e0,2026-02-02T07:00:00+07:00,20,0\n"
            )
            (tdir / "edges.csv").write_text(edges_text, encoding="utf-8")
            (tdir / "development.csv").write_text(dev_text, encoding="utf-8")
            from hashlib import sha256

            manifest = {
                "schema": dk.VERSION,
                "feature_profile": dk.FEATURE_PROFILE,
                "feature_order": list(model.ORDER),
                "network_version": "a20-synthetic-10-v1",
                "simulator_version": "demo-flow-1",
                "source": "synthetic",
                "fixture": False,
                "time_windows": {
                    "train": ["2026-01-05"],
                    "val": ["2026-01-06"],
                    "cal": ["2026-01-07"],
                    "test_time": ["2026-02-02"],
                    "test_area": ["2026-02-09"],
                    "stress": ["2026-02-16"],
                },
                "counts": {"by_split": {"train": 1, "val": 1, "cal": 1}},
                "sha256": {
                    "edges.csv": sha256((tdir / "edges.csv").read_bytes()).hexdigest(),
                    "development.csv": sha256((tdir / "development.csv").read_bytes()).hexdigest(),
                },
            }
            (tdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                cal.load_dev_with_cal(tdir)

    def test_production_predictor_keeps_null_intervals_and_advice(self):
        for sid, mode in (("S01", "motorcycle"), ("S06", "passenger")):
            raw = read_json(ROOT / f"sample/generated_10/{sid}.json")
            req = build_request(raw, mode=mode, as_of="2026-12-28T17:00:00+07:00")
            res = model.predict(req)
            self.assertEqual(res["source"], "synthetic")
            self.assertEqual(res["feature_profile"], "geometry_core")
            self.assertIsNone(res["advice"])
            self.assertEqual(len(res["results"]), 3)
            for row in res["results"]:
                self.assertIsNone(row["eta_low_s"])
                self.assertIsNone(row["eta_high_s"])


if __name__ == "__main__":
    unittest.main()
