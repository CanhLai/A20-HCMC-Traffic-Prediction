# Thay đổi so với ZIP gốc DK7.1

- Đổi **hợp đồng toàn gói sang DK7.2**, không trộn với tệp DK7.1.
- Chuyển mô hình P0 sang **8 biến geometry_core** có thể tính trên route GeoJSON. Không lệ thuộc `lanes`, `maxspeed_kmh`, `road_class` từ provider.
- Giữ `enriched_optional` để nghiên cứu riêng, có mã hóa giá trị thiếu; không cho đổi model P0 âm thầm.
- Thêm `shared/route_adapter.py`: chuẩn hóa GeoJSON [lon,lat] thành đoạn, kiểm độ dài, mode và trạng thái nguồn `fixture/probe/verified`.
- Thêm `check_handoff.py`, `sample/route_geometry_fixture.json`, 12 unit tests; thử dữ liệu thiếu, đảo tọa độ, xe không hỗ trợ, hình học lỗi, sai profile, thời gian vào đoạn.
- Chỉnh `check_train.py` dùng **cùng `features()` và `feature_keys()`** với app. Fixture-model chỉ để chứng minh giao tiếp.
- Chỉnh thông báo `verify.py` đếm đúng `pair_id` (576, trước đây in sai 0 vì không lưu vào biến đếm), mẫu vẫn 26 đoạn/8.640 lượt.
- Phân công theo **Phase 01 ngày 1–2**, **Phase 02 ngày 3–4**, **Phase 03 ngày 5–6**, **Ngày 7 dự phòng**. Ba Gate có bằng chứng cụ thể.
- Tài liệu nhấn mạnh **adapter tương thích schema ≠ chất lượng dự báo thật**, và điều kiện cấp phép/xe phải kiểm ngoài mã.
