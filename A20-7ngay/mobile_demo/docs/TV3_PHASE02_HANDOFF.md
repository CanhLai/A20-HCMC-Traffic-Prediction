# TV3 · Bàn giao bản đồ và ứng dụng Phase 02

**TV3_PHASE02_PASS trong phạm vi mô phỏng DK7.2** · 30/12/2026 UTC

Lai chủ động hoàn thiện phần TV3 với Codex. Đây là kết quả kiểm tra kỹ thuật. Chưa có xác nhận cá nhân hay chữ ký nghiệm thu của Khoa. Xem [biên bản và giới hạn Gate 02](../../handoff/TV3_PHASE02_FINAL_REPORT.md).

## Chạy trên Windows PowerShell

Cài Git, Python 3.12, Node.js 24 kèm npm. Chạy từ thư mục cha trống. Lần đầu cần mạng để tải thư viện. Không cần khóa dịch vụ định tuyến.

```powershell
git clone --branch feature/lai-complete-tv3-phase02 https://github.com/CanhLai/A20-HCMC-Traffic-Prediction.git A20-TV3
Set-Location A20-TV3
py -3.12 scripts/demo.py start
```

Mở [127.0.0.1:8000](http://127.0.0.1:8000). Lệnh `start` tạo môi trường, sinh dữ liệu phát triển, huấn luyện, kiểm tra model, build React và đặt `DK_BACKEND=model` cho máy chủ. Nhấn Ctrl+C để dừng. Lần sau chạy `py -3.12 scripts/demo.py run`. Nếu cổng đang bận, thêm `--port 8024` rồi mở cổng đó.

Để kiểm tra lại sau `setup` hoặc `start`, chạy ở gốc repo. Phần Playwright cần Google Chrome hoặc đặt `DK_TEST_CHROMIUM` trỏ tới tệp thực thi Chromium.

```powershell
py -3.12 scripts/check_submission.py
.\.venv\Scripts\python.exe -m pip install -r scripts/browser-tests.txt
$env:DK_BACKEND = "model"
.\.venv\Scripts\python.exe A20-7ngay/mobile_demo/tests/e2e_model.py
Get-FileHash A20-7ngay\tv2_ai\artifacts\tree.json -Algorithm SHA256
```

## Luồng demo để Leader đối chiếu

1. Chọn S06, ô tô, 17:00. Kiểm tra nhãn AI · synthetic, cảnh báo mô phỏng, ghim A/B và một đường R0. Ba hàng là ba thời điểm đi trên cùng tuyến.
2. Chọn +15 phút. Đọc giờ đến, thời gian chạy và ùn nặng. Bản kiểm tra chọn ngày 28/12/2026 theo giờ Việt Nam. Đổi ngày có thể làm các số thay đổi.
3. Chuyển sang S01, đi lúc 23:50. Hẹn 00:15 ngày kế tiếp, chọn +30. Xem cảnh báo trễ. Thao tác đổi hạn đến chỉ tính trên kết quả sẵn có.
4. Đổi xe hoặc kịch bản, thử hủy khi yêu cầu còn chờ. Phản hồi cũ phải bị bỏ qua. Khi thiếu model, màn hình báo lỗi và cho thử lại. Không có kết quả thay thế.
5. Nếu nền OSM không tải được, dùng nút tải lại. Đường và ghim do Leaflet vẽ độc lập với ảnh nền.

![S06, ô tô, chọn mốc +15 trên màn hình 390×844](evidence/tv3_phase02/model-390.png)

[Desktop](evidence/tv3_phase02/model-1366.png) · [360 px](evidence/tv3_phase02/model-360.png) · [430 px](evidence/tv3_phase02/model-430.png) · [Qua đêm](evidence/tv3_phase02/midnight.png) · [Thiếu model](evidence/tv3_phase02/missing.png) · [JSON kiểm thử](evidence/tv3_phase02/model-e2e.json)

## Phạm vi thay đổi

- **Đã có ở V3** — React + TypeScript + Leaflet M1.1.1, danh mục S01–S10, hai loại xe, chọn giờ, so sánh 0/+15/+30, deadline, hủy, kiểm tra lỗi phía máy chủ và cầu nối DK7.2 đến Decision Tree.
- **Lai và Codex bổ sung** — chặn tọa độ không phải số và ghim thiếu hoặc lệch đầu đường. Chặn nội dung lỗi thô từ máy chủ, dùng thông báo cục bộ theo mã lỗi. Sửa cách căn khung để thanh địa chỉ không che ghim A khi đảo điểm. Mở rộng Playwright thành 80 tổ hợp và kiểm tra hình học, thao tác kéo, nội dung ba hàng, phản hồi sai ghim. Giữ bố cục hiện có.
- **Bằng chứng** — Python 78/78, Vitest 36/36, build thành công. API và predictor khớp 240/240 hàng trước làm tròn. Playwright chạy cùng ma trận bằng model. Xem biên bản để phân biệt các bài cũ và hạn chế.

## Nhận diện model

`DecisionTreeRegressor` · `dk72-demo-tree-v1` · `a20-synthetic-10-v1` · `geometry_core` · seed 120. SHA-256 của `tree.json` dùng để chụp ảnh là `09edd194733e8f698b4d08c1bba656bad3c5eaf713cfadf69c6016346449b3f8`. Mỗi lần huấn luyện cần đối chiếu với `metadata.json` cùng lần chạy vì tệp có lưu commit huấn luyện.

Chỉ dùng S01–S10 giả định. Không dùng ứng dụng để dẫn đường. Chưa thử điện thoại vật lý, chưa xác minh đường thật hoặc quyền lưu thông từng xe.
