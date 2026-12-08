"""Real-model integration tests for Porto ETA Planner service adapter."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

APP_DIR = Path(__file__).resolve().parents[1]
V2_DIR = APP_DIR.parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))
if str(V2_DIR / "inference" / "src") not in sys.path:
    sys.path.insert(0, str(V2_DIR / "inference" / "src"))

import eta_service  # noqa: E402
from utils.constants import HORIZONS, OD_ORDER  # noqa: E402
from utils.datetime_utils import LISBON  # noqa: E402
from utils.planner_service import (  # noqa: E402
    AppServiceError,
    AppValidationError,
    load_eta_service,
    run_single_prediction,
    run_slot_comparison,
)


class TestPlannerServiceIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.service = load_eta_service()
        cls.raw_service = eta_service.ETAService()

    def test_loads_bundled_model_without_external_workspaces(self) -> None:
        forbidden = (
            "thinh-data-handoff",
            "lai-ml-retrain",
            "lai-ml-gate02",
            "lai-ml-gate03",
        )
        accessed_forbidden: list[str] = []

        def audit_hook(event: str, args: tuple[object, ...]) -> None:
            if event == "open" and args and isinstance(args[0], (str, os.PathLike)):
                path_lower = str(args[0]).lower()
                if any(token in path_lower for token in forbidden):
                    accessed_forbidden.append(str(args[0]))

        sys.addaudithook(audit_hook)
        with patch.dict(os.environ, {"PORTO_WORKSPACE": str(V2_DIR / "does-not-exist")}):
            isolated_svc = load_eta_service()
            pred = run_single_prediction(
                isolated_svc,
                "OD_MAIN",
                date(2014, 5, 14),
                time(8, 0),
                30,
            )
            self.assertGreater(pred["predicted_travel_time_min"], 0)
        self.assertEqual(accessed_forbidden, [])

    def test_corrupted_or_missing_artifact_fails_closed_with_friendly_error(self) -> None:
        with tempfile.TemporaryDirectory(dir=V2_DIR) as td:
            bad_model = Path(td) / "corrupted.joblib"
            bad_model.write_bytes(b"corrupted-model-bytes")
            with self.assertRaises(AppServiceError) as ctx:
                load_eta_service(model_path=bad_model)
            self.assertEqual(ctx.exception.code, "artifact_checksum_mismatch")
            self.assertIn("SHA-256", ctx.exception.user_message)

            missing_model = Path(td) / "missing.joblib"
            with self.assertRaises(AppServiceError) as ctx_missing:
                load_eta_service(model_path=missing_model)
            self.assertEqual(ctx_missing.exception.code, "artifact_load_failed")

    def test_all_ods_and_horizons_match_real_model_with_no_synthetic_values(self) -> None:
        dep_date = date(2014, 5, 14)
        dep_time = time(8, 0)
        iso = "2014-05-14T08:00:00+01:00"

        for od in OD_ORDER:
            horizon_etas = set()
            horizon_ptimes = set()
            for h in HORIZONS:
                expected = self.raw_service.predict(od, iso, h)
                actual = run_single_prediction(self.service, od, dep_date, dep_time, h)
                # Exact match to bundled model output — guarantees no synthetic predictions.
                self.assertEqual(
                    actual["predicted_travel_time_min"],
                    expected["predicted_travel_time_min"],
                )
                self.assertEqual(actual["raw"], expected)
                self.assertEqual(actual["model_name"], "HistoricalMedian")
                self.assertEqual(actual["dataset_version"], "porto-od-v2.0.0")
                self.assertEqual(actual["horizon_min"], h)

                # Verify arrival time calculation on UTC timeline converted to Europe/Lisbon.
                dep_utc = datetime.fromisoformat(iso).astimezone(timezone.utc)
                expected_arr_lisbon = (
                    dep_utc + timedelta(minutes=expected["predicted_travel_time_min"])
                ).astimezone(LISBON)
                self.assertEqual(
                    actual["predicted_arrival_local"],
                    expected_arr_lisbon.isoformat(),
                )
                horizon_etas.add(actual["predicted_travel_time_min"])
                horizon_ptimes.add(actual["prediction_time_utc"])

            # Historical Median produces identical ETA across all 4 horizons for same departure.
            self.assertEqual(len(horizon_etas), 1)
            self.assertEqual(len(horizon_ptimes), 4)

    def test_input_validation_errors(self) -> None:
        with self.assertRaises(AppValidationError) as ctx_od:
            run_single_prediction(self.service, "INVALID_OD", date(2014, 5, 14), time(8, 0), 30)
        self.assertEqual(ctx_od.exception.code, "invalid_od")

        for bad_h in (0, 20, True, "30", None):
            with self.assertRaises(AppValidationError) as ctx_h:
                run_single_prediction(
                    self.service,
                    "OD_MAIN",
                    date(2014, 5, 14),
                    time(8, 0),
                    bad_h,  # type: ignore[arg-type]
                )
            self.assertEqual(ctx_h.exception.code, "invalid_horizon")

        with self.assertRaises(AppValidationError):
            run_single_prediction(self.service, "OD_MAIN", None, time(8, 0), 30)
        with self.assertRaises(AppValidationError):
            run_single_prediction(self.service, "OD_MAIN", date(2014, 5, 14), None, 30)

        # Spring-forward nonexistent DST timestamp
        with self.assertRaises(AppValidationError) as ctx_dst:
            run_single_prediction(self.service, "OD_MAIN", date(2014, 3, 30), time(1, 30), 30)
        self.assertEqual(ctx_dst.exception.code, "dst_nonexistent")

        # Prediction time before frozen training cutoff (2014-03-16T23:42:55+00:00)
        with self.assertRaises(AppValidationError) as ctx_cut:
            run_single_prediction(self.service, "OD_MAIN", date(2014, 3, 16), time(23, 55), 30)
        self.assertEqual(ctx_cut.exception.code, "before_training_cutoff")

    def test_ambiguous_dst_prediction_and_fold_comparison(self) -> None:
        p0 = run_single_prediction(self.service, "OD_MAIN", date(2014, 10, 26), time(1, 30), 30, fold=0)
        p1 = run_single_prediction(self.service, "OD_MAIN", date(2014, 10, 26), time(1, 30), 30, fold=1)

        self.assertTrue(p0["is_ambiguous_dst"] and p1["is_ambiguous_dst"])
        self.assertNotEqual(p0["prediction_time_utc"], p1["prediction_time_utc"])
        self.assertEqual(p0["predicted_travel_time_min"], p1["predicted_travel_time_min"])

        comp = run_slot_comparison(
            self.service,
            "OD_MAIN",
            p0["planned_departure_local"],
            [p1["planned_departure_local"]],
            30,
        )
        self.assertTrue(comp["all_durations_tied"])
        self.assertEqual(comp["predicted_duration_range_min"], 0.0)
        self.assertIsNone(comp["recommended_departure"])
        # Distinct offset labels rendered for identical wall clock 01:30
        labels = [r["departure_label"] for r in comp["rows"]]
        self.assertIn("01:30 (UTC+01:00)", labels)
        self.assertIn("01:30 (UTC+00:00)", labels)
        # Earliest arrival is fold=0 (UTC+01:00), one hour earlier on UTC timeline.
        self.assertEqual(comp["earliest_arrival_rows"][0]["departure_label"], "01:30 (UTC+01:00)")

    def test_out_of_period_and_fallback_flags(self) -> None:
        in_window = run_single_prediction(self.service, "OD_MAIN", date(2014, 5, 14), time(8, 0), 30)
        self.assertFalse(in_window["is_out_of_historical_period"])
        self.assertFalse(in_window["is_outside_2013_2014"])
        self.assertFalse(in_window["is_fallback"])

        # Dates between 2014-07-01 00:38 and 2014-07-06 have no actual observed trips
        test_gap = run_single_prediction(self.service, "OD_MAIN", date(2014, 7, 4), time(10, 0), 30)
        self.assertEqual(test_gap["period_status"], "historical_test_gap_no_observations")
        self.assertTrue(test_gap["is_out_of_historical_period"])
        self.assertFalse(test_gap["is_outside_2013_2014"])
        self.assertTrue(any("01/07/2014 00:37" in w and "07/07/2014" in w for w in test_gap["warnings_vi"]))

        future_2026 = run_single_prediction(self.service, "OD_MAIN", date(2026, 11, 18), time(8, 0), 30)
        self.assertTrue(future_2026["is_out_of_historical_period"])
        self.assertTrue(future_2026["is_outside_2013_2014"])
        self.assertTrue(any("2013–2014" in w for w in future_2026["warnings_vi"]))

        # OD_MAIN weekend 20:00 has 8 training trips (<10) -> od_fallback
        fallback = run_single_prediction(self.service, "OD_MAIN", date(2014, 5, 17), time(20, 0), 30)
        self.assertTrue(fallback["is_fallback"])
        self.assertEqual(fallback["coverage"]["kind"], "od_fallback")
        self.assertEqual(fallback["coverage"]["bin_training_trips"], 8)

    def test_slot_comparison_differentiates_duration_vs_arrival_and_reference(self) -> None:
        primary = "2014-05-14T16:00:00+01:00"
        candidates = [
            "2014-05-14T18:00:00+01:00",
            "2014-05-14T20:00:00+01:00",
            "2014-05-14T22:00:00+01:00",
        ]
        comp = run_slot_comparison(
            self.service,
            "OD_MAIN",
            primary,
            candidates,
            30,
            reference_departure_iso=primary,
        )
        raw_expected = self.raw_service.compare_slots("OD_MAIN", primary, 30, candidates)
        self.assertEqual(comp["raw"], raw_expected)
        self.assertIsNone(comp["recommended_departure"])
        self.assertTrue(comp["all_bins_supported"])
        self.assertTrue(comp["descriptive_difference_ge_1_min"])
        self.assertFalse(comp["all_durations_tied"])
        self.assertTrue(comp["shortest_differs_from_earliest"])

        # Shortest duration is 22:00 (19.625 min), earliest arrival is 16:00 (16:23:15).
        self.assertEqual(comp["shortest_duration_rows"][0]["departure_label"], "22:00")
        self.assertEqual(comp["earliest_arrival_rows"][0]["departure_label"], "16:00")
        self.assertAlmostEqual(comp["predicted_duration_range_min"], 23.25 - 19.625, places=6)

        # Reference slot = 20:00 changes relative deltas accurately.
        comp_ref20 = run_slot_comparison(
            self.service,
            "OD_MAIN",
            primary,
            candidates,
            30,
            reference_departure_iso="2014-05-14T20:00:00+01:00",
        )
        by_label = {r["departure_label"]: r for r in comp_ref20["rows"]}
        self.assertTrue(by_label["20:00"]["is_reference"])
        self.assertAlmostEqual(by_label["20:00"]["duration_diff_vs_ref_min"], 0.0, places=6)
        self.assertAlmostEqual(by_label["16:00"]["duration_diff_vs_ref_min"], 23.25 - 21.0, places=6)
        self.assertAlmostEqual(by_label["22:00"]["duration_diff_vs_ref_min"], 19.625 - 21.0, places=6)

    def test_equal_slot_and_partial_tie_behavior(self) -> None:
        # Same 2-hour bin (08:00 and 09:00) -> exact tie
        tied = run_slot_comparison(
            self.service,
            "OD_ALT1",
            "2014-05-14T08:00:00+01:00",
            ["2014-05-14T09:00:00+01:00"],
            30,
        )
        self.assertTrue(tied["all_durations_tied"])
        self.assertEqual(tied["predicted_duration_range_min"], 0.0)
        self.assertFalse(tied["descriptive_difference_ge_1_min"])
        self.assertIsNone(tied["recommended_departure"])
        self.assertIsNotNone(tied["tie_message_vi"])
        self.assertIn("0.00 phút", tied["tie_message_vi"] or "")

        # Partial tie for shortest: OD_MAIN weekday 08:00 (21.25) and 12:00 (21.25) vs 16:00 (23.25)
        partial = run_slot_comparison(
            self.service,
            "OD_MAIN",
            "2014-05-14T08:00:00+01:00",
            ["2014-05-14T12:00:00+01:00", "2014-05-14T16:00:00+01:00"],
            30,
        )
        self.assertFalse(partial["all_durations_tied"])
        self.assertTrue(partial["shortest_is_tied"])
        self.assertEqual(
            [r["departure_label"] for r in partial["shortest_duration_rows"]],
            ["08:00", "12:00"],
        )
        self.assertIn("08:00, 12:00", partial["tie_message_vi"] or "")

    def test_insufficient_distinct_comparison_slots_raises_validation_error(self) -> None:
        with self.assertRaises(AppValidationError) as ctx:
            run_slot_comparison(
                self.service,
                "OD_MAIN",
                "2014-05-14T08:00:00+01:00",
                ["2014-05-14T08:00:00+01:00"],
                30,
            )
        self.assertEqual(ctx.exception.code, "insufficient_slots")


if __name__ == "__main__":
    unittest.main(verbosity=2)
