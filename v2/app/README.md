# Porto ETA Planner — Ứng dụng Streamlit (NT120 A20 V2)

**Porto ETA Planner** là ứng dụng web học thuật xây dựng bằng Streamlit phục vụ dự báo thời gian di chuyển dự kiến (ETA) theo giờ khởi hành trên 4 cặp ô vùng địa lý (OD cells) tại Porto, Bồ Đào Nha, sử dụng trực tiếp mô hình đóng băng **`HistoricalMedian`** từ Gate 01 (`v2/inference/assets/HistoricalMedian.joblib`).

> **Tuyên bố phạm vi:** Đây là công cụ minh họa ước lượng thời gian di chuyển dựa trên **dữ liệu taxi lịch sử giai đoạn 2013–2014**, **không** có dữ liệu giao thông thời gian thực (live traffic), **không** có thời tiết, và **không** phải ứng dụng dẫn đường theo tuyến phố.

---

## 1. Cài đặt và chạy từ một bản clone sạch (không cần tập dữ liệu gốc 1.94 GB)

Ứng dụng sử dụng hoàn toàn các tài nguyên nhỏ đã kiểm chứng đi kèm trong `v2/inference/assets/` (`HistoricalMedian.joblib`, `bin_support.csv`, `support_meta.json`). **Không cần** tập dữ liệu Porto thô 1.94 GB và **không cần** các thư mục nghiên cứu ngoài (`Thinh-Data-Handoff`, `Lai-ML-Retrain`, `Lai-ML-Gate02`, `Lai-ML-Gate03`).

### Yêu cầu hệ thống
- Python **3.13** (đã kiểm thử trên Python `3.13.12`, Windows PowerShell)
- Git
- Không cần API key, cơ sở dữ liệu hay dịch vụ trả phí bên ngoài.

### Các bước cài đặt (Windows PowerShell)

```powershell
# 1. Clone kho mã nguồn và chuyển sang nhánh ứng dụng Streamlit V2
git clone https://github.com/CanhLai/A20-HCMC-Traffic-Prediction.git
cd A20-HCMC-Traffic-Prediction
git checkout feature/khoa-streamlit-v2

# 2. Tạo môi trường ảo Python độc lập
python -m venv .venv

# 3. Cài đặt phụ thuộc cố định của V2 inference + Streamlit/Altair
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r v2\app\requirements.txt
```

### Lệnh chạy ứng dụng chính thức

Chạy từ thư mục gốc của kho mã nguồn:

```powershell
.\.venv\Scripts\python.exe -m streamlit run v2/app/app.py
```

Hoặc sau khi đã kích hoạt `.venv`:

```powershell
python -m streamlit run v2/app/app.py
```

Sau khi khởi động, mở trình duyệt tại URL hiển thị trên terminal (mặc định `http://localhost:8501`).

---

## 2. Kiến trúc ứng dụng

Ứng dụng được tổ chức gọn nhẹ trong `v2/app/`, tách biệt hoàn toàn **logic nghiệp vụ / kiểm chứng đầu vào / gọi dịch vụ suy luận** khỏi **lớp trình bày Streamlit**:

```text
v2/app/
├── __init__.py
├── app.py                        # Điểm vào Streamlit, @st.cache_resource tải ETAService 1 lần
├── requirements.txt              # Kế thừa -r ../requirements.txt + streamlit==1.67.0, altair==6.3.0
├── README.md                     # Tài liệu cài đặt, kiến trúc, kiểm thử và khắc phục sự cố
├── DEMO_SCRIPT.md                # Kịch bản trình bày trực tiếp trên lớp với số liệu thực tế
├── utils/
│   ├── __init__.py
│   ├── constants.py              # Đường dẫn tương đối, tọa độ ô OD, chỉ số Gate 01–03 đã kiểm chứng, 6 demo preset
│   ├── datetime_utils.py         # Chuẩn hóa múi giờ Europe/Lisbon, bắt lỗi DST mùa xuân/mùa thu, định dạng tiếng Việt
│   └── planner_service.py        # Lớp adapter bọc ETAService (predict & compare_slots), ánh xạ lỗi thân thiện
├── components/
│   ├── __init__.py
│   ├── header.py                 # Tiêu đề, phụ đề, nhãn phạm vi và CSS thích ứng Light/Dark
│   ├── controls.py               # Thanh bên tối giản, theo dõi trạng thái chờ cập nhật, hộp thoại "Chỉnh sửa chuyến đi" cho di động
│   ├── od_locator.py             # Sơ đồ định vị 2 ô vùng địa lý Đi (A) và Đến (B) không vẽ tuyến đường
│   ├── prediction_view.py        # Cảnh báo thay đổi chưa áp dụng, 1 lưu ý mốc lịch sử chính xác, 2 thẻ Hero ETA & giờ đến
│   ├── comparison_view.py        # Biểu đồ Altair dùng chung 1 thang màu, 2 thẻ mục tiêu ngắn nhất vs đến sớm nhất, bảng chi tiết tùy chọn
│   └── methodology_view.py       # Mục thu gọn "Phương pháp và giới hạn" với ngôn ngữ khoa học phi nhân quả và mốc quan sát chính xác
└── tests/
    ├── __init__.py
    ├── test_datetime_utils.py    # Unit test múi giờ Europe/Lisbon, DST, phân loại giai đoạn
    ├── test_planner_service.py   # Integration test với mô hình HistoricalMedian.joblib thật (không synthetic)
    └── test_streamlit_app.py     # Smoke & UI interaction test bằng streamlit.testing.v1.AppTest
```

### Nguyên tắc kiến trúc
- **Không lặp lại logic mô hình trong `app.py`:** Mọi dự báo và so sánh đều đi qua `v2/app/utils/planner_service.py`, gọi trực tiếp `ETAService.predict()` và `ETAService.compare_slots()` trong `v2/inference/src/eta_service.py`.
- **Tải mô hình an toàn, hiệu quả:** `get_cached_eta_service()` dùng `@st.cache_resource` kết hợp khóa luồng (`threading.Lock`) để chỉ tải và kiểm tra SHA-256 một lần cho mỗi tiến trình Streamlit.
- **Không hiển thị Python traceback cho người dùng cuối:** Mọi lỗi kiểm tra đầu vào (`AppValidationError`) và lỗi tài nguyên/dịch vụ (`AppServiceError`) đều được chuyển thành thông báo tiếng Việt rõ ràng kèm hướng dẫn khắc phục.

---

## 3. Hợp đồng dịch vụ suy luận được tích hợp

Ứng dụng tích hợp trực tiếp từ `v2/inference/src/eta_service.py` theo đường dẫn tương đối của kho mã nguồn:

| Hàm / Lớp | Đầu vào chính | Đầu ra sử dụng trong UI |
| --- | --- | --- |
| `ETAService()` | Mặc định trỏ tới `v2/inference/assets/HistoricalMedian.joblib` và `bin_support.csv` | Kiểm tra SHA-256 fail-closed; báo `InferenceError` nếu tệp thiếu hoặc bị thay đổi |
| `predict(od_pair_id, planned_departure, horizon_min)` | `od_pair_id` ∈ `{OD_MAIN, OD_ALT1, OD_ALT2, OD_ALT3}`, ISO-8601 có offset `Europe/Lisbon`, `horizon_min` ∈ `{15, 30, 45, 60}` | `predicted_travel_time_min`, `planned_departure_local`, `predicted_arrival_local`, `prediction_time_utc`, `model_name`, `model_version`, `dataset_version`, `coverage` (`kind`, `bin_training_trips`, `od_training_trips`, `local_two_hour_start`, `weekend`), `warnings` |
| `compare_slots(od_pair_id, planned_departure, horizon_min, candidate_slots)` | Giờ khởi hành chính + danh sách các khung giờ ứng viên khác nhau (≥ 2 thời điểm) | `slots[]`, `comparison` (`predicted_duration_range_min`, `all_bins_supported`, `descriptive_difference_ge_1_min`, `recommended_departure=None`, `earliest_predicted_arrival_index`, `shortest_predicted_duration_index`), `warnings` |

### Bảo toàn nguyên tắc khoa học của API
- **Không tự tạo khuyến nghị:** Ứng dụng giữ nguyên `recommended_departure = None` từ API và hiển thị rõ `"Không khuyến nghị tự động (null)"`.
- **Phân biệt rõ hai mục tiêu:** (A) Thời lượng di chuyển ước tính ngắn nhất vs (B) Giờ đến ước tính sớm nhất.
- **Báo hòa trung thực:** Khi tất cả khung giờ hòa (`range == 0`) hoặc nhiều khung giờ cùng đạt thời lượng ngắn nhất, ứng dụng hiển thị thông báo hòa rõ ràng thay vì chọn ngẫu nhiên một khung giờ.
- **Không bịa số chuyến hỗ trợ:** Mọi số đếm `bin_training_trips`, `od_training_trips` và trạng thái `time_bin` / `od_fallback` đều đọc trực tiếp từ `coverage` của API.

---

## 4. Nguồn gốc tệp mô hình và bộ dữ liệu

- **Tệp mô hình:** `v2/inference/assets/HistoricalMedian.joblib`
  - **SHA-256 xác thực:** `4b3503384746936bc46c4f66431e088f5ce284704b541764eddf718fed836996`
  - **Phiên bản mô hình:** `porto-od-v2.0.0-gate01-4b350338`
  - **Tập huấn luyện đóng băng:** 9,919 chuyến taxi hợp lệ (`2013-07-01` → `2014-03-16T23:42:55Z`), 88/96 ô 2 giờ đạt ngưỡng ≥ 10 chuyến.
  - **Lưu ý bảo mật:** Định dạng `joblib`/pickle có thể thực thi mã khi giải tuần tự. Ứng dụng **không** hỗ trợ tải tệp pickle từ người dùng và chỉ tải đúng tệp nội bộ đã khớp SHA-256 trong `ETAService`.
- **Tệp thống kê hỗ trợ:** `v2/inference/assets/bin_support.csv` (kiểm tra SHA-256 đối chiếu `v2/inference/assets/support_meta.json`).
- **Nguồn dữ liệu gốc:** Dẫn xuất từ Moreira-Matias et al. (2013), *Taxi Service Trajectory - Prediction Challenge* (ECML PKDD 2015, UCI Machine Learning Repository, `https://doi.org/10.24432/C55W25`, giấy phép CC BY 4.0), chuẩn hóa thành bộ dữ liệu `porto-od-v2.0.0`.
- **Chỉ số đánh giá đã kiểm chứng (từ `v2/docs/gate01/` và `v2/docs/gate02/`):**
  - Validation MAE: `HistoricalMedian` **2.8518 phút** (được chọn) vs `XGBoost` `2.9620 phút`, `Ridge` `2.9809 phút`, `Walk-forward EWMA` `3.3714 phút`.
  - Test MAE hồi cứu (2,312 chuyến; quan sát thực tế `12/05/2014 01:33 – 01/07/2014 00:37` giờ Porto trong cửa sổ chia 8 tuần đến `07/07/2014`, không có chuyến quan sát sau `01/07/2014 00:37`): Tổng thể **3.1414 phút** (≈ 3.14 phút); `OD_MAIN` **5.1799 phút** (≈ 5.18 phút, n=601); `OD_ALT1` `2.45 phút`; `OD_ALT2` `2.29 phút`; `OD_ALT3` `2.53 phút`.

---

## 5. Tính năng chính và giới hạn

### Tính năng
1. Chọn một trong 4 cặp khu vực đi – đến định sẵn với nhãn tiếng Việt dễ hiểu (không bịa tên đường; mã kỹ thuật `OD_MAIN`/`OD_ALT1–3` và tọa độ ô lưới hiển thị trong mục **"Phương pháp và giới hạn"**).
2. Nhập ngày/giờ khởi hành theo đúng giờ địa phương **Porto (`Europe/Lisbon`)**, bấm nút chính **"Dự báo ETA"** để cập nhật kết quả; các tùy chọn nâng cao (mốc lập dự báo trước `15/30/45/60 phút` và ví dụ minh họa nhanh) được xếp gọn trong **"Tùy chọn nâng cao"**.
3. Kiểm tra tự động chuyển giờ mùa hè/đông (DST): chặn giờ không tồn tại mùa xuân (`30/03/2014 01:30`), hiển thị bộ chọn lần 1 (`UTC+01:00`) vs lần 2 (`UTC+00:00`) cho giờ lặp lại mùa thu (`26/10/2014 01:30`).
4. Khu vực kết quả chính hiển thị nổi bật **thời gian di chuyển ước tính**, **giờ đến dự kiến**, câu diễn giải dễ hiểu và **một lưu ý ngắn gọn** về dữ liệu lịch sử 2013–2014.
5. Khu vực so sánh hiển thị nổi bật **biểu đồ cột tương phản cao** (hiển thị đồng thời giờ đi, thời lượng ước tính và giờ đến trên từng cột, đọc rõ ở cả chế độ Sáng và Tối), hai thẻ tách bạch **thời gian di chuyển ngắn nhất** vs **giờ đến sớm nhất**, và bảng chi tiết tùy chọn trong mục thu gọn **"Xem bảng chi tiết các khung giờ"**.
6. Toàn bộ thông tin kỹ thuật (tên mô hình `HistoricalMedian`, mã phiên bản, MAE lịch sử `3.14` / `5.18`, độ phủ mẫu, công thức GPS 15 giây và giới hạn khoa học) được gom gọn trong mục thu gọn **"Phương pháp và giới hạn"**.

### Giới hạn
- Dữ liệu taxi lịch sử giai đoạn **2013–2014** tại Porto, Bồ Đào Nha; không phản ánh giao thông hiện tại.
- Không có dữ liệu giao thông trực tiếp (live traffic), sự cố hay thời tiết.
- Không phải ứng dụng dẫn đường theo tuyến phố; mô hình không biết lộ trình tài xế chọn.
- OD là các **ô vùng địa lý (grid cells)**, không phải tuyến đường cố định.
- Thời gian di chuyển được suy ra từ chu kỳ lấy mẫu GPS 15 giây (`(n - 1) × 0.25 phút`), không phải giờ đến đo trực tiếp.
- MAE là sai số trung bình hồi cứu, **không** phải khoảng tin cậy cho từng chuyến đi.
- Chênh lệch giữa các khung giờ không chứng minh mức tiết kiệm thời gian phản thực (counterfactual savings).

---

## 6. Kiểm thử tự động

Chạy từ thư mục gốc của kho mã nguồn (sử dụng Python trong `.venv`):

```powershell
# 1. Bộ kiểm thử độc lập hiện có của V2 inference (9 test)
.\.venv\Scripts\python.exe -m unittest discover -s v2\tests -v

# 2. Bộ kiểm thử ứng dụng Streamlit Porto ETA Planner (29 test)
.\.venv\Scripts\python.exe -m unittest discover -s v2\app\tests -v
```

### Kết quả kiểm thử đã ghi nhận
- `v2/tests` (standalone inference): **9 / 9 passed** (0 failed, 0 skipped).
- `v2/app/tests` (unit + real-model integration + Streamlit `AppTest`): **29 / 29 passed** (0 failed, 0 skipped), gồm:
  - `test_datetime_utils.py`: 6 test (WET/WEST UTC conversion, DST spring-forward gap, DST fall-back fold 0/1, input validation, custom time parsing, phân loại mốc quan sát cuối `01/07/2014 00:37` vs biên cửa sổ test `07/07/2014`).
  - `test_planner_service.py`: 9 test (tải mô hình thật kèm audit hook xác nhận không đọc workspace ngoài, fail-closed SHA-256, khớp chính xác 100% đầu ra `HistoricalMedian` trên 4 OD × 4 horizon, DST, fallback, khoảng trống test không có quan sát, so sánh mục tiêu A/B, hòa toàn phần & hòa một phần).
  - `test_streamlit_app.py`: 14 test (`AppTest` end-to-end: phân cấp & tiếng Việt dễ hiểu, sơ đồ ô vùng địa lý không vẽ tuyến đường & thang màu Altair thống nhất, cảnh báo kết quả cũ chưa cập nhật cho cả OD/ngày/giờ/horizon, hộp thoại di động **Chỉnh sửa chuyến đi**, ngôn ngữ khoa học phi nhân quả & phân biệt chế độ Gate 01 vs EWMA, cảnh báo ngày `04/07/2014` không có chuyến quan sát, 4 OD × 4 horizon, hòa khung 2 giờ, cảnh báo 2026, DST mùa xuân/mùa thu, chặn ngày trước cutoff huấn luyện, cảnh báo ít chuyến mẫu & giờ tùy chỉnh sai định dạng, preset 1, xử lý lỗi mô hình hỏng thân thiện không traceback).

---

## 7. Checklist kiểm tra thủ công trước khi demo

1. Chạy `.\.venv\Scripts\python.exe -m streamlit run v2/app/app.py` và xác nhận giao diện mở sạch ở cả chế độ Sáng, Tối và màn hình hẹp `390px`, không có hộp lỗi đỏ.
2. Kiểm tra thanh bên và thanh tóm tắt + nút **"Chỉnh sửa chuyến đi"** ở vùng chính: chọn cặp vùng theo tọa độ & hướng, chọn ngày/giờ Porto, xác nhận cảnh báo *"Bạn đã thay đổi thông tin chuyến đi. Nhấn Dự báo ETA để cập nhật kết quả."* xuất hiện trước khi bấm **"Dự báo ETA"** và biến mất ngay khi bấm.
3. Thử lần lượt 4 cặp vùng tại `14/05/2014 08:00` rồi bấm **"Dự báo ETA"** → kết quả lần lượt `21.25`, `8.50`, `6.00`, `7.75 phút` và sơ đồ ô vùng Đi (A) – Đến (B) cập nhật tương ứng (không vẽ tuyến đường nối A và B).
4. Mở **"Tùy chọn nâng cao"** ở thanh bên, thử đổi mốc lập dự báo trước `15 / 30 / 45 / 60 phút` rồi bấm **"Dự báo ETA"** → xác nhận thời lượng ước tính giữ nguyên trong khi mốc phát dự báo (xem trong **"Phương pháp và giới hạn"**) thay đổi tương ứng.
5. Dùng **"Ví dụ minh họa nhanh"** bên trong **"Tùy chọn nâng cao"**:
   - Preset 1 (`Cặp vùng 1: Chiều cao điểm vs tối`): thấy rõ thời lượng ngắn nhất (`22:00`, `19.63 phút`) ≠ giờ đến sớm nhất (`16:00`, đến `16:23:15`) và thông điệp không tự động gợi ý giờ đi tối ưu.
   - Preset 2 (`Cặp vùng 2: Hai giờ cùng khung 2 giờ`): thấy thông báo các khung giờ có thời lượng bằng nhau (`8.50 phút`).
   - Preset 4 (ngày `18/11/2026`): thấy hộp cảnh báo ngoài giai đoạn 2013–2014.
   - Preset 5 (`30/03/2014 01:30`): thấy thông báo chặn giờ không tồn tại (không traceback).
   - Preset 6 (`26/10/2014 01:30`): thấy bộ chọn lần 1 (`UTC+01:00`) vs lần 2 (`UTC+00:00`).
6. Mở **"Xem bảng chi tiết các khung giờ"** và **"Phương pháp và giới hạn"** để đối chiếu bảng chi tiết, phân biệt Gate 01 đóng băng vs EWMA cập nhật tuần tự, Test MAE (`3.14`, `5.18`), mốc quan sát cuối (`01/07/2014 00:37`) vs biên cửa sổ test (`07/07/2014`), và giới hạn khoa học.

---

## 8. Khắc phục sự cố thường gặp

| Triệu chứng | Nguyên nhân & Cách xử lý |
| --- | --- |
| `ZoneInfoNotFoundError: No time zone found with key Europe/Lisbon` | Thiếu gói `tzdata` trên Windows. Cài lại bằng `.\.venv\Scripts\python.exe -m pip install -r v2\app\requirements.txt`. |
| Lỗi `Tệp mô hình ... không khớp mã kiểm tra toàn vẹn SHA-256` | Tệp trong `v2/inference/assets/` bị chỉnh sửa hoặc thiếu. Khôi phục từ Git: `git checkout -- v2/inference/assets/`. |
| Thông báo *Thời điểm phát dự báo phải nằm SAU mốc khóa dữ liệu huấn luyện* | Ngày/giờ chọn nằm trước `17/03/2014` (`prediction_time <= 2014-03-16T23:42:55Z`). Chọn ngày từ `17/03/2014` trở đi. |
| Thông báo *Thời điểm ... không tồn tại theo giờ địa phương Porto* | Giờ nằm trong khe nhảy DST mùa xuân của `Europe/Lisbon` (01:00–01:59 ngày Chủ Nhật cuối tháng 3). Chọn giờ trước `01:00` hoặc từ `02:00`. |
| Cổng `8501` đang bận | Chạy trên cổng khác: `.\.venv\Scripts\python.exe -m streamlit run v2/app/app.py --server.port 8502`. |
| Không cài được gói trên phiên bản Python cũ | Đảm bảo đang dùng Python 3.13 trong `.venv` (`.\.venv\Scripts\python.exe --version`), đúng với cấu hình `v2/requirements.txt`. |
