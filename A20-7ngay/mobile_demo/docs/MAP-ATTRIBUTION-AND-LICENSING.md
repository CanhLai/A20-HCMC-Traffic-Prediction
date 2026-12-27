# Ghi nguồn bản đồ & kiểm soát quyền sử dụng

## 1. Bản đồ nền dùng trong M1

- **Nhà cung cấp tile:** OpenStreetMap tiêu chuẩn (`https://tile.openstreetmap.org/{z}/{x}/{y}.png`).
  *(Ghi chú M1: đã thử CARTO Voyager trước đó nhưng phản hồi tile kèm watermark `API KEY REQUIRED`, nên chuyển về OpenStreetMap giống bản Streamlit đối chiếu để đảm bảo hiển thị sạch khi demo không cần API key.)*
- **Ghi nguồn bắt buộc (luôn hiển thị rõ trên bản đồ, không bị bottom sheet che):**
  `© OpenStreetMap contributors`.
- **Nguyên tắc tuân thủ:**
  - Chỉ tải tile hiển thị trực tiếp theo khung nhìn người dùng; **không** tải hàng loạt (bulk scraping), không đóng gói tile offline.
  - Khi mạng lỗi khiến tile không tải được, giao diện hiện thông báo *"Nền bản đồ chưa tải được"* cùng nút *"Tải lại bản đồ"*, nhưng vẫn giữ danh sách so sánh và dữ liệu tuyến mẫu hoạt động.
  - Không dùng logo, màu sắc thương hiệu riêng hoặc tài nguyên bản đồ có bản quyền của Google Maps / Grab.

## 2. Hình học tuyến đường trong M1

- M1 **chỉ** vẽ hình học từ `A20-7ngay/sample/route_geometry_fixture.json` (`source_kind: "fixture"`, `source_name: "synthetic_geojson_for_contract_test_only"`).
- Tuyến mẫu `R0` và `R1` không phải dữ liệu giao thông thật và không đại diện cho đường đi đã kiểm quyền xe máy/ô tô.
- Luồng định tuyến thật (`VIETMAP Route API v4`) **đang tắt** trong M1.

## 3. Điều kiện bắt buộc trước khi bật routing thật ở M2

Khoa và Lai cần xác nhận và lưu bằng chứng trước khi mở cờ `live_routing_enabled`:

1. Có `VIETMAP_API_KEY` đặt trong biến môi trường phía server (không đưa vào frontend `VITE_*`, Git, log hoặc URL trình duyệt).
2. Xác minh điều khoản sử dụng VIETMAP Route API v4 cho phép hiển thị polyline trả về trên lớp bản đồ nền đã chọn (OSM/CARTO hay phải chuyển sang nền tile của VIETMAP).
3. Kiểm chứng không lưu trữ trái phép hình học/raw response của nhà cung cấp vào kho dữ liệu hoặc repository công khai.
4. Có bằng chứng `probe` / quyền xe riêng cho từng phương tiện (`motorcycle` và `passenger`), không dùng tuyến ô tô thay xe máy.
