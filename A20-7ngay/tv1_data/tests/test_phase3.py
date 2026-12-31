"""Phase 03 TV1 regression. Only development and FIXTURE_ONLY sentinels."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from mobile_demo.tests.test_model import post, start
from shared import contract as dk
from tv1_data import demo_release, phase3
from tv1_data.generate import digest, write_csv
from tv2_ai import phase03_evaluate as ai


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(ai, "PRIVATE", self.root / "private"))
        self.receipt = self.root / "handoff_receipt.json"
        self.receipt.write_text('{"sender":"FIXTURE_ONLY"}', encoding="utf-8")
        self.sha = digest(self.receipt)
        self.manifest = self.root / "manifest.json"
        self.manifest.write_bytes(ai.DEFAULT_PHASE02_MANIFEST.read_bytes())
        self.ref = ai.read_control(self.manifest)
        self.edge_csv = self.root / "edges.csv"
        edges, _, _ = demo_release.make_network(self.ref["config"])
        write_csv(self.edge_csv, dk.EDGE_COLS, edges.values())
        self.labels = self.root / "traversals.csv"
        self.labels.write_text("FIXTURE_ONLY", encoding="utf-8")
        real_open = Path.open

        def guard(path, *args, **kwargs):
            if path.name == "traversals.csv":
                raise AssertionError("TV1 preflight opened labels")
            return real_open(path, *args, **kwargs)

        self.enterContext(patch.object(Path, "open", guard))
        self.enterContext(patch.object(ai, "evaluate_official_holdout",
                                       side_effect=AssertionError("Attempted to evaluate")))

    def fixture_record(self, **extra):
        # Isolate downstream checks without impersonating a sender.
        return patch.object(ai, "_check_receipt", return_value={
            "traversals_sha256": self.ref["sha256"]["traversals.csv"], **extra})

    def test_no_cross_machine_confirmation_or_no_digest(self):
        with self.assertRaisesRegex(ValueError, "previous attempt"):
            phase3.preflight(self.root, self.sha, False)
        for sha in (None, "", "invalid", "0" * 64):
            with self.subTest(sha=sha), self.assertRaisesRegex(ValueError, "SHA-256"):
                phase3.preflight(self.root, sha, True)

    def test_wrong_sender_and_absent_receipt_blocked(self):
        with self.assertRaisesRegex(ValueError, "sender"):
            phase3.preflight(self.root, self.sha, True)
        self.receipt.unlink()
        with redirect_stdout(StringIO()) as log:
            code = phase3.main(["preflight", "--data", str(self.root),
                                "--receipt-sha256", self.sha, "--confirm-no-prior-run"])
        self.assertEqual(code, 2)
        status = json.loads(log.getvalue())
        self.assertEqual(status["status"], ai.BLOCKED)
        self.assertFalse(status["holdout_files_opened"])

    def test_prior_attempt_blocks_even_if_interrupted(self):
        ai.PRIVATE.mkdir()
        for name in ("official.jsonl", "holdout_evaluation.json", "aggregates.json", "summary.md"):
            path = ai.PRIVATE / name
            path.touch()
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Prior official"):
                phase3.preflight(self.root, self.sha, True)
            path.unlink()

    def test_conflicting_receipt_metadata(self):
        for key, bad in (("source", "real"), ("seed", 121), ("fixture", True),
                         ("simulator_version", "pilot"), ("traversals_sha256", "bad")):
            with self.subTest(key=key), self.fixture_record(**{key: bad}), self.assertRaises(ValueError):
                phase3.preflight(self.root, self.sha, True)

    def test_pilot_or_tampered_manifest_rejected(self):
        with self.fixture_record():
            for key, value in (("seed", 121), ("network_version", "thinh-pilot-1"),
                               ("feature_order", []), ("counts", {}), ("time_windows", {})):
                self.manifest.write_text(json.dumps(dict(self.ref, **{key: value})), encoding="utf-8")
                with self.subTest(key=key), self.assertRaises(ai.LockViolationError):
                    phase3.preflight(self.root, self.sha, True)

    def test_wrong_edges_and_missing_label_file(self):
        with self.fixture_record():
            self.labels.unlink()
            with self.assertRaisesRegex(ValueError, "traversals.csv"):
                phase3.preflight(self.root, self.sha, True)
            self.edge_csv.write_bytes(b"pilot")
            with self.assertRaisesRegex(ValueError, "edges.csv"):
                phase3.preflight(self.root, self.sha, True)

    def test_metadata_only_never_reserves_or_reads(self):
        with self.fixture_record():
            report = phase3.preflight(self.root, self.sha, True)
        self.assertEqual(report["status"], "METADATA_ONLY")
        self.assertFalse(report["labels_sha256_verified"])
        self.assertFalse(report["holdout_files_opened"])
        self.assertFalse(ai.PRIVATE.exists())
        self.assertNotIn(self.sha, json.dumps(report))
        self.assertEqual(set(report["expected_only"]), set(dk.SPLITS))

    def test_alias_to_labels_rejected_before_open(self):
        self.receipt.unlink()
        self.receipt.hardlink_to(self.labels)
        with self.assertRaisesRegex(ValueError, "unaliased"):
            phase3.preflight(self.root, self.sha, True)

    def test_development_refuses_a_full_folder(self):
        with self.assertRaisesRegex(ValueError, "development-only"):
            phase3.development(self.root)


class DevelopmentTests(unittest.TestCase):
    def test_route_sequence_identity_and_clock(self):
        pair = "120:2026-01-05:450:motorcycle:S01"
        row = (pair, "motorcycle", "2026-01-05T07:30:00+07:00", "S01:e")
        paths = {"S01": ["S01:e"]}
        ref = ai.read_control(ai.DEFAULT_PHASE02_MANIFEST)
        self.assertEqual(phase3.summarize_trips([row], paths, ref)["trips"], 1)
        for info in ([row, row], [(*row[:3], "B1:e")], [("other", *row[1:])],
                     [(pair, row[1], "2026-01-05T07:31:00+07:00", row[3])]):
            with self.subTest(info=info), self.assertRaises(ValueError):
                phase3.summarize_trips(info, paths, ref)

    def test_hand_computed_fixture_metrics_use_lai_definition(self):
        # FIXTURE_ONLY. Two errors per target: (+3, -1) and (-1, +1).
        block = ai._metric_block(np.array([[10, 2], [20, 4]]), np.array([[13, 1], [19, 5]]))
        self.assertEqual(block["travel_s"], {"mae": 2, "rmse": 2.23607, "bias": 1})
        self.assertEqual(block["heavy_s"], {"mae": 1, "rmse": 1, "bias": 0})

    def test_compare_denominators_with_fixture_export_only(self):
        # FIXTURE_ONLY. Exercise the real aggregate shape, including +0 and mode groups.
        report = ai.aggregate_report(ai.run_fixture_dry_run())
        ref = ai.read_control(ai.DEFAULT_PHASE02_MANIFEST)
        for name, block in report["splits"].items():
            ref["time_windows"][name] = block["days"]
            ref["counts"]["trips"][name] = 48 if name == "stress" else 96
            ref["counts"]["by_split"][name] = 360 if name == "stress" else 720
        phase3.reconcile_counts(report, ref)
        report["splits"]["test_area"]["trip_plus0_groups"]["passenger"]["B0"]["n"] -= 1
        with self.assertRaisesRegex(ValueError, "mode counts"):
            phase3.reconcile_counts(report, ref)
        fixture = ai.LOCK_PATH.with_name("fixture_evaluation_dryrun.json")
        with self.assertRaisesRegex(ValueError, "provenance"):
            phase3.reconcile(fixture, "0" * 64)

    def test_development_through_real_http_and_corruption(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        demo_release.generate(folder, seed=120, development_only=True)
        self.assertFalse((folder / "traversals.csv").exists())
        report = phase3.development(folder)
        self.assertEqual(report["edges_by_area"], {"A": 115, "B": 30})
        self.assertEqual(set(report["expected_only"]), set(ai.HOLDOUT_SPLITS))
        self.assertEqual(sum(s["trips"] for s in report["observed_development"].values()), 19040)
        self.assertEqual(report["b0_sha256"], ai.B0_SHA)
        trace = report["example"]
        self.assertEqual(tuple(trace["features"]), dk.feature_keys())
        self.assertEqual(trace["label_s"], [31.768484, 31.768484])
        self.assertAlmostEqual(trace["prediction_s"][0], 44.256415, places=6)
        with patch.dict(os.environ, DK_BACKEND="model"):
            server, thread, base = start()
            try:
                status, body = post(base, trace["api_request"])
            finally:
                server.shutdown()
                server.server_close()
                thread.join()
        self.assertEqual(status, 200)
        self.assertEqual(body["dk72_response"], trace["dk72_response"])
        self.assertFalse(body["ui_source"]["is_real_traffic"])
        with (folder / "development.csv").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaisesRegex(ValueError, "development.csv"):
            phase3.development(folder)


if __name__ == "__main__":
    unittest.main()
