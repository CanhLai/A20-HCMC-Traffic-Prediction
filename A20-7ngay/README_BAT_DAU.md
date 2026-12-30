> **Hồ sơ khởi động DK7.2.** Để chạy sản phẩm V3 với mô hình đã học, xem [README bản nộp](../README.md). Các lệnh fixture dưới đây dùng cho kiểm tra hợp đồng.

# Bắt đầu A20 DK7.2 (3 Phase)

**Đọc trước:** `A20-Phan-cong-7-ngay.md` → `docs/DK7.2-CONTRACT.md` → `prompts/TVX-*.md` đúng vai trò.

## Test từ gốc `A20-7ngay/`

```bash
python verify.py
python check_api.py
python check_handoff.py
python -m unittest discover -s tests -v
```

Tất cả bốn lệnh trên dùng **Python chuẩn**, không tải mạng. Tùy chọn kiểm ML fixture:

```bash
python -m pip install scikit-learn
python check_train.py
python check_handoff.py --backend fixture_model
```

`check_handoff.py` mặc định dùng `sample/route_geometry_fixture.json`: **hình học và nhãn giả**, không phải đường thật, không phải AI V3. `--backend fixture_model` học trên fixture trong RAM; không được báo cáo kết quả khoa học từ đây.

## Khi Khoa có GeoJSON thực từ dịch vụ định tuyến

Tạo `tv3_web/route_probe_motorcycle.json` theo mẫu `sample/route_geometry_fixture.json` nhưng `source_kind=probe`, nguồn/hình học thật có quyền sử dụng; tuyến theo đúng phương tiện. Tuyến chưa kiểm chiều/cấm xe thì **không gọi là verified**. Sau đó:

```bash
python check_handoff.py --route tv3_web/route_probe_motorcycle.json --mode motorcycle --out tv3_web/proof_motorcycle.json
```

Thịnh xem `optional_coverage` và Lai xem `feature_order`; nếu PASS chỉ chứng minh **mô hình/giao tiếp có thể đọc request**, chưa chứng minh route có quyền đi hay độ chính xác dự báo.

## Tình trạng ngay trong ZIP

- ✅ Contract DK7.2, chuẩn hóa GeoJSON → đoạn/đặc trưng, mock, fixture-model, kiểm tra 12 tình huống.
- ✅ Fixture CSV 26 đoạn giả, 8.640 lượt qua đoạn, 576 nhóm; chỉ phục vụ test hợp đồng.
- ⏳ **Chưa có** tuyến real, quyền theo phương tiện, dữ liệu quan sát thực, mô hình V3 và app Streamlit hoàn chỉnh.

Không trộn với DK7.1. Tệp gốc V1/V2 không nằm trong ZIP này và không phải sửa để triển khai V3.

## Artifact cho bản chạy sạch

File `tv2_ai/artifacts/` được bỏ qua trong Git để tránh lỡ commit mô hình chưa duyệt. Khi làm bản phát hành, **Lai phải cung cấp một gói mô hình nhỏ đã duyệt + SHA-256 + phiên bản thư viện** dưới dạng tệp bàn giao riêng hoặc đặt trong release có quyền, rồi Thịnh kiểm chạy lại trên máy thứ hai. Clone Git không tự có mô hình; không được đánh dấu Gate 03 đạt nếu chưa cài được gói chính xác.
