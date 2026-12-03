
import sys
from pathlib import Path
from datetime import date, time, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st


# ==================================================
# 1. CAU HINH DU AN
# ==================================================

ROOT_DIR = Path(__file__).resolve().parents[2]
INFERENCE_DIR = ROOT_DIR / "v2" / "inference" / "src"

if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from eta_service import predict, compare_slots

LISBON = ZoneInfo("Europe/Lisbon")


st.set_page_config(
    page_title="Dự đoán thời lượng Porto",
    page_icon="🚕",
    layout="wide"
)


# ==================================================
# 2. CAC HAM XU LY THOI GIAN
# ==================================================

def get_lisbon_candidates(local_datetime):
    """
    Kiem tra gio Lisbon va xu ly cac truong hop DST.
    """

    candidates = []
    seen_offsets = set()

    for fold in (0, 1):
        aware = local_datetime.replace(
            tzinfo=LISBON,
            fold=fold
        )

        round_trip = (
            aware.astimezone(timezone.utc)
            .astimezone(LISBON)
            .replace(tzinfo=None)
        )

        offset = aware.utcoffset()

        if (
            round_trip == local_datetime
            and offset not in seen_offsets
        ):
            candidates.append(aware)
            seen_offsets.add(offset)

    return candidates


def format_timezone(value):
    return value.strftime("%Z (UTC%z)")


def format_lisbon_datetime(value):
    dt = datetime.fromisoformat(value).astimezone(LISBON)

    return dt.strftime(
        "%d/%m/%Y %H:%M:%S %Z (UTC%z)"
    )


def get_coverage_label(kind):
    if kind == "time_bin":
        return "Có dữ liệu theo khung giờ"

    return "Sử dụng dữ liệu tổng hợp OD"


def translate_warning(warning):
    """
    Chuyen cac canh bao tu Inference Service sang tieng Viet.
    """

    translations = {
        "Historical 2013–2014 taxi GPS sampling-span estimate; no live traffic or weather.":
            "Ước lượng dựa trên dữ liệu GPS taxi lịch sử 2013–2014; không sử dụng giao thông hoặc thời tiết thời gian thực.",

        "Historical MAE is not a prediction interval.":
            "MAE lịch sử không phải là khoảng tin cậy của dự đoán.",

        "Departure slot comparisons are observational, not verified savings.":
            "So sánh khung giờ khởi hành chỉ mang tính quan sát, chưa chứng minh được thời gian tiết kiệm thực tế.",

        "Departure is outside the 2013–2014 training-era data; transfer to current conditions is unvalidated.":
            "Ngày khởi hành nằm ngoài giai đoạn dữ liệu huấn luyện 2013–2014; khả năng áp dụng cho điều kiện hiện tại chưa được kiểm chứng.",

        "Predicted duration and predicted arrival are different objectives. Each slot uses its own departure-minus-horizon prediction time; this is not a common decision-time evaluation.":
            "Thời lượng dự đoán và giờ đến dự kiến là hai tiêu chí khác nhau. Mỗi khung giờ sử dụng một thời điểm dự báo riêng (giờ khởi hành trừ Horizon), không phải đánh giá tại cùng một thời điểm quyết định."
    }

    return translations.get(warning, warning)


def translate_reason(reason):
    if reason.startswith("No recommendation:"):
        return (
            "Không đưa ra khuyến nghị: dữ liệu quan sát lịch sử "
            "chưa chứng minh được lợi ích thực tế khi thay đổi "
            "giờ khởi hành hoặc độ tin cậy của thứ hạng các khung giờ."
        )

    return reason


# ==================================================
# 3. TIEU DE UNG DUNG
# ==================================================

st.title("🚕 Dự đoán thời lượng hành trình Porto")

st.warning(
    "**DỮ LIỆU LỊCH SỬ – KHÔNG PHẢI GIAO THÔNG THỜI GIAN THỰC.** "
    "Mô hình sử dụng dữ liệu hành trình taxi Porto giai đoạn "
    "2013–2014, không sử dụng tình trạng giao thông hoặc thời tiết trực tiếp."
)

st.info(
    "Các cặp OD đại diện cho vùng xuất phát và vùng đến, "
    "không phải những tuyến đường cố định."
)

st.write(
    "Ứng dụng ước lượng thời lượng hành trình dựa trên "
    "các mẫu GPS lịch sử giữa những vùng tại Porto."
)

st.divider()


# ==================================================
# 4. CAU HINH HANH TRINH
# ==================================================

st.subheader("1. Thông tin hành trình")

col1, col2 = st.columns(2)

with col1:

    od_pair = st.selectbox(
        "Vùng xuất phát → Vùng đến (OD)",
        [
            "OD_MAIN",
            "OD_ALT1",
            "OD_ALT2",
            "OD_ALT3"
        ]
    )

    departure_date = st.date_input(
        "Ngày khởi hành",
        value=date(2014, 3, 17)
    )


with col2:

    departure_time = st.time_input(
        "Giờ khởi hành (theo múi giờ Lisbon)",
        value=time(8, 0)
    )

    horizon = st.selectbox(
        "Thời gian dự báo trước (Horizon)",
        [15, 30, 45, 60],
        index=1,
        format_func=lambda value: f"{value} phút"
    )


# ==================================================
# 5. KIEM TRA MUI GIO
# ==================================================

local_datetime = datetime.combine(
    departure_date,
    departure_time
)

candidates = get_lisbon_candidates(local_datetime)

selected_departure = None

if not candidates:

    st.error(
        "Thời điểm này không tồn tại theo giờ Lisbon "
        "do thay đổi giờ mùa hè (DST). "
        "Vui lòng chọn một thời điểm khác."
    )

elif len(candidates) == 1:

    selected_departure = candidates[0]

else:

    st.warning(
        "Thời điểm này xuất hiện hai lần do thay đổi giờ mùa hè. "
        "Vui lòng chọn múi giờ tương ứng."
    )

    selected_fold = st.selectbox(
        "Chọn lần xuất hiện của thời điểm này",
        options=list(range(len(candidates))),
        format_func=lambda index: (
            f"Lần {index + 1} – "
            f"{format_timezone(candidates[index])}"
        )
    )

    selected_departure = candidates[selected_fold]


st.divider()


# ==================================================
# 6. DU DOAN THOI LUONG HANH TRINH
# ==================================================

st.subheader("2. Dự đoán thời lượng hành trình")

current_signature = (
    od_pair,
    selected_departure.isoformat() if selected_departure else None,
    horizon
)

if st.button(
    "Dự đoán thời lượng",
    type="primary",
    disabled=selected_departure is None
):

    try:

        with st.spinner("Đang chạy mô hình Historical Median..."):

            prediction_result = predict(
                od_pair,
                selected_departure,
                horizon
            )

        st.session_state["prediction_result"] = prediction_result

        st.session_state["prediction_signature"] = current_signature

    except Exception as error:

        st.error(f"Dự đoán thất bại: {error}")


# Hien thi ket qua du doan

if (
    st.session_state.get("prediction_signature")
    == current_signature
):

    result = st.session_state["prediction_result"]

    st.success("Dự đoán hoàn tất!")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Thời lượng GPS ước lượng",
            f"{result['predicted_travel_time_min']:.2f} phút"
        )

    with col2:

        st.metric(
            "Giờ đến suy ra",
            format_lisbon_datetime(
                result["predicted_arrival_local"]
            )
        )

    st.caption(
        f"Giờ khởi hành: "
        f"{format_lisbon_datetime(result['planned_departure_local'])}"
        f" | Horizon: {result['horizon_min']} phút"
    )


    # THONG TIN MODEL

    st.divider()
    st.subheader("3. Thông tin mô hình")

    coverage = result["coverage"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Mô hình",
        result["model_name"]
    )

    col2.metric(
        "Số chuyến trong khung giờ",
        coverage["bin_training_trips"]
    )

    col3.metric(
        "Tổng số chuyến hỗ trợ OD",
        coverage["od_training_trips"]
    )

    st.caption(
        f"Phiên bản model: {result['model_version']} | "
        f"Phiên bản dữ liệu: {result['dataset_version']}"
    )

    st.caption(
        f"Loại dữ liệu hỗ trợ: "
        f"{get_coverage_label(coverage['kind'])}"
    )


    # CANH BAO MODEL

    st.subheader("4. Cảnh báo dự đoán")

    for warning in result["warnings"]:

        st.warning(translate_warning(warning))


# ==================================================
# 7. SO SANH CAC KHUNG GIO KHOI HANH
# ==================================================

st.divider()

st.subheader("5. So sánh các khung giờ khởi hành")

st.write(
    "So sánh thời lượng GPS ước lượng tại nhiều thời điểm "
    "khởi hành khác nhau, sử dụng cùng cặp OD và Horizon."
)

st.caption(
    "Các khung giờ bổ sung được tính từ giờ khởi hành đã chọn "
    "và sử dụng múi giờ Lisbon."
)


candidate_offsets = st.multiselect(
    "Chọn các khung giờ muốn so sánh thêm",
    options=[
        30,
        60,
        90,
        120,
        180,
        240
    ],
    default=[
        60,
        120
    ],
    format_func=lambda minutes: f"+{minutes} phút"
)


# ==================================================
# 8. THUC HIEN SO SANH
# ==================================================

comparison_signature = (
    current_signature,
    tuple(sorted(candidate_offsets))
)

if st.button(
    "So sánh các khung giờ",
    disabled=(
        selected_departure is None
        or not candidate_offsets
    )
):

    try:

        with st.spinner("Đang so sánh các khung giờ..."):

            # Chuyen gio khoi hanh goc sang UTC

            base_utc = selected_departure.astimezone(
                timezone.utc
            )

            # Tao cac khung gio bo sung

            candidate_slots = [
                (
                    base_utc + timedelta(minutes=offset)
                ).astimezone(LISBON)

                for offset in candidate_offsets
            ]

            # Goi Inference Service

            comparison_result = compare_slots(
                od_pair,
                selected_departure,
                horizon,
                candidate_slots
            )

        st.session_state["comparison_result"] = comparison_result

        st.session_state["comparison_signature"] = (
            comparison_signature
        )

    except Exception as error:

        st.error(f"So sánh thất bại: {error}")


# ==================================================
# 9. HIEN THI KET QUA SO SANH
# ==================================================

if (
    st.session_state.get("comparison_signature")
    == comparison_signature
):

    comparison_result = st.session_state["comparison_result"]

    slots = comparison_result["slots"]

    comparison = comparison_result["comparison"]

    st.success("So sánh các khung giờ hoàn tất!")

    # TAO BANG SO SANH

    table_rows = []

    for slot in slots:

        coverage = slot["coverage"]

        table_rows.append({

            "Giờ khởi hành (Lisbon)": format_lisbon_datetime(
                slot["planned_departure_local"]
            ),

            "Thời lượng GPS ước lượng (phút)": round(
                slot["predicted_travel_time_min"],
                2
            ),

            "Giờ đến suy ra (Lisbon)": format_lisbon_datetime(
                slot["predicted_arrival_local"]
            ),

            "Loại dữ liệu hỗ trợ": get_coverage_label(
                coverage["kind"]
            ),

            "Số chuyến trong khung giờ": coverage[
                "bin_training_trips"
            ],

            "Tổng chuyến hỗ trợ OD": coverage[
                "od_training_trips"
            ]

        })

    st.subheader("Kết quả so sánh")

    st.dataframe(
        pd.DataFrame(table_rows),
        use_container_width=True,
        hide_index=True
    )


    # CAC CHI SO SO SANH

    st.subheader("6. Tổng hợp kết quả")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Độ chênh thời lượng",
        f"{comparison['predicted_duration_range_min']:.2f} phút"
    )

    col2.metric(
        "Tất cả khung giờ có dữ liệu hỗ trợ",
        "Có" if comparison["all_bins_supported"] else "Không"
    )

    col3.metric(
        "Chênh lệch từ 1 phút trở lên",
        "Có" if comparison[
            "descriptive_difference_ge_1_min"
        ] else "Không"
    )


    # PHAN BIET HAI TIEU CHI

    shortest_index = comparison[
        "shortest_predicted_duration_index"
    ]

    earliest_index = comparison[
        "earliest_predicted_arrival_index"
    ]

    shortest_slot = slots[shortest_index]

    earliest_slot = slots[earliest_index]

    st.write(
        "**Khung giờ có thời lượng dự đoán ngắn nhất "
        "(chỉ mang tính mô tả):** "
        + format_lisbon_datetime(
            shortest_slot["planned_departure_local"]
        )
    )

    st.write(
        "**Khung giờ có thời điểm đến dự đoán sớm nhất "
        "(chỉ mang tính mô tả):** "
        + format_lisbon_datetime(
            earliest_slot["planned_departure_local"]
        )
    )


    # KHONG KHUYEN NGHI GIO TOI UU

    st.info(
        translate_reason(comparison["reason"])
    )

    st.caption(
        "Kết quả chỉ mang tính so sánh mô tả. "
        "Không chứng minh được thời gian tiết kiệm thực tế "
        "hoặc khung giờ khởi hành tối ưu."
    )


    # CANH BAO SO SANH

    all_warnings = list(dict.fromkeys(

        comparison_result["warnings"]

        + [
            warning

            for slot in slots

            for warning in slot["warnings"]
        ]

    ))

    st.subheader("7. Cảnh báo khi so sánh")

    for warning in all_warnings:

        st.warning(translate_warning(warning))
