"""Application-layer adapter around the verified V2 ETA inference service.

Keeps all validation, inference orchestration, error translation, and comparison
presentation logic strictly separated from Streamlit UI widgets.
"""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from pathlib import Path
import sys
import threading
from typing import Any

from .constants import (
    HORIZONS,
    INFERENCE_SRC_DIR,
    OD_METADATA,
    OD_ORDER,
    TRAINING_CUTOFF_UTC,
)
from .datetime_utils import (
    LISBON,
    classify_date_period,
    format_delta_minutes_vi,
    format_lisbon_datetime,
    format_lisbon_time_short,
    format_minutes_detail_vi,
    format_minutes_vi,
    format_two_hour_bin,
    format_utc_datetime,
    inspect_lisbon_wall_time,
    weekday_name_vi,
)

# Ensure repository-relative access to v2/inference/src/eta_service.py without external workspaces.
_INFERENCE_SRC_STR = str(INFERENCE_SRC_DIR)
if _INFERENCE_SRC_STR not in sys.path:
    sys.path.insert(0, _INFERENCE_SRC_STR)

import eta_service  # noqa: E402

_MODEL_LOAD_LOCK = threading.Lock()


class AppValidationError(ValueError):
    """User-facing validation error with a clean Vietnamese explanation."""

    def __init__(self, user_message: str, code: str = "validation_error") -> None:
        super().__init__(user_message)
        self.user_message = user_message
        self.code = code


class AppServiceError(RuntimeError):
    """User-facing service/artifact error that avoids exposing raw tracebacks."""

    def __init__(self, user_message: str, code: str = "service_error") -> None:
        super().__init__(user_message)
        self.user_message = user_message
        self.code = code


_WARNING_TRANSLATIONS: dict[str, str] = {
    "Historical 2013–2014 taxi GPS sampling-span estimate; no live traffic or weather.": (
        "Ước lượng dựa trên khoảng lấy mẫu GPS taxi lịch sử tại Porto (2013–2014); "
        "không có dữ liệu giao thông trực tiếp hay thời tiết."
    ),
    "Historical MAE is not a prediction interval.": (
        "MAE lịch sử là sai số trung bình hồi cứu, không phải khoảng tin cậy cho từng chuyến cụ thể."
    ),
    "Departure slot comparisons are observational, not verified savings.": (
        "So sánh các khung giờ khởi hành mang tính quan sát lịch sử, "
        "không phải mức tiết kiệm thời gian đã kiểm chứng ngoài thực tế."
    ),
    "Fewer than 10 training trips in this OD/weekend/two-hour bin; OD median fallback used.": (
        "Ô dữ liệu OD / ngày thường-cuối tuần / khung 2 giờ này có dưới 10 chuyến huấn luyện; "
        "hệ thống đang dùng trung vị dự phòng theo cặp OD."
    ),
    "Departure is outside the 2013–2014 training-era data; transfer to current conditions is unvalidated.": (
        "Ngày khởi hành nằm ngoài giai đoạn dữ liệu lịch sử 2013–2014; kết quả chỉ mang tính "
        "minh họa theo quy luật lịch tuần/khung giờ quá khứ và chưa được kiểm chứng cho điều kiện hiện tại."
    ),
    "Predicted duration and predicted arrival are different objectives. Each slot uses its own departure-minus-horizon prediction time; this is not a common decision-time evaluation.": (
        "Thời gian di chuyển dự báo và giờ đến dự báo là hai mục tiêu khác nhau. "
        "Mỗi khung giờ sử dụng thời điểm phát dự báo riêng (giờ khởi hành trừ tầm dự báo), "
        "không phải đánh giá tại cùng một thời điểm ra quyết định chung."
    ),
}


def translate_inference_warning(warning_en: str) -> str:
    """Translate known English warnings from eta_service.py into accurate Vietnamese."""
    return _WARNING_TRANSLATIONS.get(warning_en, warning_en)


def load_eta_service(
    model_path: str | Path | None = None,
    support_path: str | Path | None = None,
) -> eta_service.ETAService:
    """Load the hash-verified HistoricalMedian inference service safely.

    Only loads trusted repository artifacts checked by SHA-256 inside ETAService.
    """
    try:
        with _MODEL_LOAD_LOCK:
            return eta_service.ETAService(
                model_path=model_path,
                support_path=support_path,
            )
    except eta_service.InferenceError as exc:
        msg = str(exc)
        if "checksum mismatch" in msg.lower():
            raise AppServiceError(
                "Tệp mô hình hoặc tệp thống kê hỗ trợ (HistoricalMedian.joblib / bin_support.csv) "
                "không khớp mã kiểm tra toàn vẹn SHA-256. Ứng dụng dừng tải để bảo đảm an toàn.",
                code="artifact_checksum_mismatch",
            ) from exc
        raise AppServiceError(
            "Không thể tải tệp mô hình đã xác thực trong thư mục v2/inference/assets/. "
            "Vui lòng kiểm tra lại cấu trúc kho mã nguồn.",
            code="artifact_load_failed",
        ) from exc
    except Exception as exc:
        raise AppServiceError(
            "Đã xảy ra lỗi không mong muốn khi khởi tạo dịch vụ suy luận ETA. "
            "Vui lòng kiểm tra môi trường Python và tệp mô hình đi kèm.",
            code="service_init_failed",
        ) from exc


def _validate_od_and_horizon(od_pair_id: Any, horizon_min: Any) -> None:
    if od_pair_id not in OD_ORDER:
        raise AppValidationError(
            f"Cặp vùng OD '{od_pair_id}' không hợp lệ. Vui lòng chọn một trong: {', '.join(OD_ORDER)}.",
            code="invalid_od",
        )
    if type(horizon_min) is not int or horizon_min not in HORIZONS:
        raise AppValidationError(
            f"Tầm dự báo '{horizon_min}' không hợp lệ. Chỉ hỗ trợ các mốc 15, 30, 45 hoặc 60 phút.",
            code="invalid_horizon",
        )


def _map_inference_value_error(exc: ValueError) -> AppValidationError:
    raw_msg = str(exc)
    lower = raw_msg.lower()
    if "training availability cutoff" in lower:
        cutoff_lisbon = format_lisbon_datetime(TRAINING_CUTOFF_UTC, include_seconds=True)
        cutoff_utc = format_utc_datetime(TRAINING_CUTOFF_UTC)
        return AppValidationError(
            "Thời điểm phát dự báo (giờ khởi hành trừ tầm dự báo) phải nằm SAU mốc khóa dữ liệu "
            f"huấn luyện ({cutoff_lisbon} / {cutoff_utc}). Vui lòng chọn ngày từ 17/03/2014 trở đi.",
            code="before_training_cutoff",
        )
    if "nonexistent local time" in lower:
        return AppValidationError(
            "Thời điểm khởi hành không tồn tại theo giờ địa phương Porto (Europe/Lisbon) "
            "do bước nhảy chuyển giờ mùa hè (DST). Vui lòng chọn khung giờ hợp lệ.",
            code="dst_nonexistent",
        )
    if "distinct instants" in lower:
        return AppValidationError(
            "Các khung giờ so sánh phải là những thời điểm khác nhau. "
            "Vui lòng loại bỏ các mốc trùng lặp.",
            code="duplicate_slots",
        )
    if "at least two candidate slots" in lower:
        return AppValidationError(
            "Cần ít nhất 2 khung giờ khởi hành khác nhau để thực hiện so sánh.",
            code="insufficient_slots",
        )
    if "od_pair_id" in lower:
        return AppValidationError(
            f"Cặp vùng OD không hợp lệ. Chỉ hỗ trợ: {', '.join(OD_ORDER)}.",
            code="invalid_od",
        )
    if "horizon_min" in lower:
        return AppValidationError(
            "Tầm dự báo không hợp lệ. Chỉ hỗ trợ 15, 30, 45 hoặc 60 phút.",
            code="invalid_horizon",
        )
    return AppValidationError(
        "Dữ liệu đầu vào ngày/giờ hoặc tham số dự báo không hợp lệ. Vui lòng kiểm tra lại.",
        code="invalid_input",
    )


def build_coverage_summary_vi(coverage: dict[str, Any]) -> str:
    """Create a concise, factual Vietnamese coverage description directly from API fields."""
    bin_label = format_two_hour_bin(int(coverage["local_two_hour_start"]))
    day_type = "Cuối tuần" if coverage["weekend"] else "Ngày thường"
    bin_trips = int(coverage["bin_training_trips"])
    od_trips = int(coverage["od_training_trips"])
    if coverage["kind"] == "time_bin":
        return (
            f"Ô 2 giờ trực tiếp ({bin_label}, {day_type}) — "
            f"{bin_trips:,} chuyến huấn luyện trong ô / {od_trips:,} chuyến của OD"
        )
    return (
        f"Trung vị OD dự phòng ({bin_label}, {day_type}) — "
        f"chỉ có {bin_trips:,} chuyến (< 10) trong ô / {od_trips:,} chuyến của OD"
    )


def run_single_prediction(
    service: eta_service.ETAService,
    od_pair_id: str,
    local_date: date | None,
    local_time: time | None,
    horizon_min: int,
    fold: int = 0,
) -> dict[str, Any]:
    """Validate inputs, call real ETAService.predict(), and enrich for UI presentation."""
    _validate_od_and_horizon(od_pair_id, horizon_min)
    dt_status = inspect_lisbon_wall_time(local_date, local_time, fold=fold)
    if not dt_status.is_valid or dt_status.resolved_dt is None:
        code = "dst_nonexistent" if dt_status.is_nonexistent else "invalid_datetime"
        raise AppValidationError(
            dt_status.error_message or "Ngày hoặc giờ khởi hành không hợp lệ.",
            code=code,
        )

    departure_iso = dt_status.resolved_dt.isoformat()
    try:
        raw = service.predict(od_pair_id, departure_iso, horizon_min)
    except ValueError as exc:
        raise _map_inference_value_error(exc) from exc
    except Exception as exc:
        raise AppServiceError(
            "Dịch vụ dự báo gặp sự cố khi tính toán ETA. Vui lòng thử lại hoặc kiểm tra tệp mô hình.",
            code="predict_failed",
        ) from exc

    local_dep_dt = datetime.fromisoformat(raw["planned_departure_local"]).astimezone(LISBON)
    period_status = classify_date_period(local_dep_dt)
    warnings_vi = [translate_inference_warning(w) for w in raw.get("warnings", [])]

    if period_status == "historical_test_gap_no_observations":
        warnings_vi.append(
            "Thời điểm này nằm trong tuần cuối không đủ ngày của cửa sổ chia tập test "
            "(đến 07/07/2014), nhưng sau chuyến đi quan sát cuối cùng thực tế "
            "(01/07/2014 00:37 giờ Porto / 30/06/2014 23:37 UTC). "
            "Tập dữ liệu không có chuyến quan sát trong các ngày này."
        )
    elif period_status == "historical_year_post_dataset":
        warnings_vi.append(
            "Ngày khởi hành nằm sau thời điểm quan sát cuối cùng của tập dữ liệu Porto V2 "
            "(01/07/2014 00:37 giờ Porto; cửa sổ chia tập test kết thúc ngày 07/07/2014). "
            "Kết quả chỉ là minh họa theo quy luật lịch sử, không có chuyến quan sát thực tế."
        )

    coverage = raw["coverage"]
    return {
        "raw": raw,
        "od_pair_id": raw["od_pair_id"],
        "od_info": OD_METADATA[raw["od_pair_id"]],
        "predicted_travel_time_min": float(raw["predicted_travel_time_min"]),
        "predicted_duration_label": format_minutes_vi(float(raw["predicted_travel_time_min"])),
        "predicted_duration_detail": format_minutes_detail_vi(float(raw["predicted_travel_time_min"])),
        "planned_departure_local": raw["planned_departure_local"],
        "planned_departure_display": format_lisbon_datetime(raw["planned_departure_local"]),
        "predicted_arrival_local": raw["predicted_arrival_local"],
        "predicted_arrival_display": format_lisbon_datetime(raw["predicted_arrival_local"]),
        "prediction_time_utc": raw["prediction_time_utc"],
        "prediction_time_utc_display": format_utc_datetime(raw["prediction_time_utc"]),
        "prediction_time_lisbon_display": format_lisbon_datetime(raw["prediction_time_utc"]),
        "horizon_min": int(raw["horizon_min"]),
        "model_name": raw["model_name"],
        "model_version": raw["model_version"],
        "dataset_version": raw["dataset_version"],
        "weekday_vi": weekday_name_vi(local_dep_dt),
        "day_type_vi": "Cuối tuần" if coverage["weekend"] else "Ngày thường",
        "two_hour_bin_label": format_two_hour_bin(int(coverage["local_two_hour_start"])),
        "coverage": coverage,
        "coverage_summary_vi": build_coverage_summary_vi(coverage),
        "is_fallback": coverage["kind"] != "time_bin",
        "is_ambiguous_dst": dt_status.is_ambiguous,
        "offset_label": dt_status.offset_label,
        "period_status": period_status,
        "is_out_of_historical_period": period_status != "historical_eval_window",
        "is_outside_2013_2014": period_status == "outside_historical_era",
        "warnings_vi": warnings_vi,
    }


def run_slot_comparison(
    service: eta_service.ETAService,
    od_pair_id: str,
    primary_departure_iso: str,
    candidate_departure_isos: list[str],
    horizon_min: int,
    reference_departure_iso: str | None = None,
) -> dict[str, Any]:
    """Invoke real ETAService.compare_slots() and prepare honest comparison summaries.

    Preserves the API's null recommendation, detects ties accurately, and separates
    shortest predicted duration from earliest predicted arrival.
    """
    _validate_od_and_horizon(od_pair_id, horizon_min)
    if not primary_departure_iso:
        raise AppValidationError(
            "Thiếu giờ khởi hành chính để làm cơ sở so sánh.",
            code="missing_primary_slot",
        )

    # Deduplicate exact identical instants (comparing canonical UTC epoch) while tracking count.
    seen_utc: set[datetime] = set()
    primary_utc = datetime.fromisoformat(primary_departure_iso.replace("Z", "+00:00")).astimezone(timezone.utc)
    seen_utc.add(primary_utc)

    distinct_candidates: list[str] = []
    skipped_duplicates = 0
    for iso_str in candidate_departure_isos:
        try:
            cand_utc = datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone(timezone.utc)
        except (ValueError, TypeError) as exc:
            raise AppValidationError(
                f"Khung giờ so sánh '{iso_str}' không hợp lệ.",
                code="invalid_candidate_datetime",
            ) from exc
        if cand_utc in seen_utc:
            skipped_duplicates += 1
            continue
        seen_utc.add(cand_utc)
        distinct_candidates.append(iso_str)

    if not distinct_candidates:
        raise AppValidationError(
            "Vui lòng chọn ít nhất 1 khung giờ so sánh khác với giờ khởi hành chính.",
            code="insufficient_slots",
        )

    try:
        raw = service.compare_slots(
            od_pair_id=od_pair_id,
            planned_departure=primary_departure_iso,
            horizon_min=horizon_min,
            candidate_slots=distinct_candidates,
        )
    except ValueError as exc:
        raise _map_inference_value_error(exc) from exc
    except Exception as exc:
        raise AppServiceError(
            "Không thể hoàn tất so sánh các khung giờ khởi hành. Vui lòng thử lại.",
            code="compare_failed",
        ) from exc

    slots_raw = raw["slots"]
    # Sort chronologically by UTC departure instant for clean chart and table reading.
    slots_sorted = sorted(
        slots_raw,
        key=lambda r: datetime.fromisoformat(r["planned_departure_local"]).astimezone(timezone.utc),
    )

    # Detect whether any two slots share the same HH:MM wall time (e.g. DST fold 0 vs fold 1).
    wall_hm_counts: dict[str, int] = {}
    for s in slots_sorted:
        hm = format_lisbon_time_short(s["planned_departure_local"], include_offset=False)
        wall_hm_counts[hm] = wall_hm_counts.get(hm, 0) + 1

    # Resolve reference slot (defaults to primary_departure_iso).
    target_ref_utc = primary_utc
    if reference_departure_iso:
        try:
            target_ref_utc = datetime.fromisoformat(
                reference_departure_iso.replace("Z", "+00:00")
            ).astimezone(timezone.utc)
        except (ValueError, TypeError):
            target_ref_utc = primary_utc

    ref_idx = 0
    for idx, s in enumerate(slots_sorted):
        dep_utc = datetime.fromisoformat(s["planned_departure_local"]).astimezone(timezone.utc)
        if dep_utc == target_ref_utc:
            ref_idx = idx
            break

    ref_slot = slots_sorted[ref_idx]
    ref_duration = float(ref_slot["predicted_travel_time_min"])
    ref_arrival_utc = datetime.fromisoformat(ref_slot["predicted_arrival_local"]).astimezone(timezone.utc)

    durations = [float(s["predicted_travel_time_min"]) for s in slots_sorted]
    min_duration = min(durations)
    max_duration = max(durations)
    duration_range = float(raw["comparison"]["predicted_duration_range_min"])

    arrival_utcs = [
        datetime.fromisoformat(s["predicted_arrival_local"]).astimezone(timezone.utc)
        for s in slots_sorted
    ]
    min_arrival_utc = min(arrival_utcs)

    shortest_duration_indices = [
        i for i, d in enumerate(durations) if abs(d - min_duration) < 1e-9
    ]
    earliest_arrival_indices = [
        i for i, arr in enumerate(arrival_utcs) if arr == min_arrival_utc
    ]

    all_durations_tied = abs(duration_range) < 1e-9
    shortest_is_tied = len(shortest_duration_indices) > 1
    shortest_differs_from_earliest = set(shortest_duration_indices) != set(earliest_arrival_indices)

    rows: list[dict[str, Any]] = []
    for idx, s in enumerate(slots_sorted):
        hm = format_lisbon_time_short(s["planned_departure_local"], include_offset=False)
        need_offset = wall_hm_counts[hm] > 1
        dep_label = format_lisbon_time_short(
            s["planned_departure_local"],
            include_offset=need_offset,
        )
        arr_label = format_lisbon_time_short(
            s["predicted_arrival_local"],
            include_offset=need_offset,
            include_seconds=True,
        )
        dep_utc = datetime.fromisoformat(s["planned_departure_local"]).astimezone(timezone.utc)
        arr_utc = arrival_utcs[idx]
        duration = float(s["predicted_travel_time_min"])
        duration_diff = duration - ref_duration
        arrival_diff = (arr_utc - ref_arrival_utc).total_seconds() / 60.0
        is_ref = idx == ref_idx
        is_primary = dep_utc == primary_utc
        cov = s["coverage"]
        is_fallback = cov["kind"] != "time_bin"

        tags: list[str] = []
        if is_ref:
            tags.append("Giờ làm chuẩn")
        if all_durations_tied:
            tags.append("Thời lượng bằng nhau")
        elif idx in shortest_duration_indices:
            tags.append("Hòa thời lượng ngắn nhất" if shortest_is_tied else "Thời lượng ngắn nhất")
        if idx in earliest_arrival_indices:
            tags.append("Đến sớm nhất")

        support_text = (
            f"Khung {format_two_hour_bin(int(cov['local_two_hour_start']))} · "
            f"Dữ liệu trực tiếp ({int(cov['bin_training_trips']):,} chuyến mẫu)"
            if not is_fallback
            else f"Khung {format_two_hour_bin(int(cov['local_two_hour_start']))} · "
            f"Ước lượng dự phòng chung của vùng ({int(cov['bin_training_trips']):,} chuyến < 10)"
        )

        rows.append(
            {
                "index": idx,
                "planned_departure_local": s["planned_departure_local"],
                "departure_label": dep_label,
                "departure_full": format_lisbon_datetime(s["planned_departure_local"]),
                "predicted_travel_time_min": duration,
                "duration_diff_vs_ref_min": duration_diff,
                "duration_diff_label": format_delta_minutes_vi(duration_diff, is_reference=is_ref),
                "predicted_arrival_local": s["predicted_arrival_local"],
                "arrival_label": arr_label,
                "arrival_short_hm": format_lisbon_time_short(
                    s["predicted_arrival_local"],
                    include_offset=False,
                    include_seconds=False,
                ),
                "arrival_full": format_lisbon_datetime(s["predicted_arrival_local"]),
                "arrival_diff_vs_ref_min": arrival_diff,
                "prediction_time_utc_display": format_utc_datetime(s["prediction_time_utc"]),
                "coverage_kind": cov["kind"],
                "is_fallback": is_fallback,
                "bin_training_trips": int(cov["bin_training_trips"]),
                "od_training_trips": int(cov["od_training_trips"]),
                "two_hour_bin": format_two_hour_bin(int(cov["local_two_hour_start"])),
                "support_label": support_text,
                "is_reference": is_ref,
                "is_primary": is_primary,
                "is_shortest_duration": idx in shortest_duration_indices,
                "is_earliest_arrival": idx in earliest_arrival_indices,
                "status_category": (
                    "Giờ chọn"
                    if is_ref
                    else ("Dự phòng (ít mẫu)" if is_fallback else "Giờ so sánh")
                ),
                "objective_notes": " · ".join(tags) if tags else "—",
            }
        )

    if all_durations_tied:
        tie_message_vi = (
            f"Tất cả {len(rows)} khung giờ đang so sánh đều có cùng thời gian di chuyển ước tính "
            f"({format_minutes_vi(min_duration)}, chênh lệch 0.00 phút) vì cùng thuộc một khung 2 giờ "
            "lịch sử hoặc cùng dùng mức ước lượng dự phòng chung của khu vực."
        )
    elif shortest_is_tied:
        tied_labels = ", ".join(rows[i]["departure_label"] for i in shortest_duration_indices)
        tie_message_vi = (
            f"Có {len(shortest_duration_indices)} khung giờ cùng đạt thời gian di chuyển ước tính ngắn nhất "
            f"({format_minutes_vi(min_duration)}): {tied_labels}."
        )
    else:
        tie_message_vi = None

    comp = raw["comparison"]
    return {
        "raw": raw,
        "od_pair_id": od_pair_id,
        "horizon_min": int(raw["horizon_min"]),
        "model_name": raw["model_name"],
        "model_version": raw["model_version"],
        "rows": rows,
        "reference_index": ref_idx,
        "reference_row": rows[ref_idx],
        "shortest_duration_indices": shortest_duration_indices,
        "earliest_arrival_indices": earliest_arrival_indices,
        "shortest_duration_rows": [rows[i] for i in shortest_duration_indices],
        "earliest_arrival_rows": [rows[i] for i in earliest_arrival_indices],
        "min_duration_min": min_duration,
        "max_duration_min": max_duration,
        "predicted_duration_range_min": duration_range,
        "all_bins_supported": bool(comp["all_bins_supported"]),
        "descriptive_difference_ge_1_min": bool(comp["descriptive_difference_ge_1_min"]),
        # Strictly preserve API null recommendation — never invent an automatic recommendation.
        "recommended_departure": comp["recommended_departure"],
        "recommendation_reason_vi": (
            "Hệ thống không tự động gợi ý một giờ đi tối ưu và không khẳng định mức tiết kiệm thực tế: "
            "số liệu lịch sử chỉ dùng để đối chiếu tham khảo giữa các chuyến đi khác nhau trong quá khứ."
        ),
        "all_durations_tied": all_durations_tied,
        "shortest_is_tied": shortest_is_tied,
        "shortest_differs_from_earliest": shortest_differs_from_earliest,
        "tie_message_vi": tie_message_vi,
        "skipped_duplicates": skipped_duplicates,
        "warnings_vi": [translate_inference_warning(w) for w in raw.get("warnings", [])],
    }
