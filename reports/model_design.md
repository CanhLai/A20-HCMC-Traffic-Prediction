# Thiết kế baseline ETA Day 1

Pipeline đọc route-series CSV, kiểm tra kiểu dữ liệu, offset, khóa và độ phủ, rồi tạo forecast tại mỗi mốc quan sát. Với từng horizon, join nhãn theo đúng `(route_id, target_at)` và đếm những forecast thiếu nhãn. CSV lỗi hoặc có khóa trùng bị từ chối với thông báo cụ thể. Cấu hình chạy thử có horizon 30 và 60 phút, cutoff `2026-10-15T00:00:00+07:00`.

Train gồm các hàng có cả `issued_at` và `target_at` trước cutoff. Test bắt đầu từ cutoff theo `issued_at`. Pipeline đếm riêng các hàng bị loại tại ranh giới. Mỗi horizon có một bản fit riêng. Baseline lấy median ETA của train theo tuyến, thứ trong tuần và khung nửa giờ tại `target_at`. Khi thiếu nhóm, thứ tự fallback là tuyến + khung giờ, toàn tuyến, rồi toàn tập train. Khi dự báo chỉ đưa vào ID và thời điểm đích, hai trường biết trước lúc phát dự báo.

Đánh giá MAE theo phút trên test và MAE trong khung cao điểm theo `target_at` tại `Asia/Ho_Chi_Minh`. Mặc định dùng [07:00, 09:00) và [17:00, 19:00). Hàm đánh giá nhận được khung giờ khác. Khi không có mẫu cao điểm, CSV để trống metric và ghi `n_samples=0`.

[Fixture](../tests/fixtures/README.md) mang nhãn **SYNTHETIC — NOT FOR EVALUATION**. Kết quả, số mẫu và số hàng bị loại của lần chạy được ghi trong [báo cáo Day 1](ML_DAY1_REPORT_2026-11-09.md). ETA proxy thật phụ thuộc dữ liệu tốc độ và độ phủ do Thịnh xác minh.

Ngày 10/11 có thể dùng lại bước align horizon, split và đánh giá cho regressor, XGBoost hoặc mô hình chuỗi thời gian. Fit preprocessing trên train và dùng validation theo thời gian khi chọn tham số. Chọn mô hình và đầu ra theo Gate đã xác nhận.
