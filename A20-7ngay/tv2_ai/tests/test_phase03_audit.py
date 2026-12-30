"""Independent regression cases for Phase 03. Only the public fixture has labels here."""
import csv
from contextlib import redirect_stdout
from datetime import timedelta
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from shared import contract as dk
from tv2_ai import phase03_calibration as cal, phase03_evaluate as p3, predictor
from tv2_ai.guards import read_json

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "handoff/phase03_evidence/model_lock.json"
SAMPLE = ROOT / "sample"


class FrozenInputs(unittest.TestCase):
    def test_rehashed_lock_rejects_b0_plan_and_expected_data_substitutions(self):
        for section, field, value in [
            ("baseline_b0", "rates", None),
            ("pre_registered_evaluation_plan", "lead_min_evaluated", [15]),
            ("dataset", "expected_holdout_traversals_sha256", "0" * 64),
            ("model", "eta_interval_policy", {"calibrated": True}),
        ]:
            with self.subTest(field=field):
                lock = read_json(LOCK)
                if field == "rates":
                    b0 = lock[section]
                    b0[field][0][2] *= 2
                    b0["b0_sha256"] = p3.canonical_sha256(b0[field])
                else:
                    lock[section][field] = value
                del lock["lock_sha256"]
                lock["lock_sha256"] = p3.canonical_sha256(lock)
                with self.assertRaises(p3.LockViolationError):
                    p3.verify_lock_against_artifacts(lock)

    def test_rehashed_tree_metadata_and_lock_cannot_move_together(self):
        for change in ("node", "seed", "training_range", "output", "training_commit"):
            with self.subTest(change=change), TemporaryDirectory() as tmp:
                root = Path(tmp)
                lock = read_json(LOCK)
                tree = read_json(predictor.ARTIFACTS / "tree.json")
                meta = tree["metadata"]
                if change == "node":
                    next(n for n in tree["nodes"] if len(n) == 2)[0] += .001
                    lock["model"]["nodes_sha256"] = p3.nodes_sha256(tree["nodes"])
                elif change == "seed":
                    lock["dataset"]["seed"] = meta["seed"] = 121
                elif change == "training_range":
                    meta["training_range"]["weekday"][1] = 99
                else:
                    meta[change] = "invalid"
                del lock["lock_sha256"]
                lock["lock_sha256"] = p3.canonical_sha256(lock)
                data = predictor.encode(tree)
                (root / "tree.json").write_bytes(data)
                (root / "metadata.json").write_bytes(predictor.encode(
                    dict(meta, artifact_sha256=sha256(data).hexdigest())))
                with self.assertRaises(p3.LockViolationError):
                    p3.verify_lock_against_artifacts(lock, root)

    def test_development_manifest_is_checked_before_csv(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for field, value in (("seed", 121), ("time_windows", {}), ("sha256", {})):
                manifest = read_json(p3.DEFAULT_PHASE02_MANIFEST)
                manifest[field] = value
                (folder / "manifest.json").write_bytes(predictor.encode(manifest))
                for fn in (p3.build_lock_manifest, cal.load_dev_with_cal):
                    with self.subTest(field=field, fn=fn.__name__), self.assertRaises(ValueError):
                        fn(folder)


class Gate(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.receipt = self.root / "handoff_receipt.json"
        self.manifest = read_json(p3.DEFAULT_PHASE02_MANIFEST)
        self.tv1 = dict(sender="Thịnh", handoff_date="2026-12-30", schema=dk.VERSION,
                        network_version=self.manifest["network_version"],
                        traversals_sha256=self.manifest["sha256"]["traversals.csv"])
        (self.root / "manifest.json").write_bytes(p3.DEFAULT_PHASE02_MANIFEST.read_bytes())
        for name in ("edges.csv", "traversals.csv"):
            (self.root / name).write_text("sentinel", encoding="utf8")
        real = Path.open

        def forbid(path, *args, **kwargs):
            if path == self.root / "traversals.csv":
                raise AssertionError("premature label access")
            return real(path, *args, **kwargs)

        guard = patch.object(Path, "open", forbid)
        guard.start()
        self.addCleanup(guard.stop)

    def test_direct_loader_cannot_open_official_files(self):
        with self.assertRaises(p3.HoldoutBlockedError):
            p3.load_holdout_splits(self.root, mode="official")

    def test_receipt_fields_are_not_coerced_to_strings(self):
        for field, value in [("sender", None), ("sender", "other"), ("sender", 42),
                             ("handoff_date", "2026-02-30"), ("handoff_date", "2099-01-01"),
                             ("handoff_date", "2026-01-01"), ("handoff_date", True)]:
            self.receipt.write_bytes(predictor.encode(dict(self.tv1, **{field: value})))
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                p3.evaluate_official_holdout(self.root, LOCK, handoff_receipt_path=self.receipt)

    def test_wrong_release_rejected_before_opening_labels(self):
        self.receipt.write_bytes(predictor.encode(self.tv1))
        for key, value in [("seed", 121), ("counts", {}), ("feature_order", []),
                           ("time_windows", {}), ("simulator_version", "other"),
                           ("sha256", dict(self.manifest["sha256"], **{"edges.csv": "0"*64}))]:
            (self.root / "manifest.json").write_bytes(predictor.encode(dict(self.manifest, **{key: value})))
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "manifest"):
                p3.evaluate_official_holdout(self.root, LOCK, handoff_receipt_path=self.receipt)

    def test_aliases_cannot_open_labels_instead_of_json(self):
        for key in ("receipt", "lock"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                trav = self.root / "traversals.csv"
                p3.evaluate_official_holdout(self.root, trav if key == "lock" else LOCK,
                                             handoff_receipt_path=trav if key == "receipt" else None)

    def test_blocked_cannot_succeed_or_replace_results(self):
        dest = self.root / "holdout_evaluation.json"
        dest.write_text("existing", encoding="utf8")
        for extra in ([], ["--allow-blocked"]):
            with self.subTest(extra=extra), redirect_stdout(io.StringIO()) as log:
                with patch("sys.stderr", new=io.StringIO()):
                    try:
                        code = p3.main(["evaluate", "--data", str(self.root), "--lock",
                                        str(LOCK), "--out", str(dest), *extra])
                    except SystemExit as exc:
                        code = exc.code
                self.assertEqual(code, 2)
                self.assertEqual(dest.read_text(encoding="utf8"), "existing")
                if not extra:
                    status = json.loads(log.getvalue())
                    self.assertEqual(status["status"], "BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF")
                    self.assertNotIn("splits", status)
                    self.assertFalse(status["holdout_files_opened"])

    def test_no_fake_fixture(self):
        (self.root / "manifest.json").write_bytes((SAMPLE / "manifest.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "sample"):
            p3.run_fixture_dry_run(self.root)


    def test_unconfirmed_receipt_is_blocked_even_if_fields_match(self):
        self.receipt.write_bytes(predictor.encode(self.tv1))
        result = p3.evaluate_official_holdout(self.root, LOCK, handoff_receipt_path=self.receipt)
        self.assertEqual(result["status"], p3.BLOCKED)
        self.assertFalse(result["holdout_files_opened"])
        with self.assertRaisesRegex(ValueError, "receipt SHA"):
            p3.evaluate_official_holdout(self.root, LOCK, handoff_receipt_path=self.receipt,
                                         receipt_sha256="0" * 64)

    def test_ledger_stops_repeat_after_interrupted_read(self):
        # No real labels or official scores. Intercept the first attempted read.
        self.receipt.write_bytes(predictor.encode(self.tv1))
        digest = sha256(self.receipt.read_bytes()).hexdigest()
        private = self.root / "private"
        edge = self.root / "edges.csv"
        ref = read_json(p3.DEFAULT_PHASE02_MANIFEST)
        ref["sha256"]["edges.csv"] = sha256(edge.read_bytes()).hexdigest()
        original = p3._reference

        def fixture_reference(path, expected):
            return ref if path == self.root / "manifest.json" else original(path, expected)

        with patch.object(p3, "PRIVATE", private), patch.object(p3, "_reference", fixture_reference):
            kwargs = dict(handoff_receipt_path=self.receipt, receipt_sha256=digest)
            with self.assertRaisesRegex(AssertionError, "premature label access"):
                p3.evaluate_official_holdout(self.root, LOCK, **kwargs)
            with self.assertRaises(p3.HoldoutBlockedError):
                p3.evaluate_official_holdout(self.root, LOCK, **kwargs)
        events = [json.loads(line)["event"] for line in (private / "official.jsonl").read_text().splitlines()]
        self.assertEqual(events, ["started", "failed"])
        self.assertFalse((private / "holdout_evaluation.json").exists())

    def test_fixture_rows_reject_pair_day_area_and_crossing_midnight(self):
        data = (SAMPLE / "traversals.csv").read_text(encoding="utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(data)))
        first = rows[0]
        area = next(r for r in rows if r["split"] == "test_area")
        val = next(r for r in rows if r["split"] == "val")
        for row, change, reason in [
            (val, dict(pair_id=first["pair_id"]), "pair_id"),
            (val, dict(depart_at=first["depart_at"]), "date"),
            (area, dict(edge_id=first["edge_id"]), "Area"),
            (first, dict(travel_s="86400"), "day boundary"),
            (first, dict(seq="1"), "sequence"),
        ]:
            with self.subTest(reason=reason), patch.dict(row, change):
                out = io.StringIO()
                writer = csv.DictWriter(out, fieldnames=dk.DATA_COLS)
                writer.writeheader()
                writer.writerows(rows)
                with self.assertRaisesRegex(ValueError, reason):
                    p3._parse_splits(read_json(SAMPLE / "manifest.json"),
                                     (SAMPLE / "edges.csv").read_bytes(), out.getvalue().encode())

    def test_public_result_has_no_label_records(self):
        report = p3.run_fixture_dry_run(SAMPLE)
        public = p3.aggregate_report(report)
        self.assertNotIn("true_travel_s", json.dumps(public))
        self.assertIn("failure_cases", report["splits"]["test_time"])
        self.assertEqual(public["status"], "PASS_FIXTURE_DRY_RUN_ONLY")
        self.assertEqual(p3.fixture_summary(report), read_json(LOCK.parent / "fixture_evaluation_dryrun.json"))


class MatchedMetrics(unittest.TestCase):
    def test_shape_mismatch_never_broadcasts(self):
        for shape in ((1, 2), (2,), (2, 1)):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                p3._metric_block(np.zeros((2, 2)), np.ones(shape))

    def test_hand_calculated_two_routes_and_autoregressive_clock(self):
        dep = "2026-01-05T07:59:50+07:00"
        edges = {"e": dict(area="A", length_m=100, mid_lat=10, mid_lon=106)}
        rows = [dict(pair_id="p", route_id=rid, seq=str(i), edge_id="e", mode="passenger",
                     depart_at=dep, entered_at=(dk.when(dep) + timedelta(seconds=i*5)).isoformat(),
                     travel_s="5", heavy_s="1", split="val")
                for rid, i in (("R0", 0), ("R0", 1), ("R1", 0))]

        def tree(f):
            self.assertEqual(tuple(f), predictor.ORDER)
            return (12., 3.) if p3.hour_of_day(f) == 7 else (8., 1.)

        r = p3.score_split("val", edges, rows, tree, lambda f: (5., 1.), model_version="unit")
        self.assertEqual((r["edge_rows"], r["trip_count"]), (3, 2))
        self.assertEqual(r["edge"]["tree"]["travel_s"]["mae"], 7)
        self.assertEqual(r["trip_plus0"]["tree"]["travel_s"],
                         dict(mae=8.5, rmse=round((149/2)**.5, 5), bias=8.5))
        self.assertEqual(r["trip_plus0"]["tree"]["heavy_s"]["mae"], 2)
        self.assertEqual(r["trip_plus0"]["B0"]["n"], 2)
        self.assertEqual(r["trip_plus0"]["B0"]["travel_s"]["rmse"], 0)

    def test_lodo_excludes_held_day_and_weights_trips(self):
        rows = [dict(day=str(day), mode=m, regime=reg, day_type="weekday",
                     true_travel_s=100+day, pred_tree_travel_s=100,
                     signed_err_travel_s=day, rel_abs_err_travel_s=day/100)
                for day in (1, 2, 40) for m in dk.MODES for reg in ("peak", "off_peak")
                for _ in range(10 if day < 40 else 20)]
        cv = cal._evaluate_lodo_conformal(rows, alphas=(.1,))["nominal_90"]
        for method in cv.values():
            self.assertEqual(method["empirical_coverage"], .5)
            self.assertEqual(method["by_day_coverage"]["40"], 0)
            self.assertEqual(method["n_trips"], 160)
        self.assertEqual(cv["global_symmetric_abs"]["fold_quantiles"][-1]["q_seconds"], 2)
        self.assertEqual(set(cv["stratified_mode_peak_rel"]["fold_quantiles"][-1]["q_rel"].values()), {.02})

    def test_unattainable_finite_sample_rank_rejected(self):
        with self.assertRaises(ValueError):
            cal._conformal_quantile(np.arange(6), .1)
