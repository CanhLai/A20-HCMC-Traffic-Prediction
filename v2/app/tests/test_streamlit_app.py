"""Streamlit UI smoke, layout hierarchy, stale-state, mobile edit, and scientific tests."""

from __future__ import annotations

from datetime import date, time
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parents[1]
APP_FILE = APP_DIR / "app.py"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from components.comparison_view import _build_comparison_chart  # noqa: E402
from components.od_locator import build_od_locator_chart  # noqa: E402
from utils.constants import HORIZONS, OD_ORDER  # noqa: E402
from utils.planner_service import (  # noqa: E402
    AppServiceError,
    load_eta_service,
    run_slot_comparison,
)


def _visible_main_markdown(at: AppTest) -> str:
    """Return markdown rendered in main view outside collapsed expanders."""
    expander_md_values = {
        m.value for exp in at.main.expander for m in exp.markdown
    }
    return "\n".join(
        m.value for m in at.main.markdown if m.value not in expander_md_values
    )


def _methodology_expander_markdown(at: AppTest) -> str:
    """Return markdown specifically inside the 'Phương pháp và giới hạn' expander."""
    for exp in at.main.expander:
        if exp.label == "Phương pháp và giới hạn":
            return "\n".join(m.value for m in exp.markdown)
    return ""


def _locator_expander_markdown(at: AppTest) -> str:
    """Return markdown inside the geographic OD-cell locator expander."""
    for exp in at.main.expander:
        if "Vùng đi A" in exp.label:
            return "\n".join(m.value for m in exp.markdown)
    return ""


class TestStreamlitApp(unittest.TestCase):
    def test_startup_hierarchy_plain_vietnamese_and_expanders(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()

        self.assertEqual(len(at.exception), 0, f"Unexpected exceptions: {at.exception}")
        self.assertEqual(len(at.error), 0, f"Unexpected error banners: {at.error}")

        # Sidebar structure + visible mobile edit button in main area
        self.assertEqual(at.sidebar.button(key="btn_predict_eta").label, "Dự báo ETA")
        self.assertEqual(at.main.button(key="btn_open_edit_trip").label, "Chỉnh sửa chuyến đi")
        self.assertTrue(any(e.label == "Tùy chọn nâng cao" for e in at.sidebar.expander))

        # Main expanders: OD locator + optional detail table + consolidated methodology
        main_expander_labels = [e.label for e in at.main.expander]
        self.assertIn("Xem vị trí hai ô vùng địa lý (Vùng đi A và Vùng đến B)", main_expander_labels)
        self.assertIn("Xem bảng chi tiết các khung giờ", main_expander_labels)
        self.assertIn("Phương pháp và giới hạn", main_expander_labels)

        # Single concise historical-data notice in main view (accurate last observation date)
        self.assertEqual(len(at.info), 1)
        self.assertIn("01/07/2014 00:37", at.info[0].value)

        # Visible main markdown outside expanders
        visible_main_md = _visible_main_markdown(at)
        self.assertIn("Porto ETA Planner", visible_main_md)
        self.assertIn("21.25 phút", visible_main_md)
        self.assertIn("08:21:15", visible_main_md)
        self.assertIn("Ô đi A", visible_main_md)
        self.assertIn("Ô đến B", visible_main_md)
        self.assertIn("Thời gian di chuyển ước tính ngắn nhất", visible_main_md)
        self.assertIn("Giờ đến ước tính sớm nhất", visible_main_md)

        # Technical jargon strictly absent from main visible hero/comparison view
        self.assertNotIn("porto-od-v2.0.0-gate01", visible_main_md)
        self.assertNotIn("OD_MAIN", visible_main_md)
        self.assertNotIn("od_fallback", visible_main_md)
        self.assertNotIn("(null)", visible_main_md)
        self.assertNotIn("Reference slot", visible_main_md)
        self.assertNotIn("Forecast horizon", visible_main_md)

        # Geographic OD locator distinguishes Origin A and Destination B + area caveat
        locator_md = _locator_expander_markdown(at)
        self.assertIn("Vùng đi (A)", locator_md)
        self.assertIn("Vùng đến (B)", locator_md)
        self.assertIn("419 m × 556 m", locator_md)
        self.assertIn("không vẽ tuyến đường lái xe", locator_md)

        # Scientific methodology & limitations inside "Phương pháp và giới hạn"
        method_md = _methodology_expander_markdown(at)
        self.assertIn("HistoricalMedian", method_md)
        self.assertIn("OD_MAIN", method_md)
        self.assertIn("3.14", method_md)
        self.assertIn("5.18", method_md)
        self.assertIn("GPS 15 giây", method_md)
        self.assertIn("không phải khoảng tin cậy", method_md)

    def test_scientific_language_non_causal_and_regime_distinction(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()
        method_md = _methodology_expander_markdown(at)

        # Non-causal phrasing for OD_MAIN higher error
        self.assertIn("đi kèm với", method_md)
        self.assertIn("không thể kết luận nguyên nhân nhân quả", method_md)
        self.assertNotIn("cao hơn do quãng đường", method_md)

        # Explicit distinction of frozen Gate 01 vs walk-forward EWMA regimes
        self.assertIn("A. Nhóm mô hình đóng băng Gate 01", method_md)
        self.assertIn("B. Mô hình cập nhật tuần tự", method_md)
        self.assertIn("không chứng minh các", method_md)
        self.assertIn("phương pháp chuỗi thời gian nói chung kém hơn", method_md)

        # Exact distinction between last actual observation and test-window end
        self.assertIn("01/07/2014 00:37", method_md)
        self.assertIn("07/07/2014 00:00", method_md)
        self.assertIn("không có chuyến đi quan sát sau `01/07/2014 00:37` đến `07/07/2014`", method_md)

    def test_stale_result_feedback_for_od_date_time_and_horizon_changes(self) -> None:
        stale_phrase = "Bạn đã thay đổi thông tin chuyến đi. Nhấn Dự báo ETA để cập nhật kết quả."
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()
        self.assertEqual(len(at.main.warning), 0)

        # 1. Changing OD without submitting triggers prominent main-area stale warning
        at.sidebar.selectbox(key="trip_od").select("OD_ALT1").run()
        self.assertEqual(len(at.exception), 0)
        main_warns = "\n".join(w.value for w in at.main.warning)
        self.assertIn(stale_phrase, main_warns)
        self.assertIn("Cặp vùng 1", main_warns)
        # Old prediction still clearly marked as belonging to previous submission
        self.assertIn("21.25 phút", _visible_main_markdown(at))
        self.assertIn("từ lượt dự báo trước", _visible_main_markdown(at))

        # Submitting clears stale warning and updates prediction to OD_ALT1 (8.50 min)
        at.sidebar.button(key="btn_predict_eta").click().run()
        self.assertEqual(len(at.main.warning), 0)
        self.assertIn("8.50 phút", _visible_main_markdown(at))

        # 2. Changing date triggers stale warning until submitted
        at.sidebar.date_input(key="trip_date").set_value(date(2014, 5, 17)).run()
        self.assertIn(stale_phrase, "\n".join(w.value for w in at.main.warning))
        at.sidebar.button(key="btn_predict_eta").click().run()
        self.assertEqual(len(at.main.warning), 0)

        # 3. Changing departure time triggers stale warning until submitted
        at.sidebar.time_input(key="trip_time").set_value(time(14, 0)).run()
        self.assertIn(stale_phrase, "\n".join(w.value for w in at.main.warning))
        at.sidebar.button(key="btn_predict_eta").click().run()
        self.assertEqual(len(at.main.warning), 0)

        # 4. Changing forecast horizon triggers stale warning until submitted
        at.sidebar.radio(key="trip_horizon").set_value(60).run()
        self.assertIn(stale_phrase, "\n".join(w.value for w in at.main.warning))
        at.sidebar.button(key="btn_predict_eta").click().run()
        self.assertEqual(len(at.main.warning), 0)
        self.assertIn("60 phút", _methodology_expander_markdown(at))

    def test_mobile_edit_trip_dialog_updates_results_and_syncs_sidebar(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()

        # Open "Chỉnh sửa chuyến đi" dialog from main area
        at.main.button(key="btn_open_edit_trip").click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertTrue(at.session_state["show_edit_dialog"])

        # Edit OD + departure time inside dialog and submit
        at.selectbox(key="dlg_trip_od").select("OD_ALT2").run()
        at.time_input(key="dlg_trip_time").set_value(time(14, 0)).run()
        at.button(key="dlg_btn_predict_eta").click().run()

        self.assertEqual(len(at.exception), 0)
        self.assertFalse(at.session_state["show_edit_dialog"])
        # OD_ALT2 weekday 14:00 = 7.75 phút; sidebar and main view stay fully synchronized
        self.assertEqual(at.session_state["trip_od"], "OD_ALT2")
        self.assertEqual(at.session_state["applied_od"], "OD_ALT2")
        self.assertEqual(len(at.main.warning), 0)
        self.assertIn("7.75 phút", _visible_main_markdown(at))

    def test_historical_test_gap_date_warning_in_ui(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()
        # 2014-07-04 lies between last observed trip (01/07/2014 00:37) and test-window end (07/07/2014)
        at.sidebar.date_input(key="trip_date").set_value(date(2014, 7, 4)).run()
        at.sidebar.button(key="btn_predict_eta").click().run()

        self.assertEqual(len(at.exception), 0)
        warn_text = "\n".join(w.value for w in at.main.warning)
        self.assertIn("01/07/2014 00:37", warn_text)
        self.assertIn("07/07/2014", warn_text)
        self.assertIn("không có chuyến quan sát", warn_text)

    def test_all_ods_and_all_horizons_render_via_predict_cta(self) -> None:
        expected_weekday_08h = {
            "OD_MAIN": "21.25 phút",
            "OD_ALT1": "8.50 phút",
            "OD_ALT2": "6.00 phút",
            "OD_ALT3": "7.75 phút",
        }
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()

        for od in OD_ORDER:
            at.sidebar.selectbox(key="trip_od").select(od).run()
            at.sidebar.button(key="btn_predict_eta").click().run()
            self.assertEqual(len(at.exception), 0)
            self.assertIn(expected_weekday_08h[od], _visible_main_markdown(at))

        at.sidebar.selectbox(key="trip_od").select("OD_MAIN").run()
        for h in HORIZONS:
            at.sidebar.radio(key="trip_horizon").set_value(h).run()
            at.sidebar.button(key="btn_predict_eta").click().run()
            self.assertEqual(len(at.exception), 0)
            self.assertIn(f"{h} phút", _methodology_expander_markdown(at))
            self.assertIn("21.25 phút", _visible_main_markdown(at))

    def test_equal_slot_tie_renders_honest_plain_vietnamese_notice(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()
        at.sidebar.button(key="preset_btn_alt1_same_bin_tie").click().run()

        self.assertEqual(len(at.exception), 0)
        info_text = "\n".join(i.value for i in at.info)
        self.assertIn("Các khung giờ có thời lượng bằng nhau", info_text)
        self.assertIn("8.50 phút", info_text)

    def test_modern_2026_date_displays_out_of_period_warning(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()
        at.sidebar.date_input(key="trip_date").set_value(date(2026, 11, 18)).run()
        at.sidebar.button(key="btn_predict_eta").click().run()

        self.assertEqual(len(at.exception), 0)
        warning_text = "\n".join(w.value for w in at.warning)
        self.assertIn("2013–2014", warning_text)
        self.assertIn("minh họa", warning_text)

    def test_release_dates_against_bundled_inference(self) -> None:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from eta_service import predict

        at = AppTest.from_file(str(APP_FILE), default_timeout=30).run()
        lisbon = ZoneInfo("Europe/Lisbon")
        historical = date(2014, 5, 14)
        for departure_date in (historical, date(2014, 8, 15), date(2026, 12, 10)):
            with self.subTest(departure_date=departure_date):
                departure = datetime.combine(departure_date, time(8), lisbon)
                expected = predict("OD_MAIN", departure.isoformat(), 30)
                at.sidebar.date_input(key="trip_date").set_value(departure_date).run()
                at.sidebar.button(key="btn_predict_eta").click().run()
                self.assertFalse(at.exception)
                self.assertFalse(at.error)
                rendered = _visible_main_markdown(at)
                self.assertIn(f'{expected["predicted_travel_time_min"]:.2f} phút', rendered)
                arrival = datetime.fromisoformat(expected["predicted_arrival_local"])
                self.assertIn(arrival.strftime("%H:%M:%S"), rendered)
                if departure_date != historical:
                    warnings = "\n".join(w.value for w in at.warning)
                    self.assertIn("chưa được kiểm chứng bằng quan sát thực tế mới", warnings)

    def test_dst_nonexistent_and_ambiguous_ui_handling(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()

        # Nonexistent spring-forward time: 2014-03-30 01:30 Europe/Lisbon
        at.sidebar.date_input(key="trip_date").set_value(date(2014, 3, 30)).run()
        at.sidebar.time_input(key="trip_time").set_value(time(1, 30)).run()
        at.sidebar.button(key="btn_predict_eta").click().run()
        self.assertEqual(len(at.exception), 0)
        err_text = "\n".join(e.value for e in at.error)
        self.assertIn("không tồn tại", err_text)

        # Ambiguous fall-back time: 2014-10-26 01:30 Europe/Lisbon
        at.sidebar.date_input(key="trip_date").set_value(date(2014, 10, 26)).run()
        fold_radio = at.sidebar.radio(key="trip_dst_fold")
        self.assertEqual(fold_radio.value, 0)
        at.sidebar.button(key="btn_predict_eta").click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.error), 0)
        self.assertIn("UTC+01:00", _visible_main_markdown(at))

        fold_radio.set_value(1).run()
        at.sidebar.button(key="btn_predict_eta").click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertIn("UTC+00:00", _visible_main_markdown(at))

    def test_pre_cutoff_date_shows_clean_error_no_traceback(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()
        at.sidebar.date_input(key="trip_date").set_value(date(2014, 3, 16)).run()
        at.sidebar.time_input(key="trip_time").set_value(time(12, 0)).run()
        at.sidebar.button(key="btn_predict_eta").click().run()

        self.assertEqual(len(at.exception), 0)
        err_text = "\n".join(e.value for e in at.error)
        self.assertIn("huấn luyện", err_text)
        self.assertNotIn("Traceback", err_text)

    def test_fallback_plain_vietnamese_and_invalid_custom_time_warning(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()
        at.sidebar.button(key="preset_btn_main_weekend_fallback").click().run()
        at.text_input(key="compare_custom_times").set_value("25:99").run()

        self.assertEqual(len(at.exception), 0)
        visible_main_md = _visible_main_markdown(at)
        self.assertIn("Ít chuyến mẫu", visible_main_md)
        self.assertNotIn("od_fallback", visible_main_md)
        self.assertIn("od_fallback", _methodology_expander_markdown(at))
        warn_text = "\n".join(w.value for w in at.warning)
        self.assertIn("25:99", warn_text)

    def test_preset_shortest_vs_earliest_and_consistent_rounding(self) -> None:
        at = AppTest.from_file(str(APP_FILE), default_timeout=20)
        at.run()
        at.sidebar.button(key="preset_btn_main_peak_vs_evening").click().run()

        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.error), 0)
        visible_main_md = _visible_main_markdown(at)
        self.assertIn("19.63 phút", visible_main_md)
        self.assertIn("Khởi hành 22:00", visible_main_md)
        self.assertIn("Khởi hành 16:00", visible_main_md)
        self.assertIn("không tự động gợi ý một giờ đi tối ưu", visible_main_md)

    def test_altair_charts_use_unified_color_scales_and_no_route_line(self) -> None:
        # Verify geographic OD locator has NO connecting line mark and 1 unified color scale
        for od in OD_ORDER:
            loc_spec = build_od_locator_chart(od).to_dict()
            mark_types = [
                layer["mark"]["type"] if isinstance(layer["mark"], dict) else layer["mark"]
                for layer in loc_spec["layer"]
            ]
            self.assertNotIn("line", mark_types)
            self.assertNotIn("rule", mark_types)
            color_scales = {
                tuple(layer["encoding"]["color"]["scale"]["range"])
                for layer in loc_spec["layer"]
                if "color" in layer.get("encoding", {}) and "scale" in layer["encoding"]["color"]
            }
            self.assertEqual(len(color_scales), 1)

        # Verify comparison chart uses 1 unified color scale across bars and duration labels
        svc = load_eta_service()
        comp = run_slot_comparison(
            svc,
            "OD_MAIN",
            "2014-05-14T08:00:00+01:00",
            ["2014-05-14T12:00:00+01:00", "2014-05-14T16:00:00+01:00"],
            30,
        )
        comp_spec = _build_comparison_chart(comp["rows"]).to_dict()
        color_scales = {
            tuple(layer["encoding"]["color"]["scale"]["range"])
            for layer in comp_spec["layer"]
            if "color" in layer.get("encoding", {}) and "scale" in layer["encoding"]["color"]
        }
        self.assertEqual(len(color_scales), 1)

    def test_mocked_corrupted_model_shows_friendly_error_without_traceback(self) -> None:
        # Mocking used solely to verify UI error handling when model loading fails.
        fake_err = AppServiceError(
            "Tệp mô hình không khớp mã kiểm tra toàn vẹn SHA-256.",
            code="artifact_checksum_mismatch",
        )
        with patch("utils.planner_service.load_eta_service", side_effect=fake_err):
            at = AppTest.from_file(str(APP_FILE), default_timeout=20)
            with patch("streamlit.cache_resource", lambda **kwargs: (lambda fn: fn)):
                at.run()

        self.assertEqual(len(at.exception), 0)
        err_text = "\n".join(e.value for e in at.error)
        self.assertIn("SHA-256", err_text)
        self.assertNotIn("Traceback", err_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
