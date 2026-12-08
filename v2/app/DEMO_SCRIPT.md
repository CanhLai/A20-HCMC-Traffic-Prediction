# Kịch bản trình bày trực tiếp — Porto ETA Planner (NT120 A20 V2)

- **Thời lượng mục tiêu:** 5–7 phút
- **Lệnh khởi chạy chuẩn bị trước giờ trình bày (từ gốc repo):**
  ```powershell
  .\.venv\Scripts\python.exe -m streamlit run v2/app/app.py
  ```
- **Lưu ý trung thực dữ liệu:** Mọi con số ETA, giờ đến, thời điểm phát dự báo và số chuyến huấn luyện bên dưới đều được trích xuất trực tiếp từ mô hình đóng băng `HistoricalMedian.joblib` (`porto-od-v2.0.0-gate01-4b350338`), **không** dùng giá trị giả lập.

---

## Bước 1 — Giới thiệu bài toán và 4 cặp vùng OD (≈ 45 giây)

1. Chỉ vào phần đầu trang **Porto ETA Planner** và 4 nhãn phạm vi: **Porto, Bồ Đào Nha · 2013–2014 · Ước lượng lịch sử · Không có giao thông trực tiếp**.
2. Giải thích ngắn gọn cho giảng viên:
   - Câu hỏi trung tâm: *"Nếu tôi dự kiến xuất phát từ vùng A đến vùng B vào thời điểm này, chuyến đi có thể mất bao lâu theo quan sát taxi lịch sử?"*
   - Bốn cặp OD (`OD_MAIN`, `OD_ALT1`, `OD_ALT2`, `OD_ALT3`) là **các cặp ô vùng lưới địa lý** (độ phân giải `0.005°`), **không** phải tuyến đường phố cố định; ứng dụng không thay thế bản đồ dẫn đường.
   - Mọi giờ hiển thị và nhập liệu đều tuân theo giờ địa phương **Porto (`Europe/Lisbon`)**, không diễn giải nhầm giờ Việt Nam (`UTC+07:00`).

---

## Bước 2 — Ví dụ thực tế 1: Dự báo ETA & So sánh giờ cao điểm chiều vs buổi tối (`OD_MAIN`) (≈ 2 phút)

**Mục tiêu:** Chứng minh suy luận thật từ mô hình, so sánh nhiều khung giờ, và làm rõ **thời lượng di chuyển ngắn hơn không đồng nghĩa đến sớm hơn**.

### Thao tác trên giao diện
- Mở **"Tùy chọn nâng cao"** ở thanh bên, phần **"Ví dụ minh họa nhanh cho buổi trình bày"** và bấm **`1. Cặp vùng 1: Chiều cao điểm vs tối (14/05/2014)`** (hoặc tự chọn `Cặp vùng 1: Ô (41.145, -8.605) → Ô Tây Bắc (≈ 11.4 km)`, ngày `14/05/2014`, giờ `16:00`, bấm nút chính **"Dự báo ETA"**, sau đó chọn khung giờ so sánh `18:00, 20:00, 22:00`).

### Kết quả thực tế từ `HistoricalMedian.joblib`
- **Dự báo chính (`16:00 UTC+01:00`, tầm dự báo `30 phút`):**
  - Thời gian di chuyển dự báo: **`23.25 phút`** (23 phút 15 giây)
  - Giờ đến ước tính (Porto): **`14/05/2014 16:23:15 (UTC+01:00)`**
  - Thời điểm phát dự báo: **`14/05/2014 14:30:00 UTC`** (`15:30` giờ Porto)
  - Độ phủ huấn luyện: Ô 2 giờ trực tiếp `16:00–17:59` (Ngày thường), **`227` chuyến huấn luyện** / `2,741` chuyến của `OD_MAIN`.
- **Thử đổi tầm dự báo (`15 / 30 / 45 / 60 phút`):**
  - Chỉ cho giảng viên thấy `prediction_time_utc` thay đổi tương ứng (`14:45 / 14:30 / 14:15 / 14:00 UTC`), trong khi ETA giữ nguyên **`23.25 phút`** vì mô hình đóng băng chỉ dùng OD và lịch, không có trạng thái giao thông trực tiếp.
- **Bảng đối chiếu 4 khung giờ (mốc `16:00`):**

| Khung giờ đi (Porto) | Thời lượng dự báo (giá trị gốc / hiển thị) | Chênh lệch vs `16:00` | Giờ đến ước tính (Porto) | Hỗ trợ dữ liệu huấn luyện | Ghi chú mục tiêu |
| --- | --- | --- | --- | --- | --- |
| **`16:00` (mốc)** | `23.25` / **`23.25 phút`** | `0.00 phút (mốc)` | **`16:23:15`** | Ô `16:00–17:59` · Trực tiếp (`227` chuyến) | **Đến sớm nhất (B)** |
| `18:00` | `22.75` / `22.75 phút` | `-0.50 phút` | `18:22:45` | Ô `18:00–19:59` · Trực tiếp (`42` chuyến) | — |
| `20:00` | `21.00` / `21.00 phút` | `-2.25 phút` | `20:21:00` | Ô `20:00–21:59` · Trực tiếp (`27` chuyến) | — |
| **`22:00`** | `19.625` / **`19.63 phút`** | **`-3.63 phút`** | `22:19:37` | Ô `22:00–23:59` · Trực tiếp (`16` chuyến) | **Thời lượng ngắn nhất (A)** |

### Điểm nhấn khi thuyết trình
1. **Tách biệt mục tiêu A và B:** Khởi hành lúc `22:00` có thời lượng ước tính ngắn nhất (**`19.63 phút`**, ít hơn `3.63 phút` so với `16:00`, biên độ `3.63 phút`, tất cả 4 ô đều ≥ 10 chuyến huấn luyện), **nhưng** khởi hành lúc `16:00` vẫn cho giờ đến sớm nhất (**`16:23:15`**). Thời gian đi ngắn hơn không đồng nghĩa đến nơi sớm hơn.
2. **Không đưa ra khuyến nghị tự động (`recommended_departure = null`):** Chỉ vào thẻ màu vàng cam — hệ thống chỉ mô tả các ước lượng lịch sử, không khẳng định hành khách chắc chắn tiết kiệm được `3.63 phút` ngoài thực tế.

---

## Bước 3 — Ví dụ thực tế 2: Hòa khung 2 giờ & Dự phòng dữ liệu ít (`OD_ALT1` và `OD_MAIN` cuối tuần) (≈ 1.5 phút)

### 3A. Trường hợp hòa trung thực (`OD_ALT1`, `14/05/2014`)
- Bấm preset **`2. OD_ALT1: Hòa khung 2 giờ (14/05/2014)`** (`OD_ALT1`, `08:00` so với `09:00`, horizon `30 phút`).
- **Kết quả thực tế:**
  - `08:00` → **`8.50 phút`**, đến `08:08:30`, ô `08:00–09:59` (`119` chuyến).
  - `09:00` → **`8.50 phút`**, đến `09:08:30`, ô `08:00–09:59` (`119` chuyến).
  - Biên độ chênh lệch = **`0.00 phút`** → ứng dụng hiển thị banner **"Kết quả hòa (Tie)"** trung thực thay vì chọn gượng ép một khung giờ.
- *(Tùy chọn)* Thêm nhanh `12:00, 14:00, 20:00` vào ô chọn giờ so sánh để cho thấy sự phân hóa giữa các ô khác nhau của `OD_ALT1`:
  - `08:00`: `8.50 phút` (`119` chuyến) · `12:00`: `8.25 phút` (`354` chuyến) · `14:00`: `10.25 phút` (`315` chuyến) · `20:00`: **`7.00 phút`** (`221` chuyến, ngắn nhất, `-1.50 phút` vs `08:00`).

### 3B. Trường hợp ô ít dữ liệu (`od_fallback`) — tùy chọn nhanh (30 giây)
- Bấm preset **`3. OD_MAIN cuối tuần: Ô dự phòng OD (<10 chuyến)`** (`17/05/2014`, `20:00` vs `10:00, 16:00, 22:00`):
  - `20:00` (`8` chuyến < 10) và `22:00` (`5` chuyến < 10) đều kích hoạt `od_fallback` (cùng trả trung vị OD **`20.50 phút`**), được tô màu hổ phách trên biểu đồ và đánh dấu rõ `Tất cả ô hỗ trợ trực tiếp: Không`.
  - Trong khi đó `10:00` (`110` chuyến) là **`20.00 phút`** và `16:00` (`88` chuyến) là **`20.63 phút`** (`20.625`).

---

## Bước 4 — Minh họa kiểm soát giới hạn dữ liệu & chuyển giờ DST (≈ 1 phút)

1. **Ngày ngoài giai đoạn 2013–2014:** Bấm preset **`4. Ngày 2026: Cảnh báo ngoài giai đoạn 2013–2014`** (`18/11/2026 08:00`).
   - Chỉ ra cảnh báo nổi bật: kết quả (`21.25 phút`, `UTC+00:00`) **chỉ minh họa quy luật lịch sử**, không phải giao thông Porto năm 2026.
2. **Xử lý giờ chuyển mùa (DST `Europe/Lisbon`):**
   - Bấm preset **`5. DST mùa xuân: Giờ không tồn tại (30/03/2014 01:30)`** → ứng dụng chặn an toàn bằng thông báo tiếng Việt, không hiện Python traceback.
   - Bấm preset **`6. DST mùa thu: Giờ lặp lại nhập nhằng (26/10/2014 01:30)`** → thanh bên tự hiện lựa chọn `UTC+01:00` (lần 1) và `UTC+00:00` (lần 2), chuyển đổi sạch mốc `prediction_time_utc` giữa `00:00:00 UTC` và `01:00:00 UTC`.

---

## Bước 5 — Kết luận về phương pháp, MAE và giới hạn (≈ 1 phút)

1. Mở mục thu gọn **"Phương pháp và giới hạn"** ở cuối trang:
   - Chỉ ra toàn bộ chi tiết kỹ thuật của lượt dự báo hiện tại (mã kỹ thuật `OD_MAIN`, tên mô hình `HistoricalMedian`, mốc phát dự báo UTC, độ phủ mẫu).
   - Giải thích lý do chọn `HistoricalMedian`: **Validation MAE thấp nhất (`2.85 phút`)** so với `XGBoost` (`2.96`), `Ridge` (`2.98`) và `Walk-forward EWMA` (`3.37`).
   - Nhắc rõ hai con số Test MAE hồi cứu: tổng thể **≈ `3.14 phút`** (2,312 chuyến) và `OD_MAIN` **≈ `5.18 phút`** (601 chuyến).
   - Nhấn mạnh: **MAE là sai số trung bình hồi cứu, KHÔNG phải khoảng tin cậy** cho một chuyến đi cụ thể.
2. Chốt nhanh 6 giới hạn khoa học trong mục **4. Các giới hạn khoa học và nguồn dữ liệu**: dữ liệu 2013–2014, không live traffic, không dẫn đường tuyến phố, ô vùng OD, nhãn suy ra từ GPS 15 giây, và chưa có bằng chứng tiết kiệm thời gian phản thực.
