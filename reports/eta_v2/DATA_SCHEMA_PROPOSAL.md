# ETA V2 — tình trạng schema ở DATA-01

15/11/2026 — **Chưa phát hành data contract ETA**. Có đủ tài liệu để ghi schema ứng viên của nguồn GPS, chưa đủ để xác nhận schema file thật hoặc tạo bảng ETA. Không tạo cột/dữ liệu giả để lấp chỗ trống.

[DỮ KIỆN] Nguồn: [PDF HPC, bảng 3–4](https://github.com/N2T-vn/hcmc_bus_tracking/blob/ac262847d243f4936ce8f7533fe97f36d26c8309/HCMC_BUS_GPS_DATASET_ver_1.pdf), [header ứng dụng](https://github.com/N2T-vn/hcmc_bus_tracking/blob/ac262847d243f4936ce8f7533fe97f36d26c8309/README.md), [SQL import](https://github.com/N2T-vn/hcmc_bus_tracking/blob/ac262847d243f4936ce8f7533fe97f36d26c8309/database/initialize.sql). Chưa đọc raw GPS.

| Trường được tài liệu mô tả | Cần xác minh trước ánh xạ |
|---|---|
| `vehicle` | ID ẩn danh có ổn định qua ngày và giữa các bản không? Không dùng `driver` để tái định danh |
| `datetime` | PDF ghi Unix int32; CSV app parse text sang datetime2. Cần đơn vị, timezone, ý nghĩa event time và quy trình chuyển đổi |
| `x`, `y` | PDF ghi x latitude, y longitude; kiểm tra range/CRS trên sample được cấp trước khi chuẩn hóa |
| `speed` | PDF ghi km/h; cần chất lượng phép đo, missing/sentinel; không tự dùng để tạo nhãn ETA |
| `heading`, trạng thái xe/cửa | Phải kiểm tra encoding, nulls, nghĩa trạng thái và timestamp thực |
| `sos`, `working` | Có trong PDF, không có trong header CSV app; chưa biết bản cụ thể có hay không |

## Trường ETA cần chứng minh, chưa có trong raw đã kiểm tra

| Trường mong muốn | Nguồn/điều kiện cần, không phải cột đã tồn tại |
|---|---|
| `route_id`, `direction`, `shape_version`, `trip_id` | Metadata tuyến + thuật toán phân chuyến đã kiểm chứng; heading không thay direction |
| `vehicle_type` | Provenance xác nhận xe buýt; không áp cho phương tiện khác |
| `observation_time` | Chuẩn hóa event time sau khi giải quyết datetime nguồn |
| `availability_time` | Log ingestion/phát hành hoặc giới hạn trễ có bằng chứng; không đặt bằng observation_time mặc định |
| `departure_time`, `arrival_time` | Sự kiện qua A/B đúng chuyến, kèm độ tin cậy và quy tắc dwell |
| `prediction_time`, `horizon_minutes` | Mốc thiết kế nghiên cứu sau khi Lai duyệt; không phải dữ liệu raw |
| `travel_time_minutes`, `label_type` | Nhãn dẫn xuất từ chuyến GPS đã kiểm chứng; phải phân biệt observed trajectory-derived và API estimate |
| `source`, `license`, `data_version` | Provenance, quyền được cấp, manifest/hash của đúng phiên bản |

[CHƯA XÁC MINH] Trường bắt buộc thiếu bằng chứng sẽ chặn contract/model, không điền giá trị mặc định tạo cảm giác đã được xác minh. Sau review DATA-01, mới thống nhất contract với Lai và Khoa.
