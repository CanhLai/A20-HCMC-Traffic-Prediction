"""Time-boundary tests and independent source-to-export integrity checks."""

import unittest
from datetime import datetime, timedelta, timezone

from src.data.validate_source_semantics import ROOT, HEADER, label_end_local, read_csv, slot_start_utc


class PeriodTests(unittest.TestCase):
    def test_first_half_hour_is_start_labeled(self):
        self.assertEqual(label_end_local("2020-12-09", "period_0_00").isoformat(),
                         "2020-12-09T07:30:00+07:00")

    def test_last_half_hour_crosses_utc_midnight(self):
        self.assertEqual(label_end_local("2020-12-31", "period_23_30").isoformat(),
                         "2021-01-01T07:00:00+07:00")

    def test_local_midnight_and_offset_preserve_instant(self):
        end = label_end_local("2020-07-03", "period_16_30")
        self.assertEqual(end.isoformat(), "2020-07-04T00:00:00+07:00")
        self.assertEqual(end.astimezone(timezone.utc), datetime(2020, 7, 3, 17, tzinfo=timezone.utc))

    def test_invalid_period_or_date_is_rejected(self):
        for period in ("period_24_00", "period_1_15", "period_-1_00", "period_1_00extra"):
            with self.subTest(period=period), self.assertRaises(ValueError):
                slot_start_utc("2020-12-09", period)
        with self.assertRaises(ValueError):
            slot_start_utc("2020-02-30", "period_1_00")


class SourceIntegrityTests(unittest.TestCase):
    def test_export_preserves_labels_and_does_not_invent_speed(self):
        source = read_csv(ROOT / "data/raw/train.csv")
        output = read_csv(ROOT / "data/processed/segment_observations.csv")
        self.assertEqual(list(output[0]), HEADER)
        # Independent conversion using raw period tokens, not the production helper.
        expected = {}
        for row in source:
            _, hour, minute = row["period"].split("_")
            start = datetime.fromisoformat(row["date"]).replace(
                hour=int(hour), minute=int(minute), tzinfo=timezone.utc)
            expected[(row["segment_id"], start + timedelta(minutes=30))] = row["LOS"]
        actual = {(r["segment_id"], datetime.fromisoformat(r["observed_at"])): r["los"] for r in output}
        self.assertEqual(len(output), len(actual))
        self.assertEqual(actual, expected)
        self.assertTrue(all(r["speed_kmh"] == "" for r in output))
        self.assertTrue(all("availability_unknown" in r["data_quality_flag"] for r in output))
        self.assertTrue(all(not r["segment_length_km"] or float(r["segment_length_km"]) > 0 for r in output))


if __name__ == "__main__":
    unittest.main()
