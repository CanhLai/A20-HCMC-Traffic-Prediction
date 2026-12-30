# Giới hạn sử dụng và diễn giải

- Các mốc địa danh giúp nhận biết 10 kịch bản. Đường nối do thuật toán dựng, chưa kiểm đường một chiều, lệnh cấm hay khả năng lưu thông. Không dùng để dẫn đường.
- Nền OpenStreetMap cần mạng. Thiếu nền có thể làm bản đồ xám dù hình học và dự báo vẫn hoạt động. Không có truy vấn giao thông trực tiếp hay API định tuyến trong phiên model.
- Dữ liệu do simulator tạo theo quy luật tải. Có 83,3997% nhãn ùn nặng của train bằng 0. Chưa kiểm chứng bằng quan sát thực tế hoặc trên toàn TP.HCM.
- Tọa độ lặp lại giữa train và validation. [Kiểm tra miền đặc trưng](../A20-7ngay/handoff/PHASE02_COVERAGE_REVIEW.md) không thay thế đánh giá trên hình học mới. Các ngày và cạnh cùng chuyến cũng có tương quan.
- Không công bố kết quả trên test_time, test_area hoặc stress. Chưa hiệu chuẩn khoảng ETA toàn chuyến. Không khuyến nghị đường tối ưu. Giá trị `advice`, `eta_low_s`, `eta_high_s` bằng null.
- Kết quả Playwright trên viewport di động chưa thay thế thử nghiệm thiết bị thật. [Gate 02](../A20-7ngay/handoff/GATE02_STATUS.md) chỉ áp dụng trong phạm vi mô phỏng.
