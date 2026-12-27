# Prompt Codex — TV3 Khoa · Map/App + routing (3 Phase, DK7.2)

Bạn phụ trách **bản đồ và ứng dụng** cho NT120 A20 — Đỡ Kẹt TP.HCM. Đọc `A20-Phan-cong-7-ngay.md`, `docs/DK7.2-CONTRACT.md`, `shared/route_adapter.py`, `shared/contract.py`, `sample/route_geometry_fixture.json`, `check_handoff.py`, `tv3_web/quickstart.py`. **Chỉ viết `tv3_web/` và `app.py`**, không đổi shared contract hoặc sinh nhãn AI. Mọi số fixture và mock phải có nhãn rõ ràng.

**Mục tiêu ghép:** route thực phải được đưa về một định dạng duy nhất rồi gọi

```python
from shared.route_adapter import build_request
from shared.contract import predict
req = build_request(provider_neutral_route_geojson)
res = predict(req)  # MOCK cho tới khi DK_BACKEND=model và Lai bàn giao artifact
```

**Quan trọng:** nhà cung cấp routing có thể cho geometry nhưng không cho `road_class/lanes/maxspeed`. Bộ DK7.2 chủ đích chạy được trên **8 trường geometry_core**, do đó **không tự gán loại đường, số làn hay tốc độ** và không tự sửa mô hình. Các đoạn và ID sau khi chuẩn hóa chỉ có ý nghĩa trong một snapshot, model không học ID.

## Phase 01 · Ngày 1–2 — Chứng minh tuyến thật có thể tới AI

1. Chạy các test khởi động. Dựng Streamlit + Folium/`streamlit-folium`: chọn/xóa/đổi hai ghim, phương tiện, giờ Việt Nam; tránh gán nhầm điểm nếu Streamlit rerun. Tạm hiển thị mock có nhãn **Dữ liệu mẫu kiểm thử**.
2. **Ngay ngày 1** kiểm dịch vụ định tuyến thực cho xe máy **và** ô tô; kiểm quyền dùng, hạn mức, điều kiện lưu/chia sẻ hình học, chiều/cổng/cấm rẽ/phương tiện. Không dùng tuyến ô tô thay xe máy. Không tự mua dịch vụ; thất bại phải báo BLOCKED và nguồn dự phòng.
3. Tạo `tv3_web/route_probe_motorcycle.json` theo format `sample/route_geometry_fixture.json` với `source_kind=probe`, `mode=motorcycle`, tọa độ GeoJSON **[lon,lat]**, các `allowed_modes` theo thông tin thật. Tương tự `route_probe_passenger.json` nếu có tuyến ô tô. Chỉ dùng probe để thử cấu trúc; sau khi có bằng chứng nguồn/xe độc lập mới có thể chuyển sang `verified`.
4. Chạy `python check_handoff.py --route tv3_web/route_probe_motorcycle.json --mode motorcycle --out tv3_web/proof_motorcycle.json`, thử tương tự cho ô tô. Giao JSON/proof **nội bộ** cho Thịnh + Lai; thông báo 3 trường optional thiếu, số đoạn, đúng đơn vị và nguồn. Nếu hình học do nhà cung cấp cho quá thưa khiến độ dài không khớp, không ép qua — lưu lỗi và thử nguồn/độ chi tiết khác.
5. Nếu dùng routing provider: chuyển raw response của nhà cung cấp sang format trung gian của nhóm **trong một adapter thuộc `tv3_web/`**, không đưa raw provider response vào `shared/contract.py`, không lưu raw trái điều khoản và **không dùng ETA của provider làm AI**. Vẽ đúng geometry nguồn; đường thẳng giữa A/B không phải route.

**Gate 01:** một route **thật** qua `build_request()` và `check_handoff.py`; có trạng thái riêng cho xe chưa xác minh; UI chọn ghim không bó OD cố định.

## Phase 02 · Ngày 3–4 — Ứng dụng thật

1. Gửi một request duy nhất cho 1–3 route hợp lệ, dùng mốc `as_of` chung. Nhận `0,15,30` phút, hiển thị `route_id, ETA, arrive_at, heavy_s`, độ dài và khoảng dự báo nếu có. Phải tô route theo các tuyến thật đã lấy, không tô đỏ từng đoạn như giao thông realtime.
2. Nếu định tuyến sai chiều, xe không hỗ trợ, thiếu route, cấp phép/hình học không hợp lệ, làm rõ lý do và không gửi AI. Xử lý mất mạng và `single_route`/`unsupported`.
3. Khi Lai giao artifact ngày 4, chạy `DK_BACKEND=model` để dùng `shared.contract.predict()`. Cùng một request phải cho kết quả hiển thị đúng với hàm. Nếu lỗi model, **dừng/hiện lỗi**, không tự rơi về mock.
4. Ghi chú ngay cạnh mỗi kết quả `Ước tính từ mô phỏng; không phản ánh giao thông trực tiếp`. `heavy_s` phải hiển thị thành phút có nhãn mô phỏng. Không gắn nhãn app hỗ trợ mọi tuyến vì chỉ mới kiểm một vùng.

**Gate 02:** từ **hai ghim → route thật → normalize → model thật → bảng** hoạt động trên máy của Khoa; có ví dụ thay xe/giờ/tuyến và ca lỗi.

## Phase 03 · Ngày 5–6 — Kiểm định demo

1. Ghi log tối thiểu 20 cặp ghim hợp lệ trong vùng mà routing cho phép; test cả hai loại xe nếu đủ chứng cứ. Đo tỷ lệ thành công, thời gian định tuyến riêng khỏi thời gian dự báo; mục tiêu UI phản hồi nhanh chỉ là **mục tiêu đo**, không viết đã đạt nếu chưa đo.
2. Thử trình duyệt thật, laptop/điện thoại hẹp, ngắt mạng, không có mô hình, một route, route đảo chiều. Khảo sát ngắn về sự hữu ích của **so sánh phút ùn nặng vs tổng ETA**, không tự điền kết quả.
3. Viết README cài đặt, khóa thư viện, biến môi trường bí mật (không ghi key), bản ứng viên và video quay đúng gói model. Kiểm máy sạch thứ hai cùng Thịnh.

**Ngày 7:** tổng duyệt bằng ghim mới, đổi xe, thời điểm, tuyến; fallback video phải ghi rõ là bản ghi.

**Bàn giao bắt buộc:** `app.py`, `tv3_web/`, JSON probe/proof chia nội bộ đúng quyền, test log, README và video từ bản thật. Không sửa `shared/` hoặc nhánh người khác.
