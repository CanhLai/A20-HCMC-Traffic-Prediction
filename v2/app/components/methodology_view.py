"""Collapsible 'Phương pháp và giới hạn' section with rigorous non-causal language & exact dates."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from utils.constants import (
    CELL_HEIGHT_M,
    CELL_WIDTH_M,
    OD_METADATA,
    OD_ORDER,
    VERIFIED_MODEL_BENCHMARKS,
    VERIFIED_SUMMARY_METRICS,
)
from utils.datetime_utils import format_minutes_vi


def render_methodology_and_limitations(
    prediction: dict[str, Any] | None = None,
    comparison: dict[str, Any] | None = None,
) -> None:
    """Render all technical model provenance, MAE metrics, coverage, GPS details, and limitations."""
    st.divider()

    with st.expander("Phương pháp và giới hạn", expanded=False):
        if prediction is not None:
            od_info = prediction["od_info"]
            o_lo, o_hi, o_lat_lo, o_lat_hi = od_info["origin_bounds"]
            d_lo, d_hi, d_lat_lo, d_lat_hi = od_info["destination_bounds"]
            st.markdown("#### 1. Chi tiết kỹ thuật của lượt dự báo hiện tại")
            st.markdown(
                f"- **Cặp vùng đã chọn:** {od_info['friendly_name']} (mã kỹ thuật `{prediction['od_pair_id']}`)\n"
                f"- **Ranh giới ô đi A (`{od_info['origin_grid']}`):** "
                f"vĩ độ `{o_lat_lo:.4f}°–{o_lat_hi:.4f}°N`, kinh độ `{o_lo:.4f}°–{o_hi:.4f}°E` "
                f"(≈ {CELL_WIDTH_M} m × {CELL_HEIGHT_M} m)\n"
                f"- **Ranh giới ô đến B (`{od_info['destination_grid']}`):** "
                f"vĩ độ `{d_lat_lo:.4f}°–{d_lat_hi:.4f}°N`, kinh độ `{d_lo:.4f}°–{d_hi:.4f}°E` "
                f"(≈ {CELL_WIDTH_M} m × {CELL_HEIGHT_M} m)\n"
                f"- **Khởi hành (Europe/Lisbon):** {prediction['planned_departure_display']}\n"
                f"- **Giờ đến ước tính (Europe/Lisbon):** {prediction['predicted_arrival_display']}\n"
                f"- **Mô hình phục vụ:** `{prediction['model_name']}` "
                f"(`{prediction['model_version']}` · bộ dữ liệu `{prediction['dataset_version']}`)\n"
                f"- **Mốc lập dự báo trước giờ đi:** {prediction['horizon_min']} phút "
                f"(thời điểm phát dự báo: `{prediction['prediction_time_utc_display']}` / "
                f"{prediction['prediction_time_lisbon_display']})\n"
                f"- **Độ phủ dữ liệu huấn luyện:** {prediction['coverage_summary_vi']} "
                f"(trạng thái API: `{prediction['coverage']['kind']}`)\n"
                f"- **Test MAE hồi cứu của `{prediction['od_pair_id']}`:** ≈ **{float(od_info['test_mae_min']):.2f} phút** "
                f"(trên {int(od_info['test_trips'])} chuyến test — *không phải khoảng tin cậy*)"
            )
            if comparison is not None:
                rec_status = (
                    "Không khuyến nghị tự động (`recommended_departure = None`)"
                    if comparison["recommended_departure"] is None
                    else str(comparison["recommended_departure"])
                )
                st.markdown(
                    f"- **Trạng thái khuyến nghị API cho bảng so sánh:** {rec_status} · "
                    f"Tất cả ô đạt ≥ 10 chuyến: **{'Có' if comparison['all_bins_supported'] else 'Không'}** · "
                    f"Biên độ chênh lệch mô tả: **{format_minutes_vi(comparison['predicted_duration_range_min'])}**"
                )
            st.markdown("---")

        m = VERIFIED_SUMMARY_METRICS
        st.markdown(
            f"""
            #### 2. Mô hình dự báo và hai chế độ cập nhật thông tin
            - **Mô hình đang phục vụ (`HistoricalMedian`):** Sử dụng trực tiếp tệp mô hình đóng băng
              đã kiểm tra toàn vẹn SHA-256 (`HistoricalMedian.joblib`, phiên bản `{m['model_version']}`),
              huấn luyện trên **{int(m['fit_trips']):,} chuyến taxi hợp lệ** tại Porto.
            - Mô hình nhóm theo **(cặp vùng OD × ngày thường/cuối tuần × khung 2 giờ địa phương)**.
              Ô có **≥ 10 chuyến huấn luyện** dùng trung vị trực tiếp
              (**{int(m['supported_bins'])} / {int(m['total_bins'])} ô**);
              ô ít hơn 10 chuyến dùng **trung vị dự phòng chung của cặp OD** (`od_fallback`).
            - **Phân biệt hai chế độ cập nhật thông tin trong đánh giá:**
              - **A. Nhóm mô hình đóng băng Gate 01 (`HistoricalMedian`, `Ridge`, `XGBoost`):**
                Chỉ huấn luyện một lần trên tập train đóng băng (`9,919` chuyến), không cập nhật thêm
                nhãn mới trong giai đoạn validation hay test.
              - **B. Mô hình cập nhật tuần tự (`Walk-forward EWMA`, `alpha = 0.05`):**
                Cập nhật trạng thái theo thời gian từ các chuyến cùng cặp OD đã hoàn tất hợp lệ
                trước thời điểm phát dự báo.
            - **Cơ sở lựa chọn trên tập validation:** Trong nhóm Gate 01, `HistoricalMedian` đạt
              Validation MAE thấp nhất (**{float(m['overall_val_mae_min']):.2f} phút**) so với
              `XGBoost` (**2.96 phút**) và `Ridge` (**2.98 phút**); `Walk-forward EWMA` (ở chế độ
              cập nhật thông tin khác) đạt **3.37 phút**. Kết quả đối chiếu này phản ánh hành vi
              dưới cấu trúc thưa và phân phối đuôi dài của bộ dữ liệu này, **không chứng minh các
              phương pháp chuỗi thời gian nói chung kém hơn**.
            """
        )

        st.dataframe(
            pd.DataFrame(VERIFIED_MODEL_BENCHMARKS),
            width="stretch",
            hide_index=True,
        )

        st.markdown(
            f"""
            #### 3. Mốc thời gian quan sát thực tế và sai số hồi cứu (Test MAE)
            - **Phân biệt mốc quan sát thực tế và biên cửa sổ chia tập:**
              - **Tập huấn luyện (train):** `9,919` chuyến, quan sát thực tế từ `01/07/2013 03:23`
                đến `16/03/2014 22:26` giờ Porto (cửa sổ chia `[01/07/2013, 17/03/2014)`).
              - **Tập validation:** `2,223` chuyến, quan sát thực tế từ `17/03/2014 00:42`
                đến `11/05/2014 23:25` giờ Porto (cửa sổ chia `[17/03/2014, 12/05/2014)`).
              - **Tập kiểm thử hồi cứu (test):** `{int(m['test_unique_trips']):,}` chuyến,
                **quan sát thực tế từ `12/05/2014 01:33` đến chuyến cuối cùng lúc `01/07/2014 00:37` giờ Porto**
                (`30/06/2014 23:37 UTC`). Biên kết thúc cửa sổ chia 8 tuần là `07/07/2014 00:00` (giờ Porto),
                trong đó tuần cuối không đủ ngày và **không có chuyến đi quan sát sau `01/07/2014 00:37` đến `07/07/2014`**.
            - **Test MAE tổng thể (`HistoricalMedian`):** ≈ **{float(m['overall_test_mae_min']):.2f} phút** (`3.1414 phút`).
            - **Test MAE của `OD_MAIN`:** ≈ **{float(m['od_main_test_mae_min']):.2f} phút**
              (`5.1799 phút`, n = 601 chuyến) so với mức gộp `{float(m['other_ods_pooled_mae_min']):.2f}` phút
              ở 3 cặp OD còn lại. Sai số lớn hơn ở `OD_MAIN` **đi kèm với** thời gian di chuyển quan sát dài hơn
              (trung bình thực tế `{float(m['od_main_actual_mean_min']):.2f}` phút, trung vị
              `{float(m['od_main_actual_median_min']):.2f}` phút so với `{float(m['other_ods_actual_mean_min']):.2f}` /
              `{float(m['other_ods_actual_median_min']):.2f}` phút ở 3 cặp còn lại) và phân phối thời lượng có đuôi dài;
              **không thể kết luận nguyên nhân nhân quả** chỉ từ tọa độ ô điểm đi – điểm đến.
            - **Theo khung giờ:** Cao điểm (`07–09h, 16–18h`): **{float(m['peak_test_mae_min']):.2f} phút**
              (n = {int(m['peak_test_trips'])}) · Ngoài cao điểm: **{float(m['off_peak_test_mae_min']):.2f} phút**
              (n = {int(m['off_peak_test_trips'])}).
            - **Diễn giải đúng:** MAE là sai số trung bình hồi cứu, **không phải khoảng tin cậy**
              cho từng chuyến đi cụ thể. Khi giữ nguyên giờ khởi hành dự kiến, thời lượng dự báo
              **không đổi** giữa các mốc lập dự báo trước `15 / 30 / 45 / 60 phút` vì mô hình đóng băng
              không sử dụng trạng thái giao thông trực tiếp.
            """
        )

        od_rows = [
            {
                "Tên hiển thị": str(OD_METADATA[oid]["friendly_name"]),
                "Mã kỹ thuật": oid,
                "Tâm ô A → B (lat, lon)": (
                    f"({OD_METADATA[oid]['origin_center'][1]:.3f}, {OD_METADATA[oid]['origin_center'][0]:.3f}) → "
                    f"({OD_METADATA[oid]['destination_center'][1]:.3f}, {OD_METADATA[oid]['destination_center'][0]:.3f})"
                ),
                "Chim bay (km)": round(float(OD_METADATA[oid]["straight_distance_km"]), 1),
                "Test MAE (phút)": round(float(OD_METADATA[oid]["test_mae_min"]), 2),
                "Số chuyến Test": int(OD_METADATA[oid]["test_trips"]),
            }
            for oid in OD_ORDER
        ]
        st.dataframe(pd.DataFrame(od_rows), width="stretch", hide_index=True)

        st.markdown(
            f"""
            #### 4. Các giới hạn khoa học và nguồn dữ liệu
            - **Dữ liệu lịch sử 2013–2014:** Quan sát taxi tại Porto, Bồ Đào Nha đến chuyến cuối
              `01/07/2014 00:37` giờ Porto; không phản ánh tình trạng giao thông hiện tại.
            - **Không có giao thông trực tiếp và thời tiết:** Mô hình không traffic-aware và không weather-aware.
            - **Không phải dẫn đường theo tuyến phố:** Không biết tài xế chọn tuyến đường cụ thể nào
              và sơ đồ ô vùng không vẽ tuyến đường lái xe.
            - **Ô vùng địa lý định sẵn (OD cells):** Mỗi ô đại diện cho một khu vực rộng khoảng
              `{CELL_WIDTH_M} m × {CELL_HEIGHT_M} m` (`0.005° × 0.005°`), không phải một địa chỉ cố định.
            - **Thời gian di chuyển suy ra từ lấy mẫu GPS:** Nhãn tính theo chu kỳ lấy mẫu GPS 15 giây
              (`(n − 1) × 0.25 phút`), không phải giờ đến đo trực tiếp.
            - **Chưa đo lường hay chứng minh mức tiết kiệm phản thực:** Kiểm toán thứ hạng mô tả trên
              tập validation ghi nhận `{int(m['val_ranking_same_order'])}/{int(m['val_ranking_eligible_pairs'])}`
              cặp ô cùng thứ tự (`{int(m['val_ranking_opposite_order'])}` ngược,
              `{int(m['val_ranking_pred_ties'])}` hòa dự báo, `{int(m['val_ranking_obs_ties'])}` hòa thực tế);
              đây là thống kê mô tả hồi cứu giữa những chuyến taxi khác nhau, không phải bằng chứng
              về mức tiết kiệm thực tế cho cùng một hành khách.
            - **Nguồn dữ liệu:** Dẫn xuất từ Moreira-Matias et al. (2013),
              *Taxi Service Trajectory - Prediction Challenge* (UCI Machine Learning Repository, CC BY 4.0),
              chuẩn hóa trong bộ `{m['dataset_version']}`.
            """
        )
