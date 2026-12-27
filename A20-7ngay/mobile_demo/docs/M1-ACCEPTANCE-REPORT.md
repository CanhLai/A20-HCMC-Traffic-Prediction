# Báo cáo kiểm thử & nghiệm thu M0/M1 · Đỡ Kẹt TP.HCM

**Dự án:** NT120 · A20 V3 · DK7.2  
**Nhánh local:** `ui/lai-mobile-demo` (tách riêng trong `A20-Mobile-Demo`, không sửa `A20-Khoa`)  
**SHA nền:** `eb078614210f442052f7158dc34a20bb212216d6` (`feature/khoa-dk72-3phase`, PR #7)  
**Trạng thái bàn giao:** **Dừng sau M1** chờ Lai và Codex review. Chưa mở M2 (VIETMAP/FastAPI), chưa mở Phase 02 AI.

## 1. Tách biệt rõ phạm vi bằng chứng

| Thành phần | Trạng thái | Ghi chú trung thực |
|---|---|---|
| **UI mẫu (M1)** | Đã hoàn thành & tự kiểm thử | React + TypeScript + Vite + Leaflet, toàn bộ số liệu tính bằng Python `mock_predict` qua `/api/compare`. |
| **Routing thật (VIETMAP, M2)** | **BLOCKED / Chưa triển khai** | Chưa có `VIETMAP_API_KEY`, chưa xác minh điều khoản vẽ tuyến VIETMAP lên nền OSM; đang chủ động tắt trong M1. |
| **Model AI Phase 02** | **Ngoài phạm vi** | Không huấn luyện, không nạp artifact ngoài nhóm, không tự gắn nhãn dữ liệu thời gian thực. |

## 2. Bảng nghiệm thu U01–U12

| ID | Phép thử | Kết quả | Môi trường & bằng chứng |
|---|---|---|---|
| U01 | Mở lần đầu ở `360×800`, `390×844`, `430×932`, `1366×768` | **PASS** | Chrome giả lập qua Playwright. Không tràn ngang (`scrollWidth === innerWidth`). Khe bản đồ thao tác được: 318 px (`360×800`), 361 px (`390×844`), 449 px (`430×932`). Nguồn `© OpenStreetMap contributors` luôn hiện, không bị sheet che. Ảnh: `m1_01_open_360x800.png`, `m1_01_open_390x844.png`, `m1_10_results_desktop_1366x768.png`. |
| U02 | Chọn A/B, kéo ghim A, đảo chiều, xóa B, chọn lại trên bản đồ, xóa cả hai | **PASS** | `e2e_m1_verify.py` (390×844). Ghim đặt đúng 1 lần, kéo A giữ nguyên B, xóa B giữ nguyên A, xóa cả hai quay về màn hình mới mở, không còn ETA cũ. |
| U03 | Tìm `"ben thanh"`, đóng hộp thoại, kéo bảng 3 nấc, pan bản đồ | **PASS** | `hcmcLandmarks.test.ts` (4/4 test) + `e2e_m1_verify.py`. Tìm đúng `"Chợ Bến Thành"` (bỏ dấu, xử lý `đ`/`Đ`). Pan bản đồ khi đang chọn điểm không làm rơi ghim nhầm. Kéo/chạm tay nắm đổi đúng `collapsed`/`half`/`expanded`. |
| U04 | Không có API key, thử tuyến mẫu, đổi `R0`/`R1`, xe và giờ `23:50` | **PASS** | `e2e_m1_verify.py`. **0 request** tới VIETMAP. Đổi `R0`/`R1` và chạm hàng `+15` phát sinh **0 request** API thêm (vẫn đúng 1 request). Hiện đúng nhãn `"Tuyến mẫu · Thời gian minh họa"`. Ảnh: `m1_05_results_r0_half_390x844.png`, `m1_08_results_r1_plus15_390x844.png`, `m1_09_overnight_2350_390x844.png`. |
| U05 | Chọn A/B tùy ý khi thiếu key, bấm so sánh, rồi bấm mở tuyến mẫu | **PASS** | Trả `503 ROUTING_NOT_CONFIGURED`, hiện *"Chưa thể kết nối dịch vụ tìm đường"*, không gắn tuyến mẫu vào A/B tùy ý. Bấm *"Mở tuyến mẫu"* hiện hộp thoại xác nhận; bấm *"Giữ điểm hiện tại"* không mất điểm, bấm xác nhận mới nạp tuyến mẫu. Ảnh: `m1_11_error_no_key_390x844.png`. |
| U06 | Ví dụ mục 3, đồng hạng 2/3, qua nửa đêm `23:50`, `<1 phút` vs `0 phút`, so sánh giây thô | **PASS** | Vitest `comparison.test.ts` (8/8 test PASS) đối chiếu cả snapshot Python thật `m1PythonSnapshots.json`. `17:00 → 17:15` đúng câu *"Đi ít hơn 9 phút, đến muộn hơn 6 phút so với đi ngay"*. Không làm tròn phút trước khi so sánh (`151 s` thắng `155 s` dù cùng hiện `3 phút`). |
| U07 | Bấm nhanh 2 lần, đổi xe khi đang tải, phản hồi đảo thứ tự | **PASS** | `e2e_m1_verify.py` (giả lập độ trễ). Nút bị khóa ngay khi tải (`1` request duy nhất). Đổi `Xe máy` → `Ô tô` với phản hồi `Xe máy` đến muộn hơn: kết quả cuối vẫn giữ đúng `Ô tô`. Ảnh: `m1_04_loading_390x844.png`. |
| U08 | Giả lập `401`, `403`, `429`, mất mạng, tuyến rỗng, sai mode, thiếu hàng `lead_min` | **PASS** | `e2e_m1_verify.py`. Tất cả trả thông báo tiếng Việt tương ứng, **0** rò token, **0** fallback âm thầm sang mock. Đã phát hiện và sửa lỗi nút *"Thử lại"* không hoạt động khi lỗi xảy ra từ màn hình mới mở (`lastAttemptTypeRef`). Ảnh: `m1_12_error_network_390x844.png`. |
| U09 | Đối chiếu cùng payload và `as_of` giữa server M1 và hàm Python tham chiếu | **PASS (phạm vi M1 fixture)** | `test_m1_fixture_server.py` (5/5 test PASS). Khớp chính xác `dk72_response` theo từng cặp `(route_id, lead_min)`, giây thô `travel_s`, `heavy_s`, `depart_at`, `arrive_at`, `schema=DK7.2`, `feature_profile=geometry_core`, `eta_low_s/eta_high_s=null`. Phần FastAPI + adapter thật kiểm ở M2. |
| U10 | Kiểm từng xe bằng tuyến VIETMAP có quyền | **BLOCKED** | Chưa có `VIETMAP_API_KEY` và chưa xác minh điều khoản vẽ tuyến VIETMAP trên OSM. Không dùng fixture thay thế. |
| U11 | Chạy lại kiểm thử chung từ `A20-7ngay` và toàn bộ test mới | **PASS** | `verify.py`, `check_api.py`, `check_handoff.py`, `test_dk72.py` (12/12), `test_m1_fixture_server.py` (5/5), Vitest (15/15), `tsc --noEmit && vite build` đều PASS. Ghi chú: chưa có script CI cho `mobile_demo` trong nhánh nền (tự bổ sung trong `mobile_demo/tests/`). |
| U12 | Kiểm trên Chrome Android hoặc Safari iPhone máy thật qua Wi-Fi | **NOT RUN** | Môi trường hiện chỉ mô phỏng di động bằng Google Chrome desktop qua Playwright. Hướng dẫn mở LAN trên máy thật đã ghi sẵn trong `mobile_demo/README.md` để Lai kiểm thử trực tiếp. |

## 3. Các lỗi đã phát hiện & tự sửa trong vòng kiểm thử M1

1. **Tile CARTO Voyager trả watermark `API KEY REQUIRED`:** phát hiện khi xem ảnh chụp thực tế lần đầu; đã chuyển sang OpenStreetMap tiêu chuẩn (`© OpenStreetMap contributors`).
2. **Sự kiện `movestart` khóa nhầm thao tác nhấn ghim trên bản đồ:** đã thu hẹp guard còn `dragstart`/`zoomstart` với cooldown `150 ms`.
3. **Biểu tượng SVG **Đỡ Kẹt** bị thu hẹp khi nhãn nguồn dài trên màn hình hẹp:** đã thêm `flex-shrink: 0` và rút gọn nhãn *"Demo · Chưa có API"*.
4. **Nút *"Thu trọn tuyến"* bị lớp tile Leaflet che (`z-index: 20` < `tilePane: 200`):** đã thêm `isolation: isolate` cho `.leaflet-map-host` và nâng `.map-fab-fit` lên `z-index: 1000`.
5. **Nút *"Thử lại"* không gửi lại yêu cầu khi lỗi xảy ra từ màn hình mới mở:** phát hiện bởi test U08; đã lưu `lastAttemptTypeRef` trong `App.tsx` và xác nhận lại U08 PASS 100%.

## 4. Hạn chế còn tồn tại & ghi chú video

- **Video demo ngắn (`m1_demo_390x844.webm`):** chưa ghi được do môi trường Playwright chưa cài binary `ffmpeg-1013` (`Executable doesn't exist`). Toàn bộ ảnh chụp từng bước (M0 và M1) đều đầy đủ trong `mobile_demo/docs/evidence/`.
- **Ghi nguồn bản đồ:** dùng OSM tile trực tiếp ở mức thử nghiệm lưu lượng thấp; chưa bật tải hàng loạt hay lưu cache.
- **Định dạng input `type="time"`:** hiển thị `AM/PM` hoặc `24h` tùy locale hệ điều hành/trình duyệt; logic tính toán bên dưới luôn cố định múi giờ `Asia/Ho_Chi_Minh (+07:00)`.
- **Mức độ mô phỏng:** kết quả mock của `shared/contract.py` cho thời gian chuyến mẫu khá ngắn (~2–3 phút, `1,04–1,29 km`), do đó vào khung giờ 00:xx khuya phần lớn `heavy_s = 0 phút`. Dùng khung `17:00` hoặc `23:50` để thấy rõ chênh lệch `ùn nặng` và nhãn `+1 ngày`.
