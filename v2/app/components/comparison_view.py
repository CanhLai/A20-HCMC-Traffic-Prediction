"""Simplified, high-contrast departure-slot comparison view with optional detail table."""

from __future__ import annotations

from datetime import date, time
from html import escape
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from utils.constants import HOURLY_SLOT_OPTIONS
from utils.datetime_utils import (
    format_lisbon_time_short,
    format_minutes_number,
    format_minutes_vi,
    inspect_lisbon_wall_time,
    parse_custom_time_list,
    round_minutes_display,
)
from utils.planner_service import (
    AppServiceError,
    AppValidationError,
    run_slot_comparison,
)


def _build_comparison_chart(rows: list[dict[str, Any]]) -> alt.LayerChart:
    """Build a high-contrast, light/dark-adaptive Altair bar chart showing duration and arrival."""
    chart_df = pd.DataFrame(
        [
            {
                "Khung giờ": r["departure_label"],
                "Thời gian di chuyển (phút)": r["predicted_travel_time_min"],
                "Nhãn thời lượng": f"{format_minutes_number(r['predicted_travel_time_min'])} phút",
                "Nhãn giờ đến": f"đến {r['arrival_short_hm']}",
                "So với giờ làm chuẩn": r["duration_diff_label"],
                "Giờ đến dự kiến": r["arrival_label"],
                "Nhóm": r["status_category"],
                "Ghi chú": r["objective_notes"],
            }
            for r in rows
        ]
    )
    ordered_labels = [r["departure_label"] for r in rows]
    max_val = max(float(r["predicted_travel_time_min"]) for r in rows)
    # Extra headroom so the 2-line duration + arrival labels above bars never clip.
    y_max = max(max_val * 1.32, max_val + 4.0)

    # Single shared color scale across bars and duration labels -> crisp contrast in both
    # Light (#ffffff) & Dark (#0e1117) themes AND zero Vega-Lite conflicting-scale warnings.
    color_scale = alt.Scale(
        domain=[
            "Giờ chọn",
            "Giờ so sánh",
            "Dự phòng (ít mẫu)",
        ],
        range=["#3b82f6", "#0d9488", "#d97706"],
    )
    shared_color = alt.Color(
        "Nhóm:N",
        scale=color_scale,
        legend=alt.Legend(
            orient="top",
            title=None,
            labelFontSize=11,
            symbolSize=100,
            columnPadding=10,
            padding=4,
        ),
    )

    bar_size = 44 if len(rows) <= 6 else 32
    base = alt.Chart(chart_df).encode(
        x=alt.X(
            "Khung giờ:N",
            sort=ordered_labels,
            title="Giờ khởi hành dự kiến (giờ Porto)",
            axis=alt.Axis(labelAngle=0, labelFontSize=13, titleFontSize=13, labelPadding=6),
        )
    )

    bars = base.mark_bar(
        cornerRadiusTopLeft=6,
        cornerRadiusTopRight=6,
        size=bar_size,
    ).encode(
        y=alt.Y(
            "Thời gian di chuyển (phút):Q",
            title="Thời gian di chuyển ước tính (phút)",
            scale=alt.Scale(domain=[0, y_max]),
            axis=alt.Axis(labelFontSize=12, titleFontSize=13, gridOpacity=0.25),
        ),
        color=shared_color,
        tooltip=[
            alt.Tooltip("Khung giờ:N", title="Giờ khởi hành (Porto)"),
            alt.Tooltip("Nhãn thời lượng:N", title="Thời lượng ước tính"),
            alt.Tooltip("So với giờ làm chuẩn:N", title="So với giờ làm chuẩn"),
            alt.Tooltip("Giờ đến dự kiến:N", title="Giờ đến dự kiến (Porto)"),
            alt.Tooltip("Nhóm:N", title="Loại ước lượng"),
            alt.Tooltip("Ghi chú:N", title="Điểm nổi bật"),
        ],
    )

    duration_labels = base.mark_text(
        dy=-24,
        fontSize=12,
        fontWeight="bold",
    ).encode(
        y=alt.Y("Thời gian di chuyển (phút):Q"),
        text=alt.Text("Nhãn thời lượng:N"),
        color=shared_color,
    )

    arrival_labels = base.mark_text(
        dy=-8,
        fontSize=11,
        fontWeight="normal",
        color="#6c7c92",
    ).encode(
        y=alt.Y("Thời gian di chuyển (phút):Q"),
        text=alt.Text("Nhãn giờ đến:N"),
    )

    return (
        (bars + duration_labels + arrival_labels)
        .properties(height=345)
        .configure_view(strokeWidth=0)
    )


def _resolve_candidate_times(
    departure_date: date,
    selected_hours: list[str],
    custom_times_text: str,
    primary_time: time,
    primary_is_ambiguous: bool,
    primary_fold: int,
    include_alt_fold: bool,
    candidate_fold: int,
) -> tuple[list[str], list[str], bool]:
    """Convert user-selected comparison hours into validated Europe/Lisbon ISO strings."""
    candidate_times: list[time] = []
    for hm in selected_hours:
        hh, mm = hm.split(":")
        candidate_times.append(time(int(hh), int(mm)))

    custom_parsed, parse_errors = parse_custom_time_list(custom_times_text)
    candidate_times.extend(custom_parsed)

    errors = list(parse_errors)
    resolved_isos: list[str] = []
    any_candidate_ambiguous = False

    if primary_is_ambiguous and include_alt_fold:
        alt_fold = 1 - primary_fold
        alt_status = inspect_lisbon_wall_time(departure_date, primary_time, fold=alt_fold)
        if alt_status.is_valid and alt_status.resolved_dt is not None:
            resolved_isos.append(alt_status.resolved_dt.isoformat())

    for t in candidate_times:
        probe = inspect_lisbon_wall_time(departure_date, t, fold=0)
        if probe.is_nonexistent:
            errors.append(
                f"Khung giờ so sánh {t.strftime('%H:%M')} không tồn tại trong ngày "
                f"{departure_date.strftime('%d/%m/%Y')} tại Porto do bước nhảy chuyển giờ mùa hè."
            )
            continue
        if probe.is_ambiguous:
            any_candidate_ambiguous = True
            resolved = inspect_lisbon_wall_time(departure_date, t, fold=candidate_fold)
        else:
            resolved = probe
        if resolved.is_valid and resolved.resolved_dt is not None:
            resolved_isos.append(resolved.resolved_dt.isoformat())

    return resolved_isos, errors, any_candidate_ambiguous


def render_comparison_section(
    service: Any,
    prediction: dict[str, Any],
    departure_date: date,
    departure_time: time,
    primary_fold: int,
) -> dict[str, Any] | None:
    """Render simplified departure-slot comparison chart, objective cards, and optional table."""
    st.divider()
    st.markdown(
        '<div class="porto-section-title">So sánh với các khung giờ khởi hành khác</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="porto-section-sub">'
        "Biểu đồ bên dưới đối chiếu thời gian đi ước tính và giờ đến dự kiến nếu bạn xuất phát "
        "vào các khung giờ khác trong cùng ngày tại Porto."
        "</p>",
        unsafe_allow_html=True,
    )

    selected_hours = st.multiselect(
        "Chọn các giờ muốn so sánh (giờ Porto)",
        options=list(HOURLY_SLOT_OPTIONS),
        key="compare_hours",
        help="Các giờ này sẽ được đặt cạnh giờ khởi hành bạn đã chọn ở thanh bên.",
    )

    include_alt_fold = False
    if prediction["is_ambiguous_dst"]:
        include_alt_fold = st.checkbox(
            "So sánh cả hai lần xuất hiện của giờ chuyển mùa (UTC+01:00 và UTC+00:00)",
            key="compare_include_alt_fold",
        )

    custom_times_text = str(st.session_state.get("compare_custom_times", ""))
    candidate_fold = int(st.session_state.get("compare_candidate_fold", 0))

    with st.expander("Tùy chỉnh thêm giờ so sánh và giờ làm chuẩn", expanded=False):
        custom_times_text = st.text_input(
            "Nhập thêm giờ tùy chỉnh (định dạng HH:MM, cách nhau bằng dấu phẩy)",
            key="compare_custom_times",
            placeholder="Ví dụ: 09:00, 15:30",
            help="Dùng để thêm các mốc lẻ hoặc kiểm tra hai giờ trong cùng khung 2 giờ (như 08:00 và 09:00).",
        )

        candidate_isos, candidate_errors, has_ambiguous_candidate = _resolve_candidate_times(
            departure_date=departure_date,
            selected_hours=selected_hours,
            custom_times_text=custom_times_text,
            primary_time=departure_time,
            primary_is_ambiguous=bool(prediction["is_ambiguous_dst"]),
            primary_fold=primary_fold,
            include_alt_fold=include_alt_fold,
            candidate_fold=candidate_fold,
        )

        if has_ambiguous_candidate:
            candidate_fold = st.radio(
                "Một số giờ so sánh rơi vào giờ chuyển mùa thu tại Porto; chọn lần xuất hiện áp dụng:",
                options=[0, 1],
                format_func=lambda f: (
                    "Lần 1 — trước khi lùi giờ (UTC+01:00)"
                    if f == 0
                    else "Lần 2 — sau khi lùi giờ (UTC+00:00)"
                ),
                horizontal=True,
                key="compare_candidate_fold",
            )
            candidate_isos, candidate_errors, _ = _resolve_candidate_times(
                departure_date=departure_date,
                selected_hours=selected_hours,
                custom_times_text=custom_times_text,
                primary_time=departure_time,
                primary_is_ambiguous=bool(prediction["is_ambiguous_dst"]),
                primary_fold=primary_fold,
                include_alt_fold=include_alt_fold,
                candidate_fold=candidate_fold,
            )

        primary_iso = prediction["planned_departure_local"]
        all_distinct_isos: list[str] = [primary_iso]
        for iso in candidate_isos:
            if iso not in all_distinct_isos:
                all_distinct_isos.append(iso)

        ref_options = all_distinct_isos
        if st.session_state.get("compare_reference_slot") not in ref_options:
            st.session_state["compare_reference_slot"] = ref_options[0]

        ref_labels = {
            iso: (
                f"{format_lisbon_time_short(iso, include_offset=True)} — Giờ bạn đã chọn"
                if iso == primary_iso
                else format_lisbon_time_short(iso, include_offset=True)
            )
            for iso in ref_options
        }
        reference_iso = st.selectbox(
            "Chọn giờ làm chuẩn để tính chênh lệch",
            options=ref_options,
            index=0,
            format_func=lambda iso: ref_labels[iso],
            key="compare_reference_slot",
        )

    for err in candidate_errors:
        st.warning(err)

    if len(all_distinct_isos) < 2:
        st.info(
            "Vui lòng chọn ít nhất **1 khung giờ khác** với giờ khởi hành của bạn để xem biểu đồ so sánh."
        )
        return None

    try:
        comp = run_slot_comparison(
            service=service,
            od_pair_id=prediction["od_pair_id"],
            primary_departure_iso=primary_iso,
            candidate_departure_isos=candidate_isos,
            horizon_min=prediction["horizon_min"],
            reference_departure_iso=reference_iso,
        )
    except (AppValidationError, AppServiceError) as exc:
        st.error(exc.user_message)
        return None

    # Prominent high-contrast chart FIRST
    chart = _build_comparison_chart(comp["rows"])
    st.altair_chart(chart, width="stretch")

    # Honest tie notice when durations tie
    if comp["tie_message_vi"]:
        st.info(f"**Các khung giờ có thời lượng bằng nhau:** {comp['tie_message_vi']}")

    # Clear 2-card distinction: Shortest Travel Duration vs Earliest Estimated Arrival
    shortest_rows = comp["shortest_duration_rows"]
    earliest_rows = comp["earliest_arrival_rows"]
    shortest_times = ", ".join(r["departure_label"] for r in shortest_rows)
    earliest_times = ", ".join(r["departure_label"] for r in earliest_rows)

    obj_a_headline = (
        f"Bằng nhau ({shortest_times})"
        if comp["shortest_is_tied"]
        else f"Khởi hành {shortest_times}"
    )
    obj_a_detail = (
        f"Ước tính {format_minutes_vi(comp['min_duration_min'])} "
        f"(chênh lệch cao nhất − thấp nhất là {format_minutes_vi(comp['predicted_duration_range_min'])})."
    )

    obj_b_headline = f"Khởi hành {earliest_times}"
    if comp["shortest_differs_from_earliest"]:
        obj_b_detail = (
            f"Dự kiến đến sớm nhất lúc {earliest_rows[0]['arrival_label']}. "
            "Lưu ý: Thời gian đi ngắn hơn không đồng nghĩa đến sớm hơn nếu bạn khởi hành muộn hơn."
        )
    else:
        obj_b_detail = (
            f"Dự kiến đến sớm nhất lúc {earliest_rows[0]['arrival_label']} "
            "(trùng khung giờ có thời gian di chuyển ngắn nhất trong nhóm đang so sánh)."
        )

    col_a, col_b = st.columns(2, gap="medium")
    with col_a:
        st.markdown(
            f"""
            <div class="porto-obj-card">
                <div class="porto-obj-label">Thời gian di chuyển ước tính ngắn nhất</div>
                <div class="porto-obj-value">{escape(obj_a_headline)}</div>
                <div class="porto-obj-sub">{escape(obj_a_detail)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_b:
        st.markdown(
            f"""
            <div class="porto-obj-card porto-obj-card-blue">
                <div class="porto-obj-label">Giờ đến ước tính sớm nhất</div>
                <div class="porto-obj-value">{escape(obj_b_headline)}</div>
                <div class="porto-obj-sub">{escape(obj_b_detail)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Plain-Vietnamese non-recommendation & non-savings statement (preserves API recommended_departure=None)
    st.markdown(
        f"""
        <div class="porto-note-strip">
            <strong>Lưu ý khi đối chiếu:</strong> {escape(comp['recommendation_reason_vi'])}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Optional detailed table (collapsed by default for a clean main view)
    st.write("")
    with st.expander("Xem bảng chi tiết các khung giờ", expanded=False):
        table_df = pd.DataFrame(
            [
                {
                    "Giờ đi (Porto)": (
                        f"{r['departure_label']} ★ (chuẩn)"
                        if r["is_reference"]
                        else r["departure_label"]
                    ),
                    "Thời lượng (phút)": round_minutes_display(
                        r["predicted_travel_time_min"]
                    ),
                    "So với mốc": r["duration_diff_label"],
                    "Giờ đến (Porto)": r["arrival_label"],
                    "Hỗ trợ dữ liệu": r["support_label"],
                    "Ghi chú": r["objective_notes"],
                }
                for r in comp["rows"]
            ]
        )
        st.dataframe(
            table_df,
            width="stretch",
            hide_index=True,
            column_config={
                "Thời lượng (phút)": st.column_config.NumberColumn(format="%.2f"),
            },
        )
        for warn in comp["warnings_vi"]:
            st.caption(warn)

    return comp
