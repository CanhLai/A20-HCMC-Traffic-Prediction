"""Sidebar trip configuration + mobile-friendly 'Chỉnh sửa chuyến đi' dialog."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta
from html import escape
from typing import Any

import streamlit as st

from utils.constants import (
    CELL_HEIGHT_M,
    CELL_WIDTH_M,
    DEFAULT_COMPARISON_HOURS,
    DEFAULT_DATE,
    DEFAULT_HORIZON,
    DEFAULT_OD,
    DEFAULT_TIME,
    DEMO_PRESETS,
    HORIZONS,
    OD_METADATA,
    OD_ORDER,
)
from utils.datetime_utils import LisbonDateTimeStatus, inspect_lisbon_wall_time


@dataclass(frozen=True)
class TripConfig:
    """Active submitted trip configuration plus explicit stale-draft tracking."""

    od_pair_id: str
    departure_date: date
    departure_time: time
    horizon_min: int
    fold: int
    datetime_status: LisbonDateTimeStatus
    has_unapplied_changes: bool = False
    submitted_summary_vi: str = ""
    draft_summary_vi: str = ""


def _format_trip_summary_vi(
    od_pair_id: str,
    dep_date: date,
    dep_time: time,
    horizon_min: int,
    fold: int,
) -> str:
    """Create a concise plain-Vietnamese trip summary for stale-state and mobile bars."""
    short_region = str(OD_METADATA[od_pair_id]["short_name"])
    status = inspect_lisbon_wall_time(dep_date, dep_time, fold=fold)
    tz_part = f" · {status.offset_label}" if status.is_valid else " · giờ không hợp lệ"
    return (
        f"{short_region} · {dep_date.strftime('%d/%m/%Y')} lúc "
        f"{dep_time.strftime('%H:%M')} (Porto{tz_part}) · lập trước {horizon_min} phút"
    )


def _ensure_session_defaults() -> None:
    """Initialize defaults and safely apply any pending submission from the edit dialog."""
    pending = st.session_state.pop("_pending_trip_sync", None)
    if pending is not None:
        st.session_state["trip_od"] = pending["od"]
        st.session_state["trip_date"] = pending["date"]
        st.session_state["trip_time"] = pending["time"]
        st.session_state["trip_horizon"] = int(pending["horizon"])
        st.session_state["trip_dst_fold"] = int(pending["fold"])

        st.session_state["applied_od"] = pending["od"]
        st.session_state["applied_date"] = pending["date"]
        st.session_state["applied_time"] = pending["time"]
        st.session_state["applied_horizon"] = int(pending["horizon"])
        st.session_state["applied_fold"] = int(pending["fold"])

    defaults: dict[str, Any] = {
        # Draft widget state in sidebar
        "trip_od": DEFAULT_OD,
        "trip_date": DEFAULT_DATE,
        "trip_time": DEFAULT_TIME,
        "trip_horizon": DEFAULT_HORIZON,
        "trip_dst_fold": 0,
        # Last submitted trip state displayed in main results
        "applied_od": DEFAULT_OD,
        "applied_date": DEFAULT_DATE,
        "applied_time": DEFAULT_TIME,
        "applied_horizon": DEFAULT_HORIZON,
        "applied_fold": 0,
        # Mobile/main edit dialog visibility
        "show_edit_dialog": False,
        # Comparison widget state
        "compare_hours": list(DEFAULT_COMPARISON_HOURS),
        "compare_custom_times": "",
        "compare_include_alt_fold": True,
        "compare_candidate_fold": 0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _commit_trip_selection() -> None:
    """Commit sidebar draft inputs as the active submitted trip configuration."""
    draft_date = st.session_state["trip_date"]
    draft_time = st.session_state["trip_time"]
    probe = inspect_lisbon_wall_time(draft_date, draft_time, fold=0)
    effective_fold = int(st.session_state.get("trip_dst_fold", 0)) if probe.is_ambiguous else 0

    st.session_state["applied_od"] = st.session_state["trip_od"]
    st.session_state["applied_date"] = draft_date
    st.session_state["applied_time"] = draft_time
    st.session_state["applied_horizon"] = int(st.session_state["trip_horizon"])
    st.session_state["applied_fold"] = effective_fold


def _apply_preset(preset_key: str) -> None:
    """Apply a verified demonstration scenario atomically to draft and active results."""
    preset = DEMO_PRESETS[preset_key]
    st.session_state["trip_od"] = preset["od"]
    st.session_state["trip_date"] = preset["date"]
    st.session_state["trip_time"] = preset["time"]
    st.session_state["trip_horizon"] = preset["horizon"]
    st.session_state["trip_dst_fold"] = 0

    st.session_state["applied_od"] = preset["od"]
    st.session_state["applied_date"] = preset["date"]
    st.session_state["applied_time"] = preset["time"]
    st.session_state["applied_horizon"] = preset["horizon"]
    st.session_state["applied_fold"] = 0

    st.session_state["show_edit_dialog"] = False
    st.session_state["compare_hours"] = list(preset["comparison_hours"])
    st.session_state["compare_custom_times"] = preset["custom_times"]


def _open_edit_dialog() -> None:
    """Seed modal dialog widgets from current draft state and open the edit dialog."""
    st.session_state["dlg_trip_od"] = st.session_state["trip_od"]
    st.session_state["dlg_trip_date"] = st.session_state["trip_date"]
    st.session_state["dlg_trip_time"] = st.session_state["trip_time"]
    st.session_state["dlg_trip_horizon"] = int(st.session_state["trip_horizon"])
    st.session_state["dlg_trip_dst_fold"] = int(st.session_state.get("trip_dst_fold", 0))
    st.session_state["show_edit_dialog"] = True


def _close_edit_dialog() -> None:
    """Close the mobile/main edit dialog cleanly when dismissed."""
    st.session_state["show_edit_dialog"] = False


@st.dialog("Chỉnh sửa chuyến đi", on_dismiss=_close_edit_dialog)
def _render_edit_trip_dialog() -> None:
    """Native Streamlit modal dialog for editing trip inputs on mobile or desktop."""
    st.caption(
        "Mỗi cặp vùng gồm một ô đi (A) và một ô đến (B) tại Porto "
        f"(mỗi ô rộng khoảng {CELL_WIDTH_M} m × {CELL_HEIGHT_M} m, không phải một địa chỉ cố định)."
    )

    dlg_od = st.selectbox(
        "Khu vực đi và đến",
        options=list(OD_ORDER),
        format_func=lambda oid: str(OD_METADATA[oid]["friendly_name"]),
        key="dlg_trip_od",
    )
    st.caption(str(OD_METADATA[dlg_od]["plain_note_vi"]))

    dlg_date = st.date_input(
        "Ngày khởi hành (giờ Porto)",
        min_value=date(2013, 7, 1),
        max_value=date(2030, 12, 31),
        format="DD/MM/YYYY",
        key="dlg_trip_date",
    )

    dlg_time = st.time_input(
        "Giờ khởi hành (giờ Porto)",
        step=timedelta(minutes=5),
        key="dlg_trip_time",
    )

    dlg_probe = inspect_lisbon_wall_time(dlg_date, dlg_time, fold=0)
    dlg_fold = 0
    if dlg_probe.is_nonexistent:
        st.error(
            "Giờ này không tồn tại tại Porto do bước nhảy chuyển giờ mùa hè (00:59 → 02:00)."
        )
    elif dlg_probe.is_ambiguous:
        st.warning(
            "Giờ này xảy ra 2 lần tại Porto do lùi đồng hồ mùa đông. Vui lòng chọn đúng mốc:"
        )
        fold_labels = {opt[0]: opt[1] for opt in dlg_probe.fold_options}
        dlg_fold = int(
            st.radio(
                "Chọn lần xuất hiện của giờ này",
                options=[0, 1],
                format_func=lambda f: fold_labels[f],
                key="dlg_trip_dst_fold",
            )
        )
    else:
        st.caption(f"Múi giờ Porto (**Europe/Lisbon · {dlg_probe.offset_label}**).")

    with st.expander("Tùy chọn nâng cao", expanded=False):
        dlg_horizon = int(
            st.radio(
                "Lập dự báo trước giờ đi bao lâu?",
                options=list(HORIZONS),
                format_func=lambda h: f"{h} phút trước giờ đi",
                key="dlg_trip_horizon",
            )
        )

    col_submit, col_cancel = st.columns([1.4, 1])
    with col_submit:
        if st.button(
            "Dự báo ETA",
            key="dlg_btn_predict_eta",
            type="primary",
            width="stretch",
        ):
            st.session_state["_pending_trip_sync"] = {
                "od": dlg_od,
                "date": dlg_date,
                "time": dlg_time,
                "horizon": dlg_horizon,
                "fold": dlg_fold,
            }
            st.session_state["show_edit_dialog"] = False
            st.rerun()
    with col_cancel:
        if st.button("Đóng", key="dlg_btn_cancel", width="stretch"):
            st.session_state["show_edit_dialog"] = False
            st.rerun()


def render_trip_controls() -> TripConfig:
    """Render simplified sidebar trip controls and return active submitted TripConfig."""
    _ensure_session_defaults()

    with st.sidebar:
        st.subheader("Thiết lập chuyến đi")
        st.caption(
            "Mỗi lựa chọn là một **cặp ô vùng địa lý đi (A) – đến (B)** định sẵn tại Porto "
            f"(mỗi ô ≈ {CELL_WIDTH_M} m × {CELL_HEIGHT_M} m, không phải một địa chỉ hay tuyến phố cố định)."
        )

        draft_od = st.selectbox(
            "Khu vực đi và đến",
            options=list(OD_ORDER),
            format_func=lambda oid: str(OD_METADATA[oid]["friendly_name"]),
            key="trip_od",
            help="Chọn một trong 4 cặp ô vùng địa lý được xác định sẵn từ dữ liệu taxi Porto.",
        )
        st.caption(str(OD_METADATA[draft_od]["plain_note_vi"]))

        draft_date = st.date_input(
            "Ngày khởi hành (giờ Porto)",
            min_value=date(2013, 7, 1),
            max_value=date(2030, 12, 31),
            format="DD/MM/YYYY",
            key="trip_date",
            help=(
                "Chuyến quan sát thực tế sau mốc huấn luyện nằm từ 17/03/2014 đến "
                "01/07/2014 00:37 (giờ Porto). Các ngày khác chỉ mang tính minh họa."
            ),
        )

        draft_time = st.time_input(
            "Giờ khởi hành (giờ Porto)",
            step=timedelta(minutes=5),
            key="trip_time",
            help="Nhập giờ dự kiến xuất phát theo đồng hồ địa phương tại Porto.",
        )

        probe_status = inspect_lisbon_wall_time(draft_date, draft_time, fold=0)
        if probe_status.is_nonexistent:
            st.error(
                "Giờ này không tồn tại tại Porto do bước nhảy chuyển giờ mùa hè (00:59 → 02:00)."
            )
        elif probe_status.is_ambiguous:
            st.warning(
                "Giờ này xảy ra 2 lần tại Porto do lùi đồng hồ mùa đông. Vui lòng chọn đúng mốc:"
            )
            fold_labels = {opt[0]: opt[1] for opt in probe_status.fold_options}
            st.radio(
                "Chọn lần xuất hiện của giờ này",
                options=[0, 1],
                format_func=lambda f: fold_labels[f],
                key="trip_dst_fold",
            )
        else:
            st.caption(
                f"Múi giờ Porto (**Europe/Lisbon · {probe_status.offset_label}**), "
                "không tự động hiểu là giờ Việt Nam."
            )

        st.button(
            "Dự báo ETA",
            key="btn_predict_eta",
            type="primary",
            on_click=_commit_trip_selection,
            width="stretch",
        )

        st.divider()

        with st.expander("Tùy chọn nâng cao", expanded=False):
            st.radio(
                "Lập dự báo trước giờ đi bao lâu?",
                options=list(HORIZONS),
                format_func=lambda h: f"{h} phút trước giờ đi",
                key="trip_horizon",
                help=(
                    "Xác định thời điểm lập dự báo trước giờ khởi hành dự kiến. "
                    "Với mô hình trung vị lịch sử hiện tại, thời lượng dự báo giữ nguyên giữa "
                    "4 mốc này; chỉ mốc thời điểm lập dự báo thay đổi."
                ),
            )
            st.caption(
                "Sau khi đổi lựa chọn, nhấn **Dự báo ETA** ở trên để cập nhật kết quả."
            )

            st.markdown("---")
            st.markdown("**Ví dụ minh họa nhanh cho buổi trình bày**")
            st.caption("Mọi ví dụ đều chạy trực tiếp trên mô hình lịch sử thật:")
            for preset_key, preset in DEMO_PRESETS.items():
                st.button(
                    str(preset["label"]),
                    key=f"preset_btn_{preset_key}",
                    help=str(preset["description"]),
                    on_click=_apply_preset,
                    args=(preset_key,),
                    width="stretch",
                )

    draft_horizon = int(st.session_state["trip_horizon"])
    draft_fold = int(st.session_state.get("trip_dst_fold", 0)) if probe_status.is_ambiguous else 0

    applied_od = str(st.session_state["applied_od"])
    applied_date = st.session_state["applied_date"]
    applied_time = st.session_state["applied_time"]
    applied_horizon = int(st.session_state["applied_horizon"])
    applied_probe = inspect_lisbon_wall_time(applied_date, applied_time, fold=0)
    applied_fold = int(st.session_state["applied_fold"]) if applied_probe.is_ambiguous else 0
    applied_status = inspect_lisbon_wall_time(applied_date, applied_time, fold=applied_fold)

    has_unapplied = (
        draft_od != applied_od
        or draft_date != applied_date
        or draft_time != applied_time
        or draft_horizon != applied_horizon
        or draft_fold != applied_fold
    )

    if has_unapplied:
        with st.sidebar:
            st.info("Bạn đã thay đổi thông tin chuyến đi. Nhấn **Dự báo ETA** để cập nhật.")

    submitted_summary = _format_trip_summary_vi(
        applied_od, applied_date, applied_time, applied_horizon, applied_fold
    )
    draft_summary = _format_trip_summary_vi(
        draft_od, draft_date, draft_time, draft_horizon, draft_fold
    )

    return TripConfig(
        od_pair_id=applied_od,
        departure_date=applied_date,
        departure_time=applied_time,
        horizon_min=applied_horizon,
        fold=applied_fold,
        datetime_status=applied_status,
        has_unapplied_changes=has_unapplied,
        submitted_summary_vi=submitted_summary,
        draft_summary_vi=draft_summary,
    )


def render_mobile_trip_bar(trip_config: TripConfig) -> None:
    """Render an always-visible trip summary bar + 'Chỉnh sửa chuyến đi' entry point.

    Ensures trip editing stays immediately discoverable at narrow mobile widths (~390px)
    where Streamlit collapses the left sidebar, without breaking desktop layout.
    """
    col_summary, col_btn = st.columns([3.2, 1.3], gap="small", vertical_alignment="center")
    with col_summary:
        stale_cls = "porto-trip-strip-stale" if trip_config.has_unapplied_changes else ""
        label_txt = (
            "Đang hiển thị kết quả của lượt dự báo trước"
            if trip_config.has_unapplied_changes
            else "Chuyến đi đang xem"
        )
        st.markdown(
            f"""
            <div class="porto-trip-strip {stale_cls}">
                <div class="porto-trip-strip-label">{escape(label_txt)}</div>
                <div>{escape(trip_config.submitted_summary_vi)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_btn:
        st.button(
            "Chỉnh sửa chuyến đi",
            key="btn_open_edit_trip",
            on_click=_open_edit_dialog,
            width="stretch",
        )

    if st.session_state.get("show_edit_dialog", False):
        _render_edit_trip_dialog()
