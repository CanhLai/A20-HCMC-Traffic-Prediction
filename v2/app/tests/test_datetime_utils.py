"""Unit tests for Europe/Lisbon timezone, DST handling, and date/time formatting."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from pathlib import Path
import sys
import unittest

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.datetime_utils import (  # noqa: E402
    LISBON,
    classify_date_period,
    inspect_lisbon_wall_time,
    parse_custom_time_list,
)


class TestLisbonDateTimeUtils(unittest.TestCase):
    def test_unambiguous_summer_and_winter_utc_conversion(self) -> None:
        # Summer time (WEST = UTC+01:00)
        summer = inspect_lisbon_wall_time(date(2014, 5, 14), time(8, 0))
        self.assertTrue(summer.is_valid)
        self.assertFalse(summer.is_nonexistent)
        self.assertFalse(summer.is_ambiguous)
        assert summer.resolved_dt is not None
        self.assertEqual(summer.resolved_dt.isoformat(), "2014-05-14T08:00:00+01:00")
        self.assertEqual(
            summer.resolved_dt.astimezone(timezone.utc),
            datetime(2014, 5, 14, 7, 0, tzinfo=timezone.utc),
        )

        # Winter time (WET = UTC+00:00)
        winter = inspect_lisbon_wall_time(date(2014, 12, 10), time(8, 0))
        self.assertTrue(winter.is_valid)
        self.assertFalse(winter.is_ambiguous)
        assert winter.resolved_dt is not None
        self.assertEqual(winter.resolved_dt.isoformat(), "2014-12-10T08:00:00+00:00")
        self.assertEqual(
            winter.resolved_dt.astimezone(timezone.utc),
            datetime(2014, 12, 10, 8, 0, tzinfo=timezone.utc),
        )

    def test_nonexistent_spring_forward_dst_rejected(self) -> None:
        # 2014-03-30: Europe/Lisbon jumps from 00:59:59+00:00 to 02:00:00+01:00
        res_2014 = inspect_lisbon_wall_time(date(2014, 3, 30), time(1, 30))
        self.assertFalse(res_2014.is_valid)
        self.assertTrue(res_2014.is_nonexistent)
        self.assertFalse(res_2014.is_ambiguous)
        self.assertIsNone(res_2014.resolved_dt)
        self.assertIn("không tồn tại", res_2014.error_message or "")

        # Modern spring-forward transition (2026-03-29 01:15)
        res_2026 = inspect_lisbon_wall_time(date(2026, 3, 29), time(1, 15))
        self.assertFalse(res_2026.is_valid)
        self.assertTrue(res_2026.is_nonexistent)

    def test_ambiguous_fall_back_dst_supports_both_folds(self) -> None:
        # 2014-10-26 01:30 occurs twice: +01:00 (fold=0) and +00:00 (fold=1)
        f0 = inspect_lisbon_wall_time(date(2014, 10, 26), time(1, 30), fold=0)
        f1 = inspect_lisbon_wall_time(date(2014, 10, 26), time(1, 30), fold=1)

        self.assertTrue(f0.is_valid and f1.is_valid)
        self.assertTrue(f0.is_ambiguous and f1.is_ambiguous)
        self.assertEqual(len(f0.fold_options), 2)
        assert f0.resolved_dt is not None and f1.resolved_dt is not None
        self.assertEqual(f0.resolved_dt.isoformat(), "2014-10-26T01:30:00+01:00")
        self.assertEqual(f1.resolved_dt.isoformat(), "2014-10-26T01:30:00+00:00")
        self.assertEqual(
            f0.resolved_dt.astimezone(timezone.utc),
            datetime(2014, 10, 26, 0, 30, tzinfo=timezone.utc),
        )
        self.assertEqual(
            f1.resolved_dt.astimezone(timezone.utc),
            datetime(2014, 10, 26, 1, 30, tzinfo=timezone.utc),
        )

    def test_missing_or_invalid_inputs_handled_cleanly(self) -> None:
        self.assertFalse(inspect_lisbon_wall_time(None, time(8, 0)).is_valid)
        self.assertFalse(inspect_lisbon_wall_time(date(2014, 5, 14), None).is_valid)
        self.assertFalse(inspect_lisbon_wall_time(date(2014, 5, 14), time(8, 0), fold=2).is_valid)
        self.assertFalse(inspect_lisbon_wall_time(date(2014, 5, 14), time(8, 0), fold=True).is_valid)  # type: ignore[arg-type]

    def test_parse_custom_time_list(self) -> None:
        times, errors = parse_custom_time_list("09:00, 15:30; 23:55")
        self.assertEqual(times, [time(9, 0), time(15, 30), time(23, 55)])
        self.assertEqual(errors, [])

        bad_times, bad_errors = parse_custom_time_list("09:00, 25:10, abc, 12:60")
        self.assertEqual(bad_times, [time(9, 0)])
        self.assertEqual(len(bad_errors), 3)

    def test_period_classification(self) -> None:
        self.assertEqual(
            classify_date_period(datetime(2014, 5, 14, 8, 0, tzinfo=LISBON)),
            "historical_eval_window",
        )
        # Exact last observed trip: 2014-07-01 00:37:48+01:00 (2014-06-30 23:37:48Z)
        self.assertEqual(
            classify_date_period(datetime(2014, 7, 1, 0, 37, 48, tzinfo=LISBON)),
            "historical_eval_window",
        )
        # Strictly after last observed trip up to 2014-07-07 split end: no observations
        self.assertEqual(
            classify_date_period(datetime(2014, 7, 1, 0, 38, 0, tzinfo=LISBON)),
            "historical_test_gap_no_observations",
        )
        self.assertEqual(
            classify_date_period(datetime(2014, 7, 4, 12, 0, tzinfo=LISBON)),
            "historical_test_gap_no_observations",
        )
        self.assertEqual(
            classify_date_period(datetime(2014, 1, 10, 8, 0, tzinfo=LISBON)),
            "historical_train_window",
        )
        self.assertEqual(
            classify_date_period(datetime(2014, 7, 7, 0, 0, tzinfo=LISBON)),
            "historical_year_post_dataset",
        )
        self.assertEqual(
            classify_date_period(datetime(2014, 10, 26, 8, 0, tzinfo=LISBON)),
            "historical_year_post_dataset",
        )
        self.assertEqual(
            classify_date_period(datetime(2026, 11, 18, 8, 0, tzinfo=LISBON)),
            "outside_historical_era",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
