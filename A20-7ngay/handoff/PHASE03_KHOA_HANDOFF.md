# Bàn giao Phase 03 · Khoa · Map/App

**NT120 · A20 · ngày 31/12/2026, GMT+7**
**Hạn nộp** — 23:59 ngày 06/01/2027, GMT+7.
**Tình trạng khi lập biên bản** — Đã kiểm cục bộ trong phạm vi synthetic. Đã công bố nhánh trên GitHub. [PR TV3 và mục Checks](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pulls?q=is%3Apr+head%3Aphase03%2Fkhoa-map-app-validation) ghi trạng thái kỹ thuật của phiên bản mới nhất. Khoa chưa ký nghiệm thu. Quyết định Gate 03 thuộc Leader.

## Bản cần xem

- Nhánh `phase03/khoa-map-app-validation`, tạo từ `main` tại `ed6da62b25bdb87e221314a897346dc7602b10b9`.
- Commit mã và kiểm thử `6654c3669bc593b22600581a0f85d8ce1dbe5403`. Commit tài liệu tiếp theo mang ảnh, video và báo cáo. Xem `git log -2 --oneline` để đối chiếu.
- Đã so với [PR #12](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/12) tại `7810308792c53e72aaa96addee6a9a5ebaf94eca`. Không có thay đổi chồng lên TV3 hoặc shared. Giữ nguyên DK7.2, model, dữ liệu và quy trình holdout.
- [Báo cáo kiểm thử và lệnh tái hiện](../mobile_demo/docs/PHASE03_TV3_VALIDATION_REPORT.md) · [Dữ liệu E2E](../mobile_demo/docs/evidence/tv3_phase03/model-e2e.json) · [Đo UI và SHA-256 minh chứng](../mobile_demo/docs/evidence/tv3_phase03/checks.json).
- [Video demo khoảng hai phút](../mobile_demo/docs/evidence/tv3_phase03/A20_TV3_Demo.mp4) · [Dàn ý sáu slide, kịch bản và lời dẫn](../mobile_demo/docs/PHASE03_MAP_DEMO.md) · [Mẫu khảo sát](../mobile_demo/docs/PHASE03_USER_STUDY.md).

## Cách kiểm nhanh trước khi trình bày

1. Từ checkout có mã TV3, dùng Python 3.12, Node 24, npm 11. Chạy `python scripts/demo.py start`. Chờ thấy `backend=model` và mở http://127.0.0.1:8000. Khi đã cài và build đúng phiên bản, lần sau dùng `python scripts/demo.py run`.
2. Chỉ nhãn AI synthetic, chọn S06, ô tô, 17:00. Kiểm hai ghim, đường màu xanh, ba hàng, giờ đến và số phút ùn nặng. Nếu ngày chạy khác thứ Hai, đọc số thực tế trên màn hình. Video cố định thứ Hai 28/12/2026 để lặp lại ví dụ.
3. Chọn +15, +30, đặt hẹn 18:00. Xóa hẹn, chọn 23:50, đặt hẹn 00:15 và kiểm tra ngày hôm sau. Xem đoạn 01:38–01:53 trong video để minh họa lỗi model và thử lại.
4. Nếu OSM không tải, có thể dùng đường và ghim sau khi trang đã mở nếu backend còn hoạt động. Nếu API/model mất kết nối, kiểm tra log, khôi phục dịch vụ và thử lại. Không chuyển sang mock. Dùng video khi không thể chạy trực tiếp và nói rõ đó là bản ghi trước.

## Kết quả và đầu việc còn mở

| Hạng mục | Kết quả hoặc việc tiếp theo |
|---|---|
| UI/API synthetic | 10 kịch bản × 2 xe × 4 giờ × 3 mốc. Khớp 240/240 dòng. Đã sửa kiểm tra nguồn khi khởi động, lỗi và retry, thao tác ghim, chỉnh giờ, cách đặt vạch hẹn, vùng bị che trên màn hình nhỏ và desktop. |
| Hồi quy | Python 78/78, Vitest 48/48, DK7.2, API, tsc, Vite và Playwright model đạt cục bộ. Đã kiểm bốn viewport, dừng và khởi động lại Python, nền OSM lỗi, model thiếu/hỏng, phản hồi trễ và reload. |
| `REAL_ROUTE_VALIDATION_BLOCKED` | Nhóm cần nguồn được phép dùng, hình học thật và bằng chứng quyền đi theo từng xe cho từng cặp trước khi kiểm 20 cặp điểm thật. Không dùng số tổ hợp synthetic thay thế. |
| `PHYSICAL_DEVICE_TEST_PENDING` | Khoa chạy trên máy thật, ghi thiết bị, hệ điều hành, trình duyệt, kích thước màn hình, khả năng chạm/chọn giờ, bàn phím, độ rõ của bảng và ảnh nếu có. |
| `USER_STUDY_NOT_CONDUCTED` | Khoa phối hợp nhóm mời tự nguyện 20–30 người, tránh định danh và vị trí riêng tư. Chỉ đưa tổng hợp ẩn danh vào báo cáo. Chưa chứng minh lợi ích thực tế. |
| GitHub | Đối chiếu SHA của PR vào main và kết quả HCMC V3 cho Ubuntu/Windows ở commit cuối. Chỉ xác nhận sẵn sàng kỹ thuật trong phạm vi mô phỏng sau khi cả hai đạt. Kiểm tra lại khi main hoặc PR khác thay đổi. Không tự merge. |
| Khoa | Xem lại bản chạy và video, diễn tập phần Map/App, ghi nhận lỗi còn lại rồi tự xác nhận nếu đồng ý. Chưa có xác nhận trong biên bản này. |
| Lai và Thịnh | Lai rà PR, kiểm CI, đối chiếu slide, đánh giá Gate 03. Thịnh bàn giao holdout theo quy trình riêng cho Lai. TV3 không thay đổi trạng thái bàn giao, không đánh giá holdout. |

**Giới hạn khi bảo vệ** — Chỉ minh họa ba mốc khởi hành trên một hình học giả định. Không dẫn đường, không xác minh quyền đi của xe, không có giao thông trực tiếp, không cam kết ETA ngoài thực tế, không đưa khuyến nghị tự động.
