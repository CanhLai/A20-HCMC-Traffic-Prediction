## Phụ lục — Phương án 10 tuyến hình học mô phỏng, không dùng VIETMAP (đề xuất điều chỉnh phạm vi)

**Quyết định sản phẩm do trưởng nhóm đề xuất:** chuyển phần *demo offline* sang **10 tuyến hình học do công cụ tự sinh** thay vì bắt buộc gọi VIETMAP có API key. Đây là thay đổi phạm vi cần được nhóm ghi nhận; **không đồng nghĩa hoàn thành Gate 01 theo tiêu chí gốc**.

### Dữ liệu được tạo

- 10 tình huống A→B tham chiếu tên các địa điểm công cộng TP.HCM; mỗi tình huống có một GeoJSON `LineString`, tọa độ WGS84 `[longitude, latitude]` và một route `R0`.
- Tệp nằm trong `sample/generated_10/S01.json` ... `S10.json`, danh mục `catalog.json`; toàn bộ dùng `schema=DK7.2`, `source_kind=fixture`, `access_verified=false`, `allowed_modes=[motorcycle,passenger]` **chỉ nhằm kiểm hợp đồng cho cả hai chế độ**.
- Hình học được sinh tái lập bằng thuật toán nội suy và nhiễu cong (`generate_routes.py`, mã phiên bản `a20-synthetic-10-v1`, seed định danh `120`). AI hỗ trợ xây dựng bộ ví dụ và thuật toán, **không phải mô hình AI đã học mạng đường**, cũng không phải dữ liệu quan sát từ nhà cung cấp.
- `shared.route_adapter.build_request()` chia đường thành các cạnh ≤500m phục vụ kiểm thử. Nếu dùng `mock_predict()`, ETA và `heavy_s` đều là giá trị **minh họa**, không dự báo giao thông thực tế.

### Hạn chế và tuyên bố bắt buộc

1. **Không phải tuyến đường thật**: các điểm trung gian là tọa độ tưởng tượng, có thể cắt qua tòa nhà, khu đất không có đường, sông hoặc đường cấm. Chấm đúng định dạng GeoJSON **không** chứng minh mạng đường có thật hay có thể di chuyển.
2. **Không xác minh quyền đi** cho xe máy/ô tô. `allowed_modes` trong fixture chỉ là lựa chọn kiểm thử, **không** có ý nghĩa cho phép điều hướng; phải giữ `access_verified=false`.
3. **Không tìm đường A/B tùy ý** và không thay thế định tuyến VIETMAP/OSM; chỉ hỗ trợ đúng 10 tình huống cố định, nếu được tích hợp vào UI.
4. **Không có tốc độ hay tình trạng kẹt xe thực tế**, không có thông tin realtime, không có ETA thật. Không được ghi “dự báo chính xác giao thông TP.HCM” hay “AI sinh dữ liệu đường phố thật”.
5. **Không thay thế dataset huấn luyện**: đây là bộ ví dụ hình học để kiểm luồng giao diện/contract. Bộ sinh lưu lượng, nhãn `travel_s` và `heavy_s`, phân chia dữ liệu và đánh giá model vẫn do TV1/TV2 quản lý; chất lượng trên bộ mô phỏng không chứng minh hiệu năng ngoài đời.
6. **Không dùng cho dẫn đường thực tế**, tránh hiển thị mũi tên chỉ đường hoặc đề xuất tuyến “tốt nhất” mang tính khuyến nghị giao thông thực.

### Tình trạng nghiệm thu

- Có thể nghiệm thu **bộ ví dụ 10 tuyến mô phỏng và luồng kiểm thử offline** nếu `python sample/generated_10/verify_catalog.py` và các test chung đều PASS trên nhánh tích hợp.
- **Gate 01 gốc** trong `A20-Phan-cong-7-ngay.md` vẫn yêu cầu tuyến từ nguồn thật; vì vậy hai kiểm tra probe VIETMAP thật và xác minh điều khoản **vẫn là `CHƯA/CHẶN` nếu áp tiêu chí gốc**.
- Nhóm có thể lập quyết định riêng: **`PHASE01_SIMULATION_SCOPE_ACCEPTED`** (chấp nhận giảm phạm vi) và **`PHASE02_GO_CONDITIONAL`** sau khi trưởng nhóm chấp thuận; **không đổi thành `GROUP_GATE01_PASS` theo bản gốc**.
- Việc đưa 10 tình huống vào giao diện M1.1.1 cần một thay đổi chọn scenario phía server/frontend; chỉ thêm các tệp JSON chưa có nghĩa UI đã dùng được cả 10.

**Dòng công bố trên UI/báo cáo:** “*10 tuyến mô phỏng do công cụ tạo để minh họa. Hình học không phản ánh đường đi thật; ETA và ùn tắc là kết quả thử trên dữ liệu mô phỏng. Không dùng cho chỉ đường.*”
