# Dữ liệu đầu vào ML

[Data contract v0.1](COMMON_DATA_CONTRACT.md) là schema nội bộ. Bảng này đối chiếu cách gọi trong đề bài Day 1 với cột dùng trong pipeline.

| Trường trong đề bài | Tên theo contract | Ý nghĩa |
|---|---|---|
| `route_id` | `route_id` | ID chuỗi ổn định của tuyến hoặc đoạn proxy |
| `timestamp` | `observed_at` | Thời điểm quan sát hoặc cuối khung quan sát. Pipeline dùng mốc này để tạo các lần phát dự báo hồi cứu `issued_at` |
| `travel_time_min` | `eta_proxy_min` | ETA proxy dương, hữu hạn, tính bằng phút |
| `target_timestamp` | `target_at` | `issued_at + horizon_min` |
| `target_travel_time_min` | `target_eta_min` | Giá trị `eta_proxy_min` của cùng tuyến tại đúng `target_at` |

Thịnh bàn giao CSV UTF-8 `data/processed/route_timeseries.csv` có header `route_id,observed_at,eta_proxy_min,label_source,coverage_ratio`. Timestamp dùng ISO 8601 với `+07:00` và lịch `Asia/Ho_Chi_Minh`. Mỗi cặp `(route_id, observed_at)` phải duy nhất. ETA proxy từ dữ liệu thật yêu cầu `label_source=segment_speed_proxy` và `coverage_ratio=1` ở mọi dòng. Fixture dùng `SYNTHETIC_FIXTURE` và được chạy riêng.

Thịnh xác nhận Gate/mode, timestamp đầu/cuối, độ phân giải, định nghĩa mốc quan sát, độ trễ phát hành, tỷ lệ thiếu theo horizon và checksum của bản bàn giao. Chọn cutoff theo thời gian lịch sau khi biết kỳ dữ liệu thật. Tên cột, đơn vị và khả năng ghép tuyến trong dữ liệu Kaggle vẫn **PROVISIONAL**. Nếu Gate B chỉ có tốc độ hoặc Gate C chỉ có LOS, cần bàn giao schema tương ứng và dùng metric theo contract.

Trong Day 1, baseline chỉ dùng `route_id` và lịch của `target_at`. Nếu Day 2 dùng lag hoặc rolling, cần biết lúc từng quan sát thực sự khả dụng để kiểm tra feature đã có tại `issued_at`. Các nguồn thời tiết hay sự kiện cũng cần mốc công bố.
