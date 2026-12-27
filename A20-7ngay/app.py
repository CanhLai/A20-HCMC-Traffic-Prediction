
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st
import folium
from streamlit_folium import st_folium

from tv3_web.vietmap_adapter import get_vietmap_payload
from shared.route_adapter import build_request
from shared.contract import predict
from tv3_web.vietmap_client import VietmapError


# =========================
# CAU HINH UNG DUNG
# =========================

st.set_page_config(
    page_title="A20 - Traffic ETA Planner",
    page_icon="🚦",
    layout="wide",
)

st.title("🚦 A20 - Traffic ETA Planner")
st.caption("Dự báo thời gian di chuyển theo khung giờ | DK7.2")


# =========================
# SIDEBAR - THIET LAP
# =========================

st.sidebar.header("Thiết lập chuyến đi")

mode_label = st.sidebar.selectbox(
    "Phương tiện",
    ["Xe máy", "Ô tô"],
)

mode = "motorcycle" if mode_label == "Xe máy" else "passenger"

departure = st.sidebar.time_input(
    "Giờ khởi hành",
)

lead_min = st.sidebar.selectbox(
    "Khung giờ dự báo",
    [0, 15, 30],
    format_func=lambda x: f"{x} phút sau",
)


# =========================
# QUAN LY DIEM A/B
# =========================

st.subheader("Chọn điểm đi và điểm đến")

st.write(
    "Nhấn lên bản đồ để đặt điểm A (điểm đi), "
    "sau đó nhấn lần nữa để đặt điểm B (điểm đến)."
)

if "points" not in st.session_state:
    st.session_state.points = []

if st.button("Xóa hai điểm"):
    st.session_state.points = []
    st.session_state.pop("prediction", None)
    st.session_state.pop("route_payload", None)
    st.rerun()


# =========================
# BAN DO
# =========================

center = [10.796284, 106.705923]

m = folium.Map(
    location=center,
    zoom_start=15,
    control_scale=True,
)

for index, point in enumerate(st.session_state.points):
    label = "A - Điểm đi" if index == 0 else "B - Điểm đến"
    color = "green" if index == 0 else "red"

    folium.Marker(
        location=point,
        popup=label,
        tooltip=label,
        icon=folium.Icon(color=color),
    ).add_to(m)

# Ve tuyen duong VIETMAP sau khi du bao
if "route_payload" in st.session_state:
    routes = st.session_state["route_payload"].get("routes", [])

    if routes:
        coordinates = routes[0]["geometry"]["coordinates"]

        route_points = [
            [lat, lon]
            for lon, lat in coordinates
        ]

        folium.PolyLine(
            locations=route_points,
            color="blue",
            weight=6,
            opacity=0.8,
            tooltip="Tuyến đường VIETMAP",
        ).add_to(m)

map_data = st_folium(
    m,
    height=500,
    width=None,
    key="route_map",
)


# =========================
# XU LY CLICK BAN DO
# =========================

if map_data and map_data.get("last_clicked"):
    clicked = map_data["last_clicked"]
    new_point = [clicked["lat"], clicked["lng"]]

    if not st.session_state.points:
        st.session_state.points.append(new_point)
        st.rerun()

    elif len(st.session_state.points) == 1:
        st.session_state.points.append(new_point)
        st.rerun()

    elif len(st.session_state.points) == 2:
        st.info("Đã có đủ hai điểm. Hãy xóa điểm để chọn lại.")


# =========================
# HIEN THI TOA DO
# =========================

if st.session_state.points:
    st.write("### Thông tin tọa độ")

    if len(st.session_state.points) >= 1:
        st.write("**Điểm A:**", st.session_state.points[0])

    if len(st.session_state.points) >= 2:
        st.write("**Điểm B:**", st.session_state.points[1])

    st.write("**Phương tiện:**", mode_label)
    st.write("**Giờ khởi hành:**", departure)
    st.write("**Khung dự báo ưu tiên:**", f"+{lead_min} phút")

    if len(st.session_state.points) == 2:
        st.success("Đã chọn đủ điểm A và B.")
else:
    st.info("Chưa chọn điểm đi và điểm đến.")


# =========================
# DU BAO ETA
# =========================

st.divider()
st.subheader("Dự báo thời gian di chuyển")

can_predict = len(st.session_state.points) == 2

if st.button(
    "🚀 Dự báo ETA",
    type="primary",
    disabled=not can_predict,
):
    try:
        timezone = ZoneInfo("Asia/Ho_Chi_Minh")
        today = datetime.now(timezone).date()

        depart_at = datetime.combine(
            today,
            departure,
        ).replace(tzinfo=timezone)

        with st.spinner("Đang lấy tuyến đường và xử lý dữ liệu..."):

            # Lay tuyen duong tu VIETMAP
            payload = get_vietmap_payload(
                tuple(st.session_state.points[0]),
                tuple(st.session_state.points[1]),
                mode=mode,
                as_of=depart_at.isoformat(timespec="seconds"),
            )

            # Chuyen du lieu sang DK7.2
            request = build_request(payload)

            # Goi backend du bao
            prediction = predict(request)

        st.session_state["prediction"] = prediction
        st.session_state["route_payload"] = payload

        st.success("Đã hoàn thành dự báo!")

    except VietmapError as exc:
        st.error(f"Lỗi VIETMAP: {exc}")

    except (ValueError, KeyError, TypeError) as exc:
        st.error(f"Lỗi xử lý dữ liệu DK7.2: {exc}")

    except Exception as exc:
        st.error(f"Lỗi hệ thống: {exc}")



# =========================
# HIEN THI KET QUA
# =========================

if "prediction" in st.session_state:
    prediction = st.session_state["prediction"]
    payload = st.session_state.get("route_payload", {})

    st.markdown("### Kết quả dự báo")

    source = prediction.get("source", "unknown")
    status = prediction.get("status", "unknown")

    if source == "mock":
        st.warning(
            "CHẾ ĐỘ DEMO - MOCK BACKEND: "
            "Kết quả dùng để kiểm tra luồng dữ liệu, "
            "chưa phải dự báo từ model AI thật."
        )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Backend", source.upper())

    with col2:
        st.metric("Trạng thái", status)

    routes = payload.get("routes", [])
    if routes:
        distance_m = routes[0].get("distance_m")
        if distance_m is not None:
            with col3:
                st.metric(
                    "Chiều dài tuyến đường",
                    f"{distance_m / 1000:.2f} km",
                )

    results = prediction.get("results", [])

    if results:
        st.write("#### So sánh các khung giờ")

        columns = st.columns(len(results))

        for column, item in zip(columns, results):
            with column:
                travel_s = item["travel_s"]
                total_seconds = round(travel_s)

                minutes = total_seconds // 60
                seconds = total_seconds % 60

                arrive_at = datetime.fromisoformat(
                    item["arrive_at"]
                ).strftime("%H:%M:%S")

                heavy_seconds = round(item["heavy_s"])
                heavy_minutes = heavy_seconds // 60
                heavy_remainder = heavy_seconds % 60

                if item["lead_min"] == lead_min:
                    label = (
                        f"⭐ Khung giờ đã chọn: "
                        f"+{item['lead_min']} phút"
                    )
                else:
                    label = f"Sau +{item['lead_min']} phút"

                st.markdown(f"**{label}**")

                st.metric(
                    "Thời gian di chuyển",
                    f"{minutes} phút {seconds:02d} giây",
                )

                st.write(f"**Giờ đến:** {arrive_at}")

                st.write(
                    "**Thời gian ùn nặng:** "
                    f"{heavy_minutes} phút "
                    f"{heavy_remainder:02d} giây"
                )

    else:
        st.warning("Backend chưa trả về kết quả dự báo.")
