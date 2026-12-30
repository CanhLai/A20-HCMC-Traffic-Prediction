# Kiến trúc V3

## Chuẩn bị mô hình

1. [Bộ sinh TV1](../A20-7ngay/tv1_data/demo_release.py) đọc 10 GeoJSON, chuẩn hóa bằng [route adapter](../A20-7ngay/shared/route_adapter.py). Cùng một hình học dùng cho hai phương tiện. Simulator cộng thời gian qua mỗi đoạn và số giây ở tốc độ mô phỏng ≤10 km/h.
2. [Bộ đọc development](../A20-7ngay/tv2_ai/development.py) kiểm cấu trúc, hash, ngày và nhóm chuyến. Chỉ train được dùng để fit. Val đánh giá trên các ngày sau. Không fit hoặc hiệu chuẩn bằng cal.
3. [Train](../A20-7ngay/tv2_ai/train.py) xuất cây số và metadata sau khi so với sklearn. [Evaluate](../A20-7ngay/tv2_ai/evaluate.py) tính B0 bằng tổng giây chia tổng mét trong mỗi nhóm xe × giờ. Hai phương pháp được chấm trên cùng chuyến.

## Phục vụ một yêu cầu

```text
React + Leaflet → POST /api/compare → Kiểm tra mã S01–S10, xe và giờ
                                    → Đọc hình học R0 đã cho phép
                                    → Trích 8 biến và suy luận từng đoạn
                                    → Trả 3 hàng DK7.2 → Hiển thị và so với giờ hẹn
```

[Hợp đồng DK7.2](../A20-7ngay/docs/DK7.2-CONTRACT.md) quy định thứ tự `length_m, mid_lat, mid_lon, motorcycle, weekday, is_weekend, time_sin, time_cos`. Không dùng mã tuyến hay nhãn để tạo vector. [Predictor](../A20-7ngay/tv2_ai/predictor.py) đọc hai tỷ lệ giây/mét từ cùng lá và nhân với chiều dài. Giờ vào đoạn sau được suy từ dự báo đoạn trước.

API nhận mã kịch bản thay cho đường dẫn tệp. Cây chỉ được nạp từ thư mục artifact của ứng dụng. Khi mất hoặc sai model trong lúc phục vụ, API trả 503 và UI báo lỗi. Khi chưa có artifact ngay lúc khởi động, launcher yêu cầu setup. Không cần dữ liệu train lúc phục vụ. [Ví dụ JSON](../A20-7ngay/handoff/phase02_evidence/example.json).
