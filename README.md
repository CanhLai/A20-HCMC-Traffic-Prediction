# ĐỠ KẸT TP.HCM — Ứng dụng AI dự báo thời gian di chuyển và mức độ ùn tắc theo khung giờ

**NT120 — Nhập môn Trí tuệ nhân tạo trong An toàn thông tin** · Nhóm A20 · V3

Nếu đợi thêm 15 phút, mình có đến sớm hơn không? Ứng dụng so sánh ba giờ xuất phát trên cùng một hành trình. Với mỗi lựa chọn, người dùng thấy thời gian đi, giờ đến dự kiến và số phút ùn nặng.

> **Phạm vi mô phỏng.** Cả 10 tuyến đều có hình học giả định. Mô hình học từ dữ liệu giao thông tổng hợp. Không dùng ứng dụng để dẫn đường.

<p align="center">
  <img src="A20-7ngay/handoff/phase02_evidence/model-390.png" width="300" alt="Màn hình S06, ô tô, xuất phát lúc 17 giờ, ba kết quả từ mô hình synthetic">
</p>

Ảnh từ [phiên chạy mô hình Phase 02](A20-7ngay/handoff/phase02_evidence/model-e2e.json). Khi nền OpenStreetMap không tải được, ứng dụng vẫn vẽ tuyến và tính thời gian cục bộ.

## Thành viên

| Họ tên | MSSV | Vai trò |
|---|---|---|
| Liêu Đường Cảnh Lai | 24520925 | Trưởng nhóm · AI và đánh giá |
| Lê Hướng Tiến Thịnh | 24521713 | Dữ liệu và mô phỏng |
| Trần Nguyễn Đăng Khoa | 24520844 | Bản đồ và ứng dụng |

## Chạy demo

Dùng Git, **Python 3.12**, **Node.js 24 và npm 11**. Kiểm tra bằng `python --version`, `node --version` và `npm.cmd --version` trên PowerShell (Linux dùng `npm --version`). Lần đầu cần Internet để tải thư viện. Không cần khóa VIETMAP, CSV hoặc model có sẵn.

### Windows 10/11 PowerShell và Linux

Dùng terminal có lệnh `python` trỏ đến Python 3.12. Mở tại một thư mục mới. Giữ thư mục Git để ghi nhận phiên bản mã khi huấn luyện.

```powershell
git clone https://github.com/CanhLai/A20-HCMC-Traffic-Prediction.git A20-V3
cd A20-V3
python scripts/demo.py start
```

Lệnh `start` tạo môi trường `.venv`, cài thư viện, sinh dữ liệu phát triển, huấn luyện và kiểm tra model, build giao diện rồi chạy máy chủ với `DK_BACKEND=model`. Khi terminal báo máy chủ đã chạy, mở **[http://127.0.0.1:8000](http://127.0.0.1:8000)**. Dừng bằng **Ctrl+C**.

Lần sau, từ thư mục `A20-V3`, dùng `python scripts/demo.py run` để mở lại mà không huấn luyện. Nếu muốn tách riêng phần cài đặt, chạy `python scripts/demo.py setup` rồi `python scripts/demo.py run`. Xem [các lệnh tạo môi trường, cài phụ thuộc và build](docs/REPRODUCIBILITY.md).

### Thử một hành trình

1. Chọn **S06 · ĐH Bách Khoa TP.HCM → Sân bay Tân Sơn Nhất**.
2. Chọn **Ô tô**, đặt giờ đi **17:00** và kiểm tra nhãn **AI · synthetic**.
3. So sánh các hàng 17:00, 17:15 và 17:30. Có thể đặt giờ hẹn để xem mức sớm hoặc trễ.

Trong [ví dụ đã ghi ngày 28/12/2026](A20-7ngay/handoff/phase02_evidence/example.json), đi lúc 17:15 mất khoảng 51 phút, ngắn hơn lúc 17:00 khoảng 4 phút. Tuy vậy, giờ đến chuyển từ 17:54 sang 18:05. **Đi nhanh hơn vẫn có thể đến muộn hơn.** Kết quả thay đổi theo ngày trong tuần và giờ xuất phát.

## Giải pháp và kiến trúc

```text
HUẤN LUYỆN
Hình học giả định → Mô phỏng giao thông → Dữ liệu synthetic
   → 8 đặc trưng DK7.2 → B0 và Decision Tree → Validation → Cây JSON

DỰ BÁO
React → Python API → GeoJSON đã chọn → DK7.2 → Cây JSON
   → Cộng dồn từng đoạn cho +0, +15, +30 phút → React và Leaflet
```

| Thành phần | Chức năng |
|---|---|
| [Data](A20-7ngay/tv1_data/demo_release.py) | Sinh nhãn từ tốc độ mô phỏng theo thời điểm và phương tiện |
| [DK7.2](A20-7ngay/shared/contract.py) | Trích xuất đặc trưng thống nhất và tính giờ vào đoạn tiếp theo |
| [AI](A20-7ngay/tv2_ai/train.py) | So sánh B0 theo giờ và xe với Decision Tree Regressor đa đầu ra |
| [Predictor](A20-7ngay/tv2_ai/predictor.py) | Kiểm tra và nạp cây JSON, dùng dự báo trước để tính đoạn kế |
| [Backend](A20-7ngay/mobile_demo/api/m1_fixture_service.py) | Nhận mã tuyến, phương tiện, giờ và trả đúng ba kết quả trên một tuyến |
| [Frontend](A20-7ngay/mobile_demo/web/src/App.tsx) | Hiển thị bản đồ Leaflet, so sánh giờ đi và kiểm tra giờ hẹn bằng React, TypeScript và Vite |

Khi người dùng yêu cầu dự báo, máy chủ chỉ cần hình học và mô hình đã học. Trình mô phỏng không cung cấp nhãn tương lai cho API.

## Kết quả Phase 02

Mạng `a20-synthetic-10-v1`, mô phỏng `demo-flow-1`, seed 120. Bản đầy đủ có 303.620 lượt qua đoạn. Bộ phát triển có 109.480 lượt train, 54.740 lượt validation và 54.740 lượt dành cho hiệu chuẩn. Bảng dưới đánh giá **4.760 chuyến validation** tại giờ đi gốc trên bảy ngày tiếp theo, cùng hình học. Sai số tính bằng giây, thấp hơn tốt hơn.

| Mô hình | MAE thời gian đi | RMSE thời gian đi | MAE ùn nặng | RMSE ùn nặng |
|---|---:|---:|---:|---:|
| B0 | 165,47 | 328,82 | 213,79 | 483,58 |
| Decision Tree | **103,20** | **227,34** | **123,19** | **336,86** |

Ngoài hai khung cao điểm, MAE thời gian đi của cây cao hơn B0 khoảng 0,02 giây mỗi đoạn. [Kết quả theo nhóm](A20-7ngay/tv2_ai/PHASE02_MODEL_REPORT.md) và [metadata gốc](A20-7ngay/handoff/phase02_evidence/metadata.json) nêu chi tiết.

Kiểm thử Phase 02 bao phủ 10 kịch bản, hai phương tiện và ba mốc đi. 240/240 hàng API khớp kết quả dự báo trước khi làm tròn. Màn hình đã được kiểm ở chiều rộng 360, 390, 430 và 1366 px. [Bằng chứng Gate 02](A20-7ngay/handoff/GATE02_STATUS.md).

## Giới hạn

Không có dữ liệu ùn tắc thời gian thực. Kết quả trên mô phỏng chưa chứng minh độ chính xác ngoài đời hoặc trên toàn TP.HCM. Hệ thống không đề xuất tuyến tốt nhất, không xác nhận đường được phép đi và chưa cung cấp khoảng ETA đã hiệu chuẩn. Chưa đánh giá các tập giữ lại của Phase 03.

## Tài liệu

- [Kiến trúc](docs/ARCHITECTURE.md) · [Kết quả](docs/RESULTS.md) · [Giới hạn](docs/LIMITATIONS.md) · [Tái tạo](docs/REPRODUCIBILITY.md)
- [Dữ liệu](A20-7ngay/tv1_data/PHASE02_HANDOFF.md) · [AI](A20-7ngay/tv2_ai/PHASE02_MODEL_REPORT.md) · [Ứng dụng](A20-7ngay/mobile_demo/docs/PHASE02_MODEL_INTEGRATION_REPORT.md)
- [Gate 01](A20-7ngay/handoff/GATE01_FINAL_REPORT.md) · [Gate 02](A20-7ngay/handoff/GATE02_FINAL_REPORT.md) · [Kiểm toán repository](docs/REPOSITORY_CLEANUP_AUDIT.md) · [Kiểm tra bản nộp](docs/SUBMISSION_READINESS_REPORT.md)
- **Phase 03 · chưa đánh giá holdout** [Báo cáo đánh giá & bảo vệ AI (Lai)](A20-7ngay/tv2_ai/PHASE03_EVALUATION_REPORT.md) · [Bàn giao Lai & Gate 03](A20-7ngay/handoff/PHASE03_LAI_HANDOFF.md)
