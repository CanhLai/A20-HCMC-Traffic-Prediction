# M0 · Kiểm toán nền mã nguồn & hiện trạng trước khi làm UI mới

**Ngày kiểm:** 2026-12-27 (giờ TP.HCM +07:00)  
**Nhánh làm việc local:** `ui/lai-mobile-demo` (tách từ `A20-Mobile-Demo`, không đụng vào bản clone `A20-Khoa`)  
**Remote:** `https://github.com/CanhLai/A20-HCMC-Traffic-Prediction.git`  
**SHA nền đã chốt:** `eb078614210f442052f7158dc34a20bb212216d6` (`feature/khoa-dk72-3phase`, PR #7)

## 1. Đối chiếu các ref trên remote

| Ref | SHA đã kiểm | Ghi chú |
|---|---|---|
| `main` (`HEAD`) | `885ffd93401d84f9a35e0ac73ff56bb10eccd26b` | Merge PR #6 (`release/porto-eta-v2`), chưa chứa `A20-7ngay/` |
| `feature/khoa-dk72-3phase` (`PR #7`) | `eb078614210f442052f7158dc34a20bb212216d6` | Có đầy đủ `A20-7ngay/`, `app.py`, `shared/`, `sample/`, `tv3_web/` |
| `tv2/phase01-dk72` | `afc1233c785b830cb731853d1d04631c64cba754` | Nhánh TV2 cũ; không trộn nguyên cây vào bản UI này |

**Lý do chọn nền `feature/khoa-dk72-3phase` (`eb07861`):** đây là bản TV3 mới nhất trên remote có đầy đủ hợp đồng DK7.2, `sample/route_geometry_fixture.json`, ứng dụng Streamlit đối chiếu (`app.py`) và adapter VIETMAP (`tv3_web/`). Giữ nguyên toàn bộ file gốc của nhóm; chỉ thêm mới trong `A20-7ngay/mobile_demo/`.

## 2. Môi trường & công cụ đã kiểm

| Công cụ | Phiên bản | Ghi chú |
|---|---|---|
| Node.js | `v24.14.1` | Dùng `npm.cmd` / `npx.cmd` trên Windows PowerShell 5.1 |
| npm | `11.11.0` | Lockfile frontend lưu tại `mobile_demo/web/package-lock.json` |
| Python (hệ thống) | `3.13.12` | Có sẵn `requests 2.34.2`, `playwright`, `tzdata 2026.2`, `sklearn 1.9.1` |
| Python (`A20-Khoa/.venv`) | Streamlit `1.69.0`, Folium `1.0.0`, `streamlit_folium` | Dùng chỉ để chạy và chụp baseline `app.py` |
| Trình duyệt kiểm thử | Google Chrome local (qua Playwright `channel="chrome"`) | Chưa kiểm trên máy điện thoại thật (xem U12) |

## 3. Kết quả kiểm thử nền DK7.2 (trên `A20-Mobile-Demo/A20-7ngay/`)

| Lệnh | Kết quả | Tóm tắt |
|---|---|---|
| `python verify.py` | PASS | `OK sample fixture= True edges= 26 rows= 8640 pairs= 576` |
| `python check_api.py` | PASS | `OK mock 8 ca gồm đổi ngày, 2 phương tiện, 0–3 tuyến` |
| `python check_handoff.py` | PASS_CONTRACT_ONLY | `route_source=fixture`, `backend=mock`, `feature_profile=geometry_core`, 8 đặc trưng đúng thứ tự, 2 tuyến, 6 đoạn, 6 kết quả |
| `python -m unittest discover -s tests -v` | PASS | `Ran 12 tests in 0.004s · OK` |

Lưu ý: Không có file `.env` hay `VIETMAP_API_KEY` trong máy local tại thời điểm kiểm. Các script trên hoàn toàn chạy offline bằng Python chuẩn.

## 4. Hiện trạng ứng dụng Streamlit của Khoa (`app.py`)

Đã đối chiếu trực tiếp mã nguồn và ảnh chụp thực tế tại `mobile_demo/docs/evidence/m0_khoa_mobile_390x844.png` và `m0_khoa_desktop_1366x768.png`:

1. Bản đồ Folium cố định chiều cao `500px`, bị đặt giữa tiêu đề, nút xóa và phần hiển thị tọa độ mảng thô `[lat, lon]`, không phủ toàn màn hình.
2. Trên điện thoại, phần chọn phương tiện, giờ khởi hành và khung dự báo bị giấu trong sidebar Streamlit phải bấm mở riêng.
3. Chọn lại điểm bắt buộc bấm **"Xóa hai điểm"** (mất cả A lẫn B), không hỗ trợ kéo ghim, không đảo chiều A/B, không tìm kiếm địa danh.
4. Thanh trạng thái `Deploy` và header mặc định Streamlit chiếm diện tích, mang cảm giác công cụ kỹ thuật/dashboard hơn là ứng dụng bản đồ di động.
5. Adapter `tv3_web/vietmap_client.py` đặt `alternative=false`, ghép nội dung exception mạng vào `VietmapError`; `vietmap_adapter.py` lấy `paths[0]` làm `R0`, `source_kind=probe`, `access_verified=false`. Chưa có bằng chứng nhiều tuyến VIETMAP hoặc quyền dùng tuyến.

## 5. Giới hạn & blocker ghi nhận ở M0

| Mục | Trạng thái M0/M1 | Hướng xử lý |
|---|---|---|
| `VIETMAP_API_KEY` | Chưa có trên máy local | M1 tắt định tuyến thật, dùng rõ ràng luồng **Tuyến mẫu · Thời gian minh họa** từ Python `mock_predict`. |
| Điều khoản vẽ polyline VIETMAP trên nền OSM/CARTO | Chưa được Khoa xác minh | Xem `MAP-ATTRIBUTION-AND-LICENSING.md`. Chỉ mở routing thật ở M2 sau khi Lai và Khoa chốt điều khoản. |
| Model AI Phase 02 (`DK_BACKEND=model`) | Ngoài phạm vi đợt UI này | Không huấn luyện, không nạp artifact ngoài nhóm, không tự gắn nhãn thời gian thực. |
| `check_api.py` / `verify.py` cho `mobile_demo` | Không sửa script gốc | Viết bộ test riêng `mobile_demo/tests/` đối chiếu trực tiếp kết quả server M1 với `build_request` + `mock_predict`. |

## 6. Danh mục 8 địa danh công cộng TP.HCM cho tìm kiếm cục bộ P0

Mọi tọa độ WGS84 dưới đây được đối chiếu từ Wikipedia / Mapcarta / Geoview / HCMUT trước khi đưa vào `hcmcLandmarks.ts`. Chỉ dùng làm danh mục gợi ý điểm mẫu trên máy, **không** gửi truy vấn tự động ra dịch vụ autocomplete bên ngoài.

| Địa điểm | Khu vực | Vĩ độ (lat) | Kinh độ (lon) | Nguồn đối chiếu |
|---|---|---:|---:|---|
| Chợ Bến Thành | Quận 1 | `10.7725` | `106.6980` | Wikipedia / Mapcarta |
| Dinh Độc Lập | Quận 1 | `10.7770` | `106.6954` | Mapcarta / Wikipedia |
| Nhà thờ Đức Bà Sài Gòn | Quận 1 | `10.7797` | `106.6992` | Wikipedia / Latitude.to |
| Sân bay Tân Sơn Nhất | Tân Bình | `10.8189` | `106.6519` | Wikipedia |
| Đại học Bách Khoa TP.HCM | Quận 10 | `10.7721` | `106.6578` | HCMUT (268 Lý Thường Kiệt) |
| Ngã tư Hàng Xanh | Bình Thạnh | `10.8014` | `106.7111` | Geoview |
| Bến xe Miền Đông (cũ) | Bình Thạnh | `10.8149` | `106.7113` | Wikipedia (292 Đinh Bộ Lĩnh) |
| Cầu Sài Gòn | Bình Thạnh – TP. Thủ Đức | `10.7989` | `106.7272` | Wikipedia |
