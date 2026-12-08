"""Simplified single-trip ETA prediction display with explicit stale-state & date notices."""

from __future__ import annotations

from datetime import datetime
from html import escape
from typing import Any

import streamlit as st

from components.controls import TripConfig
from components.od_locator import render_od_locator
from utils.datetime_utils import format_lisbon_time_short, format_offset_short


def render_stale_banner(trip_config: TripConfig) -> None:
    """Show a prominent main-area warning whenever draft inputs differ from submitted results."""
    if not trip_config.has_unapplied_changes:
        return
    st.warning(
        "**Bạn đã thay đổi thông tin chuyến đi. Nhấn Dự báo ETA để cập nhật kết quả.**\n\n"
        f"- Kết quả đang hiển thị thuộc lượt dự báo trước: **{trip_config.submitted_summary_vi}**.\n"
        f"- Lựa chọn mới chưa áp dụng: **{trip_config.draft_summary_vi}**."
    )


def render_prediction_error(
    message: str,
    code: str = "validation_error",
    trip_config: TripConfig | None = None,
) -> None:
    """Display a clear, plain-Vietnamese error notice without raw Python tracebacks."""
    if trip_config is not None:
        render_stale_banner(trip_config)

    title_map = {
        "dst_nonexistent": "Giờ đã chọn không tồn tại theo giờ địa phương Porto",
        "before_training_cutoff": "Ngày chọn nằm trong giai đoạn dữ liệu huấn luyện",
        "artifact_checksum_mismatch": "Không thể xác thực tệp mô hình",
        "artifact_load_failed": "Không thể tải tệp mô hình dự báo",
    }
    heading = title_map.get(code, "Chưa thể tính dự báo cho lựa chọn hiện tại")
    st.error(f"**{heading}**\n\n{message}")


def _render_historical_notice(prediction: dict[str, Any]) -> None:
    """Render exactly one concise, date-accurate historical-data notice in the main view."""
    period = prediction["period_status"]
    if period == "outside_historical_era":
        st.warning(
            "**Lưu ý ngoài giai đoạn dữ liệu lịch sử (2013–2014):** Ngày bạn chọn nằm ngoài "
            "phạm vi quan sát taxi Porto (chuyến quan sát cuối cùng: 01/07/2014 00:37 giờ Porto). "
            "Kết quả chỉ minh họa theo quy luật lịch tuần và khung giờ quá khứ, không phải giao thông hiện tại. "
            "Dự báo ngoài giai đoạn dữ liệu lịch sử chưa được kiểm chứng bằng quan sát thực tế mới."
        )
    elif period == "historical_test_gap_no_observations":
        st.warning(
            "**Lưu ý khoảng trống không có chuyến quan sát (sau 01/07/2014 00:37 đến 07/07/2014):** "
            "Cửa sổ chia tập test kết thúc ngày 07/07/2014, nhưng chuyến đi quan sát cuối cùng thực tế "
            "diễn ra lúc 01/07/2014 00:37 giờ Porto (30/06/2014 23:37 UTC). "
            "Tập dữ liệu không có chuyến quan sát trong ngày này; kết quả chỉ là ước lượng lịch sử."
        )
    elif period == "historical_year_post_dataset":
        st.warning(
            "**Lưu ý sau thời điểm quan sát cuối cùng (01/07/2014 00:37 giờ Porto):** "
            "Ngày này nằm sau cả chuyến quan sát cuối cùng và mốc kết thúc cửa sổ test (07/07/2014). "
            "Kết quả chỉ minh họa theo quy luật quá khứ, không có dữ liệu giao thông trực tiếp. "
            "Dự báo ngoài giai đoạn dữ liệu lịch sử chưa được kiểm chứng bằng quan sát thực tế mới."
        )
    else:
        st.info(
            "**Lưu ý:** Đây là ước lượng tham khảo từ dữ liệu taxi lịch sử tại Porto "
            "(quan sát đến 01/07/2014 00:37 giờ Porto), không có giao thông trực tiếp và không dẫn đường theo tuyến phố."
        )


def render_prediction_result(
    prediction: dict[str, Any],
    trip_config: TripConfig | None = None,
) -> None:
    """Render prominent predicted travel duration, arrival time, explanation, and OD locator."""
    is_stale = bool(trip_config and trip_config.has_unapplied_changes)
    if trip_config is not None:
        render_stale_banner(trip_config)

    _render_historical_notice(prediction)

    section_heading = (
        "Kết quả ước lượng (từ lượt dự báo trước — chưa cập nhật)"
        if is_stale
        else "Kết quả ước lượng cho chuyến đi của bạn"
    )
    st.markdown(
        f'<div class="porto-section-title">{escape(section_heading)}</div>',
        unsafe_allow_html=True,
    )

    dep_dt = datetime.fromisoformat(prediction["planned_departure_local"])
    arr_dt = datetime.fromisoformat(prediction["predicted_arrival_local"])
    dep_clock = format_lisbon_time_short(dep_dt, include_offset=False)
    arr_clock = format_lisbon_time_short(arr_dt, include_offset=False, include_seconds=True)
    dep_offset = format_offset_short(dep_dt)
    arr_offset = format_offset_short(arr_dt)
    dep_date_str = prediction["planned_departure_display"].split(" ")[0]
    arr_date_str = prediction["predicted_arrival_display"].split(" ")[0]

    od_info = prediction["od_info"]
    orig_label = str(od_info["origin_label"])
    dest_label = str(od_info["destination_label"])

    arrival_date_note = (
        f"Xuất phát {dep_clock} · {prediction['weekday_vi']}, {dep_date_str} ({arr_offset})"
        if arr_date_str == dep_date_str
        else f"Xuất phát {dep_clock} ({dep_date_str}) → đến ngày {arr_date_str} ({arr_offset})"
    )

    duration_sub = f"Khoảng {prediction['predicted_duration_detail']}"
    if prediction["is_fallback"]:
        duration_sub += " · Ít chuyến mẫu ở khung giờ này (dùng mức chung của cặp vùng)"

    stale_cls = "porto-hero-card-stale" if is_stale else ""
    col_eta, col_arr = st.columns(2, gap="medium")
    with col_eta:
        card_variant = "porto-hero-card-amber" if prediction["is_fallback"] else ""
        st.markdown(
            f"""
            <div class="porto-hero-card {card_variant} {stale_cls}">
                <div class="porto-hero-label">Thời gian di chuyển ước tính</div>
                <div class="porto-hero-value">{escape(prediction['predicted_duration_label'])}</div>
                <div class="porto-hero-sub">{escape(duration_sub)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_arr:
        st.markdown(
            f"""
            <div class="porto-hero-card porto-hero-card-blue {stale_cls}">
                <div class="porto-hero-label">Giờ đến dự kiến (giờ Porto)</div>
                <div class="porto-hero-value">{escape(arr_clock)}</div>
                <div class="porto-hero-sub">{escape(arrival_date_note)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    explanation_text = (
        f"Nếu xuất phát từ <strong>{escape(orig_label)}</strong> đến "
        f"<strong>{escape(dest_label)}</strong> lúc <strong>{escape(dep_clock)}</strong> "
        f"({escape(prediction['weekday_vi'])}, {escape(dep_date_str)}, giờ Porto {escape(dep_offset)}), "
        f"các chuyến taxi lịch sử trong khung giờ này thường mất khoảng "
        f"<strong>{escape(prediction['predicted_duration_label'])}</strong>, "
        f"tương ứng giờ đến dự kiến khoảng <strong>{escape(arr_clock)}</strong>."
    )
    st.markdown(
        f'<div class="porto-explain-box">{explanation_text}</div>',
        unsafe_allow_html=True,
    )

    render_od_locator(prediction["od_pair_id"])
